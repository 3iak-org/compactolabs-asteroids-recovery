"""Out-of-sample test in the non-F1 DECam exposures (neighbouring pointings), from the TAP boxes fetched by
tap_boxes.py ($TMPDIR/tap/<exposure>.csv; provenance tap_log.csv).  Same acceptance and chance estimate as
hit_test2.py; on-silicon = >= 1 detection in the +-60" box.  Output hits_nb.csv, hits_nb_nights.csv, and the
combined per-linkage table confirm_all.csv (F1 + neighbours)."""
import os, numpy as np, pandas as pd
from common import *
P = pd.read_csv('predictions.csv')
F1 = set(pd.read_csv(f'{PR7}/results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv').exposure)
P = P[~P.exposure.isin(F1)]
psv = read_psv(); linkmag = psv.groupby('trkSub').mag.median(); own = psv.groupby('trkSub').remarks.apply(set)
cls = classes(); CACHE = os.path.join(os.environ['TMPDIR'], 'tap')
OFF = [(20 * np.cos(a), 20 * np.sin(a)) for a in np.radians(np.arange(0, 360, 45))]
lab = pd.read_csv(f'{PR7}/results/truth/F1/labels.csv', usecols=['measid'])  # F1-only labels; not used for neighbours
rows = []
for exp, g in P.groupby('exposure'):
    fn = f'{CACHE}/{exp}.csv'
    if not os.path.exists(fn):
        continue
    M = pd.read_csv(fn)
    for _, r in g.iterrows():
        cd = np.cos(np.radians(r.pred_dec))
        x = (M.ra.values - r.pred_ra) * cd * 3600; y = (M.dec.values - r.pred_dec) * 3600
        box = (abs(x) < 60) & (abs(y) < 60) & ~M.measid.isin(own[r.linkage_id]).values
        xb, yb, mb = x[box], y[box], M[box]
        Ci = np.linalg.inv(np.array([[r.cxx + 0.09, r.cxy], [r.cxy, r.cyy + 0.09]]))
        magok = np.abs(mb.mag_auto.values - linkmag[r.linkage_id]) <= 1.0
        acc = lambda dx, dy: (Ci[0, 0]*(xb-dx)**2 + 2*Ci[0, 1]*(xb-dx)*(yb-dy) + Ci[1, 1]*(yb-dy)**2 <= 16) & magok
        a = acc(0, 0)
        rows.append(dict(linkage_id=r.linkage_id, exposure=exp, night=r.night, in_arc_night=r.in_arc_night, n_box=int(box.sum()),
                         n_hit=int(a.sum()), hit_measids=';'.join(mb.measid.values[a]),
                         hit_ndet=';'.join(map(str, mb.ndet.values[a])), **{f'o{k}': int(acc(dx, dy).sum()) for k, (dx, dy) in enumerate(OFF)}))
H = pd.DataFrame(rows); H = H[H.n_box > 0]
H['final_class'] = H.linkage_id.map(cls.final_class); H['mag'] = H.linkage_id.map(linkmag)
H.to_csv('hits_nb.csv', index=False)
oc = [f'o{k}' for k in range(8)]
# night level: all nights (in-arc nights included here: these are OTHER pointings, so the detections are new data)
G = H.groupby(['linkage_id', 'night']).agg(final_class=('final_class', 'first'), mag=('mag', 'first'), in_arc=('in_arc_night', 'first'),
        nexp=('n_hit', 'size'), nhitexp=('n_hit', lambda s: (s > 0).sum()), **{c: (c, lambda s: (s > 0).sum()) for c in oc}).reset_index()
G['h1'] = G.nhitexp >= 1; G['h2'] = G.nhitexp >= 2
G['chance_h1'] = (G[oc] >= 1).mean(axis=1); G['chance_h2'] = (G[oc] >= 2).mean(axis=1)
G.to_csv('hits_nb_nights.csv', index=False)
G['cls'] = G.final_class.where(G.final_class.isin(['pure_known', 'residue']), 'other')
G['mbin'] = pd.cut(G.mag, [0, 21.5, 22, 22.5, 23, 30])
print(G.groupby(['mbin', 'cls'], observed=True).agg(nights=('h1', 'size'), h1=('h1', 'sum'), ch1=('chance_h1', 'sum'), h2=('h2', 'sum'), ch2=('chance_h2', 'sum')).round(2).to_string())
# combined per-linkage confirmation
F = pd.read_csv('hits_f1_v2_nights.csv').rename(columns={'any': 'h1', 'two': 'h2', 'chance_two': 'chance_h2', 'chance_any': 'chance_h1'})
F['src'] = 'F1'; G['src'] = 'nb'
A = pd.concat([F[['linkage_id', 'night', 'final_class', 'mag', 'h1', 'h2', 'chance_h1', 'chance_h2', 'src']],
               G[['linkage_id', 'night', 'final_class', 'mag', 'h1', 'h2', 'chance_h1', 'chance_h2', 'src']]])
C = A.groupby('linkage_id').agg(final_class=('final_class', 'first'), mag=('mag', 'first'), tests=('h1', 'size'), h2_nights=('h2', 'sum'),
        h1_nights=('h1', 'sum'), p_chance_any_h2=('chance_h2', lambda s: 1 - np.prod(1 - s)), srcs=('src', lambda s: ','.join(sorted(set(s)))))
C['confirmed'] = (C.h2_nights >= 1) & (C.p_chance_any_h2 < 0.2)
C.to_csv('confirm_all.csv')
for c in ['residue', 'pure_known', 'artifact']:
    s = C[C.final_class == c]
    print(c, 'tested', len(s), 'confirmed (>=1 night with 2+ exposures hit, P_chance<0.2):', int(s.confirmed.sum()),
          ' expected false confirmations', round(s[s.confirmed].p_chance_any_h2.sum(), 2), ' any-night-h2', int((s.h2_nights > 0).sum()))
