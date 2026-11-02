"""Shared hit machinery: acceptance of a detection near a predicted position (see hit_test.py docstring)."""
import numpy as np, pandas as pd
from functools import lru_cache
from common import *
OFF = [(20 * np.cos(a), 20 * np.sin(a)) for a in np.radians(np.arange(0, 360, 45))]

@lru_cache(maxsize=32)
def meas(exp):
    return pd.read_csv(f'{DATA}/pipeline/tap/meas_{exp}.csv', usecols=['measid', 'ra', 'dec', 'mag_auto', 'ndet', 'deltamjd'])

def hits(exp, pred_ra, pred_dec, C, linkmag, exclude=()):
    """Return (n_box, accepted measids, list of 8 displaced-centre hit counts)."""
    M = meas(exp)
    cd = np.cos(np.radians(pred_dec))
    x = (M.ra.values - pred_ra) * cd * 3600; y = (M.dec.values - pred_dec) * 3600
    box = (abs(x) < 60) & (abs(y) < 60) & ~M.measid.isin(exclude).values
    xb, yb = x[box], y[box]; mb = M[box]
    Ci = np.linalg.inv(C + 0.09 * np.eye(2))
    magok = np.abs(mb.mag_auto.values - linkmag) <= 1.0
    def acc(dx, dy):
        u, v = xb - dx, yb - dy
        return (Ci[0, 0] * u * u + 2 * Ci[0, 1] * u * v + Ci[1, 1] * v * v <= 16) & magok
    a = acc(0, 0)
    return int(box.sum()), list(mb.measid.values[a]), [int(acc(dx, dy).sum()) for dx, dy in OFF]
