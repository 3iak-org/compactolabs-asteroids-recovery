"""Fit every linkage with orbit2b; write per-linkage fit summary and the best attributable + covariance (npz)."""
import sys, numpy as np, pandas as pd, pickle
from multiprocessing import Pool
from common import *
import orbit2b as ob

def elements(r, v):
    k = ob.GM
    # ICRS equatorial -> ecliptic J2000
    eps = np.radians(23.43927944)
    Rx = np.array([[1, 0, 0], [0, np.cos(eps), np.sin(eps)], [0, -np.sin(eps), np.cos(eps)]])
    r = Rx @ r; v = Rx @ v
    h = np.cross(r, v); rn = np.linalg.norm(r)
    a = 1 / (2 / rn - v @ v / k)
    ev = np.cross(v, h) / k - r / rn
    inc = np.degrees(np.arccos(h[2] / np.linalg.norm(h)))
    return a, np.linalg.norm(ev), inc, rn

def one(lid):
    d = PSV[PSV.trkSub == lid]
    o = ob.Obs(d.mjd_mid.values, d.ra.values, d.dec.values, 0.1)
    f = ob.Fit(o).fit()
    if f is None:
        return dict(linkage_id=lid, ok=False), None
    r, v, ts = f.state(f.p)
    a, e, i, rh = elements(r, v)
    rr = f.resid(f.p).reshape(2, -1) * 0.1
    nights = d.night.values
    pn = {n: float(np.hypot(rr[0][nights == n].mean(), rr[1][nights == n].mean())) for n in np.unique(nights)}
    row = dict(linkage_id=lid, ok=True, n=len(d), n_nights=len(pn), rms=f.rms, max_res=f.res_arcsec.max(),
               chi2_sig0p1=f.chi2, rho=f.p[4], rhodot=f.p[5], a=a, e=e, i=i, r_helio=rh,
               max_night_mean_offset=max(pn.values()), mag_med=float(np.median(d.mag)))
    return row, dict(p=f.p, cov=f.cov, tref=f.tref, chi2=f.chi2, n=len(d))

PSV = read_psv()
if __name__ == '__main__':
    ids = sorted(PSV.trkSub.unique())
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        out = pool.map(one, ids, chunksize=4)
    df = pd.DataFrame([o[0] for o in out])
    cl = classes()
    df['final_class'] = df.linkage_id.map(cl.final_class)
    df.to_csv('fits.csv', index=False)
    pickle.dump({o[0]['linkage_id']: o[1] for o in out}, open(f'{os.environ.get("TMPDIR","/tmp")}/fits.pkl', 'wb'))
    print(df.groupby('final_class')[['rms', 'max_res', 'a', 'e', 'i']].median())
    print(df.ok.value_counts())
