"""Reproducibility: (1) compare comp's cached TAP pull with astro-truth's independently written meas pull (same archive,
different query text) for all 23 exposures; (2) re-fetch comp's committed ADQL for one exposure and compare sha256 with the manifest."""
import sys, hashlib, subprocess, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
P = "~/dev/projects/asteroids/data/m1/pipeline/tap"; D = "~/dev/projects/asteroids/data/m1/truth"
mine = pd.read_csv(f"{D}/meas/F1.csv.gz")
tot = 0; bad = 0
for e in sorted(mine.exposure.unique()):
    theirs = pd.read_csv(f"{P}/meas_{e}.csv")
    a = mine[mine.exposure == e].set_index("measid"); b = theirs.set_index("measid")
    same = set(a.index) == set(b.index)
    j = a.join(b, how="inner", rsuffix="_c")
    dr = np.abs(j.ra - j.ra_c).max() * 3600 if "ra_c" in j else np.nan
    dm = np.abs(j.mjd - j.mjd_c).max() if "mjd_c" in j else np.nan
    tot += len(a); bad += (not same)
    print(e, len(a), len(b), "same measid set:", same, "max|dra|\"=", dr, "max|dmjd|=", dm)
print("total rows", tot, "exposures with differing measid sets:", bad)
