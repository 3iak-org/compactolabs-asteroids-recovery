"""Whole-box sb_ident census at ONE epoch, any magnitude, asteroids AND comets.
Box: centre (207.17, -11.38), Dec half-width 1.5 deg (RA half-width / cos dec): the targets span
RA 206.2-208.1, Dec -12.3..-10.5, so the box reaches >= 0.5 deg (1,800") beyond every target and covers the whole
F1 footprint. Epoch T0 = JD 2456772.607314 UTC (midpoint of c4d_140425_023545, the middle exposure of the middle night).
No vmag-lim, mag-required=false. Asteroids are split on semi-major axis (sb-cdata) because whole-box requests fail
at 2014 epochs (team's G3); a failing bin is halved up to 3 times. Comets: one request with sb-kind=c (split on q if it fails).
Second epoch (T1): JD 2456770.588134 UTC, midpoint of c4d_140423_020808 (middle exposure of night 2014-04-22),
run as `sb_field.py 2456770.588134 T1`.  Output: census_<TAG>.csv (one row per object), census_bins.csv (one row per request: constraint, status, n, sha256, url)."""
import json, sys
import numpy as np, pandas as pd
import jplq

T0 = float(sys.argv[1]) if len(sys.argv) > 1 else 2456772.607314
TAG = sys.argv[2] if len(sys.argv) > 2 else "T0"
RA0, DE0, HW = 207.17, -11.38, 1.5
edges = [0, 1.0, 1.7, 2.0] + [round(x, 2) for x in np.arange(2.05, 3.51, 0.05)] + [4.0, 6.0, 1000.0]
spans = [(edges[i], edges[i + 1]) for i in range(len(edges) - 1)]
log, objs = [], []


def run(kind, cons, span, depth=0):
    url = jplq.sbident_url(T0, RA0, DE0, HW, kind=kind, cdata=[cons] if cons else None)
    txt, m = jplq.get(url)
    if m["status"] == 200:
        rows, d = jplq.parse_sbident(txt)
        for r in rows: r.update(kind=kind, constraint=cons)
        objs.extend(rows)
        log.append(dict(kind=kind, constraint=cons, status=200, n=len(rows), sha256=m["sha256"], fetched_utc=m["fetched_utc"], url=url))
        print(kind, cons, len(rows), "cached" if m["cached"] else "", flush=True)
        return
    log.append(dict(kind=kind, constraint=cons, status=m["status"], n=None, sha256=None, fetched_utc=None, url=url))
    print("FAIL", kind, cons, m["status"], m.get("err", "")[:200], flush=True)
    if span is None or depth >= 3: return
    lo, hi = span; mid = round((lo + hi) / 2, 4)
    var = cons.split("|")[0]
    run(kind, f"{var}|RG|{lo}|{mid}", (lo, mid), depth + 1)
    run(kind, f"{var}|RG|{mid}|{hi}", (mid, hi), depth + 1)


run("c", None, None)
if not any(l["kind"] == "c" and l["status"] == 200 for l in log):
    for lo, hi in [(0, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, 5.0), (5.0, 100.0)]:
        run("c", f"q|RG|{lo}|{hi}", (lo, hi))
run("a", "a|LT|0", None)
for lo, hi in spans:
    run("a", f"a|RG|{lo}|{hi}", (lo, hi))
df = pd.DataFrame(objs).drop_duplicates("name")
df["epoch_jd"] = T0
df.to_csv(f"census_{TAG}.csv", index=False)
pd.DataFrame(log).to_csv(f"census_bins_{TAG}.csv", index=False)
print("DONE", len(df), "objects;", sum(l["status"] != 200 for l in log), "failed requests")
