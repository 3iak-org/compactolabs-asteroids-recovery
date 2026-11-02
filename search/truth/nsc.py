"""Data Lab TAP helpers for NSC DR2, with an on-disk cache of results (parquet-free: CSV) keyed by query sha256.
Anonymous access; one query at a time; query text + date + row count + sha256 of result appended to
results/truth/nsc_query_log.csv so every pull is reproducible."""
import hashlib, os, time, datetime, csv, io
import pandas as pd, pyvo
CACHE = "~/dev/projects/asteroids/data/m1/truth/nsc_cache"
LOG = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "nsc_query_log.csv")
_tap = None
def tap():
    global _tap
    if _tap is None: _tap = pyvo.dal.TAPService("https://datalab.noirlab.edu/tap")
    return _tap

def query(q, tag=""):
    os.makedirs(CACHE, exist_ok=True)
    key = hashlib.sha256(" ".join(q.split()).encode()).hexdigest()
    path = os.path.join(CACHE, key + ".csv")
    if os.path.exists(path): return pd.read_csv(path)
    for attempt in range(4):
        try:
            t0 = time.time()
            df = tap().run_sync(q, maxrec=2000000).to_table().to_pandas()
            break
        except Exception as e:
            if attempt == 3: raise
            time.sleep(10 * 2 ** attempt)
    df.to_csv(path, index=False)
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["date_utc", "tag", "rows", "seconds", "result_sha256", "query"])
        w.writerow([datetime.datetime.utcnow().isoformat(timespec="seconds"), tag, len(df), round(time.time() - t0, 1), sha, " ".join(q.split())])
    return df

def chips(expnums):
    """Chip vertices (4 corners, ra/dec deg) for exposures given by integer `expnum`.  NB the chip and exposure tables'
    `exposure` strings lack the `_v1` suffix carried by comp's exposures.csv / meas, so join on expnum."""
    ids = ",".join(str(int(e)) for e in expnums)
    return query(f"select exposure, expnum, ccdnum, ra, dec, vertex_ra1, vertex_ra2, vertex_ra3, vertex_ra4, vertex_dec1, vertex_dec2, vertex_dec3, vertex_dec4, mjd, exptime, depth95, depth10sig, filter from nsc_dr2.chip where expnum in ({ids})", tag="chips")
