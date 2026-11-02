"""Phase B: fit linkages with OpenOrb ranging/MCMC (verify env python); reads ONLY observation files.

  nice -n 10 ~/dev/projects/asteroids/.envs/verify/env/bin/python verify/fit_linkages.py \
      --workers 5 --epoch 56772 \
      --job floor  data/m1/verify/phaseB/observations_floor0.1.psv  verify/orbits/oorb.csv  ALL \
      --job truesig data/m1/verify/phaseB/observations_07ebb0e.psv  verify/orbits/oorb_truesigma.csv  L00205,L00044,...

Jobs are queued in the order given (put long route-L jobs first); results are appended to each
job's csv as they finish; linkages already in a csv are skipped (resumable).  The inversion epoch
is the common epoch given (MJD TT; = TDB to < 2 ms).  Samples per linkage go to
data/m1/verify/orbits/<job>/<linkage>/samples_{state,weight,chi2}.npy; the csv records the sha256.
"""
import argparse, csv, hashlib, multiprocessing as mp, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
import oorbrun as O
from psv import linkages

WORK = "~/dev/projects/asteroids/data/m1/verify/orbits"
EL = ["a", "e", "i", "node", "argperi", "M", "q", "tp"]
PCT = [("p00135", .00135), ("p01587", .15866), ("p50", .5), ("p84134", .84134), ("p99865", .99865)]
FIELDS = (["linkage_id", "failed", "failure_reason", "route", "method", "epoch_mjd_tt", "nobs",
           "nnights", "arc_days", "sigma_min_arcsec", "nsamp", "ess", "chi2_min", "dof", "rchi2_min",
           "rms_arcsec_best", "stage1", "stage2_ladder", "runtime_s"]
          + ["best_" + e for e in EL]
          + [p + "_" + e for e in EL for p, _ in PCT]
          + ["sd_" + e for e in EL[:6]]
          + ["cov_kep_ut"]  # 21 upper-triangle entries, weighted sample cov of (a,e,i,node,argperi,M)
          + ["frac_hyperbolic", "frac_neo_q_lt_1p3", "samples_sha256"])
METHOD = {"M": "OpenOrb 1.3.0 (burnin patch) oorb --task=ranging: MC-ranging seed (2 nights) -> "
               "MCMC ranging, n-body DE430; weights = repetition pdf",
          "L": "OpenOrb 1.3.0 oorb --task=ranging: MC-ranging ladder (sigma floors 1.0/0.3/0.1/0.03\" "
               "-> true), n-body DE430; weights = importance pdf"}


def circ_unwrap(x, ref):
    return ref + ((x - ref + 180.0) % 360.0 - 180.0)


def fit_one(args):
    job, lid, obs, epoch = args
    wd = os.path.join(WORK, job, lid.replace("/", "_"))
    ns = O.nights_of(obs)
    row = {"linkage_id": lid, "nobs": len(obs), "nnights": len(ns), "epoch_mjd_tt": epoch,
           "arc_days": "%.5f" % (obs[-1]["mjd_utc"] - obs[0]["mjd_utc"]),
           "sigma_min_arcsec": "%.4f" % min(min(o["rmsRA"], o["rmsDec"]) for o in obs)}
    t0 = time.time()
    try:
        if len(ns) < 2:
            raise RuntimeError("fewer than 2 nights")
        r = O.fit(obs, "L" + hashlib.sha1(lid.encode()).hexdigest()[:8], wd, epoch_tt=epoch)
        row.update(stage1=r.get("stage1", ""), stage2_ladder=r.get("stage2_ladder", ""),
                   route=r.get("route", ""), method=METHOD.get(r.get("route", ""), ""))
        if "failed" in r:
            raise RuntimeError(r["failed"])
        S, w = r["state"], O.weights(r)
        c2, rms = O.chi2(S, epoch, obs)
        k = O.kepler(S)
        k["tp"] = epoch + k.pop("tp_rel")
        b = int(np.argmin(c2))
        for ang in ("node", "argperi", "M"):
            k[ang] = circ_unwrap(k[ang], k[ang][b])
        ell = k["e"] < 1
        dof = 2 * len(obs) - 6
        ess = O.ess(w)
        row.update(nsamp=len(S), ess="%.1f" % ess, chi2_min="%.4f" % c2[b], dof=dof,
                   rchi2_min="%.4f" % (c2[b] / dof), rms_arcsec_best="%.4f" % rms[b],
                   frac_hyperbolic="%.4f" % w[~ell].sum(),
                   frac_neo_q_lt_1p3="%.4f" % w[k["q"] < 1.3].sum())
        for e in EL:
            row["best_" + e] = "%.10g" % k[e][b]
            m = ell if e in ("a", "M", "tp") else np.ones(len(S), bool)
            for p, q in PCT:
                row[p + "_" + e] = ("%.10g" % O.wquantile(k[e][m], w[m], q)) if m.any() else ""
        X = np.column_stack([k[e][ell] for e in EL[:6]])
        if len(X) > 6:
            C = np.cov(X.T, aweights=w[ell])
            for j, e in enumerate(EL[:6]):
                row["sd_" + e] = "%.6g" % np.sqrt(C[j, j])
            row["cov_kep_ut"] = " ".join("%.6e" % C[i, j] for i in range(6) for j in range(i, 6))
        os.makedirs(wd, exist_ok=True)
        for nm, arr in (("state", S), ("weight", w), ("chi2", c2)):
            np.save(os.path.join(wd, "samples_%s.npy" % nm), arr)
        row["samples_sha256"] = hashlib.sha256(
            open(os.path.join(wd, "samples_state.npy"), "rb").read()).hexdigest()
        if ess < 50:  # CRITERION amendment 1.2
            row.update(failed=1, failure_reason="ESS %.1f < 50" % ess)
        else:
            row.update(failed=0, failure_reason="")
    except Exception as ex:  # record, never crash the pool
        row.update(failed=1, failure_reason=str(ex)[:200])
    row["runtime_s"] = "%.1f" % (time.time() - t0)
    return job, row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--epoch", type=float, required=True)
    ap.add_argument("--job", nargs=4, action="append", metavar=("NAME", "PSV", "CSV", "IDS"),
                    required=True)
    a = ap.parse_args()
    outs, done, tasks = {}, {}, []
    for name, psv, out, ids in a.job:
        L = linkages(psv)
        sel = sorted(L) if ids == "ALL" else ids.split(",")
        missing = [x for x in sel if x not in L]
        if missing:
            sys.exit("not in %s: %s" % (psv, missing))
        outs[name] = out
        done[name] = {r["linkage_id"]: r for r in csv.DictReader(open(out))} if os.path.exists(out) else {}
        tasks += [(name, lid, L[lid], a.epoch) for lid in sel if lid not in done[name]]
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    print("tasks", len(tasks), flush=True)
    with mp.Pool(a.workers, maxtasksperchild=1) as pool:
        for job, row in pool.imap_unordered(fit_one, tasks):
            done[job][row["linkage_id"]] = row
            with open(outs[job] + ".tmp", "w", newline="") as f:
                wr = csv.DictWriter(f, FIELDS)
                wr.writeheader()
                for lk in sorted(done[job]):
                    wr.writerow({kk: done[job][lk].get(kk, "") for kk in FIELDS})
            os.replace(outs[job] + ".tmp", outs[job])
            print(job, row["linkage_id"], row.get("route"), row["failed"], row.get("failure_reason", ""),
                  row.get("ess"), row.get("rchi2_min"), row.get("p50_a"), row["runtime_s"], flush=True)


if __name__ == "__main__":
    main()
