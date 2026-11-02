"""Round 2 (adversary item 2), the team's own stale-ephemeris sweep.  Read-only MPC get-obs (https://data.minorplanetcenter.net/api/get-obs, ADES_DF), one designation per
request, serial, >= 1 s apart, cached under data/m1/truth/getobs_census/.  Request log (UTC, designation, status, bytes, n_obs) -> results/truth/r2_getobs_request_log.csv.
Then every W84 observation 2014-04-21..28 of every queried object is matched to EVERY linkage detection (all 385 linkages, 5,482 detections) with the section-7 matcher:
|dt| <= 3 s (t = NSC mjd + exptime/2), separation <= 1.5 arcsec -> results/truth/F1/r2_census_matches.csv.  Usage: r2_getobs_sweep.py designations.txt"""
import os, sys, json, time, hashlib, datetime, urllib.request
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
D = "~/dev/projects/asteroids/data/m1/truth"; HERE = os.path.dirname(os.path.abspath(__file__)); RT = os.path.join(HERE, "..", "..", "results", "truth")
CACHE = f"{D}/getobs_census"; os.makedirs(CACHE, exist_ok=True)
UA = "asteroids-m1/truth (research; contact via repo)"
names = [l.strip() for l in open(sys.argv[1]) if l.strip()]
LOG = f"{RT}/r2_getobs_request_log.csv"
if not os.path.exists(LOG): open(LOG, "w").write("utc,designation,status,seconds,bytes,n_w84_window\n")
last = 0.0
def get(des):
    global last
    p = f"{CACHE}/{hashlib.sha256(des.encode()).hexdigest()}.json"
    if os.path.exists(p): return json.load(open(p))
    time.sleep(max(0, 1.1 - (time.time() - last)))
    body = json.dumps({"desigs": [des], "output_format": ["ADES_DF"]}).encode()
    d = None; st = "err"; t0 = time.time(); nb = 0
    for a in range(4):
        try:
            req = urllib.request.Request("https://data.minorplanetcenter.net/api/get-obs", data=body, method="GET", headers={"Content-Type": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r: raw = r.read(); st = r.status
            nb = len(raw); d = json.loads(raw); break
        except Exception as e:
            d = {"error": repr(e)}; st = "err:" + repr(e)[:60]; time.sleep(5 * 2 ** a)
    last = time.time()
    json.dump(d, open(p, "w"))
    w = nwin(d)
    open(LOG, "a").write(f"{datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat()}Z,{des},{st},{last-t0:.2f},{nb},{w}\n")
    return d
def rows_of(d):
    try: return d[0]["ADES_DF"] or []
    except Exception: return []
def nwin(d): return sum(1 for o in rows_of(d) if o.get("stn") == "W84" and "2014-04-21" <= str(o.get("obstime", ""))[:10] <= "2014-04-28")
for k, n in enumerate(names):
    get(n)
    if k % 50 == 0: print(k, len(names), flush=True)
# ---- match
M = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "ra", "dec", "mjd", "exposure"])
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv"); et = dict(zip(ex.exposure, ex.exptime))
M["t"] = M.mjd + M.exposure.map(et) / 86400 / 2
L = pd.read_csv(os.path.join(RT, "..", "pipeline", "linkages", "linkages.csv")).merge(M, on="measid")
assert len(L) == 5482
def mjd_of(s): return pd.Timestamp(s.replace("Z", "")).to_julian_date() - 2400000.5
obs = []
for n in names:
    d = get(n)
    for o in rows_of(d):
        if o.get("stn") == "W84" and "2014-04-21" <= str(o.get("obstime", ""))[:10] <= "2014-04-28":
            obs.append((n, o.get("trksub", ""), o.get("permid", ""), o.get("provid", ""), o["obstime"], mjd_of(o["obstime"]), float(o["ra"]), float(o["dec"])))
O = pd.DataFrame(obs, columns=["queried", "trkSub", "permID", "provID", "obstime", "t", "ra", "dec"])
print("designations", len(names), "with errors", sum(1 for n in names if "error" in (get(n) if isinstance(get(n), dict) else get(n)[0] if get(n) and isinstance(get(n)[0], dict) else {})),
      "with >=1 W84 window obs", O.queried.nunique(), "W84 window obs", len(O))
out = []
Lt = L.sort_values("t").reset_index(drop=True)
for o in O.itertuples():
    c = Lt[(Lt.t - o.t).abs() * 86400 <= 3]
    for r in c.itertuples():
        sep = np.hypot((o.ra - r.ra) * np.cos(np.radians(r.dec)), o.dec - r.dec) * 3600
        if sep <= 1.5: out.append(dict(linkage_id=r.linkage_id, measid=r.measid, queried=o.queried, trkSub=o.trkSub, permID=o.permID, provID=o.provID, obstime=o.obstime, sep_arcsec=round(sep, 3), dt_s=round((o.t - r.t) * 86400, 2)))
R = pd.DataFrame(out); R.to_csv(f"{RT}/F1/r2_census_matches.csv", index=False)
print("matches", len(R), "linkages", R.linkage_id.nunique() if len(R) else 0)
if len(R): print(R.groupby(["linkage_id", "queried"]).size())
