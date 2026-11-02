"""Validate orbit2b against JPL Horizons ephemerides (the team's ephemerides.csv, Horizons W84) for pure-known linkages:
fit the linkage, predict every F1 exposure midpoint, compare with Horizons."""
import sys, numpy as np, pandas as pd
from common import *
import orbit2b as ob
psv = read_psv(); cl = classes()
eph = pd.read_csv(f'{PR7}/results/truth/F1/ephemerides.csv')
eph['mjd_mid'] = eph.jd_utc - 2400000.5
ids = sys.argv[1:] or ['L00001', 'L00050', 'L00100', 'L00200', 'L00300']
for lid in ids:
    d = psv[psv.trkSub == lid]
    o = ob.Obs(d.mjd_mid.values, d.ra.values, d.dec.values, 0.1)
    f = ob.Fit(o).fit()
    obj = cl.loc[lid, 'top_object']
    e = eph[eph.designation == obj]
    P = f.samples(n=200)
    pr = f.predict_many(P, e.mjd_mid.values)
    ra, dec = pr[0, :, 0], pr[0, :, 1]
    dra = ((ra - np.radians(e.ra.values) + np.pi) % (2*np.pi) - np.pi) * np.cos(dec) / ob.ARCSEC
    ddec = (dec - np.radians(e.dec.values)) / ob.ARCSEC
    spread = np.hypot(pr[:, :, 0].std(0) * np.cos(dec), pr[:, :, 1].std(0)) / ob.ARCSEC
    inarc = np.isin(np.floor(e.mjd_mid - 0.5).astype(int), d.night.unique())
    print(f'{lid} {obj} n={len(d)} rms={f.rms:.3f}" rho={f.p[4]:.3f} nsamp={len(P)}')
    for m, dx, dy, s, ia in zip(e.mjd_mid.values, dra, ddec, spread, inarc):
        print(f'   {m:.4f} {"arc" if ia else "OUT"} dRA*={dx:7.3f} dDec={dy:7.3f}  envelope1sig={s:7.3f}')
