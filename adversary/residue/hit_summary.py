import numpy as np, pandas as pd, sys
from common import *
fn = sys.argv[1] if len(sys.argv) > 1 else 'hits_f1.csv'
H = pd.read_csv(fn); H = H[H.on_silicon]
psv = read_psv(); mag = psv.groupby('trkSub').mag.median()
H['mag'] = H.linkage_id.map(mag)
H['hit'] = H.n_hit > 0
H['cls'] = H.final_class.where(H.final_class.isin(['pure_known', 'residue']), 'other')
k = H[(H.cls == 'pure_known') & H.hit]
print('positive control: pure_known hits whose label == the linkage object:',
      (k.hit_labels.fillna('') == k.top_object).sum(), 'of', len(k), '; other label:', ((k.hit_labels.notna()) & (k.hit_labels != k.top_object)).sum(),
      '; unlabelled:', k.hit_labels.isna().sum())
print('hits that are in another linkage:', H[H.hit_in_other_linkage.notna()][['linkage_id', 'cls', 'exposure', 'hit_in_other_linkage']].to_string())
bins = [0, 21.5, 22.0, 22.5, 23.0, 30]
H['mbin'] = pd.cut(H.mag, bins)
T = H.groupby(['in_arc_night', 'mbin', 'cls'], observed=True).agg(n=('hit', 'size'), hits=('hit', 'sum'), chance=('chance_hits', 'sum')).reset_index()
T['rate_minus_chance'] = (T.hits - T.chance) / T.n
print(T[T.cls != 'other'].to_string())
# per-linkage, off-arc nights: any night with a hit
G = H[~H.in_arc_night].groupby(['linkage_id', 'night', 'cls', 'mbin'], observed=True).agg(hit=('hit', 'any'), nexp=('hit', 'size'), nhit=('hit', 'sum'), chance=('chance_hits', 'sum')).reset_index()
G['night_hit2'] = G.nhit >= 2
print(G.groupby(['mbin', 'cls'], observed=True).agg(nights=('hit', 'size'), any_hit=('hit', 'sum'), hit2=('night_hit2', 'sum'), chance=('chance', 'sum')).to_string())
G.to_csv(fn.replace('.csv', '_nights.csv'), index=False)
