"""Attack 1, extra checks: sb_ident extrapolation vs Horizons (predicted.csv vs ephemerides.csv), the 95 no-uncertainty candidates,
the 77 unlabelled linkages' magnitudes, distinct objects among pure linkages, objects in >1 linkage. Writes a1_extra.json."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *
R = {}
P = pd.read_csv(f"{TRUTH}/predicted.csv"); eph = ephem(); ex = exposures(); M = meas(); L = linkages()
P["expnum"] = P.exposure.map(dict(zip(ex.exposure, ex.expnum)))
j = P.merge(eph[["designation", "expnum", "ra", "dec"]], on=["designation", "expnum"])
j["sep"] = sep_arcsec(j.pred_ra.values, j.pred_dec.values, j.ra.values, j.dec.values)
R["sbident_vs_horizons_sep_p50_p95_p99"] = np.percentile(j.sep, [50, 95, 99]).round(3).tolist(); R["n_pred"] = len(j)
D05, D0, D1 = denominators(); jd = j[j.designation.isin(D05)]
R["sbident_vs_horizons_sep_301_p50_p99_max"] = np.percentile(jd.sep, [50, 99, 100]).round(3).tolist()
nu = eph.groupby("designation").ra3s_arcsec.apply(lambda s: s.isna().all())
R["no_uncertainty_candidates"] = int(nu.sum()); R["no_unc_median_V"] = round(float(eph[eph.designation.isin(nu[nu].index)].groupby("designation").V.median().median()), 2)
lab = pd.read_csv(f"{OUT}/a1_labels_mine.csv")
jl = L.merge(lab[["measid", "designation"]], on="measid", how="left").merge(M[["measid", "mag_auto"]], on="measid")
per = jl.groupby("linkage_id").agg(nk=("designation", lambda s: s.notna().sum()), n=("measid", "size"), nobj=("designation", "nunique"),
                                   top=("designation", lambda s: s.dropna().iloc[0] if s.notna().any() else ""))
nolab = per[per.nk == 0].index
R["unlabelled_linkages"] = len(nolab); R["unlabelled_median_mag_auto"] = round(float(jl[jl.linkage_id.isin(nolab)].mag_auto.median()), 2)
R["unlabelled_median_of_linkage_medians"] = round(float(jl[jl.linkage_id.isin(nolab)].groupby("linkage_id").mag_auto.median().median()), 2)
pure = per[(per.nk == per.n) & (per.nobj == 1)]
R["pure_distinct_objects"] = int(pure.top.nunique()); R["pure_n"] = len(pure)
g = jl.dropna(subset=["designation"]).groupby("designation").linkage_id.unique()
R["objects_in_more_than_one_linkage"] = {k: list(v) for k, v in g.items() if len(v) > 1}
json.dump(R, open(f"{OUT}/a1_extra.json", "w"), indent=1); print(json.dumps(R, indent=1))
