"""Per-target verdicts -> known_check_results.csv, control_recall.csv. Rules (fixed on the controls):
[K]  the MPC holds W84 2014-04 observations of a designated object that coincide with the target's detections
     (get-obs, |dt|<=3 s, sep<=1.5"), or Horizons residuals rms <= 1" with the object's own ephemeris;
[H]  a Horizons constant offset with scatter <= 1" AND the offset within ~3x the stated 3-sigma (or no sigma and an
     orbit poor enough, U >= 5, that the offset is possible), V within 1 mag;
none otherwise. Offsets far beyond a good orbit's 3-sigma (U <= 4) are rejected whatever the scatter."""
import numpy as np, pandas as pd
t = pd.read_csv("targets.csv"); h = pd.read_csv("horizons_check.csv"); m = pd.read_csv("getobs_matches_all_cached.csv")
s2 = pd.read_csv("screen2_summary.csv")
out = []
for _, r in t.iterrows():
    mm = m[m.target_id == r.target_id]; hh = h[h.target_id == r.target_id]
    rec = dict(target_id=r.target_id, kind=r.kind, n_det=r.n_det, n_nights=r.n_nights, mag_med=round(r.mag_med, 2), expected=r.expected)
    rec["n_horizons_pairs"] = len(hh)
    rec["horizons_pairs"] = ";".join(f"{x['name']}|off={x.offset_T0:.0f}|scat={x.hz_scatter_about_offset:.2f}|U={x.U}" for _, x in hh.iterrows())
    if len(mm):
        d = mm.designation.value_counts().index[0]; k = mm[mm.designation == d]
        rec.update(verdict="K", designation=d, basis="MPC get-obs: W84 2014-04 obs of this designation coincide with the detections",
                   n_matched=len(k), rms_vs_mpc_arcsec=float(np.sqrt((k.sep ** 2).mean())))
        x = hh[hh.name.str.contains(d, regex=False)]
        if len(x): rec.update(jpl_offset_arcsec=float(x.offset_T0.iloc[0]), jpl_scatter_about_offset=float(x.hz_scatter_about_offset.iloc[0]),
                              jpl_raw_rms=float(x.hz_raw_rms.iloc[0]))
    else:
        ok = []
        for _, x in hh.iterrows():
            sig = np.hypot(x.hz_sig3_ra, x.hz_sig3_dec)
            if x.hz_raw_rms <= 1.0: ok.append((x["name"], "K"))
            elif x.hz_scatter_about_offset <= 1.0 and abs(x.V - r.mag_med) <= 1.0 and (
                    (np.isfinite(sig) and x.offset_T0 <= 3 * sig) or (not np.isfinite(sig) and float(x.U) >= 5)):
                ok.append((x["name"], "H"))
        if ok:
            rec.update(verdict=ok[0][1], designation=ok[0][0], basis="Horizons")
        else:
            rec.update(verdict="none", designation="", basis="no catalogued object passes (see horizons_pairs for rejected kinematic look-alikes)")
    out.append(rec)
R = pd.DataFrame(out); R.to_csv("known_check_results.csv", index=False)
print(R.groupby(["kind", "verdict"]).size())
c = R[R.kind == "control"]; print(c[["target_id", "expected", "verdict", "designation", "basis"]].to_string())
