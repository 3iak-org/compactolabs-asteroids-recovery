"""Independent re-match of every linkage detection to MPC W84 observations in the ITF / UnnObs / NumObs flat
files (the team's downloads; itf.gz sha256 7f942b7b...d74, Last-Modified 2026-11-01 02:26 UTC), own obs80 parser.
Match: |dt| <= 3 s (dt = obs80 time - NSC mid-exposure) and sep <= 1.5".  Chance rate from the density of W84
lines in the F1 footprint at each exposure.  Output itf_match_detections.csv, itf_match_linkages.csv."""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from common import *
from mpc_w84_by_exposure import parse
psv = read_psv(); cl = classes()
xyz = lambda ra, dec: np.c_[np.cos(np.radians(dec))*np.cos(np.radians(ra)), np.cos(np.radians(dec))*np.sin(np.radians(ra)), np.sin(np.radians(dec))]
out = psv[['trkSub', 'remarks', 'mjd_mid', 'ra', 'dec', 'night']].copy()
for name in ['itf', 'UnnObs', 'NumObs']:
    M = parse(f'{DATA}/truth/mpc/{name}_W84_2014-04-21_28.obs80')
    tree = cKDTree(xyz(M.ra, M.dec))
    idx = tree.query_ball_point(xyz(out.ra, out.dec), r=np.radians(1.5 / 3600))
    best = []
    for k, cand in enumerate(idx):
        c = [j for j in cand if abs(M.mjd.values[j] - out.mjd_mid.values[k]) * 86400 <= 3]
        best.append(M.id.values[c[0]] if c else '')
    out[name] = best
out['final_class'] = out.trkSub.map(cl.final_class)
out.to_csv('itf_match_detections.csv', index=False)
g = out.groupby('trkSub').agg(n=('remarks', 'size'), cls=('final_class', 'first'), n_itf=('itf', lambda s: (s != '').sum()),
        n_unn=('UnnObs', lambda s: (s != '').sum()), n_num=('NumObs', lambda s: (s != '').sum()),
        itf_ids=('itf', lambda s: ';'.join(sorted(set(s) - {''}))),
        itf_nights=('night', lambda s: 0))
g['itf_nights'] = out[out.itf != ''].groupby('trkSub').night.nunique().reindex(g.index).fillna(0).astype(int)
g['nights'] = out.groupby('trkSub').night.nunique()
g['itf_frac'] = g.n_itf / g.n
g.to_csv('itf_match_linkages.csv')
for c in ['residue', 'artifact', 'pure_known', 'mislink_known_plus_other', 'known_with_outlier_detection']:
    s = g[g.cls == c]
    print(c, len(s), '| >=90% ITF:', (s.itf_frac >= 0.9).sum(), '| any ITF:', (s.n_itf > 0).sum(), '| no MPC match at all:',
          ((s.n_itf + s.n_unn + s.n_num) == 0).sum(), '| any UnnObs:', (s.n_unn > 0).sum())
s = g[g.cls == 'residue']
print(pd.crosstab(s.nights, s.itf_nights))
# chance: density of ITF lines in footprint per exposure x area of 1.5" circle
dens = pd.read_csv('mpc_w84_per_f1_exposure.csv')
A = np.pi * 1.1**2 * 3600**2
p = (dens.itf * np.pi * 1.5**2 / A)
print('per-detection chance ITF match prob: median', p.median(), 'max', p.max())
nres = (out.final_class == 'residue').sum()
print('residue detections', nres, 'expected chance ITF matches', nres * p.max())
