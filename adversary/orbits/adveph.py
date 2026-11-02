"""Adversary's own astrometric ephemeris (two-body, light time, W84 topocentric, astropy builtin Earth)."""
import os, sys, warnings
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advlib as A
warnings.filterwarnings("ignore")
from astropy.utils import iers
iers.conf.auto_download = False
from astropy.time import Time
from astropy.coordinates import EarthLocation, get_body_barycentric, solar_system_ephemeris
import astropy.units as u

C_AUD = 173.1446326846693
RE_KM = 6378.137
AU_KM = 149597870.7
lon = np.radians(289.19358); rc, rs = 0.865572, -0.499793
ce, se = np.cos(A.OBL), np.sin(A.OBL)


def eq2ecl(v):
    return np.stack([v[..., 0], ce * v[..., 1] + se * v[..., 2], -se * v[..., 1] + ce * v[..., 2]], -1)


def ecl2eq(v):
    return np.stack([v[..., 0], ce * v[..., 1] - se * v[..., 2], se * v[..., 1] + ce * v[..., 2]], -1)


def read_psv(path):
    rows = [l.rstrip("\n").split("|") for l in open(path) if not l.startswith(("#", "!"))]
    hdr = rows[0]
    df = pd.DataFrame(rows[1:], columns=hdr)
    for c in ("ra", "dec", "rmsRA", "rmsDec"):
        df[c] = df[c].astype(float)
    return df


def observer(times_utc):
    t = Time(list(times_utc), format="isot", scale="utc")
    loc = EarthLocation.from_geocentric(*(np.array([rc * np.cos(lon), rc * np.sin(lon), rs]) * RE_KM) * u.km)
    # exact geocentric cartesian from parallax constants: x,y in equatorial plane, z along axis
    with solar_system_ephemeris.set("builtin"):
        e = get_body_barycentric("earth", t).xyz.to(u.au).value.T
        s = get_body_barycentric("sun", t).xyz.to(u.au).value.T
    g, _ = loc.get_gcrs_posvel(t)
    g = g.xyz.to(u.au).value.T
    return eq2ecl(e - s + g), t.tdb.mjd


def radec(X, te, robs, ttdb):
    """X (n,6) at te -> RA, Dec (rad) arrays (n, m) at the m observation times (light time)."""
    n, m = len(X), len(ttdb)
    ra = np.empty((n, m)); de = np.empty((n, m))
    for k in range(m):
        tau = np.zeros(n)
        for _ in range(4):
            r = A.kepler_prop(X, ttdb[k] - tau - te)[:, :3]
            rho = r - robs[k]
            tau = np.linalg.norm(rho, axis=1) / C_AUD
        q = ecl2eq(rho)
        ra[:, k] = np.arctan2(q[:, 1], q[:, 0])
        de[:, k] = np.arcsin(q[:, 2] / np.linalg.norm(q, axis=1))
    return ra, de


def resid(X, te, ob):
    ra, de = radec(X, te, ob["robs"], ob["tdb"])
    dra = ((ra - ob["ra"] + np.pi) % (2 * np.pi) - np.pi) * np.cos(ob["dec"]) * 206264.806 / ob["sra"]
    dde = (de - ob["dec"]) * 206264.806 / ob["sde"]
    return np.hstack([dra, dde])  # (n, 2m) normalised residuals


