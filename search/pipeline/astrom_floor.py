#!/usr/bin/env python
"""Truth-free astrometric-error calibration from static sources seen in two exposures of one pointing.
For objects (same objectid, ndet >= 10, i.e. static) detected once in each exposure, compare the
on-sky position difference d = (dRA cos dec, dDec) [arcsec] with the reported raerr/decerr.
If raerr is in arcsec on-sky and complete, d/sqrt(raerrA^2 + raerrB^2) has unit RMS. A per-coordinate
systematic floor f per exposure solves  var(d) = raerrA^2 + raerrB^2 + 2 f^2  (fitted in magnitude bins).
    astrom_floor.py <measall_A.csv> <measall_B.csv>
"""
import sys, numpy as np, pandas as pd
a = pd.read_csv(sys.argv[1], dtype={"objectid": str}); b = pd.read_csv(sys.argv[2], dtype={"objectid": str})
a = a[a.ndet >= 10].drop_duplicates("objectid", keep=False); b = b[b.ndet >= 10].drop_duplicates("objectid", keep=False)
m = a.merge(b, on="objectid", suffixes=("A", "B"))
dra = (m.raB - m.raA) * np.cos(np.radians(m.decA)) * 3600; dde = (m.decB - m.decA) * 3600
# remove the mean offset (exposure-to-exposure WCS zero point is common to all sources)
dra -= np.median(dra); dde -= np.median(dde)
ea = np.hypot(m.raerrA, m.raerrB); ed = np.hypot(m.decerrA, m.decerrB)
print(f"{len(m)} static objects matched; median raerr {np.median(m.raerrA):.4f} decerr {np.median(m.decerrA):.4f}")
print(" mag bin        n   rms(dRA)  med(sqrt2 raerr)   rms(dDec)  med(sqrt2 decerr)  floor_ra  floor_dec  chi_ra chi_dec")
bins = [14, 17, 18, 19, 20, 21, 22, 23.5]
for lo, hi in zip(bins[:-1], bins[1:]):
    s = (m.mag_autoA >= lo) & (m.mag_autoA < hi)
    if s.sum() < 50:
        continue
    def rob(x):  # robust rms via 1.4826*MAD
        return 1.4826 * np.median(np.abs(x - np.median(x)))
    r, d = rob(dra[s]), rob(dde[s]); er, ed_ = np.median(ea[s]), np.median(ed[s])
    fr = np.sqrt(max(r ** 2 - np.median(ea[s] ** 2), 0) / 2); fd = np.sqrt(max(d ** 2 - np.median(ed[s] ** 2), 0) / 2)
    print(f"{lo:5.1f}-{hi:4.1f} {s.sum():7d}   {r:7.4f}   {er:7.4f}          {d:7.4f}   {ed_:7.4f}          {fr:7.4f}   {fd:7.4f}   {rob(dra[s]/ea[s]):5.2f} {rob(dde[s]/ed[s]):5.2f}")

# --- optional cross-night check: a third file (any night, e.g. a g1s_ file without objectid/raerr) is
# position-matched (0.5") to A's static sources; its scatter vs A includes systematics that do not
# cancel between consecutive exposures (dither, seeing, airmass, WCS solution).
if len(sys.argv) > 3:
    from scipy.spatial import cKDTree
    c = pd.read_csv(sys.argv[3]); c = c[c.ndet >= 10]
    d0 = np.radians(a.dec.median())
    t = cKDTree(np.c_[c.ra * np.cos(d0), c.dec]); dist, j = t.query(np.c_[a.ra * np.cos(d0), a.dec], distance_upper_bound=0.5 / 3600)
    ok = np.isfinite(dist); A = a[ok]; C = c.iloc[j[ok]]
    dra = (C.ra.values - A.ra.values) * np.cos(np.radians(A.dec.values)) * 3600; dde = (C.dec.values - A.dec.values) * 3600
    dra -= np.median(dra); dde -= np.median(dde)
    print(f"cross-night vs {sys.argv[3].rsplit('/',1)[-1]}: {ok.sum()} matches")
    for lo, hi in zip(bins[:-1], bins[1:]):
        s = (A.mag_auto.values >= lo) & (A.mag_auto.values < hi)
        if s.sum() < 50: continue
        rob = lambda x: 1.4826 * np.median(np.abs(x - np.median(x)))
        print(f"{lo:5.1f}-{hi:4.1f} {s.sum():7d}  rms(dRA) {rob(dra[s]):.4f}  rms(dDec) {rob(dde[s]):.4f}   med(sqrt2 raerr_A) {np.sqrt(2)*np.median(A.raerr.values[s]):.4f}")
