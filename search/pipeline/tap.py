#!/usr/bin/env python
"""Run one committed ADQL query against Astro Data Lab TAP and record its provenance.

    tap.py <name> [--async] [--maxrec N] [--force]

Reads   search/pipeline/queries/<name>.adql
Writes  ~/dev/projects/asteroids/data/m1/pipeline/tap/<name>.csv   (gitignored data)
        results/pipeline/queries/<name>.json  (committed provenance: query text, endpoint,
        UTC date run, HTTP status, elapsed seconds, row count, sha256 of the CSV bytes)
Cached: a query whose CSV already exists is not re-sent unless --force.
One request at a time; anonymous; User-Agent identifies the project.
"""
import argparse, hashlib, json, pathlib, socket, subprocess, sys, time, datetime
import requests

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = pathlib.Path("~/dev/projects/asteroids/data/m1/pipeline/tap")
BASE = "https://datalab.noirlab.edu/tap"
UA = "asteroids-m1/pipeline (research; contact via repo)"


def commit():
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def run_sync(query, maxrec, timeout):
    data = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": query}
    if maxrec is not None:
        data["MAXREC"] = str(maxrec)
    r = requests.post(f"{BASE}/sync", data=data, headers={"User-Agent": UA}, timeout=timeout)
    return r.status_code, r.content


def run_async(query, maxrec, timeout):
    s = requests.Session(); s.headers["User-Agent"] = UA
    data = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": query}
    if maxrec is not None:
        data["MAXREC"] = str(maxrec)
    # Data Lab ignores PHASE=RUN on job creation (job stays PENDING; checked 2026-10-31),
    # so create the job, then start it with a separate UWS POST to <job>/phase.
    r = s.post(f"{BASE}/async", data=data, allow_redirects=False, timeout=60)
    job = r.headers.get("Location")
    if not job:
        return r.status_code, r.content
    s.post(f"{job}/phase", data={"PHASE": "RUN"}, allow_redirects=False, timeout=60)
    t0 = time.time(); wait = 5; ph = "UNKNOWN"
    while time.time() - t0 < timeout:
        ph = s.get(f"{job}/phase", timeout=60).text.strip()
        if ph in ("COMPLETED", "ERROR", "ABORTED"):
            break
        time.sleep(wait); wait = min(wait * 1.5, 60)
    if ph != "COMPLETED":
        err = s.get(f"{job}/error", timeout=60)
        return 599, f"async phase {ph}: {err.text[:2000]}".encode()
    r = s.get(f"{job}/results/result", timeout=600)
    return r.status_code, r.content


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("--async", dest="asyn", action="store_true")
    ap.add_argument("--maxrec", type=int); ap.add_argument("--force", action="store_true")
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    qfile = ROOT / "search/pipeline/queries" / f"{a.name}.adql"
    query = qfile.read_text().strip()
    out = DATA / f"{a.name}.csv"; prov = ROOT / "results/pipeline/queries" / f"{a.name}.json"
    if out.exists() and not a.force:
        print(f"cached: {out}", file=sys.stderr); print(prov.read_text()); return
    DATA.mkdir(parents=True, exist_ok=True)
    when = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    t0 = time.time()
    for attempt in range(4):
        try:
            code, body = (run_async if a.asyn else run_sync)(query, a.maxrec, a.timeout)
        except requests.RequestException as e:
            code, body = 0, str(e).encode()
        if code == 200 and not body.lstrip().startswith(b"<"):
            break
        print(f"attempt {attempt}: HTTP {code}: {body[:500]!r}", file=sys.stderr)
        if code == 200 or code == 400:  # VOTable error document / bad query: do not retry
            break
        time.sleep(10 * 2 ** attempt)
    el = round(time.time() - t0, 1)
    ok = code == 200 and not body.lstrip().startswith(b"<")
    nrows = body.count(b"\n") - 1 if ok else None  # CSV with header; no embedded newlines in NSC columns
    rec = {"name": a.name, "query": query, "endpoint": f"{BASE}/{'async' if a.asyn else 'sync'}",
           "maxrec": a.maxrec, "run_utc": when, "elapsed_s": el, "http_status": code, "ok": ok,
           "rows": nrows, "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body),
           "data_file": str(out), "commit": commit(), "host": socket.gethostname()}
    if ok:
        out.write_bytes(body)
    else:
        rec["error"] = body[:3000].decode(errors="replace")
    prov.write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: rec[k] for k in ("name", "ok", "rows", "elapsed_s", "http_status")}))
    if not ok:
        print(rec["error"][:1500], file=sys.stderr); sys.exit(1)


if __name__ == "__main__":
    main()
