"""Phase 2 (3): are the 'no_known_label' linkages known objects whose ephemeris is simply poor (offset > match radius)?
For each non-pure linkage and each candidate (of the 1,225) within 1800" of its first detection: offset vector (detection - Horizons) at every
detection of the linkage; a real association with an orbit error has a near-constant offset (rms scatter about its mean < 1") much larger
than the label radius.  Reports the best candidate per linkage by scatter and the offset size."""
import os, numpy as np, pandas as pd
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
C = pd.read_csv(f"{R}/linkage_classes.csv"); unl = set(C.linkage_id[C.cls != "pure_known"])
dl = pd.read_csv(f"{R}/detection_features.csv", usecols=["linkage_id", "measid", "expnum"])
M = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "ra", "dec"]); dl = dl.merge(M, on="measid")
eph = pd.read_csv(f"{R}/ephemerides.csv", usecols=["designation", "expnum", "ra", "dec"])
E = {e: g.set_index("designation") for e, g in eph.groupby("expnum")}
def best(g):
    res = []
    d0 = g.iloc[0]; e0 = E[d0.expnum]; k = np.cos(np.radians(d0.dec))
    near = e0.index[np.hypot((e0.ra - d0.ra) * k * 3600, (e0.dec - d0.dec) * 3600) < 1800]
    for name in near:
        ox, oy = [], []
        for r in g.itertuples():
            e = E[r.expnum]
            ox.append((r.ra - e.ra[name]) * k * 3600); oy.append((r.dec - e.dec[name]) * 3600)
        ox, oy = np.array(ox), np.array(oy)
        res.append((float(np.sqrt(ox.var() + oy.var())), name, float(np.hypot(ox.mean(), oy.mean()))))
    return sorted(res)[:2]
rows = []
for lid in sorted(unl):
    g = dl[dl.linkage_id == lid].sort_values("expnum"); b = best(g)
    rows.append(dict(linkage_id=lid, best_candidate=b[0][1] if b else "", scatter_arcsec=b[0][0] if b else np.nan, offset_arcsec=b[0][2] if b else np.nan,
                     second_scatter=b[1][0] if len(b) > 1 else np.nan, n_det=len(g)))
O = pd.DataFrame(rows).merge(C[["linkage_id", "cls", "top_object", "n_labelled"]], on="linkage_id")
O["coherent_offset_match"] = (O.scatter_arcsec < 1.0)
O.to_csv(f"{R}/offset_match.csv", index=False)
print(O.groupby("cls").coherent_offset_match.agg(["sum", "size"]))
print(O[O.coherent_offset_match].sort_values("offset_arcsec").round(2).to_string())
print(O.scatter_arcsec.describe())
