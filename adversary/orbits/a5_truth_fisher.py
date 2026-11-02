"""Attack 1b: is the JPL orbit inside find_orb's 3-sigma region when that region is computed from
the data (information matrix N, no 12-digit inversion), and inside F's 3-sigma likelihood region?

For each linkage in a1_truth_coverage.csv: N = J^T W J at find_orb's state (my ephemeris, as in
a3); JPL state propagated (my n-body) to find_orb's covariance epoch;
  D2_truth_fisher = d^T N d                      (linear 6-D test, nominal 99.73% at 20.062)
  lr_truth        = chi2(JPL) - chi2(F)          (my 2-body ephemeris over the arc)
  lr_truth_check  = SBDB_dchi2 - F_dchi2         (check's OpenOrb n-body numbers, validation)
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advlib as A
from adveph import read_psv, observer, resid

PR7 = "/tmp/gp-scratch/asteroids/adv-recovery/pr7"
HERE = os.path.dirname(os.path.abspath(__file__))
T = A.CHI2_6_3SIG
cmp_ = pd.read_csv(f"{PR7}/verify/comparison_floor.csv").set_index("linkage_id")
cov = {json.loads(l)["linkage_id"]: json.loads(l) for l in open(f"{PR7}/results/pipeline/orbits_floor0.1/findorb_covar.jsonl")}
psv = read_psv(f"{PR7}/results/pipeline/linkages/observations_floor0.1.psv")
ref = pd.read_csv(f"{PR7}/results/truth/F1/reference_orbits.csv")
a1 = pd.read_csv(os.path.join(HERE, "a1_truth_coverage.csv"))
EL = ("a", "e", "i", "node", "argperi", "M")
rows = []
for r in a1.itertuples():
    lid = r.linkage_id
    j = cov[lid]
    te = j["epoch_jd"] - 2400000.5
    sv = np.array(j["state_vect"])
    o = psv[psv.trkSub == lid]
    robs, tdb = observer(o.obsTime.str.rstrip("Z"))
    ob = {"robs": robs, "tdb": tdb, "ra": np.radians(o.ra.values), "dec": np.radians(o.dec.values),
          "sra": o.rmsRA.values, "sde": o.rmsDec.values}
    r0 = resid(sv[None, :], te, ob)[0]
    h = np.array([1e-6] * 3 + [1e-8] * 3)
    J = np.empty((len(r0), 6))
    for k in range(6):
        dx = np.zeros(6); dx[k] = h[k]
        J[:, k] = (resid((sv + dx)[None, :], te, ob)[0] - resid((sv - dx)[None, :], te, ob)[0]) / (2 * h[k])
    N = J.T @ J
    R = ref[np.isclose(ref.a, r.a_jpl, rtol=0, atol=1e-12)].iloc[0]
    XJ = A.kep_to_cart(*[R[c] for c in EL])
    XJt = A.nbody_prop(XJ, 56772.0, te)[0]
    d = XJt - sv
    rj = resid(XJ, 56772.0, ob)[0]
    rows.append({"linkage_id": lid, "verdict": r.verdict, "jpl_cc": r.jpl_cc,
                 "D2_truth_fisher": float(d @ N @ d), "D2_truth_raw": r.D2_raw_nbody,
                 "lr_truth": float(rj @ rj - r0 @ r0),
                 "lr_truth_check": float(cmp_.loc[lid, "SBDB_dchi2"] - cmp_.loc[lid, "F_dchi2"]),
                 "SBDB_verdict": r.SBDB_verdict, "fo_all6_in_3sig": r.fo_all6_in_3sig, "oo_all6_in": r.oo_all6_in})
df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, "a5_truth_fisher.csv"), index=False)
L = []
def P(x):
    print(x); L.append(str(x))
P(f"validation lr_truth (mine, 2-body) vs check's SBDB_dchi2-F_dchi2 (OpenOrb n-body): median diff "
  f"{np.median(df.lr_truth - df.lr_truth_check):.3f}, 90th pct |diff| {np.percentile(np.abs(df.lr_truth - df.lr_truth_check), 90):.3f}")
for name, m in (("all", np.ones(len(df), bool)), ("JPL cc<=5", df.jpl_cc <= 5), ("JPL cc>=6", df.jpl_cc >= 6),
                ("the 7", df.linkage_id.isin(["L00075", "L00129", "L00138", "L00233", "L00282", "L00242", "L00246"]))):
    s = df[m]
    n = len(s)
    P(f"[{name}] n={n}: JPL inside find_orb 6-D 3sigma (data-derived N) {int((s.D2_truth_fisher <= T).sum())}/{n}; "
      f"(find_orb C as written, raw solve, incl. non-PD) {int((s.D2_truth_raw.between(0, T)).sum())}/{n}; "
      f"inside F's 3sigma likelihood region (lr<=20.06) {int((s.lr_truth <= T).sum())}/{n}; "
      f"find_orb per-element 3sigma all 6 {int(s.fo_all6_in_3sig.sum())}/{n}; OpenOrb 99.73% all 6 {int(s.oo_all6_in.sum())}/{n}")
P(df[df.linkage_id.isin(["L00075", "L00129", "L00138", "L00233", "L00282", "L00242", "L00246"])].to_string(index=False))
open(os.path.join(HERE, "a5_truth_fisher.txt"), "w").write("\n".join(L) + "\n")
