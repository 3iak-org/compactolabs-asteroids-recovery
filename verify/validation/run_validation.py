"""Phase-A validation: fit short arcs of known objects with OpenOrb ranging/MCMC and ask how
often the JPL orbit lies inside our stated uncertainty region.  Run with the verify env python:
  nice -n 10 ~/dev/projects/asteroids/.envs/verify/env/bin/python verify/validation/run_validation.py
Truth = JPL Horizons heliocentric ecliptic-J2000 state at the fit epoch (TDB; our epoch is TT,
|TT-TDB| < 2 ms, negligible).  Outputs verify/validation/results.csv; per-arc samples in
data/m1/verify/validation/<arc>/.
"""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import oorbrun as O
from fetch import horizons_vectors

WORK = "~/dev/projects/asteroids/data/m1/verify/validation"
arcs = json.load(open(os.path.join(HERE, "arcs.json")))
RESCORE = "--rescore" in sys.argv  # recompute statistics from the saved stage-2 .orb, no refit
only = [a for a in sys.argv[1:] if not a.startswith("--")]
out_path = os.path.join(HERE, "results.csv")
done = {}
if os.path.exists(out_path):
    done = {r["arc"]: r for r in csv.DictReader(open(out_path))}
FIELDS = ["arc", "desig", "stn", "rms_from_ades", "nights", "nobs", "span_d", "epoch_tt",
          "failed", "stage1", "runtime_s", "nsamp", "nuniq", "chi2_min", "rms_min_arcsec",
          "chi2_truth", "rms_truth_arcsec", "dchi2_truth", "in_1sig_lr", "in_3sig_lr",
          "cred_level_truth", "ess", "D2_gauss_cart", "a_truth", "a_p0135", "a_p50", "a_p99865",
          "a_pct_truth", "e_truth", "e_p50", "e_pct_truth", "i_truth", "i_p50", "i_pct_truth",
          "sig_a_over_a", "rho_med_au", "route", "stage2_ladder"]
rows = []
for arc in arcs:
    name = arc["arc"]
    if (only and name not in only) or (name in done and not only and not RESCORE):
        if name in done:
            rows.append(done[name])
        continue
    obs = arc["obs"]
    for o in obs:
        o["mjd_utc"] = O.iso_to_mjd_utc(o["obsTime"])
    wd = os.path.join(WORK, name)
    if RESCORE:
        prev = done.get(name, {})
        orb_l = os.path.join(wd, "L3_refine", "ranging_mc.orb")
        orb = orb_l if os.path.exists(orb_l) else os.path.join(wd, "s2", "ranging_mcmc.orb")
        if prev.get("failed") or not os.path.exists(orb):
            rows.append(prev)
            continue
        r = O.read_orb(orb)
        r.update(epoch_tt=float(prev["epoch_tt"]), flavor="mc" if orb == orb_l else "mcmc",
                 route="L" if orb == orb_l else "M", stage1=prev["stage1"],
                 stage1_runtime_s=float(prev["runtime_s"]), stage2_runtime_s=0.0,
                 stage2_ladder=prev.get("stage2_ladder", ""))
    else:
        r = O.fit(obs, "A" + arc["desig"], wd)
    row = {k: arc.get(k) for k in ("arc", "desig", "stn", "rms_from_ades", "nights", "nobs")}
    row["span_d"] = round(arc["span_d"], 3)
    row["epoch_tt"] = r["epoch_tt"]
    row["runtime_s"] = round(r.get("stage1_runtime_s", 0) + r.get("stage2_runtime_s", 0), 1)
    row["stage1"] = r.get("stage1")
    row["stage2_ladder"] = r.get("stage2_ladder", "")
    row["route"] = r.get("route", "")
    truth = np.array(horizons_vectors(arc["desig"] + ";", r["epoch_tt"] + 2400000.5))
    kt = O.kepler(truth)
    row.update(a_truth=kt["a"][0], e_truth=kt["e"][0], i_truth=kt["i"][0])
    if "failed" in r:
        row["failed"] = r["failed"]
        rows.append(row)
        print(name, "FAILED", r["failed"], flush=True)
        S = None
    ct, rt = O.chi2(truth, r["epoch_tt"], obs)
    row.update(chi2_truth=ct[0])
    if "failed" not in r:
        S = r["state"]
        c2, rms = O.chi2(S, r["epoch_tt"], obs)
        w = O.weights(r)
        k = O.kepler(S)
        cov = np.cov(S.T, aweights=w)
        d = truth - np.average(S, axis=0, weights=w)
        D2 = float(d @ np.linalg.solve(cov, d))
        dch = float(ct[0] - c2.min())
        rho = np.linalg.norm(S[:, :3], axis=1)
        row.update(failed="", nsamp=len(S), nuniq=len(np.unique(S[:, 0])), chi2_min=c2.min(),
                   rms_min_arcsec=rms.min(), chi2_truth=ct[0], rms_truth_arcsec=rt[0],
                   dchi2_truth=dch, in_1sig_lr=dch <= O.CHI2_6_1SIG, in_3sig_lr=dch <= O.CHI2_6_3SIG,
                   cred_level_truth=float(w[c2 < ct[0]].sum()), ess=O.ess(w), D2_gauss_cart=D2,
                   a_p0135=O.wquantile(k["a"], w, .00135), a_p50=O.wquantile(k["a"], w, .5),
                   a_p99865=O.wquantile(k["a"], w, .99865),
                   a_pct_truth=float(w[k["a"] < kt["a"][0]].sum()),
                   e_p50=O.wquantile(k["e"], w, .5), e_pct_truth=float(w[k["e"] < kt["e"][0]].sum()),
                   i_p50=O.wquantile(k["i"], w, .5), i_pct_truth=float(w[k["i"] < kt["i"][0]].sum()),
                   sig_a_over_a=float(np.sqrt(np.cov(k["a"], aweights=w)) / O.wquantile(k["a"], w, .5)),
                   rho_med_au=float(np.median(rho)))
        np.save(os.path.join(wd, "samples_state.npy"), S)
        np.save(os.path.join(wd, "samples_weight.npy"), w)
        np.save(os.path.join(wd, "samples_chi2.npy"), c2)
        rows.append(row)
        print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()
                     if k in ("chi2_min", "dchi2_truth", "cred_level_truth", "a_truth", "a_p50",
                              "a_pct_truth", "runtime_s", "nuniq")}, flush=True)
    order = {a["arc"]: n for n, a in enumerate(arcs)}
    allrows = {x["arc"]: x for x in list(done.values()) + rows}
    with open(out_path, "w", newline="") as f:
        wr = csv.DictWriter(f, FIELDS)
        wr.writeheader()
        for x in sorted(allrows.values(), key=lambda x: order[x["arc"]]):
            wr.writerow({kk: (("%.6g" % v) if isinstance(v, float) else v) for kk, v in x.items()
                         if kk in FIELDS})
