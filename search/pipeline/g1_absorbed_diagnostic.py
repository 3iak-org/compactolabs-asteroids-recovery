#!/usr/bin/env python
"""G1 follow-up (truth-free): in two consecutive exposures of one pointing, find ALL detection pairs
(any ndet) that move 1.5-6 arcsec in dt with westward PA 240-330 deg (the main-belt locus seen in F1),
using every meas row, and report the ndet / deltamjd of the NSC objects those detections belong to.
Control: same search with exposure-2 positions rotated 180 deg about the field centre.
    g1_absorbed_diagnostic.py A B     (tags of data/m1/pipeline/tap/g1_measall_<tag>.csv)"""
import sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
D = "~/dev/projects/asteroids/data/m1/pipeline/tap/"
a = pd.read_csv(D + f"g1_measall_{sys.argv[1]}.csv"); b = pd.read_csv(D + f"g1_measall_{sys.argv[2]}.csv")
ra0, de0 = a.ra.median(), a.dec.median()
def tp(ra, de):
    ra, de, r0, d0 = map(np.radians, (ra, de, ra0, de0))
    c = np.sin(d0) * np.sin(de) + np.cos(d0) * np.cos(de) * np.cos(ra - r0)
    return np.degrees(np.c_[np.cos(de) * np.sin(ra - r0) / c, (np.cos(d0) * np.sin(de) - np.sin(d0) * np.cos(de) * np.cos(ra - r0)) / c]) * 3600
print("null ndet (objectid not in object table):", a.ndet.isna().sum(), b.ndet.isna().sum(), "of", len(a), len(b))
pa, pb = tp(a.ra, a.dec), tp(b.ra, b.dec)
for label, q in (("real", pb), ("control", -pb)):
    t = cKDTree(q); I, J = [], []
    for i, js in enumerate(t.query_ball_point(pa, 6.0)):
        for j in js:
            v = q[j] - pa[i]; s = np.hypot(*v); pa_ = np.degrees(np.arctan2(v[0], v[1])) % 360
            if 1.5 <= s <= 6 and 240 <= pa_ <= 330:
                I.append(i); J.append(j)
    I, J = np.array(I), np.array(J)
    print(f"{label}: {len(I)} westward 1.5-6\" pairs")
    if label == "real" and len(I):
        na, nb = a.ndet.values[I], b.ndet.values[J]
        print("  ndet of exp-A member:", pd.Series(na).value_counts().sort_index().head(15).to_dict())
        print("  ndet of exp-B member:", pd.Series(nb).value_counts().sort_index().head(15).to_dict())
        print("  deltamjd(A member) quantiles:", np.nanpercentile(a.deltamjd.values[I], [10, 50, 90]).round(3).tolist())
        print("  same objectid in both members:", int((a.objectid.values[I] == b.objectid.values[J]).sum()))

# excess (real - control) by ndet of the exp-A member, coarse bins
def pairs(q, lo=240, hi=330):
    t = cKDTree(q); I = []; J = []
    for i, js in enumerate(t.query_ball_point(pa, 6.0)):
        for j in js:
            v = q[j] - pa[i]; s = np.hypot(*v); p = np.degrees(np.arctan2(v[0], v[1])) % 360
            if 1.5 <= s <= 6 and lo <= p <= hi:
                I.append(i); J.append(j)
    return np.array(I), np.array(J)
bins = [1, 2, 3, 4, 7, 12, 22, 42, 82, 10000]  # ndet bins [lo, hi)
# control = the mirror direction (PA 60-150, eastward) on the real positions: static-source
# autocorrelation (close pairs, shredded galaxies) is symmetric under PA -> PA+180, prograde/retrograde
# asteroid motion near opposition is not.
(Ir, Jr), (Ic, Jc) = pairs(pb), pairs(pb, 60, 150)
hr = np.histogram(a.ndet.values[Ir], bins=bins)[0]; hc = np.histogram(a.ndet.values[Ic], bins=bins)[0]
print("ndet bins (A member):", [f"{bins[k]}-{bins[k+1]-1}" for k in range(len(bins) - 1)])
print("real   :", hr.tolist()); print("control:", hc.tolist()); print("excess :", (hr - hc).tolist())
print("A-exposure ndet distribution (all rows):", np.histogram(a.ndet.values, bins=bins)[0].tolist())
