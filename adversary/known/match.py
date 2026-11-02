"""Screen every census object (sb_ident, T0, any magnitude, asteroids+comets) against every target.
For a target and an object: offset at T0 = object - target (arcsec, RA*cos dec, Dec) and rate difference ("/h).
A KNOWN object with an ephemeris error keeps a near-constant offset over 2-4 days, so its rate must match the
linkage's: offset drift over the linkage span = |drate| * span. Screen (deliberately loose, verified later on Horizons):
   |drate| <= RTOL "/h  and  |offset| <= the box (no positional cut)  and  V_pred <= mag_max + 3 (or V unknown).
Output: screen.csv (all pairs passing), screen_summary.csv (per target: n passing, best by |drate|, nearest)."""
import sys
import numpy as np, pandas as pd

RTOL = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
t = pd.read_csv("targets.csv"); c = pd.read_csv("census_T0.csv")
c = c[np.isfinite(c.ra)]
rows = []
for _, r in t.iterrows():
    cd = np.cos(np.radians(r.dec_t0))
    dx = ((c.ra.values - r.ra_t0 + 180) % 360 - 180) * cd * 3600; dy = (c.dec.values - r.dec_t0) * 3600
    drx = c.ra_rate.values - r.ra_rate; dry = c.dec_rate.values - r.dec_rate
    dr = np.hypot(drx, dry); off = np.hypot(dx, dy)
    # angle between offset vector and the motion direction (along-track errors dominate poor orbits)
    mv = np.array([r.ra_rate, r.dec_rate]); mv /= np.linalg.norm(mv)
    ang = np.degrees(np.arccos(np.clip(np.abs(dx * mv[0] + dy * mv[1]) / np.maximum(off, 1e-9), 0, 1)))
    span_h = (r.jd_last - r.jd_first) * 24
    ok = (dr <= RTOL) & (~np.isfinite(c.V.values) | (c.V.values <= r.mag_max + 3))
    for i in np.where(ok)[0]:
        o = c.iloc[i]
        rows.append(dict(target_id=r.target_id, kind=r.kind, expected=r.expected, name=o["name"], obj_kind=o["kind"],
                         V=o.V, mag_med=r.mag_med, offset_arcsec=off[i], dx=dx[i], dy=dy[i], drate=dr[i],
                         drift_over_span=dr[i] * span_h, angle_to_track_deg=ang[i]))
s = pd.DataFrame(rows).sort_values(["target_id", "drate"])
s.to_csv("screen.csv", index=False)
summ = []
for tid, g in t.set_index("target_id").iterrows():
    h = s[s.target_id == tid]
    near = h.sort_values("offset_arcsec").head(1)
    summ.append(dict(target_id=tid, kind=g.kind, expected=g.expected, n_pass=len(h),
                     n_pass_within_1800=int((h.offset_arcsec <= 1800).sum()), n_pass_within_60=int((h.offset_arcsec <= 60).sum()),
                     nearest=near.name.iloc[0] if len(near) else "", nearest_offset=near.offset_arcsec.iloc[0] if len(near) else np.nan,
                     nearest_drate=near.drate.iloc[0] if len(near) else np.nan))
pd.DataFrame(summ).to_csv("screen_summary.csv", index=False)
print(pd.DataFrame(summ).groupby("kind")[["n_pass", "n_pass_within_1800", "n_pass_within_60"]].describe().T)
