"""Referee sb_ident sweep of F1 at one exposure: no V cut (vmag-lim 30), mag-required=false, all kinds
(comets included), split on semi-major axis like the team had to (G3), failing bins halved.
Usage: python -I sweep.py <jd_utc> <ra> <dec> <out.csv>"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sbq, pandas as pd
jd, ra, dec, out = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
edges = [0, 2.0] + [round(2.0 + 0.1 * k, 1) for k in range(1, 15)] + [1000]
bins = [("a|LT|0", None)] + [(f"a|RG|{lo}|{hi}", (lo, hi)) for lo, hi in zip(edges[:-1], edges[1:])]
rows, gaps = [], []
def run(cons, span, depth=0):
    d, m = sbq.query(jd, ra, dec, 1.2, 30, extra={"sb-cdata": json.dumps({"AND": [cons]}, separators=(",", ":"))}, timeout=900)
    if d is not None:
        for r in d.get("data_second_pass") or []: rows.append(dict(name=r[0], ra=r[1], dec=r[2], V=r[6], rarate=r[7], decrate=r[8], bin=cons))
        print(cons, "ok", d.get("n_second_pass"), round(m.get("s", 0)), flush=True); return
    print(cons, "FAIL", m.get("status"), flush=True)
    if span is None or depth >= 3: gaps.append(cons); return
    lo, hi = span; mid = round((lo + hi) / 2, 4)
    run(f"a|RG|{lo}|{mid}", (lo, mid), depth + 1); run(f"a|RG|{mid}|{hi}", (mid, hi), depth + 1)
for c, s in bins: run(c, s); time.sleep(2)
pd.DataFrame(rows).drop_duplicates("name").to_csv(out, index=False)
print("DONE", len(rows), "gaps", gaps, flush=True)
