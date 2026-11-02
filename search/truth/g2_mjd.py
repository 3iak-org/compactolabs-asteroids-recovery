"""G2: is NSC `meas.mjd` the exposure START or MIDPOINT?  Settled from the data:
For bright (V<=Vmax) known asteroids that sb_ident places in an exposure, get the topocentric W84 position from
Horizons at t_start = mjd and t_mid = mjd + exptime/2 (UTC), find the nearest nsc_dr2.meas detection, and fit the
along-track time offset tau = (obs - pos(mjd)) . u / |v|  (seconds after `mjd` at which the object stood at the
measured position).  tau = 0 -> mjd is the shutter-open time and the detection is the mean position over the
exposure only if ... (see README); tau = exptime/2 -> the detection sits at the exposure midpoint, i.e. mjd is
start and the centroid is the time-averaged position (the physically expected case for a start-time mjd);
tau = 0 would mean the position is a START-of-exposure position.  If mjd were the MIDPOINT the centroid would
be at tau = 0 relative to mjd.  So: mjd = START  <=> tau ~ +exptime/2 ;  mjd = MIDPOINT <=> tau ~ 0.
Usage: g2_mjd.py <Fname> <objects.csv> <out.csv>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd, horizons
D = "~/dev/projects/asteroids/data/m1/truth"
F, objfile, out = sys.argv[1:4]
exps = pd.read_csv(f"{D}/fields/{F}_exposures.csv")
meas = pd.read_csv(f"{D}/meas/{F}.csv.gz")
objs = pd.read_csv(objfile)
nights = sorted(set(exps.night)); night = nights[0] if len(sys.argv) < 5 else sys.argv[4]
exps = exps[exps.night == night].reset_index(drop=True)
meas = meas[meas.exposure.isin(exps.exposure)]
cnt = meas.objectid.value_counts()
rows = []
for _, o in objs.iterrows():
    cmd = f"{o.number};" if str(o.number) not in ("", "nan") else f"DES={o.provisional};"
    t0 = exps.mjd.values + 2400000.5
    jds = np.concatenate([t0, t0 + exps.exptime.values / 86400 / 2])
    eph, m = horizons.ephem(cmd, jds)
    if eph is None: print("horizons fail", o.raw_name, m.get("error")); continue
    n = len(exps)   # Horizons returns rows in chronological order, NOT request order: map back by JD
    idx = [int(np.argmin(np.abs(eph.jd.values - t))) for t in jds]
    assert all(abs(eph.jd.values[k] - t) < 2e-7 for k, t in zip(idx, jds))
    e0, e1 = eph.iloc[idx[:n]].reset_index(drop=True), eph.iloc[idx[n:2 * n]].reset_index(drop=True)
    for i, ex in exps.iterrows():
        cd = np.cos(np.radians(e0.dec[i]))
        # position at tau seconds after mjd, linear in tau between the two Horizons samples (curvature < 1 mas over 40 s)
        vx = (e1.ra[i] - e0.ra[i]) * cd * 3600 / (ex.exptime / 2); vy = (e1.dec[i] - e0.dec[i]) * 3600 / (ex.exptime / 2)   # arcsec/s
        sp = np.hypot(vx, vy)
        m_ = meas[meas.exposure == ex.exposure]
        dx = (m_.ra.values - e0.ra[i]) * cd * 3600; dy = (m_.dec.values - e0.dec[i]) * 3600
        ux, uy = vx / sp, vy / sp
        along = dx * ux + dy * uy; cross = -dx * uy + dy * ux; tau = along / sp
        # Selection is made on the TRACK, not on either hypothesis: |cross| < 1.5" and tau in [-30, +70] s
        # (the window is symmetric about the two candidate values 0 and exptime/2 = 20 s, and about exptime = 40 s)
        ok = (np.abs(cross) < 1.5) & (tau > -30) & (tau < 70)
        if ok.sum() == 0: continue
        cand = np.where(ok)[0]; k = cand[np.argmin(np.abs(cross[cand]))]
        rows.append(dict(F=F, exposure=ex.exposure, name=o.raw_name, V=e0.V[i], rate_arcsec_h=sp * 3600, exptime=ex.exptime,
                         measid=m_.measid.values[k], objcount=int(cnt.get(m_.objectid.values[k], 0)), mag=m_.mag_auto.values[k],
                         n_cand=int(ok.sum()), along_arcsec=along[k], cross_arcsec=cross[k], tau_s=tau[k],
                         raerr=m_.raerr.values[k], ephem_3s=max(e0.ra3s[i], e0.dec3s[i])))
    pd.DataFrame(rows).to_csv(out, index=False); print(o.raw_name, len(rows), flush=True)
