"""Offline (no network): match the target detections against the W84 2014-04 observations in EVERY cached MPC get-obs
response (cache/getobs_*.json; pass 1 = 644 census-T0 unnumbered designations, complete; pass 2 stopped at the
coordinator's request after 612 of 1,799 designations, 218 of them new requests).  |dt| <= 3 s, sep <= 1.5".
Output: mpc_w84_obs_all_cached.csv, getobs_matches_all_cached.csv"""
import glob, json
import numpy as np, pandas as pd
from astropy.time import Time
rows = []
for f in glob.glob("cache/getobs_*.json"):
    j = json.load(open(f)); d = j["data"]
    try: a = pd.DataFrame(d[0]["ADES_DF"] or [])
    except Exception: continue
    if not len(a): continue
    a = a[a.stn == "W84"]
    if not len(a): continue
    a = a.assign(jd=Time(list(a.obstime.str.replace("Z", "")), format="isot", scale="utc").jd)
    a = a[(a.jd > 2456769.5) & (a.jd < 2456776.5)]
    for _, o in a.iterrows():
        rows.append(dict(designation=j["des"], jd=o.jd, ra=float(o.ra), dec=float(o.dec), trksub=o.get("trksub")))
W = pd.DataFrame(rows); W.to_csv("mpc_w84_obs_all_cached.csv", index=False)
dets = pd.read_csv("target_detections.csv"); m = []
for _, x in dets.iterrows():
    k = np.abs(W.jd.values - x.jd) * 86400 <= 3
    if not k.any(): continue
    s = np.hypot((W.ra.values[k] - x.ra) * np.cos(np.radians(x.dec)), W.dec.values[k] - x.dec) * 3600; i = np.argmin(s)
    if s[i] <= 1.5: m.append(dict(target_id=x.target_id, measid=x.measid, designation=W[k].iloc[i].designation, sep=s[i], trksub=W[k].iloc[i].trksub))
M = pd.DataFrame(m); M.to_csv("getobs_matches_all_cached.csv", index=False)
print(len(glob.glob("cache/getobs_*.json")), "cached responses;", W.designation.nunique(), "with W84 2014-04 obs;", len(W), "obs")
print(M.groupby(["target_id", "designation"]).size().to_string())
