"""Phase 2 (3): final class of every comp linkage.  Combines labels (JPL/Horizons), the SkyBoT cone check, the coherent-offset test and the
artifact features.  Classes:
  pure_known                     every detection within the label radius of ONE known object
  known_with_outlier_detection   one unlabelled detection lies <=1.5" from the dominant object's ephemeris (counts as impure under the STRICT rule)
  mislink_known_plus_other       a known object's detections plus >=2 detections that are not it (far from its ephemeris)
  mislink_multi_known            detections of >=2 known objects (none)
  artifact                       >=50% of detections carry an artifact signature (static counterpart in >=3 other exposures, FWHM<0.35 of the exposure median,
                                 on a Hough line of >=8 detections) or the cubic-in-time fit rms > 0.5"
  residue                        coherent mover, no artifact signature, no known object (JPL candidate list, offset-coherence test, SkyBoT) -- an [H] count,
                                 never 'new'
"""
import os, json
import numpy as np, pandas as pd
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
C = pd.read_csv(f"{R}/linkage_classes.csv"); F = pd.read_csv(f"{R}/linkage_features.csv"); df = pd.read_csv(f"{R}/detection_features.csv")
ll = pd.read_csv(f"{R}/linkage_detection_labels.csv"); OM = pd.read_csv(f"{R}/offset_match.csv")
S = pd.read_csv(f"{R}/skybot_cone_results.csv").dropna(subset=["name"]).rename(columns={"cls": "sky_class"})
# --- artifact signature per detection
M = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "ra", "dec"])
df["static"] = df.n_other_exposures_same_place_1arcsec >= 3; df["sharp"] = df.fwhm_rel < 0.35
# trail flags (recomputed list from the Hough script)
exec(open(os.path.join(os.path.dirname(__file__), "p2_trails.py")).read().replace("__file__", repr(os.path.join(os.path.dirname(__file__), "p2_trails.py"))).split("L = pd.DataFrame")[0])
df["trail"] = df.measid.isin(flag)
df["artifact_like"] = df.static | df.sharp | df.trail
art = df.groupby("linkage_id").artifact_like.mean().rename("artifact_fraction")
C = C.merge(art, on="linkage_id").merge(F[["linkage_id", "cubic_fit_rms_arcsec", "mag_median", "class_star_median"]], on="linkage_id")
# --- dominant-object separation for unlabelled detections
E = pd.read_csv(f"{R}/ephemerides.csv", usecols=["designation", "expnum", "ra", "dec"])
d2 = ll.merge(M, on="measid"); d2["expnum"] = d2.measid.str.split(".").str[1].astype(int)
top = C.set_index("linkage_id").top_object.to_dict()
sep_top = []
for r in d2.itertuples():
    t = top.get(r.linkage_id)
    if isinstance(t, str) and t:
        e = E[(E.designation == t) & (E.expnum == r.expnum)]
        sep_top.append(float(np.hypot((r.ra - e.ra.iloc[0]) * np.cos(np.radians(r.dec)) * 3600, (r.dec - e.dec.iloc[0]) * 3600)) if len(e) else np.nan)
    else: sep_top.append(np.nan)
d2["sep_to_top"] = sep_top
unl = d2[d2.designation.isna() & d2.sep_to_top.notna()]
outl = unl.groupby("linkage_id").agg(n_unlabelled=("measid", "size"), n_within_1p5=("sep_to_top", lambda s: int((s <= 1.5).sum())), max_sep=("sep_to_top", "max"))
C = C.merge(outl, on="linkage_id", how="left")
# --- SkyBoT: night-level agreement; match radius from the control (pure_known) sample: max(8", 3*err) with err<30"
S["near"] = (S.d_arcsec <= 8.0) | ((S.err_arcsec < 30) & (S.d_arcsec <= 3 * S.err_arcsec))
sk = S.groupby("linkage_id").agg(sky_queries_with_object=("name", "size"), sky_near=("near", "sum"), sky_names=("name", lambda s: ";".join(sorted(set(s)))[:80])).reset_index()
C = C.merge(sk, on="linkage_id", how="left").merge(OM[["linkage_id", "best_candidate", "scatter_arcsec", "offset_arcsec"]], on="linkage_id", how="left")
def cls(r):
    if r.cls == "pure_known": return "pure_known"
    if r.cls == "mislink_known_plus_unlabelled":
        return "known_with_outlier_detection" if r.n_unlabelled == r.n_within_1p5 else "mislink_known_plus_other"
    if r.cls == "mislink_multi_known": return "mislink_multi_known"
    if r.artifact_fraction >= 0.5 or r.cubic_fit_rms_arcsec > 0.5: return "artifact"
    return "residue"
C["final_class"] = C.apply(cls, axis=1)
C["note"] = ""
C.loc[C.linkage_id == "L00335", "note"] = "moves parallel to 707977 (2011 TE23), which is already the pure linkage L00050; offset 545\", scatter 0.67\": chance parallel, not an identification"
C.loc[C.linkage_id == "L00347", "note"] = "coherent (0.45\" scatter) but 282\" offset from (2025 OG675), whose orbit has no covariance (11-yr back-extrapolation from a recent short arc); possible known object, [H]"
C.loc[(C.final_class == "residue") & (C.sky_near > 0), "note"] += " SkyBoT object within tolerance on >=1 night: " + C.sky_names.fillna("")
C.to_csv(f"{R}/linkage_classification.csv", index=False)
n = len(C); vc = C.final_class.value_counts().to_dict()
strict = vc.get("pure_known", 0) / n; extended = (vc.get("pure_known", 0) + vc.get("known_with_outlier_detection", 0)) / n
out = {"linkages": n, "classes": vc, "purity_strict": round(strict, 4), "purity_if_outlier_detections_attached": round(extended, 4),
       "mislink_fraction": round((vc.get("mislink_known_plus_other", 0) + vc.get("mislink_multi_known", 0)) / n, 4),
       "residue_linkages_with_skybot_object_near_on_any_night": int(((C.final_class == "residue") & (C.sky_near > 0)).sum()),
       "control_pure_known_with_skybot_near": [int(((C.final_class == "pure_known") & (C.sky_near > 0)).sum()), int(((C.final_class == "pure_known") & (C.sky_queries_with_object > 0)).sum())],
       "residue_artifact_fraction_mean": round(float(C[C.final_class == "residue"].artifact_fraction.mean()), 4),
       "pure_known_artifact_fraction_mean": round(float(C[C.final_class == "pure_known"].artifact_fraction.mean()), 4),
       "residue_mag_median_quantiles_10_50_90": C[C.final_class == "residue"].mag_median.quantile([.1, .5, .9]).round(2).tolist(),
       "pure_known_mag_median_quantiles_10_50_90": C[C.final_class == "pure_known"].mag_median.quantile([.1, .5, .9]).round(2).tolist()}
json.dump(out, open(f"{R}/linkage_classification_summary.json", "w"), indent=1); print(json.dumps(out, indent=1))
print(C[C.final_class.isin(["known_with_outlier_detection", "mislink_known_plus_other", "artifact"])][["linkage_id", "final_class", "top_object", "n_det", "n_unlabelled", "max_sep"]].to_string())
print(C[(C.final_class == "residue") & (C.sky_near > 0)][["linkage_id", "sky_names", "sky_near", "sky_queries_with_object"]].to_string())
