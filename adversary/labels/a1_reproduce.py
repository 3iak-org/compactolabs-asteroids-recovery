"""Attack 1: recompute finding sections 1-4, 6 numbers from committed files and the raw TAP pulls, own code.
Writes a1_reproduce.json, a1_labels_mine.csv, a1_lost30.csv."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *

R = {}
ex = exposures()
man = pd.read_csv(f"{PR7}/results/pipeline/detections/manifest.csv")
ok = 0
for _, r in man.iterrows():
    ok += sha256(f"{TAP}/meas_{r.exposure}.csv") == r.sha256
R["meas_files_sha_match_manifest"] = f"{ok}/{len(man)}"
M = meas()
R["meas_rows"] = len(M); R["meas_unique_measid"] = int(M.measid.nunique())

# ---- labels with my matcher at the team's radius rule
E = eph_frame()
lab = label(M, E, radius="theirs", cap=2.0)
lab.to_csv(f"{OUT}/a1_labels_mine.csv", index=False)
theirs = pd.read_csv(f"{TRUTH}/labels.csv")
R["labels_mine"] = dict(n=len(lab), objects=int(lab.designation.nunique()), ambiguous=int((lab.n_cand > 1).sum()),
                        sep_p50_p90_p99=np.percentile(lab.sep, [50, 90, 99]).round(3).tolist())
R["labels_theirs"] = dict(n=len(theirs), objects=int(theirs.designation.nunique()), ambiguous=int((theirs.n_candidates > 1).sum()))
mm = lab.merge(theirs[["measid", "designation"]], on="measid", how="outer", suffixes=("_mine", "_theirs"), indicator=True)
R["labels_compare"] = dict(both_same=int(((mm._merge == "both") & (mm.designation_mine == mm.designation_theirs)).sum()),
                           both_diff=int(((mm._merge == "both") & (mm.designation_mine != mm.designation_theirs)).sum()),
                           mine_only=int((mm._merge == "left_only").sum()), theirs_only=int((mm._merge == "right_only").sum()))
# separation vs V
lv = lab.merge(theirs[["measid", "V"]], on="measid", how="left")
R["sep_median_V_lt19"] = round(float(lv.sep[lv.V < 19].median()), 3); R["sep_median_V_23_24"] = round(float(lv.sep[(lv.V >= 23) & (lv.V < 24)].median()), 3)

# ---- input rule
inp = M[(M.ndet <= 5) & (M.deltamjd < 0.5) & np.isfinite(M.ra) & np.isfinite(M.dec) & np.isfinite(M.mjd)]
il = pd.read_csv(f"{TRUTH}/input_labels.csv")
R["input_rule_rows"] = len(inp); R["input_rule_same_measids_as_input_labels"] = bool(set(inp.measid) == set(il.measid))
inl = inp.merge(lab, on="measid", how="inner")
R["input_labelled"] = dict(n=len(inl), objects=int(inl.designation.nunique()))

# ---- linkages
L = linkages()
nn = L.groupby("linkage_id").night.nunique()
R["linkages"] = int(L.linkage_id.nunique()); R["linkage_dets"] = len(L); R["linkage_nights_hist"] = nn.value_counts().sort_index().to_dict()
D05, D0, D1 = denominators()

# ---- denominators recomputed from predicted.csv
P = pd.read_csv(f"{TRUTH}/predicted.csv")
den = {}
for d in (0.0, 0.5, 1.0):
    q = P[P.in_footprint & (P.V <= P.depth95 + 0.13 - d)].rename(columns={"exposure": "expnum"})
    den[d] = nights_ge(q)
R["denominator_recomputed"] = {str(d): len(s) for d, s in den.items()}
R["denominator_sets_equal_committed"] = [den[0.0] == D0, den[0.5] == D05, den[1.0] == D1]

# ---- detectable 271 (targets' definition: a meas row within 2" of the sb_ident prediction, >=2 exp on >=3 nights)
q = P[P.in_footprint & P.designation.isin(D05) & (P.V <= P.depth95 + 0.13 - 0.5)].copy()
q["expnum"] = q.exposure.map(dict(zip(ex.exposure, ex.expnum)))
hits = []
for e, p in q.groupby("expnum"):
    m = M[M.expnum == e]
    t = cKDTree(xyz(m.ra.values, m.dec.values))
    d, _ = t.query(xyz(p.pred_ra.values, p.pred_dec.values), distance_upper_bound=2 * np.sin(np.radians(2 / 3600) / 2))
    hits.append(p[np.isfinite(d)][["designation", "night", "expnum"]])
DET271 = nights_ge(pd.concat(hits))
R["detectable_2arcsec"] = len(DET271)

# ---- stages
la = lab.merge(M[["measid", "expnum", "night"]], on="measid")
S1 = nights_ge(la)
S2 = nights_ge(la[la.measid.isin(set(inp.measid))])
# tracklets (uncommitted run files, read only)
dets = pd.read_csv(f"{RUN}/dets.csv"); pair = pd.read_csv(f"{RUN}/pairdets.csv"); pair.columns = [c.lstrip("#") for c in pair.columns]
t2d = pd.read_csv(f"{RUN}/trk2det.csv"); t2d.columns = ["trk", "detnum"]
dpos = dets.set_index("idx").loc[pair.idstring.values]
dmax = float(sep_arcsec(pair.RA.values, pair.Dec.values, dpos.ra.values, dpos.dec.values).max())
R["pairdets_idstring_to_dets_idx_max_sep_arcsec"] = round(dmax, 5)
pair["measid"] = dpos.measid.values
t2d["measid"] = pair.measid.values[t2d.detnum.values]
tl = t2d.merge(lab[["measid", "designation"]], on="measid").merge(M[["measid", "night"]], on="measid")
tg = tl.groupby(["trk", "designation"]).agg(n=("measid", "size"), night=("night", "first")).reset_index()
tg = tg[tg.n >= 2]; tn = tg.groupby("designation").night.nunique(); S3 = set(tn[tn >= 3].index)
r, REC, g = score(L, lab, D05, D0, D1, DET271)
R["score"] = r
R["stage_of_301"] = dict(S1=len(S1 & D05), S2=len(S2 & D05), S3=len(S3 & D05), S4=len(REC & D05), S1_eq_DET271=(S1 & D05) == (DET271 & D05),
                         S1_minus_DET271=sorted((S1 & D05) - DET271), DET271_minus_S1=sorted((DET271 & D05) - S1))
st = pd.read_csv(f"{TRUTH}/stage_attribution_delta0.5.csv").set_index("designation")
R["stage_table_identical"] = bool(all(st.S1_labelled_in_pull == st.index.isin(S1)) and all(st.S2_passes_input_rule == st.index.isin(S2))
                                  and all(st.S3_tracklets_on_3_nights == st.index.isin(S3)) and all(st.S4_recovered == st.index.isin(REC))
                                  and all(st.detectable_2arcsec == st.index.isin(DET271)))
R["linking_loss"] = sorted((S3 & D05) - REC)
R["recovered_not_in_301"] = len(REC - D05)
# difi-like findable: >=3 nights with >=2 labelled INPUT detections (any object)
R["findable_input_any"] = len(S2); R["found_any"] = len(REC); R["findable_301"] = len(S2 & D05)

# ---- the 30 lost at detection
eph = ephem(); unc = eph.groupby("designation").apply(lambda e: np.nanmax(np.maximum(e.ra3s_arcsec, e.dec3s_arcsec)) if np.isfinite(e.ra3s_arcsec).any() else np.nan)
lost = sorted(D05 - S1)
lo = pd.DataFrame(dict(designation=lost)); lo["unc3s_max"] = lo.designation.map(unc)
lo["V_med"] = lo.designation.map(P.groupby("designation").V.median())
R["lost30"] = dict(n=len(lost), unc_gt2_or_none=int(((lo.unc3s_max > 2) | lo.unc3s_max.isna()).sum()), unc_none=int(lo.unc3s_max.isna().sum()))
lo.to_csv(f"{OUT}/a1_lost30.csv", index=False)

# ---- linkage classes; the 6 known+unlabelled: distance of the unlabelled detections from the object's ephemeris
j, _ = membership(L, lab)
per = j.groupby("linkage_id").agg(n=("measid", "size"), nk=("designation", lambda s: s.notna().sum()), nobj=("designation", "nunique"),
                                  top=("designation", lambda s: s.value_counts().index[0] if s.notna().any() else ""))
mix = per[(per.nobj == 1) & (per.nk < per.n)]
rows = []
Ei = eph.set_index(["designation", "expnum"])
for lid, p in mix.iterrows():
    u = j[(j.linkage_id == lid) & j.designation.isna()].merge(M[["measid", "ra", "dec"]], on="measid")
    e = Ei.loc[[(p.top, x) for x in u.expnum]]
    s = sep_arcsec(u.ra.values, u.dec.values, e.ra.values, e.dec.values)
    rows.append(dict(linkage_id=lid, object=p.top, n=p.n, n_obj=p.nk, unl_sep_min=round(s.min(), 2), unl_sep_max=round(s.max(), 2)))
R["known_plus_unlabelled"] = rows
nout = sum(1 for x in rows if x["unl_sep_max"] < 2.5)
R["purity_outliers_attached"] = round((r["pure"] + nout) / 385, 4)
lc = pd.read_csv(f"{TRUTH}/linkage_classification.csv")
R["their_final_class_counts"] = lc.final_class.value_counts().to_dict()

# ---- 30" east control
E30 = E.copy(); E30["ra"], E30["dec"] = offset_radec(E.ra.values, E.dec.values, 30.0, 0.0)
R["control_30arcsec_east_labels"] = len(label(M, E30))
json.dump(R, open(f"{OUT}/a1_reproduce.json", "w"), indent=1, default=lambda o: o if not isinstance(o, (np.integer, np.bool_)) else o.item())
print(json.dumps(R, indent=1, default=str))
