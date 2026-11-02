#!/usr/bin/env python
"""Aggregate the null realisations in results/null/runs/ and compare them with the frozen real run.

    analyse.py [--runs results/null/runs] [--out results/null]

Writes results/null/null_counts.csv (one row per realisation), results/null/null_linkage_features.csv (pooled null linkages with
post-hoc labels) and results/null/analysis.json. The headline counts (n_linkages) use nothing but the pipeline's own output.
Truth labels (results/truth/F1/input_labels.csv) are read ONLY afterwards, to describe what the null linkages are made of;
they never feed a count that is reported as the null expectation.
"""
import argparse, json, pathlib, glob
import numpy as np, pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument("--runs", default="results/null/runs"); ap.add_argument("--out", default="results/null")
ap.add_argument("--labels", default="results/truth/F1/input_labels.csv")
ap.add_argument("--classes", default="results/truth/F1/linkage_classes.csv")
ap.add_argument("--real-lp", default="~/dev/projects/asteroids/data/m1/pipeline/run/LPsum.csv")
ap.add_argument("--real-summary", default="results/pipeline/linkages/linkage_summary.csv")
ap.add_argument("--real-features", default="results/truth/F1/linkage_features.csv")
a = ap.parse_args()
R = pathlib.Path(a.runs); O = pathlib.Path(a.out)
lab = pd.read_csv(a.labels, dtype={"measid": str}).set_index("measid").designation

rows, feats = [], []
for d in sorted(R.iterdir()):
    if not (d / "summary.json").exists():
        continue
    s = json.load(open(d / "summary.json")); L = pd.read_csv(d / "linkages.csv"); D = pd.read_csv(d / "linkage_dets.csv", dtype={"measid": str})
    fam = d.name.split("_")[0]
    D["des"] = D.measid.map(lab)  # NaN for unlabelled and for fake.* dets
    g = D.groupby("linkage_id")
    comp = pd.DataFrame({"n_labelled": g.des.apply(lambda x: int(x.notna().sum())), "frac_unlabelled": g.des.apply(lambda x: float(x.isna().mean())),
                         "n_objects": g.des.apply(lambda x: int(x.dropna().nunique())),
                         "top_n": g.des.apply(lambda x: int(x.value_counts().iloc[0]) if x.notna().any() else 0)})
    L = L.merge(comp, left_on="linkage_id", right_index=True)
    L["run"] = d.name; L["family"] = fam
    feats.append(L)
    nn = s["n_linkages_by_nights"]
    unl = int((L.n_labelled == 0).sum())
    rows.append({"run": d.name, "family": fam, "n_linkages": s["n_linkages"], "n3": nn.get("3", 0), "n4": nn.get("4", 0), "n5": nn.get("5", 0),
                 "unlabelled_linkages": unl, "mostly_unlabelled_80pct": int((L.frac_unlabelled >= 0.8).sum()), "multi_known_object_linkages": int((L.n_objects >= 2).sum()), "linkages_with_a_known_object_in_2plus_dets": int((L.top_n >= 2).sum()),
                 "n_linked_dets": s["n_linked_dets"], "tracklets": s["funnel"]["tracklets"], "pairdets": s["funnel"]["pairdets"],
                 "heliolinc_clusters": s["funnel"]["heliolinc_clusters"], "n_with_planted": s["n_linkages_with_fake"],
                 "date_utc": s["provenance"]["date_utc"], "git_sha": s["provenance"]["git_sha"]})
C = pd.DataFrame(rows); C.to_csv(O / "null_counts.csv", index=False)
F = pd.concat(feats, ignore_index=True) if feats else pd.DataFrame(); F.to_csv(O / "null_linkage_features.csv", index=False)

# the frozen real run
lp = pd.read_csv(a.real_lp).rename(columns=lambda c: c.lstrip("#")); sm = pd.read_csv(a.real_summary); cls = pd.read_csv(a.classes); ft = pd.read_csv(a.real_features)
real = sm.merge(cls[["linkage_id", "cls", "n_labelled"]], on="linkage_id").merge(ft[["linkage_id", "mag_median"]], on="linkage_id")
real["astromRMS_arcsec"] = real.hl_astromRMS_arcsec
lpi = lp.reset_index(drop=True); lpi["linkage_id"] = [f"L{i + 1:05d}" for i in range(len(lpi))]
real = real.merge(lpi[["linkage_id", "orbit_a", "orbit_e", "totRMS"]], on="linkage_id")

def summarize(x):
    x = np.asarray(x, float)
    return {"n": int(len(x)), "mean": float(x.mean()), "sd": float(x.std(ddof=1)) if len(x) > 1 else None, "min": float(x.min()), "max": float(x.max()),
            "values": [int(v) if float(v).is_integer() else float(v) for v in x]}

out = {"real_frozen": {"linkages": int(len(real)), "by_class": real.cls.value_counts().to_dict(),
                       "by_nights": {int(k): int(v) for k, v in real.n_nights.value_counts().sort_index().items()}}}
for fam, g in C.groupby("family"):
    out[fam] = {"n_realisations": int(len(g)), "runs": g.run.tolist(), "n_linkages": summarize(g.n_linkages), "unlabelled_linkages": summarize(g.unlabelled_linkages), "mostly_unlabelled_80pct": summarize(g.mostly_unlabelled_80pct),
                "multi_known_object_linkages": summarize(g.multi_known_object_linkages),
                "n_linkages_3night": summarize(g.n3), "n_linkages_4night": summarize(g.n4), "n_linkages_5night": summarize(g.n5),
                "tracklets": summarize(g.tracklets), "heliolinc_clusters": summarize(g.heliolinc_clusters)}
q = lambda x: [float(v) for v in np.quantile(x, [.1, .5, .9])]
if len(F):
    resid = real[real.cls == "no_known_label"]
    nulls = F[F.family.isin(["perm", "sky"])]
    out["features"] = {
        "residue_real(no_known_label)": {"n": int(len(resid)), "n_det_q10_50_90": q(resid.n_det), "astromRMS_q10_50_90": q(resid.astromRMS_arcsec), "mag_median_q10_50_90": q(resid.mag_median),
                                         "frac_3night": float((resid.n_nights == 3).mean()), "orbit_a_q10_50_90": q(resid.orbit_a), "orbit_e_q10_50_90": q(resid.orbit_e)},
        "pure_known_real": {"n": int((real.cls == "pure_known").sum()), "n_det_q10_50_90": q(real[real.cls == "pure_known"].n_det), "astromRMS_q10_50_90": q(real[real.cls == "pure_known"].astromRMS_arcsec),
                            "mag_median_q10_50_90": q(real[real.cls == "pure_known"].mag_median), "orbit_a_q10_50_90": q(real[real.cls == "pure_known"].orbit_a)}}
    for fam, g in nulls.groupby("family"):
        gg = g[g.n_labelled == 0]
        out["features"][f"{fam}_all"] = {"n": int(len(g)), "n_det_q10_50_90": q(g.n_det), "astromRMS_q10_50_90": q(g.astromRMS_arcsec), "mag_median_q10_50_90": q(g.mag_median),
                                         "frac_3night": float((g.n_nights == 3).mean()), "orbit_a_q10_50_90": q(g.orbit_a), "orbit_e_q10_50_90": q(g.orbit_e),
                                         "frac_with_known_object_2plus_dets": float((g.top_n >= 2).mean())}
        out["features"][f"{fam}_unlabelled"] = {"n": int(len(gg)), "n_det_q10_50_90": q(gg.n_det) if len(gg) else None, "astromRMS_q10_50_90": q(gg.astromRMS_arcsec) if len(gg) else None,
                                                "mag_median_q10_50_90": q(gg.mag_median) if len(gg) else None}
(O / "analysis.json").write_text(json.dumps(out, indent=1) + "\n")
print(C.drop(columns=["date_utc", "git_sha"]).to_string())
print(json.dumps({k: v for k, v in out.items() if k != "features"}, indent=1)[:3000])
