"""Polite, serial, disk-cached client for JPL SSD APIs (sb_ident, Horizons, SBDB).
One request at a time (module-level lock + min spacing), application User-Agent, exponential backoff,
every response cached on disk keyed by sha256 of the full URL so nothing is re-requested.
Cache dir: ~/dev/projects/asteroids/data/m1/truth/cache/
"""
import hashlib, json, os, time, urllib.parse, urllib.request, urllib.error, datetime, fcntl

UA = "asteroids-m1/truth (research; contact via repo)"
CACHE = os.environ.get("TRUTH_CACHE", "~/dev/projects/asteroids/data/m1/truth/cache")
MIN_SPACING = 1.0
_last = [0.0]
LOG = os.path.join(CACHE, "request_log.jsonl")

def get(url, timeout=300, retries=4, use_cache=True):
    """Return (text, meta). meta: cached(bool), seconds, status, attempts."""
    os.makedirs(CACHE, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()
    path = os.path.join(CACHE, key + ".json")
    if use_cache and os.path.exists(path):
        d = json.load(open(path))
        return d["text"], {"cached": True, "seconds": d["seconds"], "status": d["status"], "attempts": d["attempts"]}
    # one JPL request at a time across ALL my processes: an exclusive flock held for the whole call
    os.makedirs(CACHE, exist_ok=True)
    lockf = open(os.path.join(CACHE, ".jpl.lock"), "w"); fcntl.flock(lockf, fcntl.LOCK_EX)
    try:
        return _fetch(url, path, timeout, retries)
    finally:
        fcntl.flock(lockf, fcntl.LOCK_UN); lockf.close()

def _fetch(url, path, timeout, retries):
    if os.path.exists(path):      # another process may have fetched it while we waited for the lock
        d = json.load(open(path))
        return d["text"], {"cached": True, "seconds": d["seconds"], "status": d["status"], "attempts": d["attempts"]}
    last_err = None
    for attempt in range(1, retries + 1):
        wait = MIN_SPACING - (time.time() - _last[0])
        if wait > 0: time.sleep(wait)
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                text = r.read().decode("utf-8", "replace"); status = r.status
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace"); status = e.code
        except Exception as e:
            text = repr(e); status = -1
        dt = time.time() - t0
        _last[0] = time.time()
        with open(LOG, "a") as f:
            f.write(json.dumps({"t": datetime.datetime.utcnow().isoformat(), "url": url, "status": status, "seconds": round(dt, 2), "attempt": attempt, "bytes": len(text)}) + "\n")
        if status == 200:
            json.dump({"url": url, "text": text, "seconds": dt, "status": status, "attempts": attempt,
                       "fetched_utc": datetime.datetime.utcnow().isoformat()}, open(path, "w"))
            return text, {"cached": False, "seconds": dt, "status": status, "attempts": attempt}
        last_err = (status, text[:300])
        # sb_ident returns intermittent HTTP 500 ("unexpected error") and HTTP 400 with an EMPTY message for
        # requests that succeed when repeated (observed 2026-10-31), so both are retried; only a 400 that
        # carries a non-empty message is treated as a genuine client error. Failures are never cached.
        if status in (400, 404) and '"message":""' not in text.replace(" ", ""):
            return text, {"cached": False, "seconds": dt, "status": status, "attempts": attempt}
        time.sleep(min(60, 5 * 2 ** attempt))
    return "", {"cached": False, "seconds": dt, "status": last_err[0] if last_err else -1, "attempts": retries, "err": last_err}

def fmt_ra(deg):
    h = (deg % 360) / 15.0
    hh = int(h); m = (h - hh) * 60; mm = int(m); ss = (m - mm) * 60
    return f"{hh:02d}-{mm:02d}-{ss:05.2f}"

def fmt_dec(deg):
    s = "M" if deg < 0 else ""
    a = abs(deg); dd = int(a); m = (a - dd) * 60; mm = int(m); ss = (m - mm) * 60
    return f"{s}{dd:02d}-{mm:02d}-{ss:05.2f}"

def sb_ident_url(jd, ra, dec, hw_ra, hw_dec, code="W84", vlim=None, two_pass=False, extra=None):
    p = {"mpc-code": code, "obs-time": f"{jd:.6f}", "fov-ra-center": fmt_ra(ra), "fov-dec-center": fmt_dec(dec),
         "fov-ra-hwidth": f"{hw_ra:.4f}", "fov-dec-hwidth": f"{hw_dec:.4f}", "two-pass": str(two_pass).lower(),
         "suppress-first-pass": "true" if two_pass else "false", "req-elem": "false", "mag-required": "true"}
    if vlim is not None: p["vmag-lim"] = str(vlim)
    if extra: p.update(extra)
    return "https://ssd-api.jpl.nasa.gov/sb_ident.api?" + urllib.parse.urlencode(p, safe=",")
