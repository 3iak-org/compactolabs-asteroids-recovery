#!/usr/bin/env python
"""Apply the frozen input rule and write heliolinx make_tracklets inputs.

    select_dets.py --config results/pipeline/config/pipeline.json --exposures <exposures.csv>
                   --meas <meas_*.csv ...> --out <dir> [--allow-missing deltamjd] [--provisional-time start|mid]

Inputs: meas CSVs (columns measid, mjd, ra, dec, mag_auto, ndet, and normally objectid, deltamjd, raerr,
        decerr, magerr_auto, exposure); exposures.csv as written by make_field.py (exptime, pointing).
Outputs in <dir>:
  dets.csv        heliolinx detection file: idx,mjd_mid_utc,ra,dec,mag,band,obscode,sigmag,sig_ra_arcsec,
                  sig_dec_arcsec,measid,exposure,ndet  (idx = integer row id; measid kept verbatim)
  colformat.txt   column map for make_tracklets (1-based)
  imgs.txt        one line per exposure: mjd_mid ra dec obscode
  selection.json  counts per exposure, ndet histogram of kept rows, rule parameters, time convention used
Time: obsTime = exposure midpoint. If config time.mjd_convention == "start", mid = mjd + exptime/2/86400;
if "mid", mid = mjd. If the config leaves it null, the run REFUSES unless --provisional-time is given, and
then every output is stamped PROVISIONAL (for preparing on gate data only).
"""
import argparse, json, pathlib, sys
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--config", required=True); ap.add_argument("--exposures", required=True)
ap.add_argument("--meas", nargs="+", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--allow-missing", nargs="*", default=[]); ap.add_argument("--provisional-time", choices=["start", "mid"])
a = ap.parse_args()
cfg = json.load(open(a.config)); sel = cfg["selection"]
conv = cfg["time"]["mjd_convention"]; provisional = False
if conv is None:
    if not a.provisional_time:
        sys.exit("time.mjd_convention is not set in the config; refusing (use --provisional-time only for prep)")
    conv, provisional = a.provisional_time, True
ex = pd.read_csv(a.exposures, dtype={"exposure": str}).set_index("exposure")
dfs = [pd.read_csv(f, dtype={"measid": str, "objectid": str, "exposure": str}) for f in a.meas]
for f, d in zip(a.meas, dfs):
    if "exposure" not in d:  # gate files lack it: recover from mjd via the exposure table
        m = dict(zip(ex.mjd.round(8), ex.index)); d["exposure"] = d.mjd.round(8).map(m)
        assert d.exposure.notna().all(), f"cannot map exposure for {f}"
m = pd.concat(dfs, ignore_index=True)
missing = [c for c in ("ndet", "deltamjd") if c not in m]
for c in missing:
    if c not in a.allow_missing:
        sys.exit(f"column {c} missing and not allowed missing")
n_in = m.groupby("exposure").size()
ok = np.isfinite(m.ra) & np.isfinite(m.dec) & np.isfinite(m.mjd)
nomatch = m.ndet.isna()
ok &= ~nomatch & (m.ndet <= sel["ndet_max"])
if "deltamjd" in m:
    ok &= m.deltamjd < sel["deltamjd_max"]
k = m[ok].copy()
exptime = k.exposure.map(ex.exptime).astype(float)
assert exptime.notna().all()
k["mjd_mid"] = k.mjd + (exptime / 2 / 86400 if conv == "start" else 0.0)
k["band"] = k.exposure.map(ex["filter"]).map(cfg["band_map"])
assert k.band.notna().all(), "band_map missing a filter"
k["obscode"] = cfg["obscode"]
floor = cfg["astrometry"]["floor_arcsec"]
def col(c, default=np.nan):
    return k[c].astype(float) if c in k else pd.Series(default, index=k.index)
k["sig_ra"] = np.hypot(col("raerr"), floor); k["sig_dec"] = np.hypot(col("decerr"), floor)
if "raerr" not in k:  # prep on gate files only: placeholder sigma, stamped in selection.json
    if "raerr" not in a.allow_missing:
        sys.exit("raerr/decerr missing")
    k["sig_ra"] = k["sig_dec"] = cfg["astrometry"]["prep_placeholder_sigma_arcsec"]
    missing.append("raerr(placeholder sigma)")
k["sigmag"] = col("magerr_auto")
k = k.sort_values(["mjd_mid", "measid"]).reset_index(drop=True)
k["idx"] = np.arange(len(k))
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
cols = ["idx", "mjd_mid", "ra", "dec", "mag_auto", "band", "obscode", "sigmag", "sig_ra", "sig_dec", "measid", "exposure", "ndet"]
k[cols].to_csv(out / "dets.csv", index=False, float_format="%.15g")  # %.12g rounded mjd to 1e-7 d (8.6 ms); caught by check_contract.py on run 1
# heliolinx parses every mapped column with std::stod, so an empty (NaN) cell aborts it: map SIGMAGCOL only
# when every kept row has a finite magnitude error.
cf = "IDCOL 1\nMJDCOL 2\nRACOL 3\nDECCOL 4\nMAGCOL 5\nBANDCOL 6\nOBSCODECOL 7\n"
if np.isfinite(k.sigmag).all():
    cf += "SIGMAGCOL 8\n"
(out / "colformat.txt").write_text(cf)
imgs = ex.loc[sorted(set(k.exposure))].copy()
imgs["mid"] = imgs.mjd + (imgs.exptime / 2 / 86400 if conv == "start" else 0.0)
with open(out / "imgs.txt", "w") as f:
    for e, r in imgs.sort_values("mid").iterrows():
        f.write(f"{r.mid:.8f} {r.ra:.6f} {r.dec:.6f} {cfg['obscode']}\n")
rep = {"rule": sel, "mjd_convention": conv, "provisional_time": provisional, "missing_columns_allowed": missing,
       "rows_in": int(len(m)), "rows_kept": int(len(k)), "no_object_match": int(nomatch.sum()),
       "per_exposure": {e: [int(n_in[e]), int((k.exposure == e).sum())] for e in n_in.index},
       "kept_ndet_hist": {int(i): int(v) for i, v in k.ndet.value_counts().sort_index().items()},
       "astrometric_floor_arcsec": floor}
(out / "selection.json").write_text(json.dumps(rep, indent=1) + "\n")
print(json.dumps({x: rep[x] for x in ("rows_in", "rows_kept", "no_object_match", "kept_ndet_hist", "provisional_time")}))
