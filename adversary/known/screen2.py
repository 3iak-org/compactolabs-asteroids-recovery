"""Two-epoch screen. For every target and every object present in BOTH censuses (T1 = night 2014-04-22, T0 = night
2014-04-24, both any magnitude, asteroids + comets): offset O = object - target at each epoch (arcsec, RA*cos dec, Dec;
target position from a quadratic-in-time fit of its detections, evaluated at the epoch).
A catalogued object whose ephemeris is wrong but which IS the target keeps (nearly) the same offset on both epochs:
for an along-track timing error dt, O(t) ~ v(t) dt, so the change |O0 - O1| is only (dv) dt.
Screen (loose, decided before looking at residue results; verified on Horizons afterwards):
    drift = |O0 - O1| <= 5" + 0.03 |O0|,   |O0| <= 1.5 deg (the box),   V_pred <= mag_max + 3 (or V unknown).
Objects present at only one epoch are listed separately (screen2_single_epoch.csv) with the T0 rate test.
Output: screen2.csv, screen2_summary.csv"""
import numpy as np, pandas as pd

T0, T1 = 2456772.607314, 2456770.588134
dets = pd.read_csv("targets.csv"), pd.read_csv("target_detections.csv")
t, d = dets
c0 = pd.read_csv("census_T0.csv").drop_duplicates("name").set_index("name")
c1 = pd.read_csv("census_T1.csv").drop_duplicates("name").set_index("name")
both = c0.index.intersection(c1.index)
A, B = c0.loc[both], c1.loc[both]


def pos_at(g, jd):
    t_ = (g.jd.values - T0) * 24; dec0 = g.dec.mean(); cd = np.cos(np.radians(dec0))
    x = (g.ra.values - g.ra.mean()) * cd * 3600; y = (g.dec.values - dec0) * 3600
    nn = len(np.unique(np.floor(g.jd.values - 0.3))); deg = 2 if nn >= 3 else 1
    px, py = np.polyfit(t_, x, deg), np.polyfit(t_, y, deg); tt = (jd - T0) * 24
    return g.ra.mean() + np.polyval(px, tt) / 3600 / cd, dec0 + np.polyval(py, tt) / 3600


rows, summ = [], []
for _, r in t.iterrows():
    g = d[d.target_id == r.target_id]
    if r.n_nights < 2:   # single-night tracklets: no night-to-night fit; handled by the T0 rate screen only
        summ.append(dict(target_id=r.target_id, kind=r.kind, n_pass=np.nan)); continue
    ra0, de0 = pos_at(g, T0); ra1, de1 = pos_at(g, T1)
    cd = np.cos(np.radians(de0))
    O0 = np.c_[((A.ra.values - ra0 + 180) % 360 - 180) * cd * 3600, (A.dec.values - de0) * 3600]
    O1 = np.c_[((B.ra.values - ra1 + 180) % 360 - 180) * cd * 3600, (B.dec.values - de1) * 3600]
    off = np.hypot(*O0.T); drift = np.hypot(*(O0 - O1).T)
    V = A.V.values
    ok = (drift <= 5 + 0.03 * off) & (~np.isfinite(V) | (V <= r.mag_max + 3))
    mv = np.array([r.ra_rate, r.dec_rate]); mv /= np.linalg.norm(mv)
    for i in np.where(ok)[0]:
        along = O0[i] @ mv; cross = -O0[i, 0] * mv[1] + O0[i, 1] * mv[0]
        rows.append(dict(target_id=r.target_id, kind=r.kind, expected=r.expected, name=both[i], obj_kind=A.kind.values[i],
                         V=V[i], mag_med=r.mag_med, offset_T0=off[i], drift=drift[i], along=along, cross=cross,
                         dV=V[i] - r.mag_med if np.isfinite(V[i]) else np.nan))
    k = np.where(ok)[0]
    summ.append(dict(target_id=r.target_id, kind=r.kind, expected=r.expected, n_pass=len(k),
                     n_pass_off_le_60=int((off[k] <= 60).sum()), n_pass_off_le_1800=int((off[k] <= 1800).sum()),
                     min_drift=float(drift.min()), name_min_drift=both[int(np.argmin(drift))], off_min_drift=float(off[int(np.argmin(drift))])))
s = pd.DataFrame(rows).sort_values(["target_id", "drift"]); s.to_csv("screen2.csv", index=False)
S = pd.DataFrame(summ); S.to_csv("screen2_summary.csv", index=False)
only = sorted(set(c0.index) ^ set(c1.index))
pd.DataFrame(dict(name=only, in_T0=[n in c0.index for n in only])).to_csv("screen2_single_epoch.csv", index=False)
print("objects in both epochs:", len(both), " only one:", len(only))
print(S.groupby("kind")[["n_pass", "n_pass_off_le_60", "n_pass_off_le_1800"]].agg(["sum", "mean", "max"]))
