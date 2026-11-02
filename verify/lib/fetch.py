"""Polite, cached, one-at-a-time fetchers for MPC get-obs and JPL Horizons/SBDB.

Every response is cached on disk under data/m1/verify/cache/ and never re-requested.
Each fetch appends (utc, url/query, rows, sha256, path) to verify/validation/manifest.csv.
"""
import hashlib, json, os, time, csv, datetime, urllib.request, urllib.parse

UA = "asteroids-m1/check-recovery (research; contact via repo)"
DATA = "~/dev/projects/asteroids/data/m1/verify"
CACHE = os.path.join(DATA, "cache")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(HERE, "validation", "manifest.csv")
_last = [0.0]


def _log(kind, query, rows, sha, path):
    new = not os.path.exists(MANIFEST)
    with open(MANIFEST, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["fetched_utc", "service", "query", "rows", "sha256", "cache_path"])
        w.writerow([datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z", kind, query,
                    rows, sha, os.path.relpath(path, DATA)])


def _request(req, tries=5):
    for k in range(tries):
        wait = 2.0 - (time.time() - _last[0])  # at most one request every 2 s, serially
        if wait > 0:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                body = r.read()
            _last[0] = time.time()
            return body
        except Exception as e:  # backoff
            _last[0] = time.time()
            print("  retry", k, e)
            time.sleep(10 * 2 ** k)
    raise RuntimeError("request failed: %s" % req.full_url)


def cached(kind, key, make_req, count_rows):
    os.makedirs(os.path.join(CACHE, kind), exist_ok=True)
    path = os.path.join(CACHE, kind, hashlib.sha1(key.encode()).hexdigest()[:16] + ".json")
    if os.path.exists(path):
        return json.load(open(path))
    body = _request(make_req())
    obj = json.loads(body)
    with open(path, "wb") as f:
        f.write(body)
    _log(kind, key, count_rows(obj), hashlib.sha256(body).hexdigest(), path)
    return obj


def mpc_get_obs(desig):
    def mk():
        return urllib.request.Request(
            "https://data.minorplanetcenter.net/api/get-obs", method="GET",
            data=json.dumps({"desigs": [desig], "output_format": ["ADES_DF"]}).encode(),
            headers={"Content-Type": "application/json", "User-Agent": UA})
    obj = cached("mpc_get_obs", "get-obs ADES_DF desigs=[%s]" % desig, mk,
                 lambda o: len(o[0]["ADES_DF"]))
    return obj[0]["ADES_DF"]


def horizons_vectors(command, jd_tdb):
    """Heliocentric (500@10) ecliptic-J2000 state, AU and AU/d, at one TDB Julian date."""
    p = {"format": "json", "COMMAND": "'%s'" % command, "OBJ_DATA": "YES", "MAKE_EPHEM": "YES",
         "EPHEM_TYPE": "VECTORS", "CENTER": "'500@10'", "REF_PLANE": "ECLIPTIC",
         "REF_SYSTEM": "ICRF", "VEC_TABLE": "2", "VEC_CORR": "NONE", "OUT_UNITS": "AU-D",
         "CSV_FORMAT": "YES", "TIME_TYPE": "TDB", "TLIST": "'%.6f'" % jd_tdb}
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(p)
    obj = cached("horizons", url, lambda: urllib.request.Request(url, headers={"User-Agent": UA}),
                 lambda o: 1)
    txt = obj["result"]
    blk = txt.split("$$SOE")[1].split("$$EOE")[0].strip().split(",")
    return [float(x) for x in blk[2:8]]


def sbdb(sstr):
    p = {"sstr": sstr, "cov": "mat", "full-prec": "true", "phys-par": "false"}
    url = "https://ssd-api.jpl.nasa.gov/sbdb.api?" + urllib.parse.urlencode(p)
    return cached("sbdb", url, lambda: urllib.request.Request(url, headers={"User-Agent": UA}),
                  lambda o: 1)


def cached_raw(kind, url, ext=".txt"):
    os.makedirs(os.path.join(CACHE, kind), exist_ok=True)
    path = os.path.join(CACHE, kind, hashlib.sha1(url.encode()).hexdigest()[:16] + ext)
    if os.path.exists(path):
        return open(path, "rb").read()
    body = _request(urllib.request.Request(url, headers={"User-Agent": UA}))
    open(path, "wb").write(body)
    _log(kind, url, body.count(b"\n"), hashlib.sha256(body).hexdigest(), path)
    return body


def horizons_observer(command, site, jd_utc_list):
    """Astrometric RA/Dec (ICRF, light-time corrected, no aberration: QUANTITIES=1) from a
    site at a list of UTC Julian dates."""
    p = {"format": "json", "COMMAND": "'%s'" % command, "OBJ_DATA": "NO", "MAKE_EPHEM": "YES",
         "EPHEM_TYPE": "OBSERVER", "CENTER": "'%s@399'" % site, "QUANTITIES": "'1'",
         "ANG_FORMAT": "DEG", "EXTRA_PREC": "YES", "CSV_FORMAT": "YES", "TIME_TYPE": "UT",
         "TLIST_TYPE": "JD", "TLIST": "'" + "','".join("%.8f" % j for j in jd_utc_list) + "'"}
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(p)
    obj = cached("horizons", url, lambda: urllib.request.Request(url, headers={"User-Agent": UA}),
                 lambda o: o["result"].count("\n"))
    blk = obj["result"].split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    return [(float(l.split(",")[3]), float(l.split(",")[4])) for l in blk]
