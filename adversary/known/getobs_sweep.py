"""Ephemeris-independent check: for EVERY unnumbered object in the sb_ident censuses (T0 and T1, any magnitude),
fetch the MPC's observations (get-obs) and keep its W84 observations of 2014-04-22..28 (UT). Then match them to the
detections of every target (|dt| <= 3 s, sep <= 1.5").  This finds targets that the MPC has ALREADY identified with a
designated object even when JPL's orbit for that object is stale (as for (2025 OG675), whose JPL orbit uses a 10-day
2025 arc while the MPC holds 2004 and 2014 W84 observations of it).
Numbered objects are excluded: their orbits are multi-opposition and JPL's 2014 ephemerides for them are good to < 1"
(the team labelled 192 numbered objects in linkages; none of the residue shows a numbered object within 15").
Output: mpc_w84_obs.csv (all W84 2014-04 obs of the swept objects), getobs_matches.csv (target detections matched)."""
import os, sys
import numpy as np, pandas as pd
from astropy.time import Time
import getobs as G

names = set()
for f in ("census_T0.csv", "census_T1.csv"):
    if os.path.exists(f): names |= set(pd.read_csv(f).name)
extra = sys.argv[1:]   # optional additional designations
des = sorted({n.strip()[1:-1] for n in names if n.strip().startswith("(") and n.strip().endswith(")")} | set(extra))
print(len(des), "designations", flush=True)
rows = []
for k, dsg in enumerate(des):
    d = G.getobs(dsg)
    try: a = pd.DataFrame(d[0]["ADES_DF"] or [])
    except Exception: print("no data", dsg, str(d)[:200], flush=True); continue
    if not len(a): continue
    a["jd"] = Time(list(a.obstime.str.replace("Z", "")), format="isot", scale="utc").jd
    w = a[(a.stn == "W84") & (a.jd > 2456769.5) & (a.jd < 2456776.5)]
    for _, o in w.iterrows():
        rows.append(dict(designation=dsg, obstime=o.obstime, jd=o.jd, ra=float(o.ra), dec=float(o.dec), mag=o.get("mag"),
                         trksub=o.get("trksub"), n_obs_total=len(a), first=a.obstime.min(), last=a.obstime.max()))
    if k % 50 == 0: print(k, dsg, len(rows), flush=True)
W = pd.DataFrame(rows); W.to_csv("mpc_w84_obs.csv", index=False)
dets = pd.read_csv("target_detections.csv")
m = []
for _, x in dets.iterrows():
    k = np.abs(W.jd.values - x.jd) * 86400 <= 3
    if not k.any(): continue
    s = np.hypot((W.ra.values[k] - x.ra) * np.cos(np.radians(x.dec)), W.dec.values[k] - x.dec) * 3600
    j = np.argmin(s)
    if s[j] <= 1.5:
        o = W[k].iloc[j]
        m.append(dict(target_id=x.target_id, measid=x.measid, designation=o.designation, sep=s[j], dt_s=(o.jd - x.jd) * 86400, trksub=o.trksub))
M = pd.DataFrame(m, columns=["target_id", "measid", "designation", "sep", "dt_s", "trksub"]); M.to_csv("getobs_matches.csv", index=False)
print(M.groupby(["target_id", "designation"]).size().to_string() if len(M) else "no matches")
