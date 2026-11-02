"""G3 (kill rule c): can JPL sb_ident serve W84 epochs of 2013-2019?   Run 2026-10-31.
T1 unsplit: whole-field box (2.4 deg), two-pass, sb-kind=a, vmag-lim = depth95+0.3, <=3 attempts, on 3 real field
   exposures (F1,F4,F5 = 2014 DECam NEO Survey, from comp-recovery's exposures.csv) + 5 pool exposures 2015-2019.
T2 split: same query split on semi-major axis (SBDB filter sb-cdata a|RG|lo|hi) in 16 bins, on 2 exposures.
Per-attempt timings are in data/m1/truth/cache/request_log.jsonl; this script writes the per-exposure summary."""
import sys, os, time, datetime, json, math
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd, sbident, jplclient
D = "~/dev/projects/asteroids/data/m1/truth"
OUT1, OUT2 = sys.argv[1], sys.argv[2]
pool = pd.read_csv(f"{D}/g3_exposure_pool.csv")
pool = pool[(pool.exptime >= 90) & pool["filter"].isin(list("griz"))].copy(); pool["year"] = pool.dateobs.str[:4].astype(int)
rng = np.random.default_rng(20261031)
pick = pd.concat([g.iloc[rng.choice(len(g), 2, replace=False)] for _, g in pool.groupby("year")]).sort_values("mjd")
fields = {k: pd.read_csv(f"{D}/fields/{k}_exposures.csv").iloc[0] for k in ("F1", "F4", "F5")}
tests = [(f"{k}#1", r) for k, r in fields.items()] + [(f"pool{r.year}", r) for _, r in pick[pick.year >= 2015].groupby("year").head(1).iterrows()]
BINS = [(0, 2.0)] + [(round(x, 1), round(x + 0.1, 1)) for x in np.arange(2.0, 3.4, 0.1)] + [(3.4, 1000)]
def jd_mid(r): return r.mjd + 2400000.5 + r.exptime / 2 / 86400      # mjd taken as exposure START (G2 tests this)
def vlim(r): return round(float(r.depth95) + 0.3, 1)
rows1, rows2 = [], []
for label, r in tests:
    t0 = time.time(); df, m = sbident.query(jd_mid(r), r.ra, r.dec, hw=1.2, vlim=vlim(r), retries=3)
    rows1.append(dict(test=label, exposure=r.exposure, dateobs=r.dateobs, exptime=r.exptime, filter=r["filter"], vlim=vlim(r), status=m["status"],
                      attempts=m["attempts"], wall_s=round(time.time() - t0, 1), n_objects=m.get("n"), run_date=str(datetime.date.today())))
    pd.DataFrame(rows1).to_csv(OUT1, index=False); print(rows1[-1], flush=True)
for label, r in [t for t in tests if t[0] in ("F1#1", "pool2018")]:
    for lo, hi in BINS:
        t0 = time.time()
        df, m = sbident.query(jd_mid(r), r.ra, r.dec, hw=1.2, vlim=vlim(r), retries=4, extra={"sb-cdata": json.dumps({"AND": [f"a|RG|{lo}|{hi}"]}, separators=(",", ":"))})
        rows2.append(dict(test=label, exposure=r.exposure, a_lo=lo, a_hi=hi, vlim=vlim(r), status=m["status"], attempts=m["attempts"],
                          wall_s=round(time.time() - t0, 1), n_objects=m.get("n"), run_date=str(datetime.date.today())))
        if df is not None: df.to_csv(f"{D}/g3_split_{label.replace('#','')}_{lo}_{hi}.csv", index=False)
        pd.DataFrame(rows2).to_csv(OUT2, index=False); print(rows2[-1], flush=True)
