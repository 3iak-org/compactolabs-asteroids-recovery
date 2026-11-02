"""Phase 2 (1)+(2): labels for the input detections and linkage detections; stage-by-stage attribution of the 301-object scoring
denominator; completeness / efficiency / purity as defined in master-plan/asteroids.md 'Milestone 1 targets' (406afe4).
Inputs (frozen by comp-recovery at 07ebb0e; copies in data/m1/truth/pipeline_in/ with matching sha256): linkages.csv, and comp's
dets.csv / pairdets.csv / trk2det.csv under data/m1/pipeline/run/ (read only).  Truth inputs: results/truth/F1/labels.csv (Horizons)."""
import sys, os, json
import numpy as np, pandas as pd
D = "~/dev/projects/asteroids/data/m1/truth"; RUN = "~/dev/projects/asteroids/data/m1/pipeline/run"
R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv"); night_of = dict(zip(ex.expnum, ex.night))
lab = pd.read_csv(f"{R}/labels.csv")
lab_by = lab.set_index("measid")
dets = pd.read_csv(f"{RUN}/dets.csv")
dets["expnum"] = dets.measid.str.split(".").str[1].astype(int); dets["night"] = dets.expnum.map(night_of)
link = pd.read_csv(f"{D}/pipeline_in/linkages.csv")
link["expnum"] = link.measid.str.split(".").str[1].astype(int); link["night"] = link.expnum.map(night_of)
def attach(df):
    j = df.join(lab_by[["designation", "sep_arcsec", "ephem_unc_arcsec", "radius_arcsec", "V"]], on="measid")
    return j
dets = attach(dets); link = attach(link)
dets[["measid", "exposure", "night", "designation", "sep_arcsec", "ephem_unc_arcsec"]].to_csv(f"{R}/input_labels.csv", index=False)
link[["linkage_id", "measid", "night", "designation", "sep_arcsec", "ephem_unc_arcsec"]].to_csv(f"{R}/linkage_detection_labels.csv", index=False)
print("input detections", len(dets), "labelled", int(dets.designation.notna().sum()), "objects", dets.designation.nunique())
print("linkage detections", len(link), "labelled", int(link.designation.notna().sum()), "objects", link.designation.nunique())

# ---------- denominators
den = pd.read_csv(f"{R}/denominator.csv")
D05 = set(den.designation[den["in_delta0.5"]]); D0 = set(den.designation); D1 = set(den.designation[den["in_delta1.0"]])
assert len(D05) == 301 and len(D0) == 354 and len(D1) == 245, (len(D05), len(D0), len(D1))

# ---------- detectable (271): prediction (sb_ident extrapolation) has a meas within 2" in >=2 exposures on >=3 nights, limit V <= depth95+0.13-0.5
from scipy.spatial import cKDTree
P = pd.read_csv(f"{R}/predicted.csv"); P = P[P.in_footprint & P.designation.isin(D05) & (P.V <= P.depth95 + 0.13 - 0.5)].copy()
M = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "exposure", "ra", "dec"]); M["expname"] = M.exposure.str.replace("_v1", "", regex=False)
P["expname"] = P.exposure.str.replace("_v1", "", regex=False)
hits = []
for e, p in P.groupby("expname"):
    m = M[M.expname == e]; k = np.cos(np.radians(p.pred_dec.mean()))
    tr = cKDTree(np.c_[m.ra.values * k * 3600, m.dec.values * 3600])
    dd, _ = tr.query(np.c_[p.pred_ra.values * k * 3600, p.pred_dec.values * 3600], distance_upper_bound=2.0)
    hits.append(pd.DataFrame(dict(designation=p.designation.values, night=p.night.values, exposure=e, hit=np.isfinite(dd))))
H = pd.concat(hits); H = H[H.hit]
g = H.groupby(["designation", "night"]).exposure.nunique().reset_index(); g = g[g.exposure >= 2]
DET271 = set(g.groupby("designation").night.nunique().loc[lambda s: s >= 3].index)
print("detectable (2\" rule, as in the lead's 271):", len(DET271))

# ---------- tracklet membership (comp's run files)
t2d = pd.read_csv(f"{RUN}/trk2det.csv"); t2d.columns = ["trk", "detnum"]
pair = pd.read_csv(f"{RUN}/pairdets.csv"); pair.columns = [c.lstrip("#") for c in pair.columns]
# NB pairdets.origindex is NOT dets.csv `idx` (verified: tracklet 0 would jump across the sky). Map each pairdets row to its dets.csv
# row by position/time instead (pairdets prints RA/Dec to 7 decimals, MJD to 7), and require a unique sub-0.0001-arcsec... match.
from scipy.spatial import cKDTree as _KD
_k = _KD(np.c_[dets.mjd_mid.values * 86400.0, dets.ra.values * 3600.0, dets.dec.values * 3600.0])
_d, _i = _k.query(np.c_[pair.MJD.values * 86400.0, pair.RA.values * 3600.0, pair.Dec.values * 3600.0])
assert _d.max() < 0.05, _d.max()          # 7-decimal rounding of RA/Dec is 0.00018"; MJD 1e-7 d is 0.009 s
assert len(set(_i)) == len(_i), "pairdets rows do not map one-to-one onto dets rows"
pair["dets_idx"] = dets.idx.values[_i]
print("pairdets->dets mapping: max distance", round(float(_d.max()), 4), "(arcsec/s units), one-to-one")
t2d["idx"] = pair.dets_idx.values[t2d.detnum.values]
t2d = t2d.merge(dets[["idx", "measid", "designation", "night"]], on="idx", how="left")

def nights_ge(df, minexp=2, minnights=3, key="designation"):
    """objects with >=minexp distinct exposures on >=minnights nights among df (needs designation, night, exposure)."""
    g = df.dropna(subset=[key]).groupby([key, "night"]).exposure.nunique().reset_index()
    g = g[g.exposure >= minexp]; n = g.groupby(key).night.nunique()
    return set(n[n >= minnights].index)

# stage 1: labelled detections in the full pull (R-based labels): >=2 exposures on >=3 nights
allm = lab.copy(); allm["expnum"] = allm.measid.str.split(".").str[1].astype(int); allm["night"] = allm.expnum.map(night_of); allm["exposure"] = allm.expnum
S_det = nights_ge(allm)
# stage 2: survived the input rule
dets["exposure_id"] = dets.expnum
S_in = nights_ge(dets.assign(exposure=dets.expnum))
# stage 3: object has >=2 of its input detections inside one tracklet on >=3 nights ("tracklet nights")
tt = t2d.dropna(subset=["designation"]).copy()
trk_nights = tt.groupby(["trk", "designation"]).agg(n=("measid", "size"), night=("night", "first")).reset_index()
trk_nights = trk_nights[trk_nights.n >= 2]
tn = trk_nights.groupby("designation").night.nunique(); S_trk = set(tn[tn >= 3].index)
# stage 4: recovered by a linkage (the lead's definition)
L = link.copy()
rows = []
for lid, g in L.groupby("linkage_id"):
    n = len(g); lab_counts = g.designation.value_counts()
    for dname, c in lab_counts.items():
        nights = g.night[g.designation == dname].nunique()
        rows.append((lid, dname, c, n, c / n, nights))
LO = pd.DataFrame(rows, columns=["linkage_id", "designation", "n_obj", "n_det", "frac", "nights"])
rec = LO[(LO.nights >= 3) & (LO.frac >= 0.90)]
REC = set(rec.designation)
print("objects recovered (any denominator):", len(REC))

def stage_table(den_set, name):
    d = pd.DataFrame({"designation": sorted(den_set)})
    d["S1_labelled_in_pull"] = d.designation.isin(S_det); d["S2_passes_input_rule"] = d.designation.isin(S_in)
    d["S3_tracklets_on_3_nights"] = d.designation.isin(S_trk); d["S4_recovered"] = d.designation.isin(REC)
    d["detectable_2arcsec"] = d.designation.isin(DET271)
    return d
ST = stage_table(D05, "d05"); ST.to_csv(f"{R}/stage_attribution_delta0.5.csv", index=False)
out = {"denominator_0.5": len(D05)}
for nm, S in (("detected_by_label (>=2 exp, >=3 nights, R-labels)", S_det), ("passes input rule", S_in), ("tracklets (>=2 dets in a tracklet, >=3 nights)", S_trk), ("recovered by a linkage", REC)):
    out[nm] = {"of_301": int(len(S & D05)), "of_271": int(len(S & D05 & DET271))}
out["detectable_271_check"] = len(DET271 & D05)
# sensitivity
for nm, Dx in (("delta0", D0), ("delta1.0", D1)):
    out[f"recovered_{nm}"] = {"denominator": len(Dx), "recovered": len(REC & Dx), "completeness": round(len(REC & Dx) / len(Dx), 4)}
out["completeness"] = round(len(REC & D05) / 301, 4); out["linking_efficiency_vs_271"] = round(len(REC & D05 & DET271) / len(DET271 & D05), 4) if DET271 else None
out["recovered_not_in_denominator"] = sorted(REC - D05)

# ---------- linkage classes
cls = []
for lid, g in L.groupby("linkage_id"):
    labs = g.designation; nk = int(labs.notna().sum()); nd = labs.nunique(); n = len(g)
    if nk == n and nd == 1: c = "pure_known"
    elif nd >= 2: c = "mislink_multi_known"
    elif nk > 0: c = "mislink_known_plus_unlabelled"
    else: c = "no_known_label"
    top = labs.value_counts().index[0] if nk else ""
    cls.append(dict(linkage_id=lid, n_det=n, n_nights=g.night.nunique(), n_labelled=nk, n_objects=nd, top_object=top, top_frac=(labs.value_counts().iloc[0] / n if nk else 0), cls=c))
C = pd.DataFrame(cls); C.to_csv(f"{R}/linkage_classes.csv", index=False)
out["linkages"] = len(C); out["class_counts"] = C.cls.value_counts().to_dict()
out["purity_strict"] = round((C.cls == "pure_known").mean(), 4)
out["mislink_fraction"] = round(C.cls.isin(["mislink_multi_known", "mislink_known_plus_unlabelled"]).mean(), 4)
out["pure_known_linkages_distinct_objects"] = int(C[C.cls == "pure_known"].top_object.nunique())
out["pure_known_linkages_duplicates"] = int((C[C.cls == "pure_known"].top_object.value_counts() > 1).sum())
LO.to_csv(f"{R}/linkage_object_membership.csv", index=False)
json.dump(out, open(f"{R}/phase2_scores.json", "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str))
