#!/usr/bin/env python
"""Write results/pipeline/field/<block_id>/exposures.csv for a block of DECam pointings around a centre field.

    make_block.py <block_id> <centre_ra> <centre_dec> <first_night> <last_night> <n_pointings> <filter> <exptime>

Pointings = friends-of-friends groups (0.2 deg linking) of the exposures (data/m1/pipeline/tap/
exposures_c4d_ecliptic.csv) taken in [first, last] nights with the given filter and exposure time; a group
qualifies if it has exposures on >= 3 nights. The block is the n_pointings qualifying groups whose median centres
are nearest the centre (the centre field itself first). The 2014-04 DECam NEO Survey tiling is hexagonal
(rows ~1 deg apart, alternate rows offset ~1.6 deg in RA), so "3x3" = the centre and its 8 nearest pointings.
Columns: as make_field.py's exposures.csv (NSC values verbatim, night, proposal from the cached archive
listing) plus `pointing` (P0 = centre, then by distance), pointing_ra, pointing_dec, pointing_sep_deg.
"""
import sys, json, pathlib, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = pathlib.Path(__file__).resolve().parents[2]; DATA = pathlib.Path("~/dev/projects/asteroids/data/m1/pipeline")
bid, ra0, de0, n0, n1, npt, flt, et = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5], int(sys.argv[6]), sys.argv[7], float(sys.argv[8])
raw = pd.read_csv(DATA / "tap/exposures_c4d_ecliptic.csv", dtype=str, keep_default_na=False)
e = pd.read_csv(DATA / "tap/exposures_c4d_ecliptic.csv"); assert (raw.exposure == e.exposure).all()
e["night"] = pd.to_datetime(e.mjd - (4.7204 + 12) / 24 + 2400000.5 - 2440587.5, unit="D").dt.strftime("%Y-%m-%d")
w = e[(e.night >= n0) & (e.night <= n1) & (e["filter"] == flt) & (e.exptime == et)].copy()
xyz = np.c_[np.cos(np.radians(w.dec)) * np.cos(np.radians(w.ra)), np.cos(np.radians(w.dec)) * np.sin(np.radians(w.ra)), np.sin(np.radians(w.dec))]
pr = cKDTree(xyz).query_pairs(np.radians(0.2), output_type="ndarray"); n = len(w)
w["grp"] = connected_components(coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(n, n)), directed=False)[1]
g = w.groupby("grp").agg(ra=("ra", "median"), dec=("dec", "median"), nights=("night", "nunique"), nexp=("exposure", "size"))
g = g[g.nights >= 3].copy()
g["sep"] = np.degrees(np.arccos(np.clip(np.sin(np.radians(de0)) * np.sin(np.radians(g.dec)) + np.cos(np.radians(de0)) * np.cos(np.radians(g.dec)) * np.cos(np.radians(g.ra - ra0)), -1, 1)))
g = g.sort_values("sep").head(npt); g["pointing"] = [f"P{k}" for k in range(len(g))]
assert g.sep.iloc[0] < 0.2, "centre field not found"
x = w[w.grp.isin(g.index)].copy()
x = x.join(g[["pointing", "ra", "dec", "sep"]].rename(columns={"ra": "pointing_ra", "dec": "pointing_dec", "sep": "pointing_sep_deg"}), on="grp")
prop, cal = {}, {}
for night in sorted(x.night.unique()):
    f = DATA / f"archive/archive_{night}.json"
    assert f.exists(), f"archive listing for {night} not cached; run make_field.py for that night first"
    for rec in json.loads(f.read_text())[1:]:
        b = rec["archive_filename"].rsplit("/", 1)[-1].replace(".fits.fz", ""); prop[b] = rec.get("proposal"); cal[b] = rec.get("caldat")
x["proposal"] = x.exposure.map(prop).fillna(""); x["archive_caldat"] = x.exposure.map(cal).fillna("")
assert ((x.archive_caldat == "") | (x.archive_caldat == x.night)).all()
cols = ["exposure", "expnum", "mjd", "dateobs", "exptime", "filter", "ra", "dec", "depth95", "depth10sig", "fwhm", "airmass",
        "nmeas", "nchips", "ngaiamatch", "rarms", "decrms", "elat", "glat"]
out = raw.loc[x.index, cols].copy()
for c in ("night", "proposal", "archive_caldat", "pointing"):
    out[c] = x[c].values
for c in ("pointing_ra", "pointing_dec", "pointing_sep_deg"):
    out[c] = x[c].round(4).values
out = out.assign(_m=x.mjd.values).sort_values(["pointing", "_m"]).drop(columns="_m")
d = ROOT / "results/pipeline/field" / bid; d.mkdir(parents=True, exist_ok=True)
out.to_csv(d / "exposures.csv", index=False)
chk = pd.read_csv(d / "exposures.csv", dtype=str).set_index("exposure").mjd
assert (chk == raw.set_index("exposure").loc[chk.index].mjd).all()
summ = x.groupby("pointing").agg(ra=("pointing_ra", "first"), dec=("pointing_dec", "first"), sep_deg=("pointing_sep_deg", "first"),
                                 nexp=("exposure", "size"), nights=("night", "nunique"),
                                 per_night=("night", lambda s: ",".join(f"{k}:{v}" for k, v in s.value_counts().sort_index().items())),
                                 nmeas=("nmeas", "sum"), proposals=("proposal", lambda s: ",".join(sorted(set(s) - {""}))))
summ.round(4).to_csv(d / "pointings.csv")
print(summ.to_string()); print("total exposures", len(out), "nmeas", int(x.nmeas.sum()), "missing proposal", int((x.proposal == "").sum()))
