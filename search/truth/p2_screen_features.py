"""Phase 2 (3): artifact-screening features for every comp linkage (385) from the FULL F1 detection pull (1,584,452 rows).
Per linkage: kinematics (cubic-in-time fit rms, rate, direction), photometry/shape (mag, class_star, fwhm vs exposure median),
location (chip edge distance, same-pixel repeats), stationary-source test (full-pull rows within 1.0" in OTHER exposures: a mover has none
except where its own track crosses a star), per-exposure astrometric offsets from labelled known objects (bad-solution test).
Output results/truth/F1/linkage_features.csv and detection_features.csv."""
import sys, os
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
M = pd.read_csv(f"{D}/meas/F1.csv.gz")
M["expnum"] = M.measid.str.split(".").str[1].astype(int)
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv"); night_of = dict(zip(ex.expnum, ex.night))
M["night"] = M.expnum.map(night_of)
link = pd.read_csv(f"{D}/pipeline_in/linkages.csv")
L = link.merge(M, on="measid", how="left")
assert L.ra.notna().all()
dec0 = np.radians(M.dec.mean()); k = np.cos(dec0)
tree = cKDTree(np.c_[M.ra.values * k * 3600, M.dec.values * 3600])
exp_arr = M.expnum.values
rows = []
for i, r in enumerate(L.itertuples()):
    idx = tree.query_ball_point([r.ra * k * 3600, r.dec * 3600], 1.0)
    others = {exp_arr[j] for j in idx if exp_arr[j] != r.expnum}
    rows.append(len(others))
L["n_other_exposures_same_place_1arcsec"] = rows
# chip edge distance (DECam CCD 2048 x 4096 px)
L["edge_px"] = np.minimum.reduce([L.x, 2048 - L.x, L.y, 4096 - L.y])
# exposure median fwhm / mag
med = M.groupby("expnum").fwhm.median(); L["fwhm_rel"] = L.fwhm / L.expnum.map(med)
lab = pd.read_csv(f"{R}/labels.csv", usecols=["measid", "designation", "sep_arcsec"])
# per-exposure astrometric offset of labelled knowns (Horizons - NSC) : needs ephemerides
eph = pd.read_csv(f"{R}/ephemerides.csv", usecols=["designation", "expnum", "ra", "dec"])
lm = lab.merge(M[["measid", "expnum", "ra", "dec"]], on="measid").merge(eph, on=["designation", "expnum"], suffixes=("", "_h"))
lm["dra"] = (lm.ra - lm.ra_h) * np.cos(np.radians(lm.dec)) * 3600; lm["ddec"] = (lm.dec - lm.dec_h) * 3600
off = lm.groupby("expnum")[["dra", "ddec"]].median(); off["n"] = lm.groupby("expnum").size()
off.to_csv(f"{R}/exposure_astrometric_offsets.csv")
# per linkage kinematics
out = []
for lid, g in L.groupby("linkage_id"):
    g = g.sort_values("mjd"); t = g.mjd.values - g.mjd.values.mean()
    x = (g.ra.values - g.ra.values.mean()) * np.cos(np.radians(g.dec.mean())) * 3600; y = (g.dec.values - g.dec.mean()) * 3600
    deg = min(3, max(1, len(g) // 4))
    try:
        rx = x - np.polyval(np.polyfit(t, x, deg), t); ry = y - np.polyval(np.polyfit(t, y, deg), t)
        rms = float(np.sqrt(np.mean(rx ** 2 + ry ** 2) / 2))
    except Exception: rms = np.nan
    px = np.polyfit(t, x, 1); py = np.polyfit(t, y, 1)   # arcsec/day
    # per-night rates (mean over nights of within-night slope)
    nr = []
    for n, h in g.groupby("night"):
        if len(h) >= 2 and np.ptp(h.mjd.values) > 0:
            tt = h.mjd.values - h.mjd.values.mean(); xx = (h.ra.values - h.ra.values.mean()) * np.cos(np.radians(h.dec.mean())) * 3600; yy = (h.dec.values - h.dec.mean()) * 3600
            nr.append((np.polyfit(tt, xx, 1)[0] / 24, np.polyfit(tt, yy, 1)[0] / 24))
    nr = np.array(nr)
    out.append(dict(linkage_id=lid, n_det=len(g), n_nights=g.night.nunique(), n_exposures=g.expnum.nunique(), arc_days=float(np.ptp(g.mjd.values)),
                    cubic_fit_rms_arcsec=rms, mean_rate_arcsec_h=float(np.hypot(px[0], py[0]) / 24), pa_deg=float(np.degrees(np.arctan2(px[0], py[0])) % 360),
                    within_night_rate_arcsec_h=float(np.hypot(*nr.mean(0))) if len(nr) else np.nan,
                    rate_scatter_across_nights_arcsec_h=float(np.hypot(*nr.std(0))) if len(nr) > 1 else np.nan,
                    mag_median=g.mag_auto.median(), mag_scatter=g.mag_auto.std(), class_star_median=g.class_star.median(), fwhm_rel_median=g.fwhm_rel.median(),
                    fwhm_rel_min=g.fwhm_rel.min(), flags_nonzero=int((g["flags"] != 0).sum()), edge_px_min=float(g.edge_px.min()), n_edge_lt50px=int((g.edge_px < 50).sum()),
                    n_static_hits=int((g.n_other_exposures_same_place_1arcsec >= 3).sum()), max_other_exposures_same_place=int(g.n_other_exposures_same_place_1arcsec.max()),
                    n_ccd=g.ccdnum.nunique(), median_raerr=g.raerr.median()))
F = pd.DataFrame(out); F.to_csv(f"{R}/linkage_features.csv", index=False)
L[["linkage_id", "measid", "expnum", "night", "ccdnum", "x", "y", "mag_auto", "class_star", "fwhm", "fwhm_rel", "flags", "edge_px", "n_other_exposures_same_place_1arcsec", "objectid"]].to_csv(f"{R}/detection_features.csv", index=False)
print(F.describe().T[["min", "50%", "max"]].round(3).to_string())
print("exposure astrometric offsets (median of labelled known, arcsec): max |dra|", off.dra.abs().max().round(3), "max |ddec|", off.ddec.abs().max().round(3))
