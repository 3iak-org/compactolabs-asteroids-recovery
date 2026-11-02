#!/usr/bin/env python
"""ADES PSV + linkage_summary.csv for one null realisation, in the format the frozen fit_orbits.py reads (same header, same
columns as search/pipeline/write_linkages.py). obsTime is the NULL time of each detection (the one the linker saw).

    write_null_psv.py --run perm_13024 [--runs results/null/runs] [--data data/m1/null] --out <dir>
"""
import argparse, pathlib
import numpy as np, pandas as pd
from astropy.time import Time
ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--runs", default="results/null/runs")
ap.add_argument("--data", default="data/m1/null"); ap.add_argument("--out", required=True); a = ap.parse_args()
O = pathlib.Path(a.out); O.mkdir(parents=True, exist_ok=True)
dets = pd.read_csv(pathlib.Path(a.data) / a.run / "dets.csv", dtype={"measid": str})
L = pd.read_csv(pathlib.Path(a.runs) / a.run / "linkage_dets.csv", dtype={"measid": str})[["linkage_id", "measid"]].merge(dets, on="measid", how="left")
assert L.ra.notna().all()
L = L.sort_values(["linkage_id", "mjd_mid", "measid"])
g = L.groupby("linkage_id")
S = pd.DataFrame({"n_det": g.size(), "n_nights": g.apply(lambda x: np.floor(x.mjd_mid - (4.7204 + 12) / 24).nunique()), "arc_days": g.mjd_mid.max() - g.mjd_mid.min()})
S["flags"] = ""
S.to_csv(O / "linkage_summary.csv")
t = Time(L.mjd_mid.values, format="mjd", scale="utc").isot
hdr = ["# version=2017", "# observatory", "! mpcCode W84", "# submitter", "! name asteroids-m1 comp-null (NULL data: not real observations)",
       "# telescope", "! aperture 4.0", "! design Reflector", "! detector CCD", "# comment", "! line NULL-REALISATION times: not for analysis"]
lines = hdr + ["trkSub|mode|stn|obsTime|ra|dec|rmsRA|rmsDec|astCat|mag|band|remarks"]
for lid, ti, r in zip(L.linkage_id, t, L.itertuples()):
    lines.append(f"{lid}|CCD|W84|{ti}Z|{r.ra:.9f}|{r.dec:.9f}|{r.sig_ra:.4f}|{r.sig_dec:.4f}|Gaia2|{r.mag_auto:.3f}|{r.band}|{r.measid}")
(O / "observations.psv").write_text("\n".join(lines) + "\n")
print(len(S), "linkages", len(L), "rows")
