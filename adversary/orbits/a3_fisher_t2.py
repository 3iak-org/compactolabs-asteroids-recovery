"""Attack 2b: T2 with find_orb's covariance replaced by an information matrix computed here from
the observations (no inversion of a near-singular 12-digit matrix), plus the likelihood-ratio form.

My own ephemeris: two-body (advlib.kepler_prop; find_orb's fits are unperturbed), light-time
iterated, astrometric RA/Dec from W84 (MPC parallax constants 289.19358, 0.865572, -0.499793),
Earth from astropy's builtin (ERFA epv00) ephemeris, ICRS -> ecliptic J2000 by obliquity 84381.448".
Observations: observations_floor0.1.psv (the floored sigma both fitters used).

Per linkage with OpenOrb samples and a find_orb state:
  chi2_F_mine         my chi^2 of find_orb's state (validation vs check's 2-body F chi^2)
  N = J^T W J         at find_orb's state (central differences), in find_orb's Cartesian set
  f_fisher            weighted fraction of OpenOrb samples (2-body to the covariance epoch) with
                      d^T N d <= 20.062  (T2 with a well-conditioned, data-derived covariance N^-1)
  f_lr_oorb           weighted fraction with chi2_s(OpenOrb n-body) - chi2_F(OpenOrb) <= 20.062
                      (non-linear likelihood-ratio version: is the sample inside F's 3-sigma
                      likelihood region?), from samples_chi2.npy and check's F_dchi2
  sig_ratio_*         my N^-1 vs find_orb's covariance (diagonal sigma ratios)
"""
import json, os, sys, warnings
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advlib as A
warnings.filterwarnings("ignore")
from adveph import read_psv, observer, radec, resid
PR7 = "/tmp/gp-scratch/asteroids/adv-recovery/pr7"
SAMP = "~/dev/projects/asteroids/data/m1/verify/orbits/floor"
HERE = os.path.dirname(os.path.abspath(__file__))
T = A.CHI2_6_3SIG
cmp_ = pd.read_csv(f"{PR7}/verify/comparison_floor.csv").set_index("linkage_id")
oo = pd.read_csv(f"{PR7}/verify/orbits/oorb.csv").set_index("linkage_id")
cov = {json.loads(l)["linkage_id"]: json.loads(l) for l in open(f"{PR7}/results/pipeline/orbits_floor0.1/findorb_covar.jsonl")}
psv = read_psv(f"{PR7}/results/pipeline/linkages/observations_floor0.1.psv")
a2 = pd.read_csv(os.path.join(HERE, "a2_t2_robustness.csv")).set_index("linkage_id")

rows = []
for lid in a2.index:
    j = cov[lid]
    te = j["epoch_jd"] - 2400000.5
    sv = np.array(j["state_vect"]); Cf = np.array(j["covar"])
    o = psv[psv.trkSub == lid]
    robs, tdb = observer(o.obsTime.str.rstrip("Z"))
    ob = {"robs": robs, "tdb": tdb, "ra": np.radians(o.ra.values), "dec": np.radians(o.dec.values),
          "sra": o.rmsRA.values, "sde": o.rmsDec.values}
    r0 = resid(sv[None, :], te, ob)[0]
    chi2F = float(r0 @ r0)
    # Jacobian, central differences
    h = np.array([1e-6] * 3 + [1e-8] * 3)
    J = np.empty((len(r0), 6))
    for k in range(6):
        dx = np.zeros(6); dx[k] = h[k]
        J[:, k] = (resid((sv + dx)[None, :], te, ob)[0] - resid((sv - dx)[None, :], te, ob)[0]) / (2 * h[k])
    N = J.T @ J
    sc = np.sqrt(np.diag(N))
    Ns = N / np.outer(sc, sc)
    Cm = np.linalg.inv(Ns) / np.outer(sc, sc)  # my covariance, inverted in the scaled set
    S = np.load(f"{SAMP}/{lid}/samples_state.npy")
    w = np.load(f"{SAMP}/{lid}/samples_weight.npy"); w = w / w.sum()
    c2 = np.load(f"{SAMP}/{lid}/samples_chi2.npy")
    d = A.kepler_prop(S, te - 56772.0) - sv
    D2 = np.einsum("ni,ij,nj->n", d, N, d)
    f_fisher = float(w[D2 <= T].sum())
    chi2F_oorb = float(cmp_.loc[lid, "F_dchi2"]) + float(oo.loc[lid, "chi2_min"])
    lr = c2 - chi2F_oorb
    f_lr = float(w[lr <= T].sum())
    # my own 2-body chi^2 of 200 samples, to validate against OpenOrb's samples_chi2
    idx = np.argsort(-w)[:200]
    rs_ = resid(S[idx], 56772.0, ob)
    c2m = np.einsum("ij,ij->i", rs_, rs_)
    ev = np.linalg.eigvalsh(Ns)
    rows.append({"linkage_id": lid, "verdict": a2.loc[lid, "verdict"], "n_obs": len(o),
                 "chi2_F_mine": chi2F, "chi2_F_2body_check": cmp_.loc[lid, "F_chi2_2body_diag"],
                 "f_in_check": a2.loc[lid, "f_in_check"], "f_floor1e-14": a2.loc[lid, "f_floor1e-14"],
                 "f_fisher": f_fisher, "f_lr_oorb": f_lr,
                 "median_D2_fisher": float(np.median(D2)), "median_lr": float(np.median(lr)),
                 "N_scaled_cond": float(ev[-1] / ev[0]),
                 "sig_ratio_mine_over_fo_x": float(np.sqrt(Cm[0, 0] / Cf[0, 0])),
                 "sig_ratio_mine_over_fo_vx": float(np.sqrt(Cm[3, 3] / Cf[3, 3])),
                 "max_abs_sig_logratio": float(np.max(np.abs(0.5 * np.log(np.diag(Cm) / np.diag(Cf))))),
                 "chi2_samples_mine_vs_oorb_median_diff": float(np.median(c2m - c2[idx])),
                 "chi2_samples_mine_vs_oorb_max_absdiff": float(np.max(np.abs(c2m - c2[idx]))),
                 "D2_findorb_cov_on_mine": float(np.median(np.einsum("ni,ij,nj->n", d, np.linalg.pinv(Cf), d)))})
    if len(rows) % 50 == 0:
        print(len(rows), flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, "a3_fisher_t2.csv"), index=False)
L = []
def P(x):
    print(x); L.append(str(x))

P(f"rows {len(df)}")
P(f"validation: my chi2(F) vs check's 2-body chi2(F): median diff {np.median(df.chi2_F_mine - df.chi2_F_2body_check):.4f}, "
  f"max |diff| {np.max(np.abs(df.chi2_F_mine - df.chi2_F_2body_check)):.4f}")
P(f"validation: my 2-body chi2 of 200 top-weight samples vs OpenOrb n-body samples_chi2: median of per-row median diff "
  f"{df.chi2_samples_mine_vs_oorb_median_diff.median():.3f}; max over rows of max|diff| {df.chi2_samples_mine_vs_oorb_max_absdiff.max():.3f}")
P(f"validation: my N^-1 vs find_orb covariance, per-row max |log sigma ratio| over the 6 diagonals: median {df.max_abs_sig_logratio.median():.4f}, max {df.max_abs_sig_logratio.max():.4f}")
SEVEN = ["L00075", "L00129", "L00138", "L00233", "L00282", "L00242", "L00246"]
grp = {"7 [C]": df.linkage_id.isin(SEVEN),
       "41 non-PD agree-weak": (df.verdict == "agree-weak") & ~df.linkage_id.isin(SEVEN),
       "disagree-width": df.verdict == "disagree-width",
       "disagree-centre": df.verdict == "disagree-centre"}
for g, m in grp.items():
    s = df[m]
    P(f"\n[{g}] n={len(s)}")
    for c in ("f_in_check", "f_floor1e-14", "f_fisher", "f_lr_oorb"):
        P(f"  {c:14s}: range {s[c].min():.3f} .. {s[c].max():.3f}, median {s[c].median():.3f}, pass(>=0.9) {int((s[c] >= 0.9).sum())}/{len(s)}")
P("\nthe 7:")
P(df[df.linkage_id.isin(SEVEN)][["linkage_id", "verdict", "f_in_check", "f_fisher", "f_lr_oorb", "median_D2_fisher", "median_lr", "chi2_F_mine", "chi2_F_2body_check"]].to_string(index=False))
P("\nrows passing T2 with the data-derived information matrix (f_fisher >= 0.9):")
P(df[df.f_fisher >= 0.9][["linkage_id", "verdict", "f_in_check", "f_floor1e-14", "f_fisher", "f_lr_oorb"]].to_string(index=False))
open(os.path.join(HERE, "a3_fisher_t2.txt"), "w").write("\n".join(L) + "\n")
