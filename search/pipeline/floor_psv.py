#!/usr/bin/env python
"""Add a systematic astrometric floor in quadrature to rmsRA/rmsDec of an ADES PSV.

    floor_psv.py --in observations.psv --out observations_floor0.1.psv [--floor 0.1]

rms' = sqrt(rms^2 + floor^2) arcsec, written to 4 decimals. Header and every other byte of each row are kept.
"""
import argparse, math
ap = argparse.ArgumentParser()
ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--floor", type=float, default=0.1)
a = ap.parse_args()
text = open(a.inp, newline="").read()
lines = text.split("\n")
out, cols, n = [], None, 0
for l in lines:
    if l.startswith("trkSub|"):
        cols = l.split("|"); iR, iD = cols.index("rmsRA"), cols.index("rmsDec"); out.append(l); continue
    if cols is None or not l or l.startswith(("#", "!")):
        out.append(l); continue
    f = l.split("|")
    assert len(f) == len(cols), l
    for i in (iR, iD):
        f[i] = "%.4f" % math.sqrt(float(f[i]) ** 2 + a.floor ** 2)
    out.append("|".join(f)); n += 1
open(a.out, "w", newline="").write("\n".join(out))
print(f"floored {n} rows, floor={a.floor}")
