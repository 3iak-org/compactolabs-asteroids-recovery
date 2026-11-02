"""Attack 1: is the JPL orbit inside OpenOrb's 99.73% interval and find_orb's 3 sigma?

For every linkage with an OpenOrb fit, a converged elliptic find_orb fit and a JPL reference orbit
(all three at MJD 56772.0, heliocentric ecliptic J2000; TT vs TDB difference 1.6 ms ignored):
  * OpenOrb: per element, the [0.135%, 99.865%] interval (a) as written in oorb.csv and (b)
    recomputed here from the weighted samples with my own converter (step quantile).
  * find_orb: per element |el_FO - el_JPL| <= 3 sigma (findorb.csv element sigmas), and the 6-D
    Mahalanobis D^2 of the JPL state in find_orb's Cartesian covariance at the covariance epoch
    (JPL propagated there with my n-body; raw solve, PD rows only, plus eigenvalue-floored forms).
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advlib as A

PR7 = "/tmp/gp-scratch/asteroids/adv-recovery/pr7"
SAMP = "~/dev/projects/asteroids/data/m1/verify/orbits/floor"
HERE = os.path.dirname(os.path.abspath(__file__))
EL = ("a", "e", "i", "node", "argperi", "M")
ANG = ("node", "argperi", "M")

cmp_ = pd.read_csv(f"{PR7}/verify/comparison_floor.csv").set_index("linkage_id")
oo = pd.read_csv(f"{PR7}/verify/orbits/oorb.csv").set_index("linkage_id")
fo = pd.read_csv(f"{PR7}/results/pipeline/orbits_floor0.1/findorb.csv").set_index("linkage_id")
cov = {json.loads(l)["linkage_id"]: json.loads(l) for l in open(f"{PR7}/results/pipeline/orbits_floor0.1/findorb_covar.jsonl")}
cls = pd.read_csv(f"{PR7}/results/truth/F1/linkage_classification.csv").set_index("linkage_id")
ref = pd.read_csv(f"{PR7}/results/truth/F1/reference_orbits.csv")
bynum = {str(int(r.number)): r for r in ref.itertuples() if pd.notna(r.number)}
byprov = {str(r.provisional).strip(): r for r in ref.itertuples() if pd.notna(r.provisional)}

SEVEN = ["L00075", "L00129", "L00138", "L00233", "L00282", "L00242", "L00246"]
rows = []
for lid in cmp_.index:
    if lid not in cls.index or pd.isna(cls.loc[lid, "top_object"]):
        continue
    num, prov = A.parse_object(cls.loc[lid, "top_object"])
    R = bynum.get(num) if num else None
    if R is None:
        R = byprov.get(prov)
    if R is None:
        continue
    if oo.loc[lid, "failed"] != 0:
        continue
    f = fo.loc[lid]
    if f.converged != 1 or pd.isna(f.a) or not (f.e < 1):
        continue
    truth = {c: getattr(R, c) for c in EL}
    truth["q"] = R.q
    S = np.load(f"{SAMP}/{lid}/samples_state.npy")
    w = np.load(f"{SAMP}/{lid}/samples_weight.npy")
    k = A.cart_to_kep(S)
    row = {"linkage_id": lid, "verdict": cmp_.loc[lid, "F_verdict"], "class": cls.loc[lid, "final_class"],
           "object": cls.loc[lid, "top_object"], "top_frac": cls.loc[lid, "top_frac"],
           "SBDB_verdict": cmp_.loc[lid, "SBDB_verdict"], "SBDB_dchi2": cmp_.loc[lid, "SBDB_dchi2"],
           "flags": cmp_.loc[lid, "F_flags"], "a_jpl": R.a, "sbdb_sigma_a": R.sbdb_sigma_a,
           "jpl_cc": R.sbdb_condition_code, "jpl_arc_d": R.sbdb_data_arc_d, "jpl_nobs": R.sbdb_n_obs}
    ok_csv, ok_mine, ok_fo = [], [], []
    for c in EL + ("q",):
        lo, hi = float(oo.loc[lid, f"p00135_{c}"]), float(oo.loc[lid, f"p99865_{c}"])
        t = truth[c]
        if c in ANG:
            mid = float(oo.loc[lid, f"p50_{c}"])
            t = A.wrap_to(t, mid)
        inside = lo <= t <= hi
        row[f"oo_lo_{c}"], row[f"oo_hi_{c}"], row[f"oo_in_{c}"] = lo, hi, inside
        ok_csv.append(inside)
        # my own recomputation
        m = np.isfinite(k[c]) & ((k["e"] < 1) if c in ("a", "M", "q") else True)
        x = k[c][m]
        tt = truth[c]
        if c in ANG:
            cm = A.circ_wmean(x, w[m])
            x = A.wrap_to(x, cm)
            tt = A.wrap_to(tt, cm)
        lo2, hi2 = A.wquantile(x, w[m], [0.00135, 0.99865])
        row[f"my_in_{c}"] = bool(lo2 <= tt <= hi2)
        ok_mine.append(row[f"my_in_{c}"])
        if c in EL:
            sig = float(f[f"{c}_sigma"])
            d = truth[c] - float(f[c])
            if c in ANG:
                d = A.wrap_to(d, 0.0)
            row[f"fo_z_{c}"] = d / sig if sig > 0 else np.inf
            ok_fo.append(abs(row[f"fo_z_{c}"]) <= 3)
    row["oo_all6_in"] = all(ok_csv[:6])
    row["my_all6_in"] = all(ok_mine[:6])
    row["fo_all6_in_3sig"] = all(ok_fo)
    row["fo_max_abs_z"] = max(abs(row[f"fo_z_{c}"]) for c in EL)
    row["oo_width_a"] = row["oo_hi_a"] - row["oo_lo_a"]
    row["fo_sigma_a"] = float(f.a_sigma)
    row["fo_minus_jpl_a"] = float(f.a) - R.a
    # 6-D Mahalanobis of JPL in find_orb's Cartesian covariance
    j = cov.get(lid)
    if j is not None:
        te = j["epoch_jd"] - 2400000.5
        XJ = A.kep_to_cart(R.a, R.e, R.i, R.node, R.argperi, R.M)
        XJn = A.nbody_prop(XJ, 56772.0, te)[0]
        XJ2 = A.kepler_prop(XJ, te - 56772.0)[0]
        sv = np.array(j["state_vect"]); C = np.array(j["covar"])
        ev, V = np.linalg.eigh(C)
        row["min_eig_over_max"] = ev[0] / ev[-1]
        for tag, XX in (("nbody", XJn), ("2body", XJ2)):
            d = XX - sv
            row[f"D2_raw_{tag}"] = float(d @ np.linalg.solve(C, d))
            for fl in (1e-14, 1e-12, 1e-10, 1e-8):
                evf = np.maximum(ev, fl * ev[-1])
                y = V.T @ d
                row[f"D2_floor{fl:g}_{tag}"] = float(np.sum(y * y / evf))
        row["jpl_nbody_minus_2body_au"] = float(np.linalg.norm(XJn[:3] - XJ2[:3]))
    rows.append(row)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(HERE, "a1_truth_coverage.csv"), index=False)

lines = []
def P(s):
    print(s); lines.append(s)

P(f"linkages with OpenOrb fit + converged elliptic find_orb + JPL reference: {len(df)}")
for name, sub in (("the 7 [C]", df[df.linkage_id.isin(SEVEN)]),
                  ("agree (5)", df[df.verdict == "agree"]),
                  ("agree-weak", df[df.verdict == "agree-weak"]),
                  ("disagree-width", df[df.verdict == "disagree-width"]),
                  ("disagree-centre", df[df.verdict == "disagree-centre"]),
                  ("all", df),
                  ("all pure_known", df[df["class"] == "pure_known"]),
                  ("JPL condition code <= 5 (good truth)", df[df.jpl_cc <= 5]),
                  ("JPL condition code <= 5, agree+agree-weak", df[(df.jpl_cc <= 5) & df.verdict.isin(["agree", "agree-weak"])]),
                  ("JPL condition code >= 6 (short-arc truth)", df[df.jpl_cc >= 6])):
    n = len(sub)
    if n == 0:
        continue
    pe = {c: int(sub[f"oo_in_{c}"].sum()) for c in EL + ("q",)}
    fz = {c: int((sub[f"fo_z_{c}"].abs() <= 3).sum()) for c in EL}
    P(f"\n[{name}] n={n}")
    P(f"  OpenOrb 99.73% (oorb.csv) contains JPL, per element: {pe}; all 6: {int(sub.oo_all6_in.sum())}/{n}")
    P(f"  OpenOrb 99.73% (my recompute) all 6: {int(sub.my_all6_in.sum())}/{n}")
    P(f"  find_orb |z|<=3, per element: {fz}; all 6: {int(sub.fo_all6_in_3sig.sum())}/{n}")
    if "D2_raw_nbody" in sub:
        pd_ = sub[sub.min_eig_over_max > 0]
        P(f"  find_orb 6-D D2<=20.06 (raw solve, PD covariances only): {int((pd_.D2_raw_nbody <= 20.062).sum())}/{len(pd_)}"
          f"; floored 1e-14: {int((sub['D2_floor1e-14_nbody'] <= 20.062).sum())}/{n}"
          f"; 1e-12: {int((sub['D2_floor1e-12_nbody'] <= 20.062).sum())}/{n}"
          f"; 1e-10: {int((sub['D2_floor1e-10_nbody'] <= 20.062).sum())}/{n}"
          f"; 1e-8: {int((sub['D2_floor1e-08_nbody'] <= 20.062).sum())}/{n}")

P("\nper-linkage, the 7:")
cols = ["linkage_id", "verdict", "object", "jpl_cc", "jpl_arc_d", "sbdb_sigma_a", "SBDB_verdict", "SBDB_dchi2", "a_jpl", "oo_lo_a", "oo_hi_a",
        "fo_minus_jpl_a", "fo_sigma_a", "fo_max_abs_z", "oo_all6_in", "fo_all6_in_3sig",
        "D2_raw_nbody", "D2_raw_2body", "D2_floor1e-14_nbody", "min_eig_over_max"]
P(df[df.linkage_id.isin(SEVEN)][cols].to_string(index=False))
for c in EL:
    P(f"  7: element {c}: OpenOrb in {df[df.linkage_id.isin(SEVEN)][f'oo_in_{c}'].tolist()}")
open(os.path.join(HERE, "a1_truth_coverage.txt"), "w").write("\n".join(lines) + "\n")
