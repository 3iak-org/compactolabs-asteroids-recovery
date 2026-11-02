"""Build the target list: 76 residue linkages, L00337, the non-known detections of L00383/4/5 (whole + per night),
and a positive control of 15 pure-known linkages drawn at random (seed 20261102) from those with median mag >= 22.0
(the residue's regime: residue median 22.7), plus 5 brighter ones.
Each target: detections (from observations.psv), quadratic-in-time fit of RA*cos(dec0), Dec, position/rate at T0.
Outputs: targets.csv, target_detections.csv."""
import io, sys
import numpy as np, pandas as pd
from astropy.time import Time

PR = "/tmp/gp-scratch/asteroids/adv-recovery/pr7/results"
OUT = sys.argv[1]
T0_JD = float(sys.argv[2])   # sb_ident epoch (UTC JD)

lines = [l for l in open(f"{PR}/pipeline/linkages/observations.psv") if not l.startswith(("#", "!"))]
obs = pd.read_csv(io.StringIO("".join(lines)), sep="|")
obs.columns = [c.strip() for c in obs.columns]
obs = obs[obs.trkSub != "trkSub"].copy()
for c in ("ra", "dec", "mag"): obs[c] = obs[c].astype(float)
obs["jd"] = Time(list(obs.obsTime.str.replace("Z", "")), format="isot", scale="utc").jd
obs["measid"] = obs.remarks.str.strip()
cls = pd.read_csv(f"{PR}/truth/F1/linkage_classification.csv")
lab = pd.read_csv(f"{PR}/truth/F1/linkage_detection_labels.csv")

targets = []   # (target_id, kind, linkage, measids, expected)
for _, r in cls[cls.final_class == "residue"].iterrows():
    targets.append((r.linkage_id, "residue", r.linkage_id, None, ""))
targets.append(("L00337", "artifact", "L00337", None, ""))
for L in ("L00383", "L00384", "L00385"):
    u = lab[(lab.linkage_id == L) & lab.designation.isna()]
    targets.append((L + "x", "mislink_nonknown", L, list(u.measid), ""))
    for n, g in u.groupby("night"):
        targets.append((f"{L}x_{n[5:]}", "mislink_nonknown_night", L, list(g.measid), ""))
pk = cls[cls.final_class == "pure_known"]
rng = np.random.default_rng(20261102)
faint = pk[pk.mag_median >= 22.0]; bright = pk[pk.mag_median < 22.0]
ctl = list(faint.iloc[rng.choice(len(faint), 15, replace=False)].linkage_id) + \
      list(bright.iloc[rng.choice(len(bright), 5, replace=False)].linkage_id)
for L in ctl:
    targets.append((L, "control", L, None, cls.set_index("linkage_id").top_object[L]))

dec0 = -11.4345
rows, dets = [], []
for tid, kind, L, mids, exp in targets:
    d = obs[obs.trkSub == L]
    if mids is not None: d = d[d.measid.isin(mids)]
    d = d.sort_values("jd")
    t = (d.jd.values - T0_JD) * 24.0                     # hours from T0
    x = (d.ra.values - 207.24) * np.cos(np.radians(dec0)) * 3600; y = (d.dec.values - dec0) * 3600
    nn = len(np.unique(np.round(d.jd.values - 0.5)))
    deg = 2 if nn >= 3 else 1
    px, py = np.polyfit(t, x, deg), np.polyfit(t, y, deg)
    rx = np.polyval(px, t) - x; ry = np.polyval(py, t) - y
    x0, y0 = np.polyval(px, 0), np.polyval(py, 0)
    vx, vy = np.polyval(np.polyder(px), 0), np.polyval(np.polyder(py), 0)
    ra0 = 207.24 + x0 / 3600 / np.cos(np.radians(dec0)); de0 = dec0 + y0 / 3600
    # rate in "/h of RA*cos(dec) and Dec at T0 (sb_ident's RA rate is dRA/dt*cos(dec), checked on controls)
    rows.append(dict(target_id=tid, kind=kind, linkage=L, n_det=len(d), n_nights=nn,
                     jd_first=d.jd.min(), jd_last=d.jd.max(), ra_t0=ra0, dec_t0=de0,
                     ra_rate=vx * np.cos(np.radians(de0)) / np.cos(np.radians(dec0)), dec_rate=vy,
                     fit_rms=float(np.sqrt(np.mean(rx ** 2 + ry ** 2))), mag_med=float(d.mag.median()),
                     mag_min=float(d.mag.min()), mag_max=float(d.mag.max()), expected=exp))
    for _, o in d.iterrows():
        dets.append(dict(target_id=tid, measid=o.measid, jd=o.jd, ra=o.ra, dec=o.dec, mag=o.mag))
pd.DataFrame(rows).to_csv(f"{OUT}/targets.csv", index=False)
pd.DataFrame(dets).to_csv(f"{OUT}/target_detections.csv", index=False)
print(pd.DataFrame(rows).groupby("kind").size())
