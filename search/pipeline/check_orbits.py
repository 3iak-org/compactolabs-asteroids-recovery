#!/usr/bin/env python
"""Certificate check for findorb.csv: recompute each linkage's residuals from the reported elements with
an independent two-body ephemeris (shares no code with find_orb), and compare with fo's rms.

    check_orbits.py --orbits findorb.csv --psv observations.psv --out check.csv

Model: Keplerian heliocentric orbit (k = 0.01720209895, ecliptic & mean equinox J2000), propagated from
the element epoch (TT) to each observation's TT minus light time (3 iterations); observer = DE440 Earth
(earth_vectors.earth_helio) + W84 geocentric site (MPC parallax constants rho cos phi' = 0.865572,
rho sin phi' = -0.499793, lon 289.19358 E) rotated ITRS->GCRS by astropy; astrometric RA/Dec (no
aberration, no deflection). The rms is over the observations fo used (its excluded_obsTimes are
left out, as in fo's own rms); the all-observation rms is reported beside it. Neglected: planetary perturbations (fo reports "unperturbed" for these arcs),
TDB-TT (<2 ms). A converged orbit whose recomputed rms differs from fo's by more than 0.05" (or 3x) is
flagged in the output: that would mean a frame, epoch or time-scale mismatch in how the elements are reported.
"""
import argparse, sys, pathlib, numpy as np, pandas as pd
from astropy.time import Time
from astropy.coordinates import EarthLocation
import astropy.units as u
from astropy.utils import iers
iers.conf.auto_download = False
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from earth_vectors import earth_helio

K = 0.01720209895; C_AUD = 173.1446326846693; AU = 149597870.7
EPS = np.radians(84381.448 / 3600)
EQ_FROM_ECL = np.array([[1, 0, 0], [0, np.cos(EPS), -np.sin(EPS)], [0, np.sin(EPS), np.cos(EPS)]])

def kepler_state(a, e, i, node, w, M0, t0, t):
    n = K / a ** 1.5; M = np.radians(M0) + n * (t - t0)
    E = M.copy()
    for _ in range(50):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    x, y = a * (np.cos(E) - e), a * np.sqrt(1 - e * e) * np.sin(E)
    i, node, w = map(np.radians, (i, node, w))
    cO, sO, ci, si, cw, sw = np.cos(node), np.sin(node), np.cos(i), np.sin(i), np.cos(w), np.sin(w)
    P = np.array([cO * cw - sO * sw * ci, sO * cw + cO * sw * ci, sw * si])
    Q = np.array([-cO * sw - sO * cw * ci, -sO * sw + cO * cw * ci, cw * si])
    return np.outer(x, P) + np.outer(y, Q)  # ecliptic, AU

def site_gcrs_au(t):
    R = 6378.137; lon = np.radians(289.19358)
    loc = EarthLocation.from_geocentric(0.865572 * R * np.cos(lon) * u.km, 0.865572 * R * np.sin(lon) * u.km, -0.499793 * R * u.km)
    p, _ = loc.get_gcrs_posvel(t)
    return p.xyz.to(u.km).value.T / AU  # equatorial (GCRS ~ ICRF axes)

ap = argparse.ArgumentParser(); ap.add_argument("--orbits", required=True); ap.add_argument("--psv", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
orb = pd.read_csv(a.orbits)
rows = [l.split("|") for l in open(a.psv).read().splitlines() if l and not l.startswith(("#", "!", "trkSub|"))]
obs = pd.DataFrame(rows).iloc[:, [0, 3, 4, 5]]; obs.columns = ["linkage_id", "obsTime", "ra", "dec"]
obs[["ra", "dec"]] = obs[["ra", "dec"]].astype(float)
out = []
for _, o in orb.iterrows():
    ob = obs[obs.linkage_id == o.linkage_id]
    if not np.isfinite(o.a) or len(ob) == 0:
        out.append({"linkage_id": o.linkage_id, "check_rms_arcsec": np.nan, "fo_rms_arcsec": o.rms_arcsec, "check_flag": "no-elements"}); continue
    t = Time(list(ob.obsTime.str.rstrip("Z")), format="isot", scale="utc")
    tt = t.tt.jd; t0 = o.epoch_mjd_tt + 2400000.5
    pe, _ = earth_helio(tt)  # ecliptic km, at TT~TDB
    obsv = EQ_FROM_ECL @ (pe.T / AU) + site_gcrs_au(t).T  # equatorial AU, (3, n)
    tau = np.zeros(len(tt))
    for _ in range(3):
        r = EQ_FROM_ECL @ kepler_state(o.a, o.e, o.i, o.node, o.argperi, o.M, t0, tt - tau).T
        rho = r - obsv; tau = np.linalg.norm(rho, axis=0) / C_AUD
    ra = np.degrees(np.arctan2(rho[1], rho[0])) % 360; de = np.degrees(np.arcsin(rho[2] / np.linalg.norm(rho, axis=0)))
    dra = ((ob.ra.values - ra + 180) % 360 - 180) * np.cos(np.radians(de)) * 3600; dde = (ob.dec.values - de) * 3600
    ex = set(str(o.get("excluded_obsTimes", "")).split(";")) - {"", "nan"}
    used = ~ob.obsTime.isin(ex).values
    rms_all = float(np.sqrt(np.mean(np.r_[dra, dde] ** 2)))
    rms = float(np.sqrt(np.mean(np.r_[dra[used], dde[used]] ** 2)))  # same observations fo's rms uses
    bad = o.converged == 1 and abs(rms - o.rms_arcsec) > max(0.05, 2 * o.rms_arcsec)
    out.append({"linkage_id": o.linkage_id, "check_rms_arcsec": rms, "fo_rms_arcsec": o.rms_arcsec, "converged": o.converged,
                "check_rms_all_obs_arcsec": rms_all, "n_excluded_by_fo": int((~used).sum()),
                "max_resid_used_arcsec": float(np.max(np.hypot(dra[used], dde[used]))), "check_flag": "MISMATCH" if bad else ""})
df = pd.DataFrame(out); df.to_csv(a.out, index=False)
c = df[df.converged == 1]
print(f"{len(df)} linkages; converged {len(c)}; mismatches {int((df.check_flag=='MISMATCH').sum())}; "
      f"median check rms {c.check_rms_arcsec.median():.4f}\" vs fo {c.fo_rms_arcsec.median():.4f}\"; "
      f"median |diff| {np.median(np.abs(c.check_rms_arcsec - c.fo_rms_arcsec)):.4f}\"")
