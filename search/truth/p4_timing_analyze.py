"""Analyse results/truth/F1/timing_horizons_detections.csv (p4_timing_horizons.py): offsets of the NSC/PSV positions from the
JPL Horizons position of the same object at the same UTC, in units of the Horizons 3-sigma ephemeris uncertainty and of time.
Conventions: d_ra = (ra_psv - ra_H) cos(dec), d_dec = dec_psv - dec_H, arcsec.  Rates are Horizons' (arcsec/h, RA rate includes cos dec).
s = uniform time shift (seconds) with  psv_position = Horizons(t + s):  d = rate * s/3600.   s > 0: the object is further along its
track than Horizons says at the stated time.  Weighted by the PSV rms with the 0.1" floor in quadrature (as in the floored comparison).
Ephemeris uncertainty as a time: tau3 = (3-sigma along-track extent)/|rate|*3600 seconds, along-track extent taken as the projection of
Horizons' axis-aligned (RA_3sigma, DEC_3sigma) box on the direction of motion ('proj'), and its diagonal ('diag', an upper bound).
Usage: python -I p4_timing_analyze.py"""
import os, numpy as np, pandas as pd
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
d = pd.read_csv(f"{R}/results/truth/F1/timing_horizons_detections.csv")
cmp = pd.read_csv(f"{R}/verify/comparison_floor.csv").set_index("linkage_id")
d["d_ra"] = (d.ra_psv - d.ra_H) * np.cos(np.radians(d.dec_H)) * 3600
d["d_dec"] = (d.dec_psv - d.dec_H) * 3600
rate = np.hypot(d.ra_rate, d.dec_rate)
d["u_ra"], d["u_dec"] = d.ra_rate / rate, d.dec_rate / rate
d["along"] = d.d_ra * d.u_ra + d.d_dec * d.u_dec
d["cross"] = -d.d_ra * d.u_dec + d.d_dec * d.u_ra
d["sig_ra"] = np.hypot(d.rmsRA, 0.1); d["sig_dec"] = np.hypot(d.rmsDec, 0.1)
d["rate"] = rate
d["a3_proj"] = np.hypot(d.u_ra * d.ra3s, d.u_dec * d.dec3s)
d["a3_diag"] = np.hypot(d.ra3s, d.dec3s)


def fit_s(g):
    """weighted LSQ for s (seconds) from both axes, with error"""
    ar = g.ra_rate / 3600; ad = g.dec_rate / 3600
    w_ra, w_dec = 1 / g.sig_ra ** 2, 1 / g.sig_dec ** 2
    num = (g.d_ra * ar * w_ra + g.d_dec * ad * w_dec).sum()
    den = (ar ** 2 * w_ra + ad ** 2 * w_dec).sum()
    return num / den, 1 / np.sqrt(den)


rows = []
for lid, g in d.groupby("linkage_id"):
    s, es = fit_s(g)
    per = {n: fit_s(h)[0] for n, h in g.groupby("night") if len(h) >= 3}
    r = dict(linkage_id=lid, group=g.group.iloc[0], designation=g.designation.iloc[0], n_det=len(g), n_nights=g.night.nunique(),
             rate_arcsec_h=g.rate.mean(), V=g.V_H.mean(), s_fit=s, s_err_data=es,
             along_mean=g.along.mean(), cross_mean=g.cross.mean(), along_rms_about_mean=g.along.std(ddof=1),
             ra3s=g.ra3s.mean(), dec3s=g.dec3s.mean(), a3_proj=g.a3_proj.mean(), a3_diag=g.a3_diag.mean(),
             s_night_spread=(max(per.values()) - min(per.values())) if len(per) >= 2 else np.nan,
             check_best_dt=cmp.loc[lid, "SBDB_best_dt_s"], check_sbdb_dchi2=cmp.loc[lid, "SBDB_dchi2"])
    r["tau3_proj"] = r["a3_proj"] / r["rate_arcsec_h"] * 3600
    r["tau3_diag"] = r["a3_diag"] / r["rate_arcsec_h"] * 3600
    r["ratio_proj"] = abs(r["along_mean"]) / r["a3_proj"]
    r["ratio_diag"] = abs(r["along_mean"]) / r["a3_diag"]
    r["s_nights"] = ";".join(f"{k}:{v:.1f}" for k, v in per.items())
    rows.append(r)
o = pd.DataFrame(rows)
o.to_csv(f"{R}/results/truth/F1/timing_horizons_objects.csv", index=False)
pd.set_option("display.width", 250, "display.max_columns", 40)
for gname, g in (("DC", o[o.group == "DC"]), ("CONTROL", o[o.group == "CONTROL"]), ("AGREE_ALL", o[o.group != "DC"])):
    print(f"\n=== {gname}: {len(g)} linkages, {g.n_det.sum()} detections")
    print("3-sigma available:", g.a3_diag.notna().sum())
    print("s_fit (s): median %.1f  mean %.1f  std %.1f  | |s| median %.1f" % (g.s_fit.median(), g.s_fit.mean(), g.s_fit.std(), g.s_fit.abs().median()))
    print("|along| (arcsec): median %.3f  90%% %.3f   |cross| median %.3f" % (g.along_mean.abs().median(), g.along_mean.abs().quantile(.9), g.cross_mean.abs().median()))
    print("3sigma_diag (arcsec) median %.3f; tau3_diag (s) median %.1f; tau3_proj median %.1f" % (g.a3_diag.median(), g.tau3_diag.median(), g.tau3_proj.median()))
    for k in ("ratio_proj", "ratio_diag"):
        v = g[k].dropna()
        print(f"{k}: |along|/3sig<=1: {(v <= 1).sum()}/{len(v)}   median {v.median():.2f}  max {v.max():.1f}")
    print("|s| <= tau3_diag:", (g.s_fit.abs() <= g.tau3_diag).sum(), "of", g.tau3_diag.notna().sum(), "; |s| <= tau3_proj:", (g.s_fit.abs() <= g.tau3_proj).sum())
    print("corr(|along|, a3_diag) spearman: %.2f" % g[["along_mean", "a3_diag"]].dropna().assign(a=lambda x: x.along_mean.abs()).a.corr(g.a3_diag.dropna(), method="spearman"))
print("\nspearman |s| vs check best_dt (DC):", o[o.group == "DC"][["s_fit", "check_best_dt"]].corr(method="spearman").iloc[0, 1])
# is there a uniform shift in objects whose ephemeris uncertainty is smaller than the shift it would hide?
for thr in (3, 5, 10, 20):
    for gn, g in (("DC", o[o.group == "DC"]), ("AGREE_ALL", o[o.group != "DC"]), ("ALL", o)):
        w = g[g.tau3_diag < thr]
        if len(w):
            wt = 1 / (w.s_err_data ** 2 + (w.tau3_diag / 3) ** 2)
            m = (w.s_fit * wt).sum() / wt.sum()
            print(f"tau3_diag<{thr}s {gn}: n={len(w)} weighted mean s={m:+.2f} s  (+-{1/np.sqrt(wt.sum()):.2f}),  median s={w.s_fit.median():+.2f},  std {w.s_fit.std():.1f}")
o2 = o.dropna(subset=["a3_diag"]).copy()
print("\nTop DC by |s|:"); print(o[o.group == "DC"].sort_values("s_fit", key=abs, ascending=False)[["linkage_id", "designation", "n_det", "rate_arcsec_h", "s_fit", "along_mean", "cross_mean", "a3_proj", "a3_diag", "tau3_diag", "ratio_diag", "check_best_dt", "s_night_spread"]].head(45).to_string())
