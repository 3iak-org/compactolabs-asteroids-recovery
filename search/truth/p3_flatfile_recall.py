"""How complete are the MPC flat files for this window?  All 302 pure-known linkages' detections matched against the flat-file rows
(ITF + UnnObs + NumObs + CmtObs, W84, 2014-04-21..28) vs the live get-obs API result for the same objects (mpc_getobs_confirmation.csv).
Answers: do the flat files contain the observations of KNOWN objects, so that 'no designated match' in the flat files is informative?"""
import os, numpy as np, pandas as pd
from scipy.spatial import cKDTree
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
O = pd.read_csv(f"{D}/mpc/mpc_W84_obs_window.csv.gz", low_memory=False)
C = pd.read_csv(f"{R}/linkage_classification.csv"); pk = C[C.final_class == "pure_known"]
dl = pd.read_csv(f"{R}/detection_features.csv", usecols=["linkage_id", "measid", "expnum"]); dl = dl[dl.linkage_id.isin(pk.linkage_id)]
M = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "ra", "dec", "mjd"]); dl = dl.merge(M, on="measid")
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv").set_index("expnum"); dl["tmid"] = dl.mjd + dl.expnum.map(ex.exptime) / 86400 / 2
k = np.cos(np.radians(-11.4)); T = np.c_[O.mjd.values * 86400.0, O.ra.values * k * 3600, O.dec.values * 3600]; tree = cKDTree(T)
q = np.c_[dl.tmid.values * 86400.0, dl.ra.values * k * 3600, dl.dec.values * 3600]
cand = tree.query_ball_point(q, r=40.0)
src = []
for i, js in enumerate(cand):
    best = None
    for j in js:
        dt = abs(T[j, 0] - q[i, 0]); dd = np.hypot((O.ra.values[j] - dl.ra.values[i]) * np.cos(np.radians(dl.dec.values[i])), O.dec.values[j] - dl.dec.values[i]) * 3600
        if dt <= 3 and dd <= 1.5 and (best is None or dd < best[0]): best = (dd, O.source.values[j])
    src.append(best[1] if best else "")
dl["flat_source"] = src
dl = dl.merge(pk[["linkage_id", "top_object"]], on="linkage_id")
live = pd.read_csv(f"{R}/mpc_getobs_confirmation.csv").set_index("designation")
g = dl.groupby("top_object").agg(n=("measid", "size"), flat=("flat_source", lambda s: int((s != "").sum())), unn=("flat_source", lambda s: int((s == "UnnObs").sum())), num=("flat_source", lambda s: int((s == "NumObs").sum())), itf=("flat_source", lambda s: int((s == "ITF").sum())))
g = g.join(live[["our_in_mpc"]]); g["numbered"] = g.index.str.match(r"^\d")
g.to_csv(f"{R}/flatfile_recall.csv")
for nm, s in (("numbered", g[g.numbered]), ("unnumbered", g[~g.numbered])):
    print(nm, "objects", len(s), "detections", int(s.n.sum()), "| live API confirms", int(s.our_in_mpc.sum()), "| flat files match", int(s.flat.sum()), "(UnnObs", int(s.unn.sum()), "NumObs", int(s.num.sum()), "ITF", int(s.itf.sum()), ")")
