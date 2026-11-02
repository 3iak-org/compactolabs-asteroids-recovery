#!/usr/bin/env python
"""G1 survey (truth-free): for pairs of same-pointing exposures, count moving-object pairs in
nsc_dr2.meas within a main-belt rate window (0.12-0.45 deg/day x dt): westward minus eastward offsets
(any ndet; meaningful near opposition), the same for ndet=1 members, and ndet=1 pairs in any
direction against a 180-deg-rotation control. Prints one line per pair; writes results/pipeline/g1/survey.csv.
    g1_survey.py expA:expB [expA:expB ...]
Each exposure is fetched once via tap.py (query file search/pipeline/queries/g1s_<exposure>.adql).
The westward locus assumes fields within ~10 deg of opposition (retrograde main-belt motion)."""
import sys, subprocess, pathlib, numpy as np, pandas as pd
from scipy.spatial import cKDTree
ROOT = pathlib.Path(__file__).resolve().parents[2]; D = pathlib.Path("~/dev/projects/asteroids/data/m1/pipeline/tap")
PY = "~/dev/projects/asteroids/.venv/bin/python"
def get(e):
    n = f"g1s_{e}"; q = ROOT / f"search/pipeline/queries/{n}.adql"
    if not q.exists():
        q.write_text("SELECT m.measid, m.mjd, m.ra, m.dec, m.mag_auto, o.ndet\nFROM nsc_dr2.meas AS m LEFT OUTER JOIN nsc_dr2.object AS o ON m.objectid = o.id\n"
                     f"WHERE m.exposure = '{e}'\n")
    subprocess.run([PY, str(ROOT / "search/pipeline/tap.py"), n, "--timeout", "600"], check=True, stdout=subprocess.DEVNULL)
    return pd.read_csv(D / f"{n}.csv")
def ctrl(a, b, pa, pb, lo, hi):
    """ndet=1 pairs in the same rate window with exposure-B positions rotated 180 deg (destroys real pairs)."""
    m1, m2 = a.ndet.values == 1, b.ndet.values == 1
    q = -pb[m2]; t = cKDTree(q); n = 0
    for i, js in enumerate(t.query_ball_point(pa[m1], hi)):
        for j in js:
            if np.hypot(*(q[j] - pa[m1][i])) >= lo: n += 1
    return n
rows = []
for arg in sys.argv[1:]:
    A, B = arg.split(":"); a, b = get(A), get(B)
    r0, d0 = np.radians(a.ra.median()), np.radians(a.dec.median())
    def tp(df):
        ra, de = np.radians(df.ra.values), np.radians(df.dec.values)
        c = np.sin(d0) * np.sin(de) + np.cos(d0) * np.cos(de) * np.cos(ra - r0)
        return np.degrees(np.c_[np.cos(de) * np.sin(ra - r0) / c, (np.cos(d0) * np.sin(de) - np.sin(d0) * np.cos(de) * np.cos(ra - r0)) / c]) * 3600
    pa, pb = tp(a), tp(b); t = cKDTree(pb)
    dt = (b.mjd.iloc[0] - a.mjd.iloc[0])  # days
    lo, hi = 0.12 * dt * 3600, 0.45 * dt * 3600  # main-belt-like rate window 0.12-0.45 deg/day, in arcsec
    I = t.query_ball_point(pa, hi)
    ii = np.repeat(np.arange(len(pa)), [len(x) for x in I]); jj = np.concatenate([np.array(x, int) for x in I])
    v = pb[jj] - pa[ii]; s = np.hypot(v[:, 0], v[:, 1]); p = np.degrees(np.arctan2(v[:, 0], v[:, 1])) % 360
    inr = (s >= lo) & (s <= hi); w = inr & (p >= 240) & (p <= 330); eb = inr & (p >= 60) & (p <= 150)
    n1 = (a.ndet.values[ii] == 1) & (b.ndet.values[jj] == 1)
    rows.append(dict(expA=A, expB=B, dt_min=round((b.mjd.iloc[0] - a.mjd.iloc[0]) * 1440, 2), nA=len(a), nB=len(b),
                     ndet1_A=int((a.ndet == 1).sum()), ndet1_B=int((b.ndet == 1).sum()),
                     west=int(w.sum()), east=int(eb.sum()), excess_all=int(w.sum() - eb.sum()),
                     west_ndet1=int((w & n1).sum()), east_ndet1=int((eb & n1).sum()),
                     ndet1_pairs_anydir=int((inr & n1).sum()), ndet1_pairs_control=ctrl(a, b, pa, pb, lo, hi),
                     filtA=A.split("_")[4] if A.startswith("c4d") else "", night=A[4:10]))
    print(rows[-1], flush=True)
out = ROOT / "results/pipeline/g1/survey.csv"; out.parent.mkdir(parents=True, exist_ok=True)
old = pd.read_csv(out) if out.exists() else pd.DataFrame()
pd.concat([old, pd.DataFrame(rows)]).drop_duplicates(["expA", "expB"], keep="last").to_csv(out, index=False)
