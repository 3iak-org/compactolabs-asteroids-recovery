"""G2 replicate on a LONG exposure: one 300 s VR exposure of 2014-04-30 (nsc_dr2.exposure), outside the candidate fields.
Writes fields/L1_exposures.csv, pulls its meas, then runs sb_ident (unsplit, vmag-lim 20.5: few objects, so no split
needed) for the object list."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd, nsc, sbident
D = "~/dev/projects/asteroids/data/m1/truth"
name = "c4d_140430_010027_ooi_VR"
ex = nsc.query(f"select exposure, expnum, ra, dec, dateobs, mjd, filter, exptime, depth95, nchips from nsc_dr2.exposure where exposure like '{name}%'", tag="G2 L1 exposure")
print(ex.T)
ex = ex.iloc[[0]].copy(); ex["night"] = "2014-04-29"
ex.to_csv(f"{D}/fields/L1_exposures.csv", index=False)
m = nsc.query(f"select measid, objectid, exposure, ccdnum, filter, mjd, x, y, ra, raerr, dec, decerr, mag_auto, magerr_auto, class_star, fwhm, flags from nsc_dr2.meas where exposure='{ex.exposure.iloc[0]}'", tag="G2 L1 meas")
os.makedirs(f"{D}/meas", exist_ok=True); m.to_csv(f"{D}/meas/L1.csv.gz", index=False); print(len(m), "meas rows")
r = ex.iloc[0]
df, meta = sbident.query(r.mjd + 2400000.5 + r.exptime / 2 / 86400, r.ra, r.dec, hw=1.2, vlim=20.5, retries=4)
print({k: meta.get(k) for k in ("status", "attempts", "seconds", "n")})
if df is not None: df[df.number != ""].to_csv(f"{D}/g2_objects_L1.csv", index=False)
