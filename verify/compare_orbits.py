"""Phase B comparison: apply verify/CRITERION.md (T1/T2/T3 + amendment 1) per linkage.

Run ONLY after verify/orbits/oorb*.csv are committed and pushed (the commit order is the evidence
of independence).  The other orbit files are read through small adapters (`read_other`) whose
column mapping is written after first opening those files; the criterion code (lib/compare.py)
was committed before (cdd0277).

  nice -n 10 ~/dev/projects/asteroids/.envs/verify/env/bin/python verify/compare_orbits.py \
      --mine verify/orbits/oorb.csv --job floor --psv <floored psv> \
      --other findorb <findorb.csv> [--covar <findorb_covar.jsonl>] --sbdb <reference_orbits.csv> \
      --out verify/comparison_floor.csv
"""
import argparse, csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
import oorbrun as O
import compare as Cm
from psv import linkages

WORK = "~/dev/projects/asteroids/data/m1/verify/orbits"


def time_shift_scan(xF0, epoch, obs):
    """CRITERION amendment 1.4 diagnostic: chi^2-minimising uniform obsTime shift of orbit F."""
    grid = np.arange(-120, 121, 5.0)
    c = [O.chi2(xF0, epoch, [dict(o, mjd_utc=o["mjd_utc"] + d / 86400) for o in obs])[0][0]
         for d in grid]
    j = int(np.argmin(c))
    return float(grid[j]), float(c[j])


def compare_one(lid, mine, obs, other, sbdb):
    out = {"linkage_id": lid}
    my_failed = mine is None or str(mine.get("failed")) == "1"
    wd = os.path.join(WORK, mine["_job"], lid) if mine else None
    if not my_failed:
        S = np.load(os.path.join(wd, "samples_state.npy"))
        w = np.load(os.path.join(wd, "samples_weight.npy"))
        c2 = np.load(os.path.join(wd, "samples_chi2.npy"))
        ep = float(mine["epoch_mjd_tt"])
        poor = float(mine["chi2_min"]) / float(mine["dof"]) > 3
        out["poor_fit"] = poor
    for tag, F in (("F", other), ("SBDB", sbdb)):
        if F is None:
            out[tag + "_verdict"] = "one-failed" if not my_failed else "both-failed"
            out[tag + "_note"] = "no %s orbit" % tag
            continue
        F_failed = not F.get("converged", True)
        if my_failed or F_failed:
            out[tag + "_verdict"] = Cm.verdict(my_failed, F_failed)
            continue
        T1 = Cm.t1(S, c2, ep, obs, F["el"], F["kind"], F["epoch"], F.get("rms"), w=w)
        out[tag + "_dchi2"] = T1["dchi2"]
        out[tag + "_cred_level"] = T1["cred_level"]
        out[tag + "_rms_by_oorb"] = T1["rms_F_by_oorb"]
        out[tag + "_rms_reported"] = F.get("rms", "")
        out[tag + "_convention_suspect"] = T1.get("convention_suspect", "")
        flags = []
        if T1["dchi2"] < 0:
            flags.append("F-better-than-chain")
        if T1["dchi2"] < -2:
            flags.append("chain-not-at-minimum")
        if not T1["t1_pass"]:
            dt, cbest = time_shift_scan(T1["state_F_at_epoch"], ep, obs)
            out[tag + "_best_dt_s"] = dt
            out[tag + "_chi2_at_best_dt"] = cbest
        T2 = None
        if tag == "F" and F.get("cov") is not None:
            T2 = Cm.t2(S, ep, F["el"], F["cov"], F["kind"], F["epoch"],
                       sigma_only=F.get("sigma_only", False), w=w)
            out["F_f_in"] = T2["f_in"]
            out["F_vol_ratio"] = T2["vol_ratio_F_over_O"]
            if T2["F_wider"]:
                flags.append("F-wider")
            if T2["sigma_only"]:
                flags.append("sigma-only")
        T3 = Cm.t3(S, ep, obs, T1["state_F_at_epoch"], w=w)
        for k in ("a_p00135", "a_p50", "a_p99865", "sig_a_over_a", "classes", "constraining",
                  "R9973_deg_t+30", "F_offset_over_R_t+30", "R9973_deg_t+365",
                  "F_offset_over_R_t+365"):
            out[tag + "_" + k] = T3.get(k)
        if tag == "SBDB":   # CRITERION: against SBDB only T1 applies
            out[tag + "_verdict"] = "agree" if T1["t1_pass"] else "disagree-centre"
        else:
            out[tag + "_verdict"] = Cm.verdict(False, False, T1, T2, T3, poor_fit=poor)
        if poor:
            flags.append("poor-fit")
        out[tag + "_flags"] = ";".join(flags)
    return out


# ---------------------------------------------------------------------------------------------
# Adapters, written 2026-11-02 AFTER the final oorb.csv was pushed (3ad4cae), on first opening
# the other files.  They change no threshold and no test; they only read the formats.
#
# find_orb (results/pipeline/orbits*/findorb.csv + findorb_covar.jsonl):
#   elements a,e,i,node,argperi,M at epoch_mjd_tdb (=56772.0), converged flag, rms_arcsec
#   (unweighted).  findorb_covar.jsonl holds state_vect + 6x6 covar at epoch_jd.  Verified here,
#   not taken from search/: state_vect is heliocentric ECLIPTIC J2000 (it equals the csv
#   elements propagated 2-body to epoch_jd to 5e-9 au; the equatorial reading is 0.5 au off),
#   and covar maps through my own Kepler Jacobian onto the csv's element sigmas to their rounding.
#   So F's stated covariance is a CARTESIAN covariance at epoch_jd, and T2 is evaluated in that
#   element set (CRITERION T2: "F's element set ... F's covariance exactly as stated").
# SBDB (results/truth/F1/reference_orbits.csv): Horizons osculating a,e,i,node,argperi,M at
#   epoch_mjd_tdb; joined to linkages through linkage_object_membership.csv (number, else
#   provisional designation).  CRITERION: against SBDB only T1.
# ---------------------------------------------------------------------------------------------

def read_findorb(csv_path, jsonl_path):
    cov = {}
    for line in open(jsonl_path):
        j = json.loads(line)
        cov[j["linkage_id"]] = j
    out = {}
    for r in csv.DictReader(open(csv_path)):
        have = all(r[k] not in ("", None) for k in ("a", "e", "i", "node", "argperi", "M"))
        el = {k: float(r[k]) for k in ("a", "e", "i", "node", "argperi", "M")} if have else None
        j = cov.get(r["linkage_id"])
        out[r["linkage_id"]] = {
            "el": el, "kind": "kep", "epoch": float(r["epoch_mjd_tdb"]),
            "rms": r["rms_arcsec"], "converged": r["converged"] == "1" and have,
            "nobs_used": r["nobs_used"], "nobs": r["nobs"],
            "cart": None if j is None else (np.array(j["state_vect"], float),
                                            np.array(j["covar"], float),
                                            float(j["epoch_jd"]) - 2400000.5)}
    return out


def _desig_keys(s):
    s = s.strip()
    keys = set()
    if "(" in s:
        keys.add(s[s.index("(") + 1:s.rindex(")")].strip())
        head = s[:s.index("(")].strip()
    else:
        head = s
    if head:
        keys.add(head.split()[0] if head.split()[0].isdigit() else head)
    return keys


def read_sbdb(ref_path, membership_path):
    ref = {}
    for r in csv.DictReader(open(ref_path)):
        el = {k: float(r[k]) for k in ("a", "e", "i", "node", "argperi", "M")}
        rec = {"el": el, "kind": "kep", "epoch": float(r["epoch_mjd_tdb"]), "rms": None,
               "converged": True, "designation": r["designation"]}
        for k in (r["number"], r["provisional"]):
            if k:
                ref[k.strip()] = rec
    out = {}
    for r in csv.DictReader(open(membership_path)):
        hit = [ref[k] for k in _desig_keys(r["designation"]) if k in ref]
        if hit:
            out[r["linkage_id"]] = dict(hit[0], member_frac=r["frac"], member=r["designation"])
    return out


def t2_cart(S, w, epoch_tt, state_F, cov_F, epoch_cov):
    """CRITERION T2 in F's Cartesian set at F's covariance epoch."""
    SF = O.propagate(S, epoch_tt, epoch_cov)
    d = SF - state_F
    D2 = np.einsum("ni,ni->n", d, np.linalg.solve(cov_F, d.T).T)
    w = w / w.sum()
    f_in = float(w[D2 <= O.CHI2_6_3SIG].sum())
    Cs = np.cov(SF.T, aweights=w)
    vol = float(np.sqrt(abs(np.linalg.det(cov_F)) / abs(np.linalg.det(Cs))))
    return {"t2_pass": f_in >= 0.90, "f_in": f_in, "vol_ratio_F_over_O": vol,
            "F_wider": vol > 10.0, "sigma_only": False}


def compare_linkage(args):
    lid, mine, obs, F, SB = args
    out = {"linkage_id": lid}
    my_failed = mine is None or mine.get("failed") != "0"
    out["my_status"] = ("fitted" if not my_failed else
                        ("not run" if mine and "not run" in mine.get("failure_reason", "") else "failed"))
    if not my_failed:
        wd = os.path.join(WORK, mine["_job"], lid)
        S = np.load(os.path.join(wd, "samples_state.npy"))
        w = np.load(os.path.join(wd, "samples_weight.npy"))
        c2 = np.load(os.path.join(wd, "samples_chi2.npy"))
        ep = float(mine["epoch_mjd_tt"])
        poor = float(mine["chi2_min"]) / float(mine["dof"]) > 3
    for tag, X in (("F", F), ("SBDB", SB)):
        if X is None:
            out[tag + "_verdict"] = "no-orbit" if tag == "SBDB" else ("one-failed" if not my_failed else "both-failed")
            continue
        X_failed = not X["converged"]
        if tag == "F":
            out["F_converged"] = X["converged"]
            out["F_nobs_used"] = "%s/%s" % (X["nobs_used"], X["nobs"])
        else:
            out["SBDB_member"] = X["member"]
            out["SBDB_member_frac"] = X["member_frac"]
        if my_failed or X_failed:
            out[tag + "_verdict"] = Cm.verdict(my_failed, X_failed)
            continue
        flags = []
        if X["el"]["e"] < 1:
            xF0 = O.propagate(Cm.other_state(X["el"], "kep", X["epoch"]), X["epoch"], ep)[0] \
                if abs(X["epoch"] - ep) > 1e-9 else Cm.other_state(X["el"], "kep", X["epoch"])
        else:   # hyperbolic: my elliptic converter does not apply; use F's own state vector
            sv, _, te = X["cart"]
            xF0 = O.propagate(sv, te, ep)[0]
            flags.append("F-hyperbolic(state_vect used)")
        cF, rmsF = O.chi2(xF0, ep, obs)
        d = float(cF[0] - c2.min())
        T1 = {"dchi2": d, "t1_pass": d <= O.CHI2_6_3SIG, "cred_level": float(w[c2 < cF[0]].sum() / w.sum()),
              "rms_F_by_oorb": float(rmsF[0]), "state_F_at_epoch": xF0}
        out[tag + "_dchi2"] = d
        out[tag + "_cred_level"] = T1["cred_level"]
        out[tag + "_rms_by_oorb"] = T1["rms_F_by_oorb"]
        c2b, rmsb = O.chi2(xF0, ep, obs, dyn="2")
        out[tag + "_chi2_2body_diag"] = float(c2b[0])
        out[tag + "_rms_by_oorb_2body_diag"] = float(rmsb[0])
        if X.get("rms") not in (None, ""):
            r = float(X["rms"])
            out[tag + "_rms_reported"] = r
            if abs(rmsF[0] - r) > 0.05 and abs(rmsF[0] - r) > 0.5 * max(r, 1e-6):
                flags.append("convention-suspect")
        if d < 0:
            flags.append("F-better-than-chain")
        if d < -2:
            flags.append("chain-not-at-minimum")
        if not T1["t1_pass"]:
            dt, cb = time_shift_scan(xF0, ep, obs)
            out[tag + "_best_dt_s"], out[tag + "_chi2_at_best_dt"] = dt, cb
        T2 = None
        if tag == "F":
            if X["cart"] is not None:
                sv, cv, te = X["cart"]
                T2 = t2_cart(S, w, ep, sv, cv, te)
                out["F_f_in"], out["F_vol_ratio"] = T2["f_in"], T2["vol_ratio_F_over_O"]
                # DIAGNOSTIC (not a verdict input): median chi2 increase, against these
                # observations and sigma, of 200 points on the surface of F's own 1-sigma
                # ellipsoid.  ~1 if F's covariance is the inverse chi2 curvature at the stated
                # sigma; ~weighted_rms^2 if it was rescaled by the a-posteriori rms.
                rng = np.random.default_rng(int(lid[1:]))
                u = rng.standard_normal((200, 6))
                u /= np.linalg.norm(u, axis=1)[:, None]
                try:
                    Lc = np.linalg.cholesky(cv)
                    pts = O.propagate(sv + u @ Lc.T, te, ep)
                    cpt, _ = O.chi2(pts, ep, obs)
                    out["F_diag_dchi2_on_own_1sig_ellipsoid_median"] = float(np.median(cpt - cF[0]))
                except np.linalg.LinAlgError:
                    flags.append("F-cov-not-PD")
                if T2["F_wider"]:
                    flags.append("F-wider")
            else:
                flags.append("no-F-covariance")
        T3 = Cm.t3(S, ep, obs, xF0, w=w)
        for k in ("a_p00135", "a_p50", "a_p99865", "sig_a_over_a", "classes", "constraining",
                  "R9973_deg_t+30", "F_offset_over_R_t+30", "R9973_deg_t+365", "F_offset_over_R_t+365"):
            out[tag + "_" + k] = T3.get(k)
        if poor:
            flags.append("poor-fit")
        if tag == "SBDB":
            out[tag + "_verdict"] = "agree" if T1["t1_pass"] else "disagree-centre"
        else:
            out[tag + "_verdict"] = Cm.verdict(False, False, T1, T2, T3, poor_fit=poor)
        out[tag + "_flags"] = ";".join(flags)
    return out


def main():
    import multiprocessing as mp
    ap = argparse.ArgumentParser()
    ap.add_argument("--mine", required=True)
    ap.add_argument("--job", required=True)
    ap.add_argument("--psv", required=True)
    ap.add_argument("--findorb", nargs=2, required=True, metavar=("CSV", "COVAR_JSONL"))
    ap.add_argument("--sbdb", nargs=2, required=True, metavar=("REFERENCE_ORBITS", "MEMBERSHIP"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    mine = {r["linkage_id"]: dict(r, _job=a.job) for r in csv.DictReader(open(a.mine))}
    L = linkages(a.psv)
    F = read_findorb(*a.findorb)
    SB = read_sbdb(*a.sbdb)
    tasks = [(lid, mine.get(lid), L[lid], F.get(lid), SB.get(lid)) for lid in sorted(mine)]
    with mp.Pool(a.workers) as pool:
        rows = list(pool.imap(compare_linkage, tasks, chunksize=2))
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(a.out, "w", newline="") as f:
        wr = csv.DictWriter(f, keys)
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (("%.6g" % v) if isinstance(v, float) else v) for k, v in r.items()})
    print("wrote", a.out, len(rows))


if __name__ == "__main__":
    main()
