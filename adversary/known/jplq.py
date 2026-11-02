"""Adversary's own polite client for JPL SSD APIs (sb_ident, Horizons).
- ONE request at a time (exclusive flock across processes), >= 2.5 s between requests, User-Agent header.
- Exponential backoff on HTTP 5xx / empty-message 400 / network errors (failures are never cached).
- Every successful response is cached in ./cache/<sha256(url)>.json; every attempt (cached or not) is logged in
  ./cache/request_log.jsonl with UTC time, URL, HTTP status, seconds and sha256 of the response body.
Written independently of the team's search/truth/jplclient.py (only the request FORM was learned from it).
"""
import datetime, fcntl, hashlib, json, math, os, re, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
LOG = os.path.join(CACHE, "request_log.jsonl")
UA = "asteroids-adversary-known-check/0.1 (research; one request at a time)"
SPACING = 2.5
_STAMP = os.path.join(CACHE, ".last_request")


def _log(rec):
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")


def get(url, timeout=900, retries=5):
    """Return (text, meta). meta has status, cached, sha256, attempts."""
    os.makedirs(CACHE, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()
    path = os.path.join(CACHE, key + ".json")
    if os.path.exists(path):
        d = json.load(open(path))
        return d["text"], dict(status=200, cached=True, sha256=d["sha256"], attempts=d["attempts"], fetched_utc=d["fetched_utc"])
    lk = open(os.path.join(CACHE, ".lock"), "w")
    fcntl.flock(lk, fcntl.LOCK_EX)
    try:
        if os.path.exists(path):
            return get(url)
        status, text, dt = -1, "", 0.0
        for attempt in range(1, retries + 1):
            last = float(open(_STAMP).read()) if os.path.exists(_STAMP) else 0.0
            w = SPACING - (time.time() - last)
            if w > 0:
                time.sleep(w)
            t0 = time.time()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    text = r.read().decode("utf-8", "replace"); status = r.status
            except urllib.error.HTTPError as e:
                text = e.read().decode("utf-8", "replace"); status = e.code
            except Exception as e:  # network / timeout
                text = repr(e); status = -1
            dt = time.time() - t0
            open(_STAMP, "w").write(str(time.time()))
            sha = hashlib.sha256(text.encode()).hexdigest()
            now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            _log(dict(utc=now, url=url, status=status, seconds=round(dt, 2), attempt=attempt, bytes=len(text), sha256=sha))
            if status == 200:
                json.dump(dict(url=url, text=text, sha256=sha, fetched_utc=now, seconds=dt, attempts=attempt), open(path, "w"))
                return text, dict(status=200, cached=False, sha256=sha, attempts=attempt, fetched_utc=now)
            # a 400 with a real message is a client error: do not retry
            if status == 400 and '"message":""' not in text.replace(" ", "") and "message" in text:
                break
            time.sleep(min(120, 6 * 2 ** attempt))
        return text, dict(status=status, cached=False, sha256=None, attempts=attempt, err=text[:300])
    finally:
        fcntl.flock(lk, fcntl.LOCK_UN); lk.close()


# ---------------------------------------------------------------- sb_ident
def _ra_s(deg):
    h = (deg % 360) / 15; hh = int(h); m = (h - hh) * 60; mm = int(m); return f"{hh:02d}-{mm:02d}-{(m - mm) * 60:05.2f}"


def _dec_s(deg):
    a = abs(deg); dd = int(a); m = (a - dd) * 60; mm = int(m)
    return ("M" if deg < 0 else "") + f"{dd:02d}-{mm:02d}-{(m - mm) * 60:05.2f}"


def sbident_url(jd_utc, ra, dec, hw_dec, kind=None, cdata=None, vlim=None, code="W84"):
    hw_ra = hw_dec / math.cos(math.radians(dec))   # RA half-width is in RA-coordinate degrees
    p = {"mpc-code": code, "obs-time": f"{jd_utc:.6f}", "fov-ra-center": _ra_s(ra), "fov-dec-center": _dec_s(dec),
         "fov-ra-hwidth": f"{hw_ra:.4f}", "fov-dec-hwidth": f"{hw_dec:.4f}", "two-pass": "true",
         "suppress-first-pass": "true", "req-elem": "false", "mag-required": "false"}
    if vlim is not None: p["vmag-lim"] = str(vlim)
    if kind: p["sb-kind"] = kind
    if cdata: p["sb-cdata"] = json.dumps({"AND": cdata}, separators=(",", ":"))
    return "https://ssd-api.jpl.nasa.gov/sb_ident.api?" + urllib.parse.urlencode(p)


def _hms(s):
    h, m, x = s.split(":"); return (float(h) + float(m) / 60 + float(x) / 3600) * 15


def _dms(s):
    m = re.match(r"^([+-])(\d+) (\d+)'([\d.]+)\"$", s.strip())
    return (-1 if m.group(1) == "-" else 1) * (int(m.group(2)) + int(m.group(3)) / 60 + float(m.group(4)) / 3600)


def _f(x):
    try: return float(x)
    except Exception: return float("nan")


def parse_sbident(text):
    d = json.loads(text)
    assert d["signature"]["version"] == "1.1", d["signature"]
    flds = d.get("fields_second") or []
    rows = []
    for r in d.get("data_second_pass") or []:
        rec = dict(zip(flds, r))
        rows.append(dict(name=r[0].strip(), ra=_hms(r[1]), dec=_dms(r[2]), V=_f(r[6]),
                         ra_rate=_f(r[7]), dec_rate=_f(r[8])))
    return rows, d


# ---------------------------------------------------------------- Horizons
def horizons_url(command, jd_list_utc, code="W84"):
    p = {"format": "json", "COMMAND": f"'{command}'", "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'",
         "CENTER": f"'{code}@399'", "TLIST": "'" + " ".join(f"{j:.7f}" for j in jd_list_utc) + "'", "TLIST_TYPE": "'JD'",
         "TIME_TYPE": "'UT'", "QUANTITIES": "'1,3,9,36'", "ANG_FORMAT": "'DEG'", "EXTRA_PREC": "'YES'", "CSV_FORMAT": "'YES'"}
    return "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(p)


def parse_horizons(text):
    """-> list of dict(jd, ra, dec, dra_rate, ddec_rate, V, sig_ra, sig_dec) (deg, "/h, mag, arcsec 3-sigma)."""
    d = json.loads(text)
    res = d.get("result", "")
    if "$$SOE" not in res:
        return None, res[:2000]
    hdr = None
    lines = res.split("\n")
    for i, l in enumerate(lines):
        if l.startswith("$$SOE"):
            hdr = [h.strip() for h in lines[i - 2].split(",")]
            body = lines[i + 1:]
            break
    out = []
    for l in body:
        if l.startswith("$$EOE"): break
        v = [x.strip() for x in l.split(",")]
        r = dict(zip(hdr, v))
        out.append(dict(raw=r))
    return out, hdr
