"""Point-in-CCD-footprint test from NSC chip-table vertices (gnomonic tangent plane about the chip centre)."""
import numpy as np
def _tan(ra, dec, ra0, dec0):
    ra, dec, ra0, dec0 = map(np.radians, (ra, dec, ra0, dec0))
    c = np.sin(dec0) * np.sin(dec) + np.cos(dec0) * np.cos(dec) * np.cos(ra - ra0)
    xi = np.cos(dec) * np.sin(ra - ra0) / c
    eta = (np.cos(dec0) * np.sin(dec) - np.sin(dec0) * np.cos(dec) * np.cos(ra - ra0)) / c
    return np.degrees(xi), np.degrees(eta)
def in_poly(px, py, vx, vy):
    """Convex quad test via cross-product signs (vertex order irrelevant: sort by angle about centroid)."""
    cx, cy = np.mean(vx), np.mean(vy)
    o = np.argsort(np.arctan2(np.array(vy) - cy, np.array(vx) - cx)); vx = np.array(vx)[o]; vy = np.array(vy)[o]
    s = None; ok = np.ones_like(px, dtype=bool)
    for i in range(4):
        j = (i + 1) % 4
        cr = (vx[j] - vx[i]) * (py - vy[i]) - (vy[j] - vy[i]) * (px - vx[i])
        ok &= cr >= 0          # counter-clockwise after angle sort
    return ok
def ccd_of(ra, dec, chiprows, margin_arcsec=0.0):
    """Return ccdnum array (0 where outside every chip). chiprows: DataFrame rows of ONE exposure."""
    ra = np.atleast_1d(np.asarray(ra, float)); dec = np.atleast_1d(np.asarray(dec, float))
    out = np.zeros(len(ra), int)
    for _, c in chiprows.iterrows():
        vra = [c[f"vertex_ra{i}"] for i in range(1, 5)]; vdec = [c[f"vertex_dec{i}"] for i in range(1, 5)]
        vx, vy = _tan(np.array(vra), np.array(vdec), c.ra, c.dec)
        px, py = _tan(ra, dec, c.ra, c.dec)
        if margin_arcsec:   # shrink (positive margin) polygon toward centre
            m = margin_arcsec / 3600; cx, cy = vx.mean(), vy.mean()
            f = lambda v, c0: c0 + (v - c0) * (1 - m / np.maximum(1e-9, np.abs(v - c0).max()))
            vx = f(vx, cx); vy = f(vy, cy)
        hit = in_poly(px, py, vx, vy) & (out == 0)
        out[hit] = int(c.ccdnum)
    return out
