"""Attack 3, step 1: draw the objects BEFORE any Horizons query, write a3_draw.csv.
Group RANDOM: 15 drawn uniformly from the 1,225 sb_ident candidates in ephemerides.csv, rng = np.random.default_rng(SEED_R).
Group TIMING: bright, well-determined, fast objects with many labelled detections, for the start/mid test:
  median V < 20.5, max 3-sigma < 0.15", median total rate >= 25"/h, >= 15 labelled detections (my a1 labels);
  12 drawn with np.random.default_rng(SEED_T) from those."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *

SEED_R, SEED_T = 51502, 51503
eph = ephem()
objs = np.array(sorted(eph.designation.unique()))
rnd = np.random.default_rng(SEED_R).choice(objs, 15, replace=False)
lab = pd.read_csv(f"{OUT}/a1_labels_mine.csv")
g = eph.groupby("designation").agg(V=("V", "median"), u=("ra3s_arcsec", "max"), u2=("dec3s_arcsec", "max"),
                                   rate=("ra_rate_arcsec_h", lambda s: 0), number=("number", "first"), provisional=("provisional", "first"))
g["rate"] = eph.assign(r=np.hypot(eph.ra_rate_arcsec_h, eph.dec_rate_arcsec_h)).groupby("designation").r.median()
g["nlab"] = lab.designation.value_counts().reindex(g.index).fillna(0)
pool = g[(g.V < 20.5) & (np.maximum(g.u, g.u2) < 0.15) & (g.rate >= 25) & (g.nlab >= 15)]
pool = np.array(sorted(pool.index))
tim = np.random.default_rng(SEED_T).choice(pool, 12, replace=False)
d = pd.concat([pd.DataFrame(dict(designation=rnd, group="RANDOM", seed=SEED_R)), pd.DataFrame(dict(designation=tim, group="TIMING", seed=SEED_T))])
d = d.join(g[["number", "provisional", "V", "rate", "nlab"]], on="designation")
d.to_csv(f"{OUT}/a3_draw.csv", index=False)
print(f"timing pool {len(pool)}"); print(d.to_string())
