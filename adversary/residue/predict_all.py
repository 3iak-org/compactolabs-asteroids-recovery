"""For every linkage: sample acceptable orbits (orbit2b), predict the position at every nearby DECam exposure
that is NOT one of the linkage's own exposures; keep predictions within 1.15 deg of the exposure centre and with
a usable envelope.  Output predictions.csv (one row per linkage x exposure)."""
import sys, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from common import *
import orbit2b as ob

E = pd.read_csv(f'{DATA}/pipeline/tap/exposures_c4d_ecliptic.csv')
ra0, dec0 = np.radians(207.24), np.radians(-11.43)
sep = np.degrees(np.arccos(np.clip(np.sin(dec0)*np.sin(np.radians(E.dec)) + np.cos(dec0)*np.cos(np.radians(E.dec))*np.cos(np.radians(E.ra)-ra0), -1, 1)))
E = E[(sep < 7) & (E.mjd > 56768) & (E.mjd < 56783) & (E['filter'] == 'VR')].reset_index(drop=True)
E['mjd_mid'] = E.mjd + E.exptime / 2 / 86400
R, V, TDB = ob.observer_helio(E.mjd_mid.values)
PSV = read_psv()
FITS = pickle.load(open(f'{os.environ.get("TMPDIR","/tmp")}/fits.pkl', 'rb'))

def one(lid):
    d = PSV[PSV.trkSub == lid]
    own = set(d.expnum)
    o = ob.Obs(d.mjd_mid.values, d.ra.values, d.dec.values, 0.1)
    f = ob.Fit(o, tref_utc=FITS[lid]['tref'])
    f.p, f.cov, f.chi2 = FITS[lid]['p'], FITS[lid]['cov'], FITS[lid]['chi2']
    ra, dec = f.model(f.p, R, TDB)
    s = np.degrees(np.arccos(np.clip(np.sin(dec)*np.sin(np.radians(E.dec)) + np.cos(dec)*np.cos(np.radians(E.dec))*np.cos(ra-np.radians(E.ra)), -1, 1)))
    keep = np.where((s < 1.15) & ~E.expnum.isin(own).values)[0]
    if len(keep) == 0:
        return []
    P = f.samples(n=150, seed=1)
    out = np.empty((len(P), len(keep), 2))
    for k, p in enumerate(P):
        a, b = f.model(p, R[keep], TDB[keep]); out[k, :, 0] = a; out[k, :, 1] = b
    rows = []
    for j, idx in enumerate(keep):
        a0, d0 = ra[idx], dec[idx]
        x = ((out[:, j, 0] - a0 + np.pi) % (2*np.pi) - np.pi) * np.cos(d0) / ob.ARCSEC
        y = (out[:, j, 1] - d0) / ob.ARCSEC
        C = np.cov(np.vstack([x, y]))
        rows.append(dict(linkage_id=lid, exposure=E.exposure[idx], expnum=int(E.expnum[idx]), mjd_mid=E.mjd_mid[idx],
                         exptime=E.exptime[idx], night=int(np.floor(E.mjd_mid[idx]-0.5)), sep_center=s[idx],
                         pred_ra=np.degrees(a0), pred_dec=np.degrees(d0), cxx=C[0,0], cxy=C[0,1], cyy=C[1,1],
                         env_max=float(np.sqrt(max(np.linalg.eigvalsh(C)))), nsamp=len(P),
                         in_arc_night=int(np.floor(E.mjd_mid[idx]-0.5)) in set(d.night)))
    return rows

if __name__ == '__main__':
    ids = sorted(PSV.trkSub.unique())
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        out = pool.map(one, ids, chunksize=4)
    df = pd.DataFrame([r for o in out for r in o])
    df.to_csv('predictions.csv', index=False)
    print(len(df), df.linkage_id.nunique(), df.exposure.nunique())
    print(df.groupby('night').agg(n=('linkage_id','size'), env_med=('env_max','median')))
