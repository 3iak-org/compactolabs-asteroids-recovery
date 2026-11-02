"""As hit_test.py, but stores the 8 displaced-centre counts so chance can be evaluated at night level (>=1 and >=2
exposures hit in a night).  Output hits_f1_v2.csv and a night-level table hits_f1_v2_nights.csv."""
import numpy as np, pandas as pd
from common import *
import hitlib
P = pd.read_csv('predictions.csv')
F1 = pd.read_csv(f'{PR7}/results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv')
P = P[P.exposure.isin(F1.exposure)]
psv = read_psv(); linkmag = psv.groupby('trkSub').mag.median(); own = psv.groupby('trkSub').remarks.apply(set)
cls = classes()
rows = []
for _, r in P.iterrows():
    C = np.array([[r.cxx, r.cxy], [r.cxy, r.cyy]])
    nb, ids, off = hitlib.hits(r.exposure, r.pred_ra, r.pred_dec, C, linkmag[r.linkage_id], exclude=own[r.linkage_id])
    rows.append(dict(linkage_id=r.linkage_id, exposure=r.exposure, night=r.night, in_arc_night=r.in_arc_night, n_box=nb,
                     n_hit=len(ids), hit_measids=';'.join(ids), **{f'o{k}': v for k, v in enumerate(off)}))
H = pd.DataFrame(rows); H = H[H.n_box > 0]
H['final_class'] = H.linkage_id.map(cls.final_class); H['mag'] = H.linkage_id.map(linkmag)
H.to_csv('hits_f1_v2.csv', index=False)
oc = [f'o{k}' for k in range(8)]
G = H[~H.in_arc_night].groupby(['linkage_id', 'night']).agg(final_class=('final_class', 'first'), mag=('mag', 'first'), nexp=('n_hit', 'size'),
        nhitexp=('n_hit', lambda s: (s > 0).sum()), **{c: (c, lambda s: (s > 0).sum()) for c in oc}).reset_index()
G['any'] = G.nhitexp >= 1; G['two'] = G.nhitexp >= 2
G['chance_any'] = (G[oc] >= 1).mean(1); G['chance_two'] = (G[oc] >= 2).mean(1)
G.to_csv('hits_f1_v2_nights.csv', index=False)
G['mbin'] = pd.cut(G.mag, [0, 21.5, 22, 22.5, 23, 30])
G['cls'] = G.final_class.where(G.final_class.isin(['pure_known', 'residue']), 'other')
print(G.groupby(['mbin', 'cls'], observed=True).agg(nights=('any', 'size'), any=('any', 'sum'), chance_any=('chance_any', 'sum'),
      two=('two', 'sum'), chance_two=('chance_two', 'sum')).round(2).to_string())
