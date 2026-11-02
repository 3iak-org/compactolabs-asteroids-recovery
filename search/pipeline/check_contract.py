#!/usr/bin/env python
"""Independent check of the frozen contract files against the RAW TAP pulls (not against dets.csv or any
heliolinx file), so the whole chain select_dets -> make_tracklets -> heliolinc -> write_linkages is closed.

    check_contract.py --linkages results/pipeline/linkages --exposures <exposures.csv> --meas <meas_*.csv ...>

Checks, for every PSV row:
  1. linkages.csv and observations.psv list the same (linkage_id, measid) pairs, one row each;
  2. the measid exists in the raw nsc_dr2.meas pull, and passes the frozen input rule (ndet<=5, deltamjd<0.5);
  3. PSV ra/dec equal the raw values (|d| < 1e-8 deg), mag equals mag_auto to 1e-3, rmsRA/rmsDec equal raerr/decerr;
  4. PSV obsTime - raw mjd == exptime/2 (start convention) to <= 0.6 ms (PSV obsTime is rounded to 1 ms);
  5. every linkage has >= 3 distinct nights and no exposure twice.
Exits 1 on any failure. Prints counts.
"""
import argparse, json, sys
import numpy as np, pandas as pd
from astropy.time import Time

ap = argparse.ArgumentParser(); ap.add_argument("--linkages", required=True); ap.add_argument("--exposures", required=True)
ap.add_argument("--meas", nargs="+", required=True); a = ap.parse_args()
lk = pd.read_csv(f"{a.linkages}/linkages.csv", dtype=str)
rows = [l.rstrip("\n").split("|") for l in open(f"{a.linkages}/observations.psv") if l[0] not in "#!"]
psv = pd.DataFrame(rows[1:], columns=rows[0])
ex = pd.read_csv(a.exposures, dtype={"exposure": str}).set_index("exposure")
raw = pd.concat([pd.read_csv(f, dtype={"measid": str, "exposure": str}) for f in a.meas]).set_index("measid")
fail = {}
def check(name, bad):
    n = int(np.sum(bad)); fail[name] = n
check("pairs_differ", len(lk) != len(psv) or (set(zip(lk.linkage_id, lk.measid)) != set(zip(psv.trkSub, psv.remarks))))
check("duplicate_measid", psv.remarks.duplicated())
inraw = psv.remarks.isin(raw.index); check("measid_not_in_raw", ~inraw)
r = raw.loc[psv.remarks[inraw]]; p = psv[inraw]
check("fails_input_rule", ~((r.ndet <= 5) & (r.deltamjd < 0.5)).values)
check("ra_mismatch", np.abs(p.ra.astype(float).values - r.ra.values) >= 1e-8)
check("dec_mismatch", np.abs(p.dec.astype(float).values - r.dec.values) >= 1e-8)
check("mag_mismatch", np.abs(p.mag.astype(float).values - r.mag_auto.values) > 6e-4)
check("rms_mismatch", (np.abs(p.rmsRA.astype(float).values - r.raerr.values) > 6e-5) | (np.abs(p.rmsDec.astype(float).values - r.decerr.values) > 6e-5))
t = Time([s.rstrip("Z") for s in p.obsTime], format="isot", scale="utc").mjd
dt = (t - r.mjd.values) * 86400 - r.exposure.map(ex.exptime).values / 2
check("obstime_not_start_plus_half_exptime", np.abs(dt) > 6e-4)  # PSV is rounded to 1 ms
psv["night"] = psv.remarks.map(raw.exposure).map(ex.night)
g = psv.groupby("trkSub")
check("linkage_lt_3_nights", g.night.nunique() < 3)
check("exposure_twice", g.remarks.apply(lambda s: raw.loc[s, "exposure"].duplicated().any()))
out = {"psv_rows": len(psv), "linkages": int(psv.trkSub.nunique()), "max_abs_obstime_offset_error_s": float(np.abs(dt).max()),
       "failures": fail, "ok": not any(fail.values())}
print(json.dumps(out, indent=1)); sys.exit(0 if out["ok"] else 1)
