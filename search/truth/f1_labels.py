"""Labels for the FULL F1 detection set (truth-only; needs no linkages).  For every nsc_dr2.meas row of the 23 F1 exposures, the known
asteroid (from the 1225 sb_ident candidates, Horizons W84 positions at mjd+exptime/2) predicted nearest to it, if within a radius
that follows from the ephemeris and measurement errors:
    R = 0.3" + sqrt( (ephem 3-sigma)^2 + (3 * max(raerr, decerr))^2 )   capped at 2.0"
0.3" covers the unexplained ~1.2 s timing shortfall of G2 (0.012"/s x ...) with margin and the NSC frame (rarms 0.026"); the cap keeps
the match well inside the ~5" typical separation to the next object.  Output sparse: only rows with a label.
results/truth/F1/labels.csv : measid, designation, sep_arcsec, ephem_unc_arcsec, radius_arcsec, n_candidates, second_sep_arcsec, V, in_footprint_ccd
"""
import sys, os
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
eph = pd.read_csv(f"{R}/ephemerides.csv")
SHIFT = float(os.environ.get("LABEL_CONTROL_SHIFT_ARCSEC", "0"))   # control: displace predictions east by this many arcsec
eph["ra"] = eph.ra + SHIFT / 3600 / np.cos(np.radians(eph.dec))
meas = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "objectid", "exposure", "ccdnum", "mjd", "ra", "raerr", "dec", "decerr", "mag_auto", "class_star", "flags"])
meas["expnum"] = meas.measid.str.split(".").str[1].astype(int)
out = []
for expnum, m in meas.groupby("expnum"):
    e = eph[eph.expnum == expnum].reset_index(drop=True)
    k = np.cos(np.radians(e.dec.mean()))
    tree = cKDTree(np.c_[m.ra.values * k * 3600, m.dec.values * 3600])
    # Horizons gives NO 3-sigma uncertainty for 95 of the 1,225 candidates (poorly determined orbits, median V 22.8). For those the radius is the
    # 2" cap (an unknown uncertainty is treated as 'at least the cap'). Their predictions may be wrong by far more than the cap: see p2_offset_match.py.
    unc = np.maximum(e.ra3s_arcsec.values, e.dec3s_arcsec.values)
    # for each object: all detections within 3" (to size the radius per detection afterwards)
    for i in range(len(e)):
        idx = tree.query_ball_point([e.ra[i] * k * 3600, e.dec[i] * 3600], 3.0)
        for j in idx:
            d = np.hypot((m.ra.values[j] - e.ra[i]) * k * 3600, (m.dec.values[j] - e.dec[i]) * 3600)
            err = max(m.raerr.values[j], m.decerr.values[j])
            rad = 2.0 if not np.isfinite(unc[i]) else min(2.0, 0.3 + np.hypot(unc[i], 3 * err))
            if d <= rad:
                out.append((m.measid.values[j], e.designation[i], d, unc[i], rad, e.V[i], int(m.ccdnum.values[j])))
L = pd.DataFrame(out, columns=["measid", "designation", "sep_arcsec", "ephem_unc_arcsec", "radius_arcsec", "V", "ccdnum"])
L = L.sort_values(["measid", "sep_arcsec"])
L["n_candidates"] = L.groupby("measid").designation.transform("size")
L["second_sep_arcsec"] = L.groupby("measid").sep_arcsec.transform(lambda s: s.iloc[1] if len(s) > 1 else np.nan)
best = L.drop_duplicates("measid").copy()
best.to_csv(f"{R}/labels.csv" if SHIFT == 0 else f"{D}/labels_control_shift{SHIFT:.0f}.csv", index=False)
print("labelled detections", len(best), "objects", best.designation.nunique(), "ambiguous (n_candidates>1)", int((best.n_candidates > 1).sum()),
      "| separation quantiles 50/90/99:", np.percentile(best.sep_arcsec, [50, 90, 99]).round(3))
