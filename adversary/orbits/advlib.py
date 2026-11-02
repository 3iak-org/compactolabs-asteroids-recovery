"""Adversary's own orbit tools (written from scratch; nothing imported from verify/ or search/).

Frame: heliocentric ecliptic J2000, au, au/d, degrees.  GM = k^2 (Gaussian constant), the
convention of find_orb's heliocentric elements, OpenOrb's element output and Horizons' 500@10
osculating elements.
"""
import numpy as np

K = 0.01720209895
GM = K * K
OBL = np.radians(84381.448 / 3600.0)  # J2000 obliquity (IAU 1976), equatorial -> ecliptic
CHI2_6_3SIG = 20.062


# ---------------------------------------------------------------- elements <-> cartesian
def cart_to_kep(X):
    """X (n,6) -> dict of arrays a, e, i, node, argperi, M (deg), q.  Hyperbolic: a<0, M=nan."""
    X = np.atleast_2d(np.asarray(X, float))
    r, v = X[:, :3], X[:, 3:]
    rn = np.linalg.norm(r, axis=1)
    v2 = np.einsum("ij,ij->i", v, v)
    h = np.cross(r, v)
    hn = np.linalg.norm(h, axis=1)
    inc = np.degrees(np.arccos(np.clip(h[:, 2] / hn, -1, 1)))
    nvec = np.column_stack([-h[:, 1], h[:, 0], np.zeros(len(h))])
    nn = np.linalg.norm(nvec, axis=1)
    node = np.degrees(np.arctan2(nvec[:, 1], nvec[:, 0])) % 360
    evec = np.cross(v, h) / GM - r / rn[:, None]
    e = np.linalg.norm(evec, axis=1)
    a = 1.0 / (2.0 / rn - v2 / GM)
    # argument of perihelion: angle node -> e vector in orbital plane
    cosw = np.einsum("ij,ij->i", nvec, evec) / (nn * e)
    w = np.degrees(np.arccos(np.clip(cosw, -1, 1)))
    w = np.where(evec[:, 2] < 0, 360 - w, w)
    # true anomaly
    cosf = np.einsum("ij,ij->i", evec, r) / (e * rn)
    f = np.arccos(np.clip(cosf, -1, 1))
    rv = np.einsum("ij,ij->i", r, v)
    f = np.where(rv < 0, 2 * np.pi - f, f)
    M = np.full(len(X), np.nan)
    ell = e < 1
    E = 2 * np.arctan2(np.sqrt(1 - e[ell]) * np.sin(f[ell] / 2), np.sqrt(1 + e[ell]) * np.cos(f[ell] / 2))
    M[ell] = np.degrees(E - e[ell] * np.sin(E)) % 360
    q = a * (1 - e)
    return {"a": a, "e": e, "i": inc, "node": node, "argperi": w, "M": M, "q": q}


def kep_to_cart(a, e, inc, node, argp, M):
    """Elliptic elements (au, deg) -> (n,6) cartesian."""
    a, e, inc, node, argp, M = [np.atleast_1d(np.asarray(x, float)) for x in (a, e, inc, node, argp, M)]
    Mr = np.radians(M)
    E = Mr + e * np.sin(Mr)
    for _ in range(100):
        dE = (E - e * np.sin(E) - Mr) / (1 - e * np.cos(E))
        E -= dE
        if np.max(np.abs(dE)) < 1e-15:
            break
    b = a * np.sqrt(1 - e * e)
    xp = a * (np.cos(E) - e)
    yp = b * np.sin(E)
    n = np.sqrt(GM / a ** 3)
    Edot = n / (1 - e * np.cos(E))
    vxp = -a * np.sin(E) * Edot
    vyp = b * np.cos(E) * Edot
    O, w, i = np.radians(node), np.radians(argp), np.radians(inc)
    cO, sO, cw, sw, ci, si = np.cos(O), np.sin(O), np.cos(w), np.sin(w), np.cos(i), np.sin(i)
    P = np.column_stack([cO * cw - sO * sw * ci, sO * cw + cO * sw * ci, sw * si])
    Q = np.column_stack([-cO * sw - sO * cw * ci, -sO * sw + cO * cw * ci, cw * si])
    r = xp[:, None] * P + yp[:, None] * Q
    v = vxp[:, None] * P + vyp[:, None] * Q
    return np.hstack([r, v])


# ---------------------------------------------------------------- two-body propagation
def _stumpff(z):
    c2 = np.empty_like(z)
    c3 = np.empty_like(z)
    p = z > 1e-8
    m = z < -1e-8
    s = ~(p | m)
    sz = np.sqrt(z[p])
    c2[p] = (1 - np.cos(sz)) / z[p]
    c3[p] = (sz - np.sin(sz)) / sz ** 3
    sz = np.sqrt(-z[m])
    c2[m] = (np.cosh(sz) - 1) / (-z[m])
    c3[m] = (np.sinh(sz) - sz) / sz ** 3
    c2[s] = 0.5 - z[s] / 24
    c3[s] = 1 / 6 - z[s] / 120
    return c2, c3


def kepler_prop(X, dt):
    """Universal-variable two-body propagation of (n,6) states by dt days (scalar or (n,))."""
    X = np.atleast_2d(np.asarray(X, float))
    n = len(X)
    dt = np.broadcast_to(np.asarray(dt, float), (n,)).copy()
    r0v, v0v = X[:, :3], X[:, 3:]
    r0 = np.linalg.norm(r0v, axis=1)
    vr0 = np.einsum("ij,ij->i", r0v, v0v) / r0
    alpha = 2 / r0 - np.einsum("ij,ij->i", v0v, v0v) / GM
    sq = np.sqrt(GM)
    chi = sq * np.abs(alpha) * dt
    chi = np.where(np.abs(alpha) > 1e-12, chi, sq * dt / r0)
    for _ in range(200):
        z = alpha * chi ** 2
        c2, c3 = _stumpff(z)
        F = r0 * vr0 / sq * chi ** 2 * c2 + (1 - alpha * r0) * chi ** 3 * c3 + r0 * chi - sq * dt
        dF = r0 * vr0 / sq * chi * (1 - z * c3) + (1 - alpha * r0) * chi ** 2 * c2 + r0
        d = F / dF
        chi = chi - d
        if np.max(np.abs(d)) < 1e-14:
            break
    z = alpha * chi ** 2
    c2, c3 = _stumpff(z)
    f = 1 - chi ** 2 / r0 * c2
    g = dt - chi ** 3 / sq * c3
    r = f[:, None] * r0v + g[:, None] * v0v
    rn = np.linalg.norm(r, axis=1)
    fd = sq / (rn * r0) * (alpha * chi ** 3 * c3 - chi)
    gd = 1 - chi ** 2 / rn * c2
    v = fd[:, None] * r0v + gd[:, None] * v0v
    return np.hstack([r, v])


# ---------------------------------------------------------------- simple n-body (perturbation size)
_PL = {1: 6023600.0, 2: 408523.71, 3: 328900.56, 4: 3098708.0, 5: 1047.3486, 6: 3497.898,
       7: 22902.98, 8: 19412.24}  # Sun/planet mass ratios (EMB for 3)


def planets_ecl(mjd_tdb):
    """Heliocentric ecliptic J2000 positions (au) of the 8 planets (EMB) from ERFA plan94."""
    import erfa
    out = []
    c, s = np.cos(OBL), np.sin(OBL)
    for k in range(1, 9):
        pv = erfa.plan94(2400000.5, mjd_tdb, k)
        x, y, z = pv[0]
        out.append([x, c * y + s * z, -s * y + c * z])
    return np.array(out)


def nbody_prop(X, t0, t1, rtol=1e-12):
    """Heliocentric n-body (Sun + 8 planets from plan94, direct + indirect terms) for (n,6) states."""
    from scipy.integrate import solve_ivp
    X = np.atleast_2d(np.asarray(X, float))
    gms = np.array([GM / _PL[k] for k in range(1, 9)])

    def rhs(t, y):
        Y = y.reshape(-1, 6)
        r = Y[:, :3]
        P = planets_ecl(t)
        acc = -GM * r / np.linalg.norm(r, axis=1)[:, None] ** 3
        for gm, p in zip(gms, P):
            d = p[None, :] - r
            acc += gm * (d / np.linalg.norm(d, axis=1)[:, None] ** 3 - p / np.linalg.norm(p) ** 3)
        return np.hstack([Y[:, 3:], acc]).ravel()

    if abs(t1 - t0) < 1e-12:
        return X.copy()
    sol = solve_ivp(rhs, (t0, t1), X.ravel(), method="DOP853", rtol=rtol, atol=1e-16)
    return sol.y[:, -1].reshape(-1, 6)


# ---------------------------------------------------------------- statistics
def wquantile(x, w, qs):
    """Weighted quantile: inverse of the step CDF at cumulative weight q (left-continuous)."""
    x = np.asarray(x, float)
    w = np.asarray(w, float)
    o = np.argsort(x)
    x, w = x[o], w[o]
    cw = np.cumsum(w) / w.sum()
    qs = np.atleast_1d(qs)
    idx = np.searchsorted(cw, qs, side="left")
    return x[np.clip(idx, 0, len(x) - 1)]


def wrap_to(x, ref):
    """Wrap angles (deg) to within +-180 of ref."""
    return ref + (np.asarray(x) - ref + 180.0) % 360.0 - 180.0


def circ_wmean(x, w):
    r = np.radians(x)
    return np.degrees(np.arctan2(np.sum(w * np.sin(r)), np.sum(w * np.cos(r)))) % 360


def parse_object(s):
    """'132389 (2002 GJ90)' -> ('132389', '2002 GJ90');  '(2005 TO19)' -> ('', '2005 TO19')."""
    s = str(s).strip()
    prov = s[s.index("(") + 1:s.rindex(")")].strip() if "(" in s else ""
    head = s[:s.index("(")].strip() if "(" in s else s
    num = head.split()[0] if head and head.split()[0].isdigit() else ""
    return num, prov
