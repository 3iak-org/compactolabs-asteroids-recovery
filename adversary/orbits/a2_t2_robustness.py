"""Attack 2: robustness of T2 (f_in) to the conditioning of find_orb's 12-digit covariance.

For every linkage with OpenOrb samples and a find_orb covariance:
  samples (heliocentric ecliptic cartesian, MJD 56772 TT) -> my 2-body propagator -> find_orb's
  covariance epoch; D2 = d^T C^-1 d against find_orb's state_vect; f_in = weighted fraction D2<=20.062.
Variants:
  raw         : np.linalg.solve on C as written (what check did)
  floorX      : eigenvalues of C floored at X * largest (X = 1e-14, 1e-12, 1e-10, 1e-8), raw units
  corrfloorX  : same floor applied to the correlation matrix (unit-free), then rescaled back
  pert        : N_DRAW random perturbations of every upper-triangle entry by U(-0.5,0.5) units in its
                12th significant digit (symmetric); f_in by raw solve; fraction of draws PD
  pert_floor14: f_in of each perturbed draw with the 1e-14 floor
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advlib as A

PR7 = "/tmp/gp-scratch/asteroids/adv-recovery/pr7"
SAMP = "~/dev/projects/asteroids/data/m1/verify/orbits/floor"
HERE = os.path.dirname(os.path.abspath(__file__))
N_DRAW = 300
FLOORS = (1e-14, 1e-12, 1e-10, 1e-8)
T = A.CHI2_6_3SIG

cmp_ = pd.read_csv(f"{PR7}/verify/comparison_floor.csv").set_index("linkage_id")
cov = {json.loads(l)["linkage_id"]: json.loads(l) for l in open(f"{PR7}/results/pipeline/orbits_floor0.1/findorb_covar.jsonl")}


def digit_unit(C):
    """Unit of the 12th significant digit of each entry (as written: 12 significant digits)."""
    with np.errstate(divide="ignore"):
        ex = np.floor(np.log10(np.abs(C)))
    u = 10.0 ** (ex - 11)
    u[~np.isfinite(u)] = 0
    return u


def fin(D2, w):
    return float(w[D2 <= T].sum() / w.sum())


def D2_eig(d, ev, V):
    y = d @ V
    return np.sum(y * y / ev[None, :], axis=1)


rng = np.random.default_rng(20261102)
rows = []
for lid in cmp_.index:
    r = cmp_.loc[lid]
    if pd.isna(r.F_f_in) or lid not in cov:
        continue
    j = cov[lid]
    te = j["epoch_jd"] - 2400000.5
    sv = np.array(j["state_vect"]); C = np.array(j["covar"])
    S = np.load(f"{SAMP}/{lid}/samples_state.npy")
    w = np.load(f"{SAMP}/{lid}/samples_weight.npy")
    SF = A.kepler_prop(S, te - 56772.0)
    d = SF - sv
    out = {"linkage_id": lid, "verdict": r.F_verdict, "flags": r.F_flags, "f_in_check": r.F_f_in}
    ev, V = np.linalg.eigh(C)
    out["min_eig_over_max"] = ev[0] / ev[-1]
    out["n_neg_eig"] = int((ev < 0).sum())
    Dr = np.einsum("ni,ni->n", d, np.linalg.solve(C, d.T).T)
    out["f_raw"] = fin(Dr, w)
    out["frac_D2_neg_raw"] = float(w[Dr < 0].sum() / w.sum())
    for fl in FLOORS:
        out[f"f_floor{fl:g}"] = fin(D2_eig(d, np.maximum(ev, fl * ev[-1]), V), w)
    s = np.sqrt(np.diag(C))
    Rm = C / np.outer(s, s)
    er, Vr = np.linalg.eigh(Rm)
    out["corr_min_eig"] = er[0]
    dn = d / s
    for fl in FLOORS:
        out[f"f_corrfloor{fl:g}"] = fin(D2_eig(dn, np.maximum(er, fl * er[-1]), Vr), w)
    # perturbations at the 12th significant digit
    u = digit_unit(C)
    iu = np.triu_indices(6)
    fr, ff, pdok, mins = [], [], [], []
    for _ in range(N_DRAW):
        P = np.zeros((6, 6))
        P[iu] = rng.uniform(-0.5, 0.5, len(iu[0])) * u[iu]
        P = P + np.triu(P, 1).T
        Cp = C + P
        evp, Vp = np.linalg.eigh(Cp)
        mins.append(evp[0] / evp[-1])
        pdok.append(evp[0] > 0)
        Dp = D2_eig(d, evp, Vp)
        fr.append(fin(Dp, w))
        ff.append(fin(D2_eig(d, np.maximum(evp, 1e-14 * evp[-1]), Vp), w))
    fr, ff = np.array(fr), np.array(ff)
    out.update(pert_frac_PD=float(np.mean(pdok)), pert_mineig_min=float(np.min(mins)),
               pert_mineig_max=float(np.max(mins)), pert_f_raw_min=fr.min(), pert_f_raw_med=float(np.median(fr)),
               pert_f_raw_max=fr.max(), pert_frac_pass_raw=float(np.mean(fr >= 0.9)),
               pert_f_floor14_min=ff.min(), pert_f_floor14_max=ff.max(),
               pert_frac_pass_floor14=float(np.mean(ff >= 0.9)))
    rows.append(out)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, "a2_t2_robustness.csv"), index=False)

SEVEN = ["L00075", "L00129", "L00138", "L00233", "L00282", "L00242", "L00246"]
L = []
def P(x):
    print(x); L.append(str(x))

P(f"rows: {len(df)}; max |f_raw - f_in_check| = {np.max(np.abs(df.f_raw - df.f_in_check)):.2e}")
P(f"negative-eigenvalue covariances: {int((df.n_neg_eig > 0).sum())} of {len(df)} compared rows "
  f"(of {len(cov)} in jsonl: {sum(np.linalg.eigvalsh(np.array(j['covar']))[0] < 0 for j in cov.values())})")
neg = df[df.n_neg_eig > 0]
allneg = [k for k, j in cov.items() if np.linalg.eigvalsh(np.array(j["covar"]))[0] < 0]
extra = sorted(set(allneg) - set(neg.linkage_id))
for k in extra:
    rr = cmp_.loc[k]
    P(f"negative-eigenvalue covariance NOT among compared rows: {k}: my_status={rr.my_status}, F_verdict={rr.F_verdict}, "
      f"SBDB_verdict={rr.SBDB_verdict}, F_flags={rr.F_flags}")
P("neg-eig rows by verdict: " + str(neg.verdict.value_counts().to_dict()))
P("neg-eig rows without F-cov-not-PD flag: " + str(neg[~neg["flags"].fillna("").str.contains("F-cov-not-PD")].linkage_id.tolist()))
groups = {"agree(5)": df[df.verdict == "agree"],
          "agree-weak PD (L00242,L00246)": df[(df.verdict == "agree-weak") & (df.n_neg_eig == 0)],
          "agree-weak non-PD (41)": df[(df.verdict == "agree-weak") & (df.n_neg_eig > 0)],
          "disagree-width": df[df.verdict == "disagree-width"],
          "disagree-centre": df[df.verdict == "disagree-centre"]}
cols = ["f_raw"] + [f"f_floor{fl:g}" for fl in FLOORS] + [f"f_corrfloor{fl:g}" for fl in FLOORS]
for g, sub in groups.items():
    P(f"\n[{g}] n={len(sub)}")
    P(f"  min_eig/max range {sub.min_eig_over_max.min():.2e} .. {sub.min_eig_over_max.max():.2e}; "
      f"corr min eig range {sub.corr_min_eig.min():.2e} .. {sub.corr_min_eig.max():.2e}")
    for c in cols:
        P(f"  {c:18s}: f_in range {sub[c].min():.3f} .. {sub[c].max():.3f}, median {sub[c].median():.3f}; pass(>=0.9) {int((sub[c] >= 0.9).sum())}/{len(sub)}")
    P(f"  perturbed draws: frac PD range {sub.pert_frac_PD.min():.2f} .. {sub.pert_frac_PD.max():.2f}; "
      f"raw f_in over all draws {sub.pert_f_raw_min.min():.3f} .. {sub.pert_f_raw_max.max():.3f}; "
      f"rows whose pass/fail flips in some draw (raw): {int(((sub.pert_frac_pass_raw > 0) & (sub.pert_frac_pass_raw < 1)).sum())}; "
      f"floor1e-14 f_in over draws {sub.pert_f_floor14_min.min():.3f} .. {sub.pert_f_floor14_max.max():.3f}")
P("\nthe 7:")
P(df[df.linkage_id.isin(SEVEN)][["linkage_id", "verdict", "f_in_check", "f_raw", "min_eig_over_max", "corr_min_eig",
    "f_floor1e-10", "f_floor1e-08", "f_corrfloor1e-10", "f_corrfloor1e-08", "pert_frac_PD", "pert_f_raw_min", "pert_f_raw_max",
    "pert_frac_pass_raw"]].to_string(index=False))
# how many verdict changes under each variant (T2 only; T1/T3 unchanged)
P("\nT2-pass counts among T1-pass rows under each variant (check: 49 pass incl. 41 artefacts):")
t1 = df[df.verdict.isin(["agree", "agree-weak", "disagree-width"])]
for c in cols:
    P(f"  {c:18s}: T2 pass {int((t1[c] >= 0.9).sum())}/{len(t1)}")
open(os.path.join(HERE, "a2_t2_robustness.txt"), "w").write("\n".join(L) + "\n")
