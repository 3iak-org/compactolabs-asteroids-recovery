#!/usr/bin/env python
"""Pull nsc_dr2.meas for every exposure of the chosen field with the frozen query, one sync request at a
time via tap.py, and write the detection manifest.

    fetch_field.py --config results/pipeline/config/pipeline.json [--execute]

Without --execute (default) it only writes the per-exposure .adql files and prints what it would run.
--execute refuses unless pipeline.json has "field" and "release" (the lead's release message) set.
Frozen query (identical in form to the gate query g1_measall_*.adql, which these columns were tested on):
  SELECT m.measid, m.objectid, m.exposure, m.ccdnum, m.mjd, m.ra, m.dec, m.raerr, m.decerr, m.mag_auto,
         m.magerr_auto, m.fwhm, m.class_star, m.flags, o.ndet, o.deltamjd
  FROM nsc_dr2.meas AS m LEFT OUTER JOIN nsc_dr2.object AS o ON m.objectid = o.id
  WHERE m.exposure = '<exposure>'
Certificate: every exposure's row count must equal nsc_dr2.exposure.nmeas from exposures.csv (true for
all gate exposures); a mismatch is recorded in the manifest and stops the run.
Output: results/pipeline/detections/manifest.csv (exposure, query, rows, nmeas, sha256, run_utc);
data in data/m1/pipeline/tap/meas_<exposure>.csv.
"""
import argparse, json, pathlib, subprocess, sys
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[2]; PY = "~/dev/projects/asteroids/.venv/bin/python"
TEMPLATE = """SELECT m.measid, m.objectid, m.exposure, m.ccdnum, m.mjd, m.ra, m.dec, m.raerr, m.decerr, m.mag_auto, m.magerr_auto, m.fwhm, m.class_star, m.flags, o.ndet, o.deltamjd
FROM nsc_dr2.meas AS m LEFT OUTER JOIN nsc_dr2.object AS o ON m.objectid = o.id
WHERE m.exposure = '{exposure}'
"""
ap = argparse.ArgumentParser(); ap.add_argument("--config", required=True); ap.add_argument("--execute", action="store_true")
a = ap.parse_args(); cfg = json.load(open(a.config))
field = cfg.get("field")
if a.execute and not (field and cfg.get("release")):
    sys.exit("refusing: pipeline.json must name 'field' and 'release' before the full pull")
fields = [field] if field else sorted(p.name for p in (ROOT / "results/pipeline/field").iterdir()
                                      if p.is_dir() and "REJECTED" not in (p / "README.md").read_text()[:200])
for f in fields:
    ex = pd.read_csv(ROOT / "results/pipeline/field" / f / "exposures.csv")
    for e in ex.exposure:
        (ROOT / f"search/pipeline/queries/meas_{e}.adql").write_text(TEMPLATE.format(exposure=e))
    print(f"{f}: {len(ex)} exposure queries written; expected rows {int(ex.nmeas.sum())}")
if not a.execute:
    sys.exit(0)
ex = pd.read_csv(ROOT / "results/pipeline/field" / field / "exposures.csv"); rows = []
for e, nmeas in zip(ex.exposure, ex.nmeas):
    subprocess.run([PY, str(ROOT / "search/pipeline/tap.py"), f"meas_{e}", "--timeout", "900"], check=True)
    pv = json.load(open(ROOT / f"results/pipeline/queries/meas_{e}.json"))
    rows.append({"exposure": e, "query": f"search/pipeline/queries/meas_{e}.adql", "rows": pv["rows"], "nmeas": int(nmeas),
                 "sha256": pv["sha256"], "run_utc": pv["run_utc"]})
    if pv["rows"] != nmeas:
        break
out = ROOT / "results/pipeline/detections"; out.mkdir(parents=True, exist_ok=True)
m = pd.DataFrame(rows); m.to_csv(out / "manifest.csv", index=False)
bad = m[m.rows != m.nmeas]
print(f"{len(m)} exposures, {int(m.rows.sum())} rows; row-count mismatches: {len(bad)}")
sys.exit(1 if len(bad) else 0)
