#!/usr/bin/env python
"""Compare find_orb (frozen least-squares recipe) fits of the null linkages with the real run's residue and pure-known linkages.

    analyse_orbits.py [--orbits results/null/orbits] [--out results/null]

For each fitted null realisation: how many linkages converge by least squares (Sigmas avail = 1), how many observations fo
keeps (nobs_used of nobs), the rms over the USED observations, a and e. A linkage is "fo-clean" if it converged, fo kept all but
at most one observation, and rms <= 0.2 arcsec (the real residue's maximum is 0.135). Truth classes (results/truth/F1/
linkage_classes.csv) are read only to label the real linkages being compared with.
"""
import argparse, glob, json, pathlib
import numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--orbits", default="results/null/orbits"); ap.add_argument("--out", default="results/null")
ap.add_argument("--real", default="results/pipeline/orbits/findorb.csv"); ap.add_argument("--classes", default="results/truth/F1/linkage_classes.csv")
a = ap.parse_args()
real = pd.read_csv(a.real).merge(pd.read_csv(a.classes)[["linkage_id", "cls"]], on="linkage_id")
def prep(d):
    d = d.copy(); d["nrej"] = d.nobs - d.nobs_used; d["bound"] = (d.a > 1.0) & (d.a < 6) & (d.e < 0.7)
    d["clean"] = (d.converged == 1) & (d.nrej <= 1) & (d.rms_arcsec <= 0.2); d["clean_bound"] = d.clean & d.bound
    return d
real = prep(real)
def block(d):
    c = d[d.converged == 1]
    return {"n": int(len(d)), "converged_LSQ": int(len(c)), "frac_keeping_all_but_<=1_obs": float((d.nrej <= 1).mean()), "median_nrej": float(d.nrej.median()),
            "rms_used_q10_50_90_converged": [float(x) for x in c.rms_arcsec.quantile([.1, .5, .9])] if len(c) else None,
            "fo_clean": int(d.clean.sum()), "fo_clean_and_bound_orbit": int(d.clean_bound.sum())}
out = {"real_residue(no_known_label)": block(real[real.cls == "no_known_label"]), "real_pure_known": block(real[real.cls == "pure_known"]), "real_all": block(real)}
rows = []; pooled = {"perm": [], "sky": []}
for f in sorted(glob.glob(f"{a.orbits}/*/findorb.csv")):
    run = pathlib.Path(f).parent.name; d = prep(pd.read_csv(f)); fam = run.split("_")[0]; pooled[fam].append(d.assign(run=run))
    b = block(d); b["run"] = run; rows.append(b)
out["per_run"] = rows
for fam, L in pooled.items():
    if L:
        d = pd.concat(L); out[f"{fam}_pooled"] = block(d); out[f"{fam}_pooled"]["runs"] = len(L)
        out[f"{fam}_fo_clean_per_run"] = [int(x.clean.sum()) for x in L]; out[f"{fam}_fo_clean_bound_per_run"] = [int(x.clean_bound.sum()) for x in L]
        out[f"{fam}_n_linkages_per_run"] = [int(len(x)) for x in L]
pd.DataFrame(rows).to_csv(pathlib.Path(a.out) / "orbits_per_run.csv", index=False)
(pathlib.Path(a.out) / "orbits_summary.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: v for k, v in out.items() if k != "per_run"}, indent=1))
