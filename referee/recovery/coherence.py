"""Screen: does any catalogued object (referee's sb_ident sweep, no V cut, comets included) follow a residue
linkage at a near-constant offset?  Linear motion from the sweep epoch (sb_ident second-pass position + rate).
Usage: python -I coherence.py <lr> <sweep.csv> <sweep_jd_utc> <out.csv>"""
import sys, re, numpy as np, pandas as pd
LR, SW, JD0, OUT = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
def hms(s): h, m, x = s.split(":"); return (int(h) + int(m) / 60 + float(x) / 3600) * 15
def dms(s):
    m = re.match(r"^\s*([+-]?)(\d+)\s+(\d+)'([\d.]+)\"", s); g = -1 if m.group(1) == "-" else 1
    return g * (int(m.group(2)) + int(m.group(3)) / 60 + float(m.group(4)) / 3600)
S = pd.read_csv(SW); S["ra0"] = S.ra.map(hms); S["dec0"] = S.dec.map(dms)
L = [l.rstrip("\n").split("|") for l in open(f"{LR}/results/pipeline/linkages/observations.psv") if not l.startswith(("!", "#"))]
P = pd.DataFrame(L[1:], columns=L[0]); P["ra"] = P.ra.astype(float); P["dec"] = P.dec.astype(float)
P["jd"] = pd.to_datetime(P.obsTime.str.rstrip("Z")).map(lambda x: x.to_julian_date())
cls = pd.read_csv(f"{LR}/results/truth/F1/linkage_classification.csv").set_index("linkage_id").final_class
P = P[P.trkSub.map(cls).isin(["residue", "artifact"])]
team = set(pd.read_csv(f"{LR}/results/truth/F1/ephemerides.csv").designation.unique())
rows = []
for lid, g in P.groupby("trkSub"):
    dt = (g.jd.values - JD0) * 24  # hours
    for s in S.itertuples():
        cd = np.cos(np.deg2rad(s.dec0))
        pra = s.ra0 + float(s.rarate) * dt / 3600 / cd; pde = s.dec0 + float(s.decrate) * dt / 3600
        dx = (g.ra.values - pra) * cd * 3600; dy = (g.dec.values - pde) * 3600
        off = np.hypot(dx.mean(), dy.mean())
        if off > 3600: continue
        scat = np.hypot(dx - dx.mean(), dy - dy.mean()).max()
        # a straight-line extrapolation over up to ~3 d drifts; fit offset linear in time and report the residual too
        A = np.c_[np.ones_like(dt), dt]
        rx = dx - A @ np.linalg.lstsq(A, dx, rcond=None)[0]; ry = dy - A @ np.linalg.lstsq(A, dy, rcond=None)[0]
        drift = np.hypot(*(np.linalg.lstsq(A, np.c_[dx, dy], rcond=None)[0][1]))  # arcsec/h
        rows.append(dict(linkage=lid, cls=cls[lid], obj=s.name, in_team_list=any(s.name.strip() == t.strip() for t in team), V=s.V,
                         offset=off, max_scatter_const=scat, drift_arcsec_h=drift, max_resid_linear=np.hypot(rx, ry).max()))
R = pd.DataFrame(rows).sort_values(["linkage", "max_scatter_const"])
R.to_csv(OUT, index=False)
best = R.sort_values("max_scatter_const").groupby("linkage").head(1)
print("linkages screened:", P.trkSub.nunique(), "| pairs within 3600\":", len(R))
print(best.sort_values("max_scatter_const").head(25).to_string(index=False))
