"""Check: find_orb's covariance C against my information matrix N (same floored observations).
Eigenvalues of L^T N L (L = chol C, PD rows) are 1 if C = N^-1; and the median chi2 increase of
200 random points on C's 1-sigma ellipsoid, evaluated with my non-linear chi2 (cf. check's 1.09)."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adveph import read_psv, observer, resid
PR7 = "/tmp/gp-scratch/asteroids/adv-recovery/pr7"
HERE = os.path.dirname(os.path.abspath(__file__))
cmp_ = pd.read_csv(f"{PR7}/verify/comparison_floor.csv").set_index("linkage_id")
cov = {json.loads(l)["linkage_id"]: json.loads(l) for l in open(f"{PR7}/results/pipeline/orbits_floor0.1/findorb_covar.jsonl")}
psv = read_psv(f"{PR7}/results/pipeline/linkages/observations_floor0.1.psv")
fo = pd.read_csv(f"{PR7}/results/pipeline/orbits_floor0.1/findorb.csv").set_index("linkage_id")
rng = np.random.default_rng(1)
ids = ["L00075", "L00129", "L00138", "L00233", "L00282", "L00242", "L00246"] + \
      list(rng.choice([k for k in cmp_.index if cmp_.loc[k, "F_verdict"] == "disagree-width"], 30, replace=False))
rows = []
for lid in ids:
    j = cov[lid]; te = j["epoch_jd"] - 2400000.5
    sv = np.array(j["state_vect"]); C = np.array(j["covar"])
    o = psv[psv.trkSub == lid]
    robs, tdb = observer(o.obsTime.str.rstrip("Z"))
    ob = {"robs": robs, "tdb": tdb, "ra": np.radians(o.ra.values), "dec": np.radians(o.dec.values), "sra": o.rmsRA.values, "sde": o.rmsDec.values}
    r0 = resid(sv[None, :], te, ob)[0]
    h = np.array([1e-6] * 3 + [1e-8] * 3)
    J = np.empty((len(r0), 6))
    for k in range(6):
        dx = np.zeros(6); dx[k] = h[k]
        J[:, k] = (resid((sv + dx)[None, :], te, ob)[0] - resid((sv - dx)[None, :], te, ob)[0]) / (2 * h[k])
    N = J.T @ J
    Lc = np.linalg.cholesky(C)
    ev = np.linalg.eigvalsh(Lc.T @ N @ Lc)
    u = rng.standard_normal((200, 6)); u /= np.linalg.norm(u, axis=1)[:, None]
    pts = sv + u @ Lc.T
    rr = resid(pts, te, ob)
    dchi = np.einsum("ij,ij->i", rr, rr) - r0 @ r0
    # find_orb's own fit used nobs_used; residual of excluded obs present here
    rows.append({"linkage_id": lid, "verdict": cmp_.loc[lid, "F_verdict"], "eig_min": ev[0], "eig_med": np.median(ev), "eig_max": ev[-1],
                 "median_dchi2_on_1sig_mine": float(np.median(dchi)),
                 "check_median": cmp_.loc[lid, "F_diag_dchi2_on_own_1sig_ellipsoid_median"],
                 "fo_weighted_rms": fo.loc[lid, "weighted_rms"], "nobs_used": fo.loc[lid, "nobs_used"], "nobs": fo.loc[lid, "nobs"]})
df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, "a6_cov_consistency.csv"), index=False)
pd.set_option("display.width", 200)
print(df.round(3).to_string(index=False))
print("median eig of L^T N L over rows:", df.eig_med.median(), " min/max eig medians", df.eig_min.median(), df.eig_max.median())
print("median dchi2 on 1sig (mine) / (check):", df.median_dchi2_on_1sig_mine.median(), df.check_median.median())
