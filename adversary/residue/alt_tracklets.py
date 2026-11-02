"""Uniqueness test: for each linkage and each of its nights k, fit the OTHER nights (orbit2b), sample the
acceptable orbit family (covariance x max(1, chi2/dof) plus the rho profile, dchi2 <= 9 at sigma 0.1"), and count
the real make_tracklets tracklets on night k (comp's tracklets.csv, all 27,070) other than the linkage's own that
an orbit in that family passes within 1" of at BOTH tracklet endpoints.  Such a tracklet could replace night k
and still give a clean fit: the expected number of chimera partners.  Output alt_tracklets.csv."""
import sys, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy.spatial import cKDTree
from common import *
import orbit2b as ob
T = pd.read_csv(f'{DATA}/pipeline/run/tracklets.csv'); T.columns = [c.lstrip('#') for c in T.columns]
D = pd.read_csv(f'{DATA}/pipeline/run/dets.csv')
xyz = lambda ra, dec: np.c_[np.cos(np.radians(dec))*np.cos(np.radians(ra)), np.cos(np.radians(dec))*np.sin(np.radians(ra)), np.sin(np.radians(dec))]
tr = cKDTree(xyz(D.ra, D.dec))
_, i1 = tr.query(xyz(T.RA1, T.Dec1)); _, i2 = tr.query(xyz(T.RA2, T.Dec2))
T['t1'] = D.mjd_mid.values[i1]; T['t2'] = D.mjd_mid.values[i2]
T['m1'] = D.measid.values[i1]; T['m2'] = D.measid.values[i2]
T['night'] = np.floor(T.t1 - 0.5).astype(int)
psv = read_psv(); cls = classes()

def run(lid):
    d = psv[psv.trkSub == lid]; mine = set(d.remarks); out = []
    for k in sorted(d.night.unique()):
        keep = d[d.night != k]
        if keep.night.nunique() < 2:
            continue
        f = ob.Fit(ob.Obs(keep.mjd_mid.values, keep.ra.values, keep.dec.values, 0.1)).fit()
        if f is None:
            out.append(dict(linkage_id=lid, night=k, ok=False)); continue
        S = f.samples(n=200, seed=2)
        c = T[T.night == k]
        tm = d[d.night == k].mjd_mid.median()
        R, V, TDB = ob.observer_helio([tm])
        a0, d0 = f.model(f.p, R, TDB)
        sep = np.degrees(np.arccos(np.clip(np.sin(d0[0])*np.sin(np.radians(c.Dec1)) + np.cos(d0[0])*np.cos(np.radians(c.Dec1))*np.cos(np.radians(c.RA1)-a0[0]), -1, 1))) * 3600
        c = c[sep < 900]
        own_trk = c.m1.isin(mine) | c.m2.isin(mine)
        R1, _, T1 = ob.observer_helio(c.t1.values); R2, _, T2 = ob.observer_helio(c.t2.values)
        ok = np.zeros(len(c), bool); best = np.full(len(c), np.inf)
        for p in S:
            ra1, de1 = f.model(p, R1, T1); ra2, de2 = f.model(p, R2, T2)
            s1 = np.hypot(((np.radians(c.RA1.values) - ra1 + np.pi) % (2*np.pi) - np.pi) * np.cos(de1), np.radians(c.Dec1.values) - de1) / ob.ARCSEC
            s2 = np.hypot(((np.radians(c.RA2.values) - ra2 + np.pi) % (2*np.pi) - np.pi) * np.cos(de2), np.radians(c.Dec2.values) - de2) / ob.ARCSEC
            m = np.maximum(s1, s2); best = np.minimum(best, m); ok |= m <= 1.0
        out.append(dict(linkage_id=lid, night=k, ok=True, n_family=len(S), n_cand_15arcmin=len(c), own_found=int((ok & own_trk.values).sum()),
                        n_alt=int((ok & ~own_trk.values).sum()), alt_min_sep=float(best[~own_trk.values].min()) if (~own_trk).any() else np.nan,
                        own_min_sep=float(best[own_trk.values].min()) if own_trk.any() else np.nan,
                        family_spread=float(np.ptp(f.predict_many(S, [tm])[:, 0, 0]) * np.cos(d0[0]) / ob.ARCSEC)))
    return out

if __name__ == '__main__':
    ids = [l for l in sorted(psv.trkSub.unique()) if cls.final_class.get(l) != 'pure_known']
    rng = np.random.default_rng(20261102)
    pk = sorted(cls.index[cls.final_class == 'pure_known']); ids += list(rng.choice(pk, 100, replace=False))
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        res = pool.map(run, ids, chunksize=2)
    df = pd.DataFrame([r for o in res for r in o]); df['final_class'] = df.linkage_id.map(cls.final_class)
    df.to_csv('alt_tracklets.csv', index=False)
    print(df.groupby('final_class')[['n_alt', 'own_found']].agg(['sum', 'mean', 'size']))
