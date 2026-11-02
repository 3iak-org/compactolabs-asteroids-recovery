"""Out-of-sample prediction test.  For every (linkage, exposure) prediction from predictions.csv in the 23 F1
exposures (full NSC meas pull, data/m1/pipeline/tap/meas_*.csv, sha256 verified in ../labels/meas_sha256.txt),
look for a detection the linkage does not contain, inside the predicted envelope.

Acceptance: Mahalanobis d^2 <= 16 under C_env + (0.3")^2 I, and |mag - linkage median mag| <= 1.0.
Chance control: the same acceptance around 8 centres displaced by 20" (N, NE, ..., NW).
On-silicon: >= 1 detection inside the +-60" box (else chip gap / off field; excluded).
Writes hits_f1.csv (one row per prediction)."""
import glob, numpy as np, pandas as pd
from common import *
P = pd.read_csv('predictions.csv')
F1 = pd.read_csv(f'{PR7}/results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv')
P = P[P.exposure.isin(F1.exposure)].copy()
psv = read_psv()
linkmag = psv.groupby('trkSub').mag.median()
in_link = dict(zip(psv.remarks, psv.trkSub))
lab = pd.read_csv(f'{PR7}/results/truth/F1/labels.csv')[['measid', 'designation']]
lab = dict(zip(lab.measid, lab.designation))
inp = set(pd.read_csv(f'{PR7}/results/truth/F1/input_labels.csv', usecols=['measid']).measid)
cls = classes()
OFF = [(20 * np.cos(a), 20 * np.sin(a)) for a in np.radians(np.arange(0, 360, 45))]
rows = []
for exp, g in P.groupby('exposure'):
    M = pd.read_csv(f'{DATA}/pipeline/tap/meas_{exp}.csv', usecols=['measid', 'ra', 'dec', 'mag_auto', 'ndet', 'deltamjd'])
    for _, r in g.iterrows():
        cd = np.cos(np.radians(r.pred_dec))
        x = (M.ra.values - r.pred_ra) * cd * 3600; y = (M.dec.values - r.pred_dec) * 3600
        box = (abs(x) < 60) & (abs(y) < 60)
        xb, yb = x[box], y[box]; mb = M[box]
        C = np.array([[r.cxx + 0.09, r.cxy], [r.cxy, r.cyy + 0.09]]); Ci = np.linalg.inv(C)
        magok = np.abs(mb.mag_auto.values - linkmag[r.linkage_id]) <= 1.0
        def acc(dx, dy):
            u, v = xb - dx, yb - dy
            return (Ci[0, 0] * u * u + 2 * Ci[0, 1] * u * v + Ci[1, 1] * v * v <= 16) & magok
        a = acc(0, 0)
        chance = np.mean([acc(dx, dy).sum() for dx, dy in OFF])
        hit_ids = mb.measid.values[a]
        rows.append(dict(linkage_id=r.linkage_id, exposure=exp, night=r.night, in_arc_night=r.in_arc_night,
                         env_max=r.env_max, n_box=int(box.sum()), on_silicon=bool(box.sum() > 0),
                         n_hit=int(a.sum()), chance_hits=chance,
                         hit_measids=';'.join(hit_ids),
                         hit_in_other_linkage=';'.join(sorted({in_link[m] for m in hit_ids if m in in_link})),
                         hit_labels=';'.join(sorted({lab[m] for m in hit_ids if m in lab})),
                         hit_in_input=int(sum(m in inp for m in hit_ids)),
                         hit_sep=float(np.min(np.hypot(xb[a], yb[a]))) if a.any() else np.nan,
                         final_class=cls.final_class.get(r.linkage_id), top_object=cls.top_object.get(r.linkage_id)))
H = pd.DataFrame(rows)
H.to_csv('hits_f1.csv', index=False)
H = H[H.on_silicon]
print(H.groupby(['final_class', 'in_arc_night']).agg(pred=('n_hit', 'size'), with_hit=('n_hit', lambda s: (s > 0).sum()), chance=('chance_hits', 'sum')).to_string())
