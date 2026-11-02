"""Attack 4 (informativeness of 'agree') and the numbers for attack 3 (audit).

Inputs: OpenOrb samples, findorb.csv, reference_orbits.csv, comparison_floor.csv,
and this directory's a1_truth_coverage.csv, a2_t2_robustness.csv, a3_fisher_t2.csv.
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advlib as A
from adveph import read_psv, observer, resid

PR7 = "/tmp/gp-scratch/asteroids/adv-recovery/pr7"
SAMP = "~/dev/projects/asteroids/data/m1/verify/orbits/floor"
HERE = os.path.dirname(os.path.abspath(__file__))
SEVEN = ["L00075", "L00129", "L00138", "L00233", "L00282", "L00242", "L00246"]
L = []
def P(x):
    print(x); L.append(str(x))

cmp_ = pd.read_csv(f"{PR7}/verify/comparison_floor.csv").set_index("linkage_id")
fo = pd.read_csv(f"{PR7}/results/pipeline/orbits_floor0.1/findorb.csv").set_index("linkage_id")
ref = pd.read_csv(f"{PR7}/results/truth/F1/reference_orbits.csv")
a1 = pd.read_csv(os.path.join(HERE, "a1_truth_coverage.csv")).set_index("linkage_id")
a2 = pd.read_csv(os.path.join(HERE, "a2_t2_robustness.csv")).set_index("linkage_id")
a3 = pd.read_csv(os.path.join(HERE, "a3_fisher_t2.csv")).set_index("linkage_id")


def classes(k):
    e, a, q = k["e"], k["a"], k["q"]
    c = np.full(len(e), "other", dtype=object)
    c[(e < 1) & (a > 3.3)] = "outer"
    c[(e < 1) & (a >= 2.0) & (a <= 3.3) & (q >= 1.666)] = "main-belt"
    c[(e < 1) & (q >= 1.3) & (q < 1.666)] = "Mars-crosser"
    c[(e < 1) & (q < 1.3)] = "NEO"
    c[e >= 1] = "hyperbolic"
    return c


# population 'prior': JPL a of all reference orbits
apop = A.wquantile(ref.a.values, np.ones(len(ref)), [0.00135, 0.99865])
P(f"JPL reference population (306 objects): a 99.73% range {apop[0]:.3f}..{apop[1]:.3f} au (width {apop[1]-apop[0]:.3f}); main belt 2.0-3.3 = 1.3 au")

rows = []
for lid in cmp_.index[cmp_.my_status == "fitted"]:
    S = np.load(f"{SAMP}/{lid}/samples_state.npy"); w = np.load(f"{SAMP}/{lid}/samples_weight.npy"); w = w / w.sum()
    k = A.cart_to_kep(S)
    ell = k["e"] < 1
    lo, med, hi = A.wquantile(k["a"][ell], w[ell], [0.00135, 0.5, 0.99865])
    cl = classes(k)
    cf = pd.Series(w).groupby(cl).sum()
    elo, ehi = A.wquantile(k["e"], w, [0.00135, 0.99865])
    ilo, ihi = A.wquantile(k["i"], w, [0.00135, 0.99865])
    r = {"linkage_id": lid, "verdict": cmp_.loc[lid, "F_verdict"], "a_lo": lo, "a_med": med, "a_hi": hi,
         "a_width": hi - lo, "a_halfwidth_over_med": max(med - lo, hi - med) / med,
         "e_width": ehi - elo, "i_width": ihi - ilo, "top_class": cf.idxmax(), "top_class_frac": cf.max(),
         "constraining_mine": bool(max(med - lo, hi - med) / med <= 0.10 and cf.max() >= 0.99),
         "constraining_check": cmp_.loc[lid, "F_constraining"]}
    if lid in fo.index and pd.notna(fo.loc[lid, "a_sigma"]):
        r["fo_6sig_a"] = 6 * fo.loc[lid, "a_sigma"]
        r["width_over_fo6sig"] = r["a_width"] / r["fo_6sig_a"]
    if lid in a1.index:
        r["jpl_sigma_a"] = a1.loc[lid, "sbdb_sigma_a"]; r["jpl_cc"] = a1.loc[lid, "jpl_cc"]
    r["bits_vs_mainbelt_prior"] = np.log2(1.3 / r["a_width"])
    rows.append(r)
df = pd.DataFrame(rows).set_index("linkage_id")
df.to_csv(os.path.join(HERE, "a4_informativeness.csv"))
P(f"my 'constraining' flag equals check's for {int((df.constraining_mine == df.constraining_check).sum())}/{len(df)} fitted rows; "
  f"mine True: {df.index[df.constraining_mine].tolist()}")
P("\nthe 7 [C] orbits: OpenOrb 99.73% interval of a vs find_orb 6 sigma (= its 3-sigma span), JPL sigma, prior")
P(df.loc[SEVEN, ["verdict", "a_lo", "a_hi", "a_width", "a_halfwidth_over_med", "fo_6sig_a", "width_over_fo6sig", "jpl_sigma_a", "jpl_cc",
                 "e_width", "i_width", "top_class", "top_class_frac", "bits_vs_mainbelt_prior"]].to_string())
for g in ("agree", "agree-weak", "disagree-width"):
    s = df[df.verdict == g]
    P(f"[{g}] n={len(s)}: a 99.73% width median {s.a_width.median():.3f} au (range {s.a_width.min():.3f}..{s.a_width.max():.3f}); "
      f"width / find_orb 6 sigma median {s.width_over_fo6sig.median():.2f}; bits vs main-belt prior median {s.bits_vs_mainbelt_prior.median():.2f}")

# ---------------------------------------------------------------- L00282: the two observations find_orb dropped
psv = read_psv(f"{PR7}/results/pipeline/linkages/observations_floor0.1.psv")
o = psv[psv.trkSub == "L00282"].reset_index(drop=True)
robs, tdb = observer(o.obsTime.str.rstrip("Z"))
ob = {"robs": robs, "tdb": tdb, "ra": np.radians(o.ra.values), "dec": np.radians(o.dec.values),
      "sra": o.rmsRA.values, "sde": o.rmsDec.values}
R = ref[ref.provisional == "2014 HJ127"].iloc[0]
XJ = A.kep_to_cart(R.a, R.e, R.i, R.node, R.argperi, R.M)
f = fo.loc["L00282"]
XF = A.kep_to_cart(f.a, f.e, f.i, f.node, f.argperi, f.M)
m = len(o)
for tag, X in (("JPL 2014 HJ127", XJ), ("find_orb", XF)):
    rr = resid(X, 56772.0, ob)[0]
    tot = np.hypot(rr[:m] * o.rmsRA.values, rr[m:] * o.rmsDec.values)
    excl = o.obsTime.isin(f.excluded_obsTimes.split(";")).values
    P(f"L00282 residuals of {tag} (arcsec): excluded obs {np.round(tot[excl], 3).tolist()}; others median {np.median(tot[~excl]):.3f}, max {tot[~excl].max():.3f}; chi2 all 23 = {rr @ rr:.2f}")

# ---------------------------------------------------------------- attack 3 numbers
P("\n--- audit numbers ---")
t1 = a2[a2.verdict.isin(["agree", "agree-weak", "disagree-width"])]
P(f"T1-pass rows {len(t1)}: expected number passing raw T2 if find_orb's covariances were re-rounded at the 12th digit "
  f"= {t1.pert_frac_pass_raw.sum():.1f} (as written: {int((t1.f_raw >= 0.9).sum())}); rows with P(pass) > 0: {int((t1.pert_frac_pass_raw > 0).sum())}")
dw = a2[a2.verdict == "disagree-width"]
P(f"disagree-width rows that would pass raw T2 in >= 1 of 300 re-roundings: {int((dw.pert_frac_pass_raw > 0).sum())}/294; "
  f"expected count passing: {dw.pert_frac_pass_raw.sum():.1f}; would be non-PD in >= 1 re-rounding: {int((dw.pert_frac_PD < 1).sum())}")
nonpd = a2[(a2.verdict == "agree-weak") & (a2.n_neg_eig > 0)].index
g = a1.loc[a1.index.intersection(nonpd)]
gg = g[g.jpl_cc <= 5]
P(f"41 non-PD agree-weak: with JPL reference + fit {len(g)}; JPL cc<=5 {len(gg)}: OpenOrb 99.73% contains JPL in all 6 elements "
  f"{int(gg.oo_all6_in.sum())}/{len(gg)}; a {int(gg.oo_in_a.sum())}, e {int(gg.oo_in_e.sum())}, i {int(gg.oo_in_i.sum())}, q {int(gg.oo_in_q.sum())}")
P(f"   same 41, all JPL cc: all 6 {int(g.oo_all6_in.sum())}/{len(g)}; a {int(g.oo_in_a.sum())}/{len(g)}")
P(f"   find_orb per-element 3 sigma contains JPL (cc<=5) all 6: {int(gg.fo_all6_in_3sig.sum())}/{len(gg)}")
P(f"   OpenOrb top class of the 41: {df.loc[nonpd, 'top_class'].value_counts().to_dict()}")
gd = a1[(a1.jpl_cc <= 5)]
P(f"all good-truth rows (cc<=5) n={len(gd)}: OpenOrb a-interval excludes JPL in {int((~gd.oo_in_a).sum())}, i-interval in {int((~gd.oo_in_i).sum())}")
P(f"JPL inside the 7's OpenOrb intervals, all 6 elements: {int(a1.loc[SEVEN].oo_all6_in.sum())}/7; of these JPL cc<=5: {a1.loc[SEVEN][a1.loc[SEVEN].jpl_cc <= 5].index.tolist()}")
open(os.path.join(HERE, "a4_informativeness_audit.txt"), "w").write("\n".join(L) + "\n")
