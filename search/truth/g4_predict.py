"""G4 step 2: predicted.csv and denominator counts for one field.
Positions: sb_ident position/rates at each night's reference epoch, extrapolated linearly within the night to each exposure's
midpoint (mjd + exptime/2; G2) -- validated against Horizons in check_extrapolation.py.  Footprint: NSC chip-table vertices.
Brightness: object V (sb_ident, at the night's reference epoch) <= depth95(exposure) + VOFF - delta, VOFF = +0.13 mag
(ASSUMPTION: VR = V - 0.13, the median NSC mag_auto - Horizons V of 299 detections of 63 bright objects, G2; no colour term),
delta in {0, 0.5, 1.0}.  Denominator: >=3 distinct nights each with >=2 exposures satisfying footprint AND brightness.
Usage: g4_predict.py <Fname> [pointing]   -> results/truth/<F>/predicted.csv, denominator.csv, summary.json"""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd, nsc, footprint
D = "~/dev/projects/asteroids/data/m1/truth"
R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth")
F = sys.argv[1]; VOFF = 0.13
ex = pd.read_csv(f"{D}/fields/{F}_exposures.csv").sort_values("mjd").reset_index(drop=True)
chips = nsc.chips(list(ex.expnum))
rows = []
for night, g in ex.groupby("night"):
    fn = f"{D}/g4/{F}_{night}.csv"
    if not os.path.exists(fn): continue
    obj = pd.read_csv(fn, dtype={"number": str})
    for _, e in g.iterrows():
        dt_h = (e.mjd + 2400000.5 + e.exptime / 86400 / 2 - obj.ref_jd.values) * 24
        dec = obj.dec.values + obj.dec_rate_arcsec_h.values * dt_h / 3600
        ra = obj.ra.values + obj.ra_rate_arcsec_h.values * dt_h / 3600 / np.cos(np.radians(obj.dec.values))
        ccd = footprint.ccd_of(ra, dec, chips[chips.expnum == e.expnum])
        rows.append(pd.DataFrame(dict(designation=obj.raw_name, number=obj.number, provisional=obj.provisional, exposure=e.exposure, night=night,
                                      mjd_mid=e.mjd + e.exptime / 86400 / 2, pred_ra=ra, pred_dec=dec, V=obj.V, ra_rate_arcsec_h=obj.ra_rate_arcsec_h,
                                      dec_rate_arcsec_h=obj.dec_rate_arcsec_h, depth95=e.depth95, ccdnum=ccd, in_footprint=ccd > 0)))
P = pd.concat(rows, ignore_index=True)
os.makedirs(f"{R}/{F}", exist_ok=True)
P.to_csv(f"{R}/{F}/predicted.csv", index=False)
summ = {"field": F, "nights": sorted(P.night.unique()), "exposures": int(P.exposure.nunique()), "candidates": int(P.designation.nunique())}
den = {}
for delta in (0.0, 0.5, 1.0):
    ok = P[P.in_footprint & (P.V <= P.depth95 + VOFF - delta)]
    per = ok.groupby(["designation", "night"]).exposure.nunique().reset_index()
    per = per[per.exposure >= 2]
    nn = per.groupby("designation").night.nunique()
    keep = nn[nn >= 3]
    summ[f"denominator_delta{delta}"] = int(len(keep))
    summ[f"ge2nights_delta{delta}"] = int((nn >= 2).sum())
    summ[f"ge4nights_delta{delta}"] = int((nn >= 4).sum())
    den[delta] = keep
    if delta == 0.0:
        Vd = P[P.designation.isin(keep.index)].groupby("designation").V.median()
        summ["V_quantiles_denominator"] = {str(q): round(float(Vd.quantile(q)), 2) for q in (0, .1, .25, .5, .75, .9, 1)}
        summ["V_hist_denominator"] = {str(k): int(v) for k, v in pd.cut(Vd, [10, 18, 19, 20, 21, 22, 23, 24]).value_counts().sort_index().items()}
d = pd.DataFrame({"designation": den[0.0].index, "nights": den[0.0].values})
for delta in (0.5, 1.0): d[f"in_delta{delta}"] = d.designation.isin(den[delta].index)
d.to_csv(f"{R}/{F}/denominator.csv", index=False)
json.dump(summ, open(f"{R}/{F}/summary.json", "w"), indent=1); print(json.dumps(summ, indent=1))
