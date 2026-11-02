"""Independent confirmation of an identification from the MPC's own records: MPC get-obs (read-only,
https://data.minorplanetcenter.net/api/get-obs, ADES_DF) for a designation; count its W84 observations in
2014-04-22..28 and match them to the target's detections (|dt| <= 3 s, sep <= 1.5").
Serial, >= 2.5 s spacing, cached in cache/getobs_<sha256>.json, logged in cache/request_log.jsonl.
Usage: getobs.py pairs.csv out.csv  (pairs.csv: target_id,designation)"""
import datetime, hashlib, json, os, sys, time, urllib.request
import numpy as np, pandas as pd
from astropy.time import Time
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, "cache")
UA = "asteroids-adversary-known-check/0.1 (research; one request at a time)"


def getobs(des):
    p = os.path.join(CACHE, "getobs_" + hashlib.sha256(des.encode()).hexdigest() + ".json")
    if os.path.exists(p): return json.load(open(p))["data"]
    body = json.dumps({"desigs": [des], "output_format": ["ADES_DF"]}).encode()
    for a in range(4):
        time.sleep(2.5); t0 = time.time()
        try:
            req = urllib.request.Request("https://data.minorplanetcenter.net/api/get-obs", data=body, method="GET",
                                         headers={"Content-Type": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r: txt = r.read().decode(); st = r.status
        except Exception as e:
            txt, st = repr(e), -1
        sha = hashlib.sha256(txt.encode()).hexdigest()
        now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        open(os.path.join(CACHE, "request_log.jsonl"), "a").write(json.dumps(dict(utc=now, url="MPC get-obs " + des, status=st, seconds=round(time.time() - t0, 2), attempt=a + 1, bytes=len(txt), sha256=sha)) + "\n")
        if st == 200:
            d = json.loads(txt); json.dump(dict(des=des, data=d, sha256=sha, fetched_utc=now), open(p, "w")); return d
        time.sleep(10 * 2 ** a)
    return None


if __name__ == "__main__":
    pairs = pd.read_csv(sys.argv[1]); dets = pd.read_csv(os.path.join(HERE, "target_detections.csv"))
    out = []
    for _, p in pairs.iterrows():
        d = getobs(p.designation)
        try: ades = pd.DataFrame(d[0]["ADES_DF"] or [])
        except Exception: ades = pd.DataFrame()
        rec = dict(target_id=p.target_id, designation=p.designation, n_obs_total=len(ades))
        if len(ades):
            ades["jd"] = Time(list(ades.obstime.str.replace("Z", "")), format="isot", scale="utc").jd
            w = ades[(ades.stn == "W84") & (ades.jd > 2456769.5) & (ades.jd < 2456776.5)].copy()
            w["ra"] = w.ra.astype(float); w["dec"] = w.dec.astype(float)
            g = dets[dets.target_id == p.target_id]
            m = 0
            for _, x in g.iterrows():
                k = np.abs(w.jd.values - x.jd) * 86400 <= 3
                if k.any():
                    s = np.hypot((w.ra.values[k] - x.ra) * np.cos(np.radians(x.dec)), w.dec.values[k] - x.dec) * 3600
                    m += int(s.min() <= 1.5)
            rec.update(n_w84_2014apr=len(w), n_target_det=len(g), n_matched=m,
                       trksubs=";".join(sorted(set(w.get("trksub", pd.Series(dtype=str)).dropna().astype(str)))),
                       first_obs=ades.obstime.min(), last_obs=ades.obstime.max(), stations=len(set(ades.stn)))
        out.append(rec)
    df = pd.DataFrame(out); df.to_csv(sys.argv[2], index=False); print(df.to_string())
