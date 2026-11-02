"""Apply the lead's ruling (master-plan/milestone-1.md @ d41923a) to the frozen observations.psv:
rmsRA' = sqrt(rmsRA^2 + 0.1^2), rmsDec' likewise (arcsec), written with 4 decimals; every other
byte unchanged.  Usage: make_floor.py <in.psv> <out.psv>.  Prints sha256 of in and out."""
import hashlib, math, sys

src, dst = sys.argv[1], sys.argv[2]
out, cols = [], None
for line in open(src, newline=""):
    body = line.rstrip("\r\n")
    end = line[len(body):]
    if not body.strip() or body.lstrip()[:1] in ("#", "!"):
        cols = None
        out.append(line)
        continue
    parts = body.split("|")
    if cols is None:
        cols = [p.strip() for p in parts]
        out.append(line)
        continue
    for name in ("rmsRA", "rmsDec"):
        j = cols.index(name)
        parts[j] = "%.4f" % math.sqrt(float(parts[j]) ** 2 + 0.1 ** 2)
    out.append("|".join(parts) + end)
open(dst, "w", newline="").write("".join(out))
for p in (src, dst):
    print(hashlib.sha256(open(p, "rb").read()).hexdigest(), p)
