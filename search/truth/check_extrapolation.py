"""Validate the within-night extrapolation used for the denominator: sb_ident position (night's first exposure midpoint)
+ sb_ident rate x dt  vs  Horizons at each later exposure midpoint of the same night (F1 night 1, the 162 G2 objects).
Also checks the sb_ident rate convention (RA rate = dRA*cos(dec), "/h) and the sb_ident-vs-Horizons position difference at dt=0."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd, horizons
D = "~/dev/projects/asteroids/data/m1/truth"
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv"); ex = ex[ex.night == sorted(set(ex.night))[0]].sort_values("mjd").reset_index(drop=True)
obj = pd.read_csv(f"{D}/g2_objects_F1.csv", dtype={"number": str})
jd_mid = ex.mjd.values + 2400000.5 + ex.exptime.values / 86400 / 2
rows = []
for _, o in obj.iterrows():
    eph, m = horizons.ephem(f"{o.number};", list(jd_mid))      # cached by G2? (different TLIST: new request)
    if eph is None: continue
    eph = eph.sort_values("jd").reset_index(drop=True)
    for i in range(len(ex)):
        dt_h = (jd_mid[i] - jd_mid[0]) * 24
        cd = np.cos(np.radians(eph.dec[0]))
        pr = o.ra + o.ra_rate_arcsec_h * dt_h / 3600 / cd; pd_ = o.dec + o.dec_rate_arcsec_h * dt_h / 3600
        rows.append(dict(name=o.raw_name, i=i, dt_min=dt_h * 60, d_ra=(pr - eph.ra[i]) * cd * 3600, d_dec=(pd_ - eph.dec[i]) * 3600,
                         rate_diff=np.hypot(o.ra_rate_arcsec_h - eph.ra_rate[0], o.dec_rate_arcsec_h - eph.dec_rate[0])))
r = pd.DataFrame(rows); r["d"] = np.hypot(r.d_ra, r.d_dec)
r.to_csv(sys.argv[1], index=False)
for i, g in r.groupby("i"): print("exposure %d dt=%5.1f min: n=%d  |sb_ident-extrap - Horizons|  median %.3f\"  95%% %.3f\"  max %.3f\"" % (i, g.dt_min.iloc[0], len(g), g.d.median(), g.d.quantile(.95), g.d.max()))
print("rate difference sb_ident vs Horizons (\"/h): median %.3f max %.3f" % (r.rate_diff.median(), r.rate_diff.max()))
