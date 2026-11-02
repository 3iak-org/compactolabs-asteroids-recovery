"""Power of the out-of-sample test against clean chimeras.

Base: a pure-known 3-night linkage whose own (true) orbit has >=1 off-arc F1 night with a hit (hits_f1_v2_nights.csv).
For each of its 3 nights k: fit the other two nights, take the rho profile, and pick the acceptable orbit
(dchi2 <= 9 at sigma 0.1") whose rho is farthest from the 2-night best fit (and one at half that distance).
Replace night k's detections by positions generated from that orbit at the same times (+0.03" noise): a
'chance tracklet' that is orbit-compatible with the two real nights.  Refit the 3-night chimera; record its rms
and the offset of the fake tracklet from the real one; predict the base's off-arc F1 exposures and run the same
hit test against the real NSC pull.  Output chimera_inject.csv."""
import sys, numpy as np, pandas as pd
from multiprocessing import Pool
from common import *
import orbit2b as ob, hitlib

psv = read_psv(); linkmag = psv.groupby('trkSub').mag.median(); own = psv.groupby('trkSub').remarks.apply(set)
G = pd.read_csv('hits_f1_v2_nights.csv'); H = pd.read_csv('hits_f1_v2.csv')
P = pd.read_csv('predictions.csv')
base = G[(G.final_class == 'pure_known')].groupby('linkage_id')['any'].sum()
base = sorted(base[base > 0].index)
base = [b for b in base if psv[psv.trkSub == b].night.nunique() == 3]
R0 = np.random.default_rng(20261102)

def run(lid):
    d = psv[psv.trkSub == lid]; nights = sorted(d.night.unique())
    tgt = P[(P.linkage_id == lid) & (~P.in_arc_night) & P.exposure.isin(H[(H.linkage_id == lid) & (~H.in_arc_night)].exposure)]
    if len(tgt) == 0:
        return []
    R, V, TDB = ob.observer_helio(tgt.mjd_mid.values)
    out = []
    rng = np.random.default_rng(abs(hash(lid)) % 2**32)
    for k in nights:
        keep = d[d.night != k]; rep = d[d.night == k]
        f2 = ob.Fit(ob.Obs(keep.mjd_mid.values, keep.ra.values, keep.dec.values, 0.1)).fit()
        if f2 is None:
            continue
        prof = [(rho, c2, p) for rho, c2, p, b in f2.profile(f2.p[4] * np.geomspace(0.33, 3.0, 25)) if p is not None and b and c2 - f2.chi2 <= 9]
        if not prof:
            continue
        far = max(prof, key=lambda t: abs(np.log(t[0] / f2.p[4])))
        mid = min(prof, key=lambda t: abs(abs(np.log(t[0] / f2.p[4])) - 0.5 * abs(np.log(far[0] / f2.p[4]))))
        Rk, Vk, Tk = ob.observer_helio(rep.mjd_mid.values)
        for tag, (rho, c2, p) in [('far', far), ('mid', mid)]:
            ra, dec = f2.model(p, Rk, Tk)
            ra = np.degrees(ra) + rng.normal(0, 0.03, len(ra)) / 3600 / np.cos(dec)
            dec = np.degrees(dec) + rng.normal(0, 0.03, len(dec)) / 3600
            offset = np.median(np.hypot((ra - rep.ra.values) * np.cos(np.radians(dec)), dec - rep.dec.values)) * 3600
            mj = np.r_[keep.mjd_mid.values, rep.mjd_mid.values]
            f3 = ob.Fit(ob.Obs(mj, np.r_[keep.ra.values, ra], np.r_[keep.dec.values, dec], 0.1)).fit()
            if f3 is None:
                continue
            S = f3.samples(n=150, seed=1)
            pr = np.empty((len(S), len(tgt), 2))
            for i, s in enumerate(S):
                a, b = f3.model(s, R, TDB); pr[i, :, 0] = a; pr[i, :, 1] = b
            for j, (_, t) in enumerate(tgt.iterrows()):
                a0, d0 = f3.model(f3.p, R[j:j+1], TDB[j:j+1])
                x = ((pr[:, j, 0] - a0[0] + np.pi) % (2*np.pi) - np.pi) * np.cos(d0[0]) / ob.ARCSEC
                y = (pr[:, j, 1] - d0[0]) / ob.ARCSEC
                C = np.cov(np.vstack([x, y]))
                nb, ids, off = hitlib.hits(t.exposure, np.degrees(a0[0]), np.degrees(d0[0]), C, linkmag[lid], exclude=own[lid])
                true_ids = H[(H.linkage_id == lid) & (H.exposure == t.exposure)].hit_measids.fillna('').values[0].split(';')
                out.append(dict(linkage_id=lid, replaced_night=k, which=tag, rho_true2=f2.p[4], rho_chim=rho, fake_offset=offset,
                                chim_rms=f3.rms, chim_maxres=f3.res_arcsec.max(), exposure=t.exposure, night=t.night,
                                env=float(np.sqrt(np.linalg.eigvalsh(C).max())), n_hit=len(ids),
                                hit_true=int(any(i in true_ids and i for i in ids)), true_hit=int(any(true_ids) and true_ids != [''])))
    return out

if __name__ == '__main__':
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        res = pool.map(run, base, chunksize=2)
    df = pd.DataFrame([r for o in res for r in o]); df.to_csv('chimera_inject.csv', index=False)
    print(len(base), len(df))
