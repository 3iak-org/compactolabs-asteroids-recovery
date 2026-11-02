"""Wide census of SHORT-ARC objects only, at T0: sb_ident box of Dec half-width 5 deg (100 deg^2) around the field,
any magnitude, asteroids, restricted to JPL orbits with data_arc < 60 d (sb-cdata), split on a.
Purpose: objects whose JPL orbit rests on a short arc in another apparition can be predicted degrees away from where
they really were in 2014, i.e. outside the 3-deg census box; the MPC may nevertheless already hold these 2014 W84
observations for them (as for (2025 OG675)). Their designations are then swept with MPC get-obs (getobs_sweep.py).
Output: census_wide_shortarc.csv, census_bins_wide_shortarc.csv"""
import pandas as pd
import jplq

T0 = 2456772.607314; RA0, DE0, HW = 207.17, -11.38, 5.0
bins = [(0, 2.2), (2.2, 2.5), (2.5, 2.8), (2.8, 3.1), (3.1, 1000)]
objs, log = [], []


def run(lo, hi, depth=0):
    url = jplq.sbident_url(T0, RA0, DE0, HW, kind="a", cdata=["data_arc|LT|60", f"a|RG|{lo}|{hi}"])
    txt, m = jplq.get(url)
    if m["status"] == 200:
        rows, _ = jplq.parse_sbident(txt); objs.extend(rows)
        log.append(dict(lo=lo, hi=hi, status=200, n=len(rows), sha256=m["sha256"], fetched_utc=m["fetched_utc"], url=url))
        print(lo, hi, len(rows), flush=True); return
    log.append(dict(lo=lo, hi=hi, status=m["status"], n=None, sha256=None, fetched_utc=None, url=url))
    print("FAIL", lo, hi, m["status"], flush=True)
    if depth < 3:
        mid = round((lo + min(hi, 6)) / 2, 4); run(lo, mid, depth + 1); run(mid, hi, depth + 1)


for lo, hi in bins: run(lo, hi)
pd.DataFrame(objs).drop_duplicates("name").to_csv("census_wide_shortarc.csv", index=False)
pd.DataFrame(log).to_csv("census_bins_wide_shortarc.csv", index=False)
print("DONE", len(pd.DataFrame(objs).drop_duplicates("name")))
