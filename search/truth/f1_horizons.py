"""Truth-only prep (no linkages needed): Horizons W84 topocentric astrometric position, V, rates and 3-sigma plane-of-sky
uncertainty of every F1 candidate (the 1225 designations sb_ident placed in the F1 2.4-deg box on any of the 5 nights) at the
midpoint (mjd + exptime/2, G2) of each of the 23 F1 exposures.  One request per object, serial, cached (jplclient).
Output: results/truth/F1/ephemerides.csv ; failures in results/truth/F1/ephemerides_failed.csv.  Run 2026-11-01."""
import sys, os, glob
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd, horizons
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv").sort_values("mjd").reset_index(drop=True)
jds = ex.mjd.values + 2400000.5 + ex.exptime.values / 86400 / 2
obj = pd.concat([pd.read_csv(f, dtype={"number": str}) for f in sorted(glob.glob(f"{D}/g4/F1_2014-04-2?.csv"))]).drop_duplicates("raw_name")
obj["number"] = obj.number.fillna("").replace("nan", ""); obj["provisional"] = obj.provisional.fillna("")
print(len(obj), "candidates", flush=True)
rows, fails = [], []
for k, (_, o) in enumerate(obj.iterrows()):
    cmd = f"{o.number};" if o.number else f"DES={o.provisional};"
    eph, m = horizons.ephem(cmd, list(jds))
    if eph is None or len(eph) != len(jds):
        fails.append(dict(raw_name=o.raw_name, command=cmd, status=m.get("status"), error=(m.get("error") or "")[:200])); continue
    eph = eph.sort_values("jd").reset_index(drop=True)
    e = pd.DataFrame(dict(designation=o.raw_name, number=o.number, provisional=o.provisional, exposure=ex.exposure.values, expnum=ex.expnum.values,
                          jd_utc=eph.jd.values, ra=eph.ra.values, dec=eph.dec.values, V=eph.V.values, ra_rate_arcsec_h=eph.ra_rate.values,
                          dec_rate_arcsec_h=eph.dec_rate.values, ra3s_arcsec=eph.ra3s.values, dec3s_arcsec=eph.dec3s.values,
                          delta_au=eph["delta"].values, r_au=eph["r"].values))
    rows.append(e)
    if k % 50 == 0:
        print(k, len(rows), len(fails), flush=True)
pd.concat(rows).to_csv(f"{R}/ephemerides.csv", index=False)
pd.DataFrame(fails, columns=["raw_name", "command", "status", "error"]).to_csv(f"{R}/ephemerides_failed.csv", index=False)
print("done", len(rows), "objects;", len(fails), "failed", flush=True)
