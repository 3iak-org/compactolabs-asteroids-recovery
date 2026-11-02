"""Adversary's own two-body orbit fitter (no code shared with find_orb, OpenOrb or the team).

Method: attributable parametrisation p = (alpha, delta, alpha_dot, delta_dot, rho, rho_dot) at a
reference time t_ref (topocentric, W84), heliocentric two-body motion (universal-variable Kepler),
iterated light time, astrometric RA/Dec.  Initial values by a (rho, rho_dot) grid ("systematic
ranging"), then Levenberg-Marquardt on all six.  Prediction envelopes from samples of the
attributable-space covariance plus the rho profile.

Earth/Sun from astropy's built-in ERFA epv00 ephemeris; observatory W84 from the MPC parallax
constants (lon 289.19341, rho cos phi' 0.86474, rho sin phi' -0.50088).
"""
import numpy as np
from astropy.time import Time
from astropy.coordinates import EarthLocation, get_body_barycentric_posvel, solar_system_ephemeris
import astropy.units as u
from scipy.optimize import least_squares

GM = 2.959122082855911e-4      # AU^3/d^2 (k^2)
C_AUD = 173.1446326846693      # AU/day
AU_KM = 149597870.7
R_EARTH_KM = 6378.137
ARCSEC = np.pi / 180 / 3600

_lon = np.radians(289.19341)
W84 = EarthLocation.from_geocentric(R_EARTH_KM * 0.86474 * np.cos(_lon),
                                    R_EARTH_KM * 0.86474 * np.sin(_lon),
                                    R_EARTH_KM * -0.50088, unit=u.km)


def observer_helio(mjd_utc):
    """Heliocentric ICRS position and velocity of W84 (AU, AU/d) at UTC MJDs. Returns (pos, vel, mjd_tdb)."""
    t = Time(np.atleast_1d(mjd_utc), format='mjd', scale='utc')
    with solar_system_ephemeris.set('builtin'):
        pe, ve = get_body_barycentric_posvel('earth', t)
        ps, vs = get_body_barycentric_posvel('sun', t)
    g, gv = W84.get_gcrs_posvel(t)
    pos = (pe.xyz - ps.xyz + g.xyz).to(u.au).value.T
    vel = (ve.xyz - vs.xyz + gv.xyz).to(u.au / u.day).value.T
    return pos, vel, t.tdb.mjd


def stumpff(z):
    c = np.empty_like(z); s = np.empty_like(z)
    p = z > 1e-8; n = z < -1e-8; m = ~(p | n)
    sp = np.sqrt(z[p]); c[p] = (1 - np.cos(sp)) / z[p]; s[p] = (sp - np.sin(sp)) / sp ** 3
    sn = np.sqrt(-z[n]); c[n] = (np.cosh(sn) - 1) / (-z[n]); s[n] = (np.sinh(sn) - sn) / sn ** 3
    zz = z[m]; c[m] = 0.5 - zz / 24 + zz ** 2 / 720; s[m] = 1 / 6 - zz / 120 + zz ** 2 / 5040
    return c, s


def kepler(r0, v0, dt):
    """Propagate one state (3,) by an array of dt (days). Returns positions (n,3)."""
    dt = np.atleast_1d(dt).astype(float)
    r0n = np.linalg.norm(r0); vr0 = r0 @ v0 / r0n
    alpha = 2 / r0n - v0 @ v0 / GM
    sq = np.sqrt(GM)
    x = sq * abs(alpha) * dt if alpha > 0 else sq * dt / r0n
    for _ in range(50):
        z = alpha * x * x
        c, s = stumpff(z)
        f = r0n * vr0 / sq * x * x * c + (1 - alpha * r0n) * x ** 3 * s + r0n * x - sq * dt
        fp = r0n * vr0 / sq * x * (1 - alpha * x * x * s) + (1 - alpha * r0n) * x * x * c + r0n
        dx = f / fp
        x = x - dx
        if np.all(np.abs(dx) < 1e-12):
            break
    z = alpha * x * x
    c, s = stumpff(z)
    ff = 1 - x * x / r0n * c
    gg = dt - x ** 3 / sq * s
    return ff[:, None] * r0[None, :] + gg[:, None] * v0[None, :]


def unitvec(ra, dec):
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)


class Obs:
    """Observations at UTC MJDs with RA/Dec in degrees."""
    def __init__(self, mjd_utc, ra_deg, dec_deg, sigma_arcsec=0.1):
        self.mjd = np.asarray(mjd_utc, float)
        self.ra = np.radians(ra_deg); self.dec = np.radians(dec_deg)
        self.sig = np.broadcast_to(np.asarray(sigma_arcsec, float), self.mjd.shape) * ARCSEC
        self.R, self.V, self.tdb = observer_helio(self.mjd)


def state_from_attr(p, Rref, Vref):
    a, d, ad, dd, rho, rhod = p
    uv = unitvec(a, d)
    du_da = np.array([-np.cos(d) * np.sin(a), np.cos(d) * np.cos(a), 0.0])
    du_dd = np.array([-np.sin(d) * np.cos(a), -np.sin(d) * np.sin(a), np.cos(d)])
    udot = du_da * ad + du_dd * dd
    r = Rref + rho * uv
    v = Vref + rhod * uv + rho * udot
    return r, v


def predict(r, v, t_state_tdb, R_obs, t_obs_tdb):
    """Astrometric RA/Dec (rad) seen from R_obs at t_obs, object state (r,v) at t_state (TDB)."""
    lt = np.zeros(len(t_obs_tdb))
    for _ in range(3):
        pos = kepler(r, v, t_obs_tdb - lt - t_state_tdb)
        rel = pos - R_obs
        lt = np.linalg.norm(rel, axis=1) / C_AUD
    ra = np.arctan2(rel[:, 1], rel[:, 0]) % (2 * np.pi)
    dec = np.arcsin(rel[:, 2] / np.linalg.norm(rel, axis=1))
    return ra, dec


class Fit:
    def __init__(self, obs, tref_utc=None):
        self.o = obs
        self.tref = np.median(obs.mjd) if tref_utc is None else tref_utc
        R, V, tdb = observer_helio([self.tref])
        self.Rref, self.Vref, self.tref_tdb = R[0], V[0], tdb[0]

    def state(self, p):
        r, v = state_from_attr(p, self.Rref, self.Vref)
        return r, v, self.tref_tdb - p[4] / C_AUD

    def model(self, p, R=None, tdb=None):
        r, v, ts = self.state(p)
        R = self.o.R if R is None else R
        tdb = self.o.tdb if tdb is None else tdb
        return predict(r, v, ts, R, tdb)

    def resid(self, p):
        ra, dec = self.model(p)
        dra = ((ra - self.o.ra + np.pi) % (2 * np.pi) - np.pi) * np.cos(self.o.dec)
        ddec = dec - self.o.dec
        return np.concatenate([dra / self.o.sig, ddec / self.o.sig])

    def energy(self, p):
        r, v, _ = self.state(p)
        return 0.5 * v @ v - GM / np.linalg.norm(r)

    def attributable(self):
        o = self.o
        t = o.mjd - self.tref
        ra = np.unwrap(o.ra)
        A = np.vstack([np.ones_like(t), t, t * t]).T if np.ptp(t) > 0.5 else np.vstack([np.ones_like(t), t]).T
        ca = np.linalg.lstsq(A, ra, rcond=None)[0]
        cd = np.linalg.lstsq(A, o.dec, rcond=None)[0]
        return ca[0] % (2 * np.pi), cd[0], ca[1], cd[1]

    def fit(self, rho_grid=None, rhod_grid=None, nkeep=4):
        a, d, ad, dd = self.attributable()
        rho_grid = np.geomspace(0.05, 8, 70) if rho_grid is None else rho_grid
        rhod_grid = np.linspace(-0.03, 0.03, 25) if rhod_grid is None else rhod_grid
        cands = []
        for rho in rho_grid:
            for rhod in rhod_grid:
                p = np.array([a, d, ad, dd, rho, rhod])
                if self.energy(p) >= 0:
                    continue
                c2 = np.sum(self.resid(p) ** 2)
                cands.append((c2, p))
        cands.sort(key=lambda x: x[0])
        best = None
        tried = []
        for c2, p in cands:
            if any(abs(np.log(p[4] / q[4])) < 0.08 for q in tried):
                continue
            tried.append(p)
            try:
                res = least_squares(self.resid, p, method='lm', x_scale='jac', max_nfev=400)
            except Exception:
                continue
            if self.energy(res.x) < 0 and res.x[4] > 0 and (best is None or res.cost < best.cost):
                best = res
            if len(tried) >= nkeep:
                break
        self.res = best
        if best is None:
            return None
        self.p = best.x
        self.chi2 = 2 * best.cost
        J = best.jac
        try:
            self.cov = np.linalg.pinv(J.T @ J)
        except Exception:
            self.cov = None
        r = self.resid(self.p).reshape(2, -1) * self.o.sig / ARCSEC
        self.res_arcsec = np.hypot(r[0], r[1])
        self.rms = np.sqrt(np.mean(r ** 2))
        return self

    def profile(self, rhos):
        """chi2 of the best orbit at each fixed rho (other five free)."""
        out = []
        for rho in rhos:
            def rr(q):
                return self.resid(np.r_[q[:4], rho, q[4]])
            q0 = np.r_[self.p[:4], self.p[5]]
            try:
                res = least_squares(rr, q0, method='lm', x_scale='jac', max_nfev=300)
                p = np.r_[res.x[:4], rho, res.x[4]]
                out.append((rho, 2 * res.cost, p, self.energy(p) < 0))
            except Exception:
                out.append((rho, np.inf, None, False))
        return out

    def samples(self, n=300, dchi2=9.0, seed=0, scale=None):
        """Orbits in the acceptable region: covariance samples (scaled by max(1, reduced chi2)) plus the rho profile."""
        rng = np.random.default_rng(seed)
        dof = max(1, len(self.o.mjd) * 2 - 6)
        s = max(1.0, self.chi2 / dof) if scale is None else scale
        P = [self.p]
        if self.cov is not None:
            X = rng.multivariate_normal(self.p, self.cov * s, size=n)
            for x in X:
                if x[4] > 0 and self.energy(x) < 0:
                    P.append(x)
        rhos = self.p[4] * np.geomspace(0.5, 2.0, 21)
        for rho, c2, p, bound in self.profile(rhos):
            if p is not None and bound and c2 - self.chi2 <= dchi2 * s:
                P.append(p)
        return np.array(P)

    def predict_many(self, P, mjd_utc):
        R, V, tdb = observer_helio(mjd_utc)
        out = np.empty((len(P), len(tdb), 2))
        for i, p in enumerate(P):
            ra, dec = self.model(p, R, tdb)
            out[i, :, 0] = ra; out[i, :, 1] = dec
        return out
