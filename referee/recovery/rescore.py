"""Referee's independent re-score of milestone 1 (written from the definitions in
master-plan/asteroids.md @406afe4, not from search/truth/*.py).
Inputs: lead-recovery @e6aa0e9 committed CSVs + raw TAP pulls in data/m1/pipeline/tap.
Usage: python -I rescore.py <lr-worktree> <out-dir>
"""
import sys, json, numpy as np, pandas as pd
from scipy.spatial import cKDTree
LR, OUT = sys.argv[1], sys.argv[2]
TAP = "~/dev/projects/asteroids/data/m1/pipeline/tap"
T = f"{LR}/results/truth/F1"
ex = pd.read_csv(f"{LR}/results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv")
lk = pd.read_csv(f"{LR}/results/pipeline/linkages/linkages.csv")
eph = pd.read_csv(f"{T}/ephemerides.csv")
pred = pd.read_csv(f"{T}/predicted.csv")
res = {}

# ---- 1. denominator, from predicted.csv and the rule text
for delta in (0.0, 0.5, 1.0):
    p = pred[pred.in_footprint & (pred.V <= pred.depth95 + 0.13 - delta)]
    pn = p.groupby(["designation", "night"]).size()
    pn = pn[pn >= 2].reset_index().groupby("designation").size()
    res[f"denom_{delta}"] = int((pn >= 3).sum())
    if delta == 0.5: D = set(pn[pn >= 3].index)

# ---- 2. own labels for ALL meas rows (needed for detectable + linkages)
rows = []
for e in ex.itertuples():
    m = pd.read_csv(f"{TAP}/meas_{e.exposure}.csv", usecols=["measid", "ra", "dec", "raerr", "decerr", "mjd"])
    E = eph[eph.exposure == e.exposure]
    d0 = np.deg2rad(e.dec)
    def xy(ra, dec):  # local flat approx, arcsec (field ~1 deg; fine for <3" matching)
        return np.c_[(ra - e.ra) * np.cos(np.deg2rad(dec)) * 3600, (dec - e.dec) * 3600]
    tm = cKDTree(xy(m.ra.values, m.dec.values))
    te = xy(E.ra.values, E.dec.values)
    for i, js in enumerate(tm.query_ball_point(te, 3.0)):
        u = np.nanmax([E.ra3s_arcsec.values[i], E.dec3s_arcsec.values[i]]) if np.isfinite(E.ra3s_arcsec.values[i]) else np.nan
        for j in js:
            sep = np.hypot(*(tm.data[j] - te[i]))
            err = max(m.raerr.values[j], m.decerr.values[j])
            R = 2.0 if not np.isfinite(u) else min(2.0, 0.3 + np.hypot(u, 3 * err))
            rows.append((m.measid.values[j], E.designation.values[i], sep, R, e.exposure, e.night))
L = pd.DataFrame(rows, columns=["measid", "des", "sep", "R", "exposure", "night"])
L2 = L[L.sep <= 2.0]   # 'detectable' uses a plain 2" radius
L = L[L.sep <= L.R].sort_values("sep").drop_duplicates("measid")
res["n_labelled_all"] = len(L); res["n_obj_labelled_all"] = L.des.nunique()

# detectable (271): D objects with a meas row within 2" on >=2 exposures on >=3 nights
g = L2.drop_duplicates(["des", "exposure"]).groupby(["des", "night"]).size()
g = g[g >= 2].reset_index().groupby("des").size()
det = set(g[g >= 3].index) & D
res["detectable"] = len(det)

# ---- 3. recovery & purity
mid2night = dict(zip(ex.expnum.astype(str), ex.night))
lk["night"] = lk.measid.str.split(".").str[1].map(mid2night)
lk = lk.merge(L[["measid", "des"]], on="measid", how="left")
rec = set(); pure = 0; cls = {}
for lid, g in lk.groupby("linkage_id"):
    n = len(g)
    vc = g.des.value_counts()
    if g.des.notna().all() and g.des.nunique() == 1: pure += 1
    nk = g.des.nunique()
    cls[lid] = "pure" if (g.des.notna().all() and nk == 1) else ("residue" if nk == 0 else ("mislink" if nk >= 2 else "known+unlab"))
    for o, c in vc.items():
        if c / n >= 0.9 and g[g.des == o].night.nunique() >= 3: rec.add(o)
res["pure_known"] = pure; res["n_linkages"] = lk.linkage_id.nunique()
res["recovered_in_D"] = len(rec & D); res["recovered_all"] = len(rec)
res["classes"] = pd.Series(cls).value_counts().to_dict()
res["recovered_not_detectable"] = sorted(rec & D - det)
res["detectable_not_recovered"] = sorted(det - rec)
pd.Series(cls).rename("cls").to_csv(f"{OUT}/ref_classes.csv")
L.to_csv(f"{OUT}/ref_labels.csv", index=False)
json.dump(res, open(f"{OUT}/rescore.json", "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
