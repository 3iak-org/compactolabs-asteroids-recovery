"""Attack 3, step 2: own JPL Horizons queries for the objects in a3_draw.csv (drawn before any query).
One request per object, serial, >= 1.5 s apart, User-Agent set, every response cached in cache/ (key = sha256 of URL),
log in cache/request_log.jsonl. Epochs: all 23 exposure starts (jd_start = mjd + 2400000.5) and midpoints (+ exptime/2), UTC.
Plus one control request (TIME_TYPE=TT, TLIST shifted by TT-UTC = 67.184 s) to check that TLIST is read as UTC.
Writes a3_horizons_raw.csv."""
import sys, os, json, time, hashlib, datetime, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import OUT, exposures

CACHE = f"{OUT}/cache"; os.makedirs(CACHE, exist_ok=True)
UA = "asteroids-m1-adversary-labels/1.0 (research use; one request at a time)"
_last = [0.0]


def get(url):
    key = hashlib.sha256(url.encode()).hexdigest(); path = f"{CACHE}/{key}.json"
    if os.path.exists(path):
        return json.load(open(path))["text"]
    for attempt in range(4):
        w = 1.5 - (time.time() - _last[0])
        if w > 0: time.sleep(w)
        t0 = time.time(); status = -1; text = ""
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
                text = r.read().decode(); status = r.status
        except Exception as e:
            text = repr(e)
        _last[0] = time.time()
        with open(f"{CACHE}/request_log.jsonl", "a") as f:
            f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), url=url, status=status, seconds=round(time.time() - t0, 2))) + "\n")
        if status == 200:
            json.dump(dict(url=url, text=text, fetched_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()), open(path, "w"))
            return text
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(text[:300])


def query(cmd, jds, time_type="UT"):
    p = dict(format="json", COMMAND=f"'{cmd}'", OBJ_DATA="'NO'", MAKE_EPHEM="'YES'", EPHEM_TYPE="'OBSERVER'", CENTER="'W84'",
             TLIST_TYPE="'JD'", TIME_TYPE=f"'{time_type}'", TLIST="'" + " ".join(f"{x:.9f}" for x in jds) + "'",
             QUANTITIES="'1,3,9,36'", ANG_FORMAT="'DEG'", CSV_FORMAT="'YES'", EXTRA_PREC="'YES'", CAL_FORMAT="'JD'")
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(p, quote_via=urllib.parse.quote)
    res = json.loads(get(url))["result"]
    if "$$SOE" not in res:
        raise RuntimeError(res[:400])
    head = [l for l in res.split("$$SOE")[0].splitlines() if l.strip().startswith("Date")][-1]
    cols = [c.strip() for c in head.split(",")]
    body = [l.split(",") for l in res.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()]
    df = pd.DataFrame([[c.strip() for c in b[:len(cols)]] for b in body], columns=cols)
    out = pd.DataFrame(dict(jd=pd.to_numeric(df.iloc[:, 0]), ra=pd.to_numeric(df["R.A._(ICRF)"] if "R.A._(ICRF)" in df else df.filter(like="R.A.").iloc[:, 0]),
                            dec=pd.to_numeric(df.filter(like="DEC").iloc[:, 0])))
    for k, c in (("ra_rate", "dRA*cosD"), ("dec_rate", "d(DEC)/dt"), ("V", "APmag"), ("ra3s", "RA_3sigma"), ("dec3s", "DEC_3sigma")):
        out[k] = pd.to_numeric(df[c], errors="coerce") if c in df else np.nan
    return out


ex = exposures()
jds = np.r_[ex.jd_start.values, ex.jd_mid.values]
kind = ["start"] * len(ex) + ["mid"] * len(ex)
d = pd.read_csv(f"{OUT}/a3_draw.csv")
rows = []
for _, o in d.iterrows():
    cmd = f"{int(o.number)};" if np.isfinite(o.number) else f"DES={o.provisional};"
    q = query(cmd, jds)
    assert len(q) == len(jds), (o.designation, len(q))
    req = pd.DataFrame(dict(jd_req=jds, expnum=list(ex.expnum) * 2, epoch=kind)).sort_values("jd_req").reset_index(drop=True)
    q = q.sort_values("jd").reset_index(drop=True); assert np.abs(q.jd - req.jd_req).max() * 86400 < 0.01
    q = pd.concat([q, req], axis=1); q["designation"] = o.designation; q["group"] = o.group
    rows.append(q); print(o.designation, "ok", flush=True)
# control: TT time scale with TT-UTC = 67.184 s for the first TIMING object
o = d[d.group == "TIMING"].iloc[0]
q = query(f"{int(o.number)};", ex.jd_mid.values + 67.184 / 86400, time_type="TT")
q = q.sort_values("jd").reset_index(drop=True); q["designation"] = o.designation; q["group"] = "CONTROL_TT"; q["expnum"] = list(ex.expnum); q["epoch"] = "mid"; q["jd_req"] = ex.jd_mid.values
rows.append(q)
pd.concat(rows).to_csv(f"{OUT}/a3_horizons_raw.csv", index=False)
print("done")
