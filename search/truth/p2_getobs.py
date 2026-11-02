"""Phase 2 (4): MPC get-obs (read-only, https://data.minorplanetcenter.net/api/get-obs, ADES_DF) for every recovered object.
For each: the W84 observations MPC holds in 2014-04-21..2014-04-28, matched to our NSC detections of that object (same exposure epoch
within 3 s and position within 1.5"), i.e. which of 'our' observations are already in the MPC and which are not.  Serial, cached.
Run 2026-11-01.  Nothing is submitted."""
import os, sys, json, time, hashlib, urllib.request, urllib.parse
import numpy as np, pandas as pd
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
CACHE = f"{D}/getobs"; os.makedirs(CACHE, exist_ok=True)
UA = "asteroids-m1/truth (research; contact via repo)"
mem = pd.read_csv(f"{R}/linkage_object_membership.csv")
rec = mem[(mem.nights >= 3) & (mem.frac >= 0.9)].drop_duplicates("designation")
eph = pd.read_csv(f"{R}/ephemerides.csv", usecols=["designation", "number", "provisional"]).drop_duplicates("designation").set_index("designation")
ll = pd.read_csv(f"{R}/linkage_detection_labels.csv", usecols=["measid", "designation"]).dropna()
M = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "ra", "dec", "mjd", "expnum" if False else "exposure"])
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv"); exptime = dict(zip(ex.exposure, ex.exptime))
M["tmid"] = M.mjd + M.exposure.map(exptime) / 86400 / 2
ours = ll.merge(M, on="measid")
last = [0.0]
def getobs(des):
    p = f"{CACHE}/{hashlib.sha256(des.encode()).hexdigest()}.json"
    if os.path.exists(p): return json.load(open(p))
    time.sleep(max(0, 1.0 - (time.time() - last[0])))
    body = json.dumps({"desigs": [des], "output_format": ["ADES_DF"]}).encode()
    for a in range(4):
        try:
            req = urllib.request.Request("https://data.minorplanetcenter.net/api/get-obs", data=body, method="GET", headers={"Content-Type": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r: d = json.load(r)
            break
        except Exception as e:
            d = {"error": repr(e)}; time.sleep(5 * 2 ** a)
    last[0] = time.time(); json.dump(d, open(p, "w")); return d
def mjd_of(s):
    return pd.Timestamp(s.replace("Z", "")).to_julian_date() - 2400000.5
rows = []
for k, name in enumerate(rec.designation):
    num = eph.loc[name, "number"]; prov = eph.loc[name, "provisional"]
    des = str(int(num)) if pd.notna(num) and str(num) not in ("", "nan") else prov
    d = getobs(des)
    try: ades = d[0]["ADES_DF"] or []
    except Exception: ades = []
    w = [o for o in ades if o.get("stn") == "W84" and "2014-04-21" <= str(o.get("obstime", ""))[:10] <= "2014-04-28"]
    o_ = ours[ours.designation == name]
    matched = 0; sep = []
    for r in o_.itertuples():
        best = None
        for o in w:
            dt = abs(mjd_of(o["obstime"]) - r.tmid) * 86400
            if dt > 3: continue
            dd = np.hypot((float(o["ra"]) - r.ra) * np.cos(np.radians(r.dec)), float(o["dec"]) - r.dec) * 3600
            if best is None or dd < best: best = dd
        if best is not None and best <= 1.5: matched += 1; sep.append(best)
    rows.append(dict(designation=name, mpc_designation_used=des, mpc_total_obs=len(ades), mpc_W84_obs_window=len(w), our_detections=len(o_), our_in_mpc=matched,
                     our_not_in_mpc=len(o_) - matched, median_sep_arcsec=float(np.median(sep)) if sep else np.nan, error=d[0].get("error") if isinstance(d, list) and d and isinstance(d[0], dict) and "error" in d[0] else (d.get("error") if isinstance(d, dict) else "")))
    if k % 25 == 0: print(k, len(rec), flush=True)
G = pd.DataFrame(rows); G.to_csv(f"{R}/mpc_getobs_confirmation.csv", index=False)
print("objects", len(G), "with >=1 W84 obs in window", int((G.mpc_W84_obs_window > 0).sum()), "all our detections in MPC", int(((G.our_not_in_mpc == 0) & (G.our_detections > 0)).sum()),
      "none in MPC", int((G.our_in_mpc == 0).sum()), "| our detections:", int(G.our_detections.sum()), "in MPC:", int(G.our_in_mpc.sum()))
