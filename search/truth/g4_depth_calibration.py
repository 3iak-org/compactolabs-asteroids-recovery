"""Empirical check of the denominator's brightness limit: for every in-footprint predicted (object, exposure), is there an
NSC meas row within RADIUS of the predicted position?  Reported vs V - depth95.  Control: same test with the prediction
displaced by 40" in a fixed direction (chance coincidences with stars / other detections).  Usage: <F> -> results/truth/<F>/depth_calibration.csv"""
import sys, os
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth")
F = sys.argv[1]; RAD = 2.0
P = pd.read_csv(f"{R}/{F}/predicted.csv"); P = P[P.in_footprint].copy()
M = pd.read_csv(f"{D}/meas/{F}.csv.gz", usecols=["exposure", "ra", "dec", "mag_auto", "objectid"])
M["exposure"] = M.exposure.str.replace("_v1", "", regex=False)
P["exposure"] = P.exposure.str.replace("_v1", "", regex=False)
res = []
for e, p in P.groupby("exposure"):
    m = M[M.exposure == e]
    d0 = np.radians(p.pred_dec.mean()); k = np.cos(d0)
    tree = cKDTree(np.c_[m.ra.values * k * 3600, m.dec.values * 3600])
    for lab, dx in (("real", 0.0), ("control", 40.0)):
        dd, ii = tree.query(np.c_[p.pred_ra.values * k * 3600 + dx, p.pred_dec.values * 3600], distance_upper_bound=RAD)
        hit = np.isfinite(dd)
        res.append(pd.DataFrame(dict(exposure=e, designation=p.designation.values, V=p.V.values, depth95=p.depth95.values, kind=lab, hit=hit,
                                     sep=np.where(hit, dd, np.nan), mag=np.where(hit, m.mag_auto.values[np.minimum(ii, len(m) - 1)], np.nan))))
r = pd.concat(res); r["x"] = r.V - r.depth95
bins = np.arange(-8, 2.01, 0.5)
r["bin"] = pd.cut(r.x, bins)
t = r.groupby(["bin", "kind"], observed=True).hit.agg(["mean", "size"]).unstack("kind")
t.to_csv(f"{R}/{F}/depth_calibration.csv"); print(t.round(3).to_string())

# How many denominator objects are actually DETECTED (a meas within RADIUS of the prediction) on >=3 nights with >=2 exposures?
# (a diagnostic of what NSC holds; NOT the scoring denominator, which stays the prediction-based definition.)
import json
nightmap = dict(zip(P.exposure, P.night))
real = r[r.kind == "real"].copy(); real["night"] = real.exposure.map(nightmap)
out = {}
den = pd.read_csv(f"{R}/{F}/denominator.csv")
for delta, col in ((0.0, None), (0.5, "in_delta0.5"), (1.0, "in_delta1.0")):
    names = den.designation if col is None else den.designation[den[col]]
    x = real[real.designation.isin(names) & (real.x <= -delta) & real.hit]    # detections at exposures that are within the limit
    # re-impose the per-exposure limit used for the denominator: V <= depth95 + 0.13 - delta  <=>  x <= 0.13 - delta
    x = real[real.designation.isin(names) & (real.x <= 0.13 - delta)]
    h = x[x.hit].groupby(["designation", "night"]).exposure.nunique().reset_index(); h = h[h.exposure >= 2]
    out[f"delta{delta}"] = {"denominator": int(len(names)), "detected_>=3_nights_>=2_exp": int((h.groupby("designation").night.nunique() >= 3).sum())}
print(json.dumps(out)); json.dump(out, open(f"{R}/{F}/detected_denominator.json", "w"), indent=1)
