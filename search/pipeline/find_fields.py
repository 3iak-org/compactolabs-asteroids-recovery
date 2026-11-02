#!/usr/bin/env python
"""Find candidate DECam fields with same-night repeats on >=3 nights within a short window.

Input : data/m1/pipeline/tap/exposures_c4d_ecliptic.csv (query exposures_c4d_ecliptic.adql)
Output: results/pipeline/field/candidates.csv (all qualifying windows, ranked)

Method (exhaustive over the input table, no sampling):
  * pointing groups = friends-of-friends on exposure centres, linking length LINK deg;
  * night = calendar date of the evening the night began, local mean solar time at CTIO
    (lon -70.806 deg): date(UTC - 4.7204 h - 12 h);
  * a night "qualifies" if it has >=2 exposures of the group spaced DTMIN..DTMAX apart
    (some pair within that range);
  * a window = the qualifying nights inside any WINDOW-day span; keep windows with >=MINNIGHTS.
"""
import sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix

LINK, WINDOW, MINNIGHTS = 0.2, 15.0, 3
DTMIN, DTMAX = 10 / 1440, 2.5 / 24
src = "~/dev/projects/asteroids/data/m1/pipeline/tap/exposures_c4d_ecliptic.csv"
e = pd.read_csv(src)
e = e[(e.elat.abs() <= 10) & (e.glat.abs() >= 20)].copy()
xyz = np.c_[np.cos(np.radians(e.dec)) * np.cos(np.radians(e.ra)),
            np.cos(np.radians(e.dec)) * np.sin(np.radians(e.ra)), np.sin(np.radians(e.dec))]
t = cKDTree(xyz); pairs = t.query_pairs(np.radians(LINK), output_type="ndarray")
n = len(e); g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n))
e["group"] = connected_components(g, directed=False)[1]
e["night"] = pd.to_datetime(e.mjd - (4.7204 + 12) / 24 + 2400000.5 - 2440587.5, unit="D").dt.strftime("%Y-%m-%d")
e["nightmjd"] = np.floor(e.mjd - (4.7204 + 12) / 24).astype(int)
rows = []
for gid, ge in e.groupby("group"):
    if len(ge) < 2 * MINNIGHTS:
        continue
    qn = []
    for nm, gn in ge.groupby("nightmjd"):
        m = np.sort(gn.mjd.values)
        if len(m) < 2:
            continue
        d = m[:, None] - m[None, :]
        ok = ((d >= DTMIN) & (d <= DTMAX)).any()
        if ok:
            qn.append((nm, len(m), gn))
    if len(qn) < MINNIGHTS:
        continue
    nights = np.array([q[0] for q in qn])
    best = None
    for i, n0 in enumerate(nights):
        sel = [q for q in qn if n0 <= q[0] < n0 + WINDOW]
        if len(sel) >= MINNIGHTS and (best is None or len(sel) > len(best)):
            best = sel
    if best is None:
        continue
    sub = pd.concat([q[2] for q in best])
    rows.append(dict(group=gid, ra=round(sub.ra.median(), 4), dec=round(sub.dec.median(), 4),
                     elat=round(sub.elat.median(), 2), glat=round(sub.glat.median(), 2),
                     nights=len(best), first=sub.night.min(), last=sub.night.max(),
                     nexp=len(sub), exp_per_night=",".join(str(q[1]) for q in best),
                     filters="".join(sorted(set(sub["filter"].str[0]))),
                     exptime_med=sub.exptime.median(), depth95_med=round(sub.depth95.median(), 2),
                     fwhm_med=round(sub.fwhm.median(), 2), nexp_group_total=len(ge),
                     spread_deg=round(np.degrees(np.ptp(sub.dec)), 3) if False else round(max(np.ptp(sub.ra)*np.cos(np.radians(sub.dec.median())), np.ptp(sub.dec)), 3)))
out = pd.DataFrame(rows).sort_values(["nights", "nexp"], ascending=[False, True])
out.to_csv(sys.argv[1] if len(sys.argv) > 1 else "results/pipeline/field/candidates.csv", index=False)
print(len(e), "exposures after cuts;", e.group.nunique(), "groups;", len(out), "candidate windows")
print(out.head(60).to_string())
