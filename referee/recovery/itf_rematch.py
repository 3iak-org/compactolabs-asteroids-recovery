"""Referee's own ITF match (own obs80 parser, own matcher). Usage: python -I itf_rematch.py <lr> <itf_obs80> <out.csv>"""
import sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
LR, ITF, OUT = sys.argv[1:4]
def parse(fn):
    o = []
    for l in open(fn):
        if len(l.rstrip("\n")) < 80 or l[77:80] != "W84": continue
        try:
            y, mo, d = int(l[15:19]), int(l[20:22]), float(l[23:32])
            ra = (int(l[32:34]) + int(l[35:37]) / 60 + float(l[38:44]) / 3600) * 15
            dec = (-1 if l[44] == "-" else 1) * (int(l[45:47]) + int(l[48:50]) / 60 + float(l[51:56]) / 3600)
        except ValueError: continue
        mjd = pd.Timestamp(year=y, month=mo, day=1).to_julian_date() - 2400000.5 + d - 1
        o.append((l[5:12].strip(), mjd, ra, dec))
    return pd.DataFrame(o, columns=["trk", "mjd", "ra", "dec"])
I = parse(ITF); I = I[(I.ra > 205.5) & (I.ra < 209) & (I.dec > -13) & (I.dec < -9.8)]
L = [l.rstrip("\n").split("|") for l in open(f"{LR}/results/pipeline/linkages/observations.psv") if not l.startswith(("!", "#"))]
psv = pd.DataFrame([[x.strip() for x in r] for r in L[1:]], columns=[x.strip() for x in L[0]]).rename(columns={"trkSub": "lid", "obsTime": "t"})
psv["mjd"] = pd.to_datetime(psv.t.str.rstrip("Z")).map(lambda x: x.to_julian_date() - 2400000.5)
psv["ra"] = psv.ra.astype(float); psv["dec"] = psv.dec.astype(float)
cls = pd.read_csv(f"{LR}/results/truth/F1/linkage_classification.csv")[["linkage_id", "final_class"]]
P = psv.merge(cls, left_on="lid", right_on="linkage_id")
out = []
for c in (0.0, 30.0):  # real, and 30" displaced control
    cd = np.cos(np.deg2rad(-11.4))
    X = np.c_[I.ra * cd * 3600, I.dec * 3600, I.mjd * 86400 / 3 * 1.5]   # 3 s scaled to 1.5"
    T = cKDTree(X)
    Q = np.c_[(P.ra + c / 3600 / cd) * cd * 3600, P.dec * 3600, P.mjd * 86400 / 3 * 1.5]
    d, j = T.query(Q, distance_upper_bound=1.5 * np.sqrt(2))
    ok = np.isfinite(d)
    sep = np.where(ok, np.hypot(*(Q[:, :2] - X[np.minimum(j, len(X) - 1), :2]).T), np.nan)
    dt = np.where(ok, np.abs(P.mjd.values - I.mjd.values[np.minimum(j, len(X) - 1)]) * 86400, np.nan)
    m = ok & (sep <= 1.5) & (dt <= 3.0)
    P[f"m{int(c)}"] = m; P[f"trk{int(c)}"] = np.where(m, I.trk.values[np.minimum(j, len(X) - 1)], "")
g = P.groupby("lid").agg(cls=("final_class", "first"), n=("m0", "size"), nm=("m0", "sum"), nm_ctrl=("m30", "sum"),
                        ntrk=("trk0", lambda s: len(set(x for x in s if x))))
g.to_csv(OUT)
r = g[g.cls == "residue"]
print("residue linkages:", len(r), "| >=90% dets matched:", int((r.nm / r.n >= 0.9).sum()), "| any matched:", int((r.nm > 0).sum()),
      "| none:", list(r[r.nm == 0].index), "| control matches (all classes):", int(g.nm_ctrl.sum()))
print("ITF tracklet count per residue linkage:", r.ntrk.value_counts().sort_index().to_dict())
print("pure_known with any ITF match:", int((g[g.cls == 'pure_known'].nm > 0).sum()), "of", int((g.cls == 'pure_known').sum()))
