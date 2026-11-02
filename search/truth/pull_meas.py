"""Pull nsc_dr2.meas for every exposure of a candidate field (exposures.csv from comp-recovery, copied to
data/m1/truth/fields/<F>_exposures.csv).  Output: data/m1/truth/meas/<F>.csv.gz (all exposures concatenated).
Query provenance (text, date, rows, sha256) is appended to results/truth/nsc_query_log.csv by nsc.query()."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd, nsc
D = "~/dev/projects/asteroids/data/m1/truth"
F = sys.argv[1]
ex = pd.read_csv(f"{D}/fields/{F}_exposures.csv")
parts = []
for e in ex.exposure:
    parts.append(nsc.query(f"select measid, objectid, exposure, ccdnum, filter, mjd, x, y, ra, raerr, dec, decerr, mag_auto, magerr_auto, class_star, fwhm, flags from nsc_dr2.meas where exposure='{e}'", tag=f"{F} meas"))
m = pd.concat(parts, ignore_index=True)
os.makedirs(f"{D}/meas", exist_ok=True)
m.to_csv(f"{D}/meas/{F}.csv.gz", index=False)
print(F, len(ex), "exposures", len(m), "rows")
