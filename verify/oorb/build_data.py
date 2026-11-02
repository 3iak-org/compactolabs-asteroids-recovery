"""Build OpenOrb's data directory with current tables (run with the project venv python).

The conda-forge openorb-data 1.0.1.20181028 tables are stale: OBSCODE.dat lacks stations
created after 2018 (e.g. R17), and ET-UT.dat interpolates DeltaT linearly from 2018 (68.97 s)
to 2050 (114 s), i.e. ~+8 s too large by 2026.  We:
  * fetch the MPC ObsCodes.html (read-only, cached) and reformat it exactly as OpenOrb's own
    data/updateOBSCODE script does (drop line 2, drop lines containing '<');
  * replace the ET-UT.dat rows from 2018 on with yearly DeltaT = 32.184 + (TAI-UTC) - (UT1-UTC)
    on 1 Jan, from the IERS finals2000A table bundled in astropy_iers_data (local, no fetch);
  * copy TAI-UTC.dat (no leap second since 2017-01-01) and link de430.dat unchanged.
Output: ~/dev/projects/asteroids/data/m1/verify/oorb_data/ ; prints sha256 of each file.
"""
import hashlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from fetch import cached_raw
import numpy as np
from astropy.utils.iers import IERS_A
import astropy_iers_data

SRC = "~/dev/projects/asteroids/.envs/verify/env/share/openorb"
OUT = "~/dev/projects/asteroids/data/m1/verify/oorb_data"
os.makedirs(OUT, exist_ok=True)

html = cached_raw("mpc_obscodes", "https://minorplanetcenter.net/iau/lists/ObsCodes.html", ".html")
lines = html.decode("utf-8", "replace").splitlines()
del lines[1]
open(os.path.join(OUT, "OBSCODE.dat"), "w").write(
    "\n".join(l for l in lines if "<" not in l) + "\n")

iers = IERS_A.open(astropy_iers_data.IERS_A_FILE)
mjd = np.asarray(iers["MJD"].value, float)
dut = np.asarray(iers["UT1_UTC"].value, float)
old = open(os.path.join(SRC, "ET-UT.dat")).read().splitlines()
keep = [l for l in old if not (len(l.split()) == 4 and l.split()[0] == "1"
                               and 2018 <= int(l.split()[2]) < 2050)]
new = []
for y in range(2018, 2028):
    m = {2018: 58119, 2019: 58484, 2020: 58849, 2021: 59215, 2022: 59580, 2023: 59945,
         2024: 60310, 2025: 60676, 2026: 61041, 2027: 61406}[y]
    if m > mjd[np.isfinite(dut)].max():
        continue
    dT = 32.184 + 37.0 - float(np.interp(m, mjd[np.isfinite(dut)], dut[np.isfinite(dut)]))
    new.append("1 1 %d   %.4f" % (y, dT))
i2050 = [k for k, l in enumerate(keep) if l.split()[:3] == ["1", "1", "2050"]][0]
keep[i2050:i2050] = new
open(os.path.join(OUT, "ET-UT.dat"), "w").write("\n".join(keep) + "\n")
for f in ("TAI-UTC.dat",):
    open(os.path.join(OUT, f), "w").write(open(os.path.join(SRC, f)).read())
for f in ("de430.dat",):
    p = os.path.join(OUT, f)
    if not os.path.exists(p):
        os.symlink(os.path.join(SRC, f), p)
print("\n".join(new))
for f in sorted(os.listdir(OUT)):
    p = os.path.realpath(os.path.join(OUT, f))
    print(f, hashlib.sha256(open(p, "rb").read()).hexdigest())
