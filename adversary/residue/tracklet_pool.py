"""Composition of the tracklet pool a chance third night would be drawn from: comp's 27,070 make_tracklets
tracklets (data/m1/pipeline/run/tracklets.csv, sha256 in RUN.md), endpoint matched to dets.csv by position
(<0.01"), labelled with the team's input_labels.csv.  Reported by rate/direction window and magnitude."""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from common import *
T = pd.read_csv(f'{DATA}/pipeline/run/tracklets.csv'); T.columns = [c.lstrip('#') for c in T.columns]
D = pd.read_csv(f'{DATA}/pipeline/run/dets.csv')
img = pd.read_csv(f'{DATA}/pipeline/run/outimgs.txt', sep=r'\s+', header=None)
L = pd.read_csv(f'{PR7}/results/truth/F1/input_labels.csv')[['measid', 'designation']]
D = D.merge(L, on='measid', how='left')
xyz = lambda ra, dec: np.c_[np.cos(np.radians(dec))*np.cos(np.radians(ra)), np.cos(np.radians(dec))*np.sin(np.radians(ra)), np.sin(np.radians(dec))]
tree = cKDTree(xyz(D.ra, D.dec))
d1, i1 = tree.query(xyz(T.RA1, T.Dec1)); d2, i2 = tree.query(xyz(T.RA2, T.Dec2))
print('endpoint match max sep arcsec', np.degrees(max(d1.max(), d2.max()))*3600)
T['lab1'] = D.designation.values[i1]; T['lab2'] = D.designation.values[i2]
T['mag'] = (D.mag_auto.values[i1] + D.mag_auto.values[i2]) / 2
dt = (D.mjd_mid.values[i2] - D.mjd_mid.values[i1]) * 24
dx = (T.RA2 - T.RA1) * np.cos(np.radians(T.Dec1)) * 3600; dy = (T.Dec2 - T.Dec1) * 3600
T['rate'] = np.hypot(dx, dy) / dt; T['pa'] = np.degrees(np.arctan2(dx, dy)) % 360
T['night'] = np.floor(D.mjd_mid.values[i1] - 0.5).astype(int)
T['known'] = T.lab1.notna() & (T.lab1 == T.lab2)
psv = read_psv(); cl = classes()
# rate/PA window of the residue linkages
r = psv[psv.trkSub.isin(cl.index[cl.final_class == 'residue'])]
win = (T.rate.between(15, 50)) & (T.pa.between(255, 310))
print('tracklets', len(T), ' in residue-like rate/PA window', win.sum())
for lo, hi in [(0, 21.5), (21.5, 22.5), (22.5, 23.5), (23.5, 30)]:
    s = T[win & T.mag.between(lo, hi)]
    print(f'mag {lo}-{hi}: n={len(s)} known={s.known.sum()} f_K={s.known.mean():.2f}')
s = T[win]; print('all mags f_K', round(s.known.mean(), 3), ' outside window f_K', round(T[~win].known.mean(), 3))
T.to_csv(f'{os.environ["TMPDIR"]}/tracklets_labelled.csv', index=False)
s.groupby('night').known.agg(['size', 'mean']).to_csv('tracklet_pool_by_night.csv')
print(s.groupby('night').known.agg(['size', 'mean']))
