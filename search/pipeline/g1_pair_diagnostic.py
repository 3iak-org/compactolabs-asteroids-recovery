#!/usr/bin/env python
"""G1 truth-free diagnostic: do single-detection (ndet=1) NSC objects in two exposures of the same
pointing 4.7 min apart pair up with coherent motion, as moving objects would?
Usage: g1_pair_diagnostic.py [A B]  (exposure date_time tags; default 140423_015848 140423_020326)
Inputs: data/m1/pipeline/tap/g1_ndet1_<A>.csv, g1_ndet1_<B>.csv
Prints: pair counts vs separation, rate/direction distribution, and a random-pair control
(exp-2 positions rotated by 180 deg about the field centre, which destroys real pairs and keeps density)."""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
D = "~/dev/projects/asteroids/data/m1/pipeline/tap/"
import sys
A, B = (sys.argv[1:3] if len(sys.argv) > 2 else ("140423_015848", "140423_020326"))
a = pd.read_csv(D + f"g1_ndet1_{A}.csv"); b = pd.read_csv(D + f"g1_ndet1_{B}.csv")
ra0, de0 = a.ra.median(), a.dec.median()
print(A, B, len(a), len(b), "ndet=1 detections")
def tp(ra, de):  # gnomonic projection, arcsec
    ra, de, r0, d0 = map(np.radians, (ra, de, ra0, de0))
    c = np.sin(d0) * np.sin(de) + np.cos(d0) * np.cos(de) * np.cos(ra - r0)
    x = np.cos(de) * np.sin(ra - r0) / c; y = (np.cos(d0) * np.sin(de) - np.sin(d0) * np.cos(de) * np.cos(ra - r0)) / c
    return np.degrees(np.c_[x, y]) * 3600
dt = (b.mjd.iloc[0] - a.mjd.iloc[0]) * 1440
pa, pb = tp(a.ra, a.dec), tp(b.ra, b.dec)
for label, q in [("real", pb), ("control(rotated)", -pb)]:
    t = cKDTree(q); res = []
    for R in (1, 2, 5, 10, 20, 40):
        res.append((R, sum(len(x) for x in t.query_ball_point(pa, R))))
    print(label, "pairs within R arcsec:", res)
t = cKDTree(pb); pr = t.query_pairs if False else None
idx = t.query_ball_point(pa, 20)
v = np.array([pb[j] - pa[i] for i, js in enumerate(idx) for j in js])
s = np.hypot(*v.T); ang = np.degrees(np.arctan2(v[:, 0], v[:, 1])) % 360  # PA east of north
print(f"dt = {dt:.2f} min; {len(v)} pairs within 20\"")
print("separation hist (arcsec):", np.histogram(s, bins=[0, 0.5, 1, 2, 3, 4, 5, 7, 10, 15, 20])[0].tolist())
sel = (s > 1) & (s < 10)
print("PA hist of 1-10\" pairs (deg, 30-deg bins from 0):", np.histogram(ang[sel], bins=range(0, 361, 30))[0].tolist())
print("rate of 1-10\" pairs, deg/day: median", np.median(s[sel]) / 3600 / (dt / 1440))
