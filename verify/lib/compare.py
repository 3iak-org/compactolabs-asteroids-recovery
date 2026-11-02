"""Implements verify/CRITERION.md (T1 centre, T2 width, T3 informativeness, verdict).

Everything is evaluated with OpenOrb's propagator (pyoorb) and my own element conversions.
Written and committed before any find_orb / SBDB-reference output was seen.
"""
import numpy as np
import oorbrun as O

KEP = ["a", "e", "i", "node", "argperi", "M"]
COM = ["q", "e", "i", "node", "argperi", "tp"]
ANGLES = {"i", "node", "argperi", "M"}


def other_state(el, kind, epoch_tdb):
    """Elements dict of the other fitter -> cartesian state at its epoch (my conversion)."""
    if kind == "kep":
        return O.cart_from_kep(*[el[k] for k in KEP])[0]
    return O.cart_from_com(*[el[k] for k in COM], epoch_tdb)[0]


def _w(w, n):
    w = np.ones(n) if w is None else np.asarray(w, float)
    return w / w.sum()


def t1(S, c2, epoch_tt, obs, el, kind, epoch_F, rms_reported=None, w=None):
    xF = other_state(el, kind, epoch_F)
    xF0 = O.propagate(xF, epoch_F, epoch_tt)[0] if abs(epoch_F - epoch_tt) > 1e-9 else xF
    cF, rmsF = O.chi2(xF0, epoch_tt, obs)
    d = float(cF[0] - c2.min())
    out = {"dchi2": d, "t1_pass": d <= O.CHI2_6_3SIG, "in_1sig_lr": d <= O.CHI2_6_1SIG,
           "cred_level": float(_w(w, len(c2))[c2 < cF[0]].sum()), "rms_F_by_oorb": float(rmsF[0]),
           "state_F_at_epoch": xF0}
    if rms_reported not in (None, ""):
        r = float(rms_reported)
        out["convention_suspect"] = (abs(rmsF[0] - r) > 0.05 and
                                     abs(rmsF[0] - r) > 0.5 * max(r, 1e-6))
    return out


def sample_elements(S, epoch_tt, epoch_F, kind, ref):
    """My samples -> F's element set at F's epoch; angles wrapped to +-180 deg of F's value."""
    SF = O.propagate(S, epoch_tt, epoch_F) if abs(epoch_F - epoch_tt) > 1e-9 else S
    k = O.kepler(SF)
    k["tp"] = epoch_F + k["tp_rel"]
    names = KEP if kind == "kep" else COM
    X = np.column_stack([k[n] for n in names])
    for j, n in enumerate(names):
        if n in ANGLES:
            X[:, j] = ref[j] + ((X[:, j] - ref[j] + 180.0) % 360.0 - 180.0)
    hyper = k["e"] >= 1
    return X, hyper


def t2(S, epoch_tt, el, cov, kind, epoch_F, sigma_only=False, w=None):
    names = KEP if kind == "kep" else COM
    xF = np.array([el[n] for n in names], float)
    C = np.asarray(cov, float)
    X, hyper = sample_elements(S, epoch_tt, epoch_F, kind, xF)
    d = X - xF
    try:
        D2 = np.einsum("ni,ni->n", d, np.linalg.solve(C, d.T).T)
    except np.linalg.LinAlgError:
        return {"t2_pass": False, "f_in": np.nan, "note": "singular F covariance"}
    D2[hyper | ~np.isfinite(D2)] = np.inf
    w = _w(w, len(S))
    f_in = float(w[D2 <= O.CHI2_6_3SIG].sum())
    ok = ~hyper & np.isfinite(X).all(1)
    Cs = np.cov(X[ok].T, aweights=w[ok]) if ok.sum() > 6 else np.full((6, 6), np.nan)
    with np.errstate(all="ignore"):
        vol = float(np.sqrt(abs(np.linalg.det(C)) / abs(np.linalg.det(Cs))))
    return {"t2_pass": f_in >= 0.90, "f_in": f_in, "vol_ratio_F_over_O": vol,
            "F_wider": vol > 10.0, "sigma_only": sigma_only}


def classes(k):
    a, q, e = k["a"], k["q"], k["e"]
    c = np.full(len(a), "other", dtype=object)
    c[e >= 1] = "hyperbolic"
    ell = e < 1
    c[ell & (q < 1.3)] = "NEO"
    c[ell & (q >= 1.3) & (q < 1.666)] = "Mars-crosser"
    c[ell & (q >= 1.666) & (a >= 2.0) & (a <= 3.3)] = "main-belt"
    c[ell & (q >= 1.666) & (a < 2.0)] = "inner(<2au)"
    c[ell & (q >= 1.666) & (a > 3.3)] = "outer(>3.3au)"
    return c


def t3(S, epoch_tt, obs, xF0=None, w=None):
    w = _w(w, len(S))
    k = O.kepler(S)
    ell = k["e"] < 1
    out = {}
    for n in ("a", "e", "i", "q"):
        m = ell if n == "a" else np.ones(len(S), bool)
        out[n + "_p00135"], out[n + "_p50"], out[n + "_p99865"] = (
            O.wquantile(k[n][m], w[m], [.00135, .5, .99865]) if m.any() else (np.nan,) * 3)
    if ell.sum() > 2:
        mu = np.average(k["a"][ell], weights=w[ell])
        sd = np.sqrt(np.average((k["a"][ell] - mu) ** 2, weights=w[ell]))
        out["sig_a_over_a"] = float(sd / out["a_p50"])
    else:
        out["sig_a_over_a"] = np.nan
    c = classes(k)
    u = np.unique(c)
    fr = np.array([w[c == x].sum() for x in u])
    out["classes"] = ";".join("%s:%.3f" % (a, b) for a, b in zip(u, fr))
    top = fr.max()
    halfw = max(out["a_p50"] - out["a_p00135"], out["a_p99865"] - out["a_p50"]) / out["a_p50"]
    out["constraining"] = bool(halfw <= 0.10 and top >= 0.99 and w[ell].sum() >= 0.99)
    t_last = max(o["mjd_utc"] for o in obs)
    for dt in (30, 365):
        ra, de = O.ephem(S, epoch_tt, "500", [t_last + dt])
        ra, de = ra[:, 0], de[:, 0]
        r0, d0 = _sph_median(ra, de)
        sep = _sep(ra, de, r0, d0)
        R = float(O.wquantile(sep, w, 0.9973))
        out["R9973_deg_t+%d" % dt] = R
        if xF0 is not None:
            fr, fd = O.ephem(xF0, epoch_tt, "500", [t_last + dt])
            out["F_offset_over_R_t+%d" % dt] = float(_sep(fr[:, 0], fd[:, 0], r0, d0)[0] / R) if R > 0 else np.nan
    return out


def _sph_median(ra, de):
    v = np.column_stack([np.cos(np.radians(de)) * np.cos(np.radians(ra)),
                         np.cos(np.radians(de)) * np.sin(np.radians(ra)), np.sin(np.radians(de))])
    m = np.median(v, axis=0)
    m /= np.linalg.norm(m)
    return np.degrees(np.arctan2(m[1], m[0])) % 360, np.degrees(np.arcsin(m[2]))


def _sep(ra, de, r0, d0):
    ra, de, r0, d0 = map(np.radians, (ra, de, r0, d0))
    c = np.sin(de) * np.sin(d0) + np.cos(de) * np.cos(d0) * np.cos(ra - r0)
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def verdict(my_failed, F_failed, T1=None, T2=None, T3=None, poor_fit=False):
    if my_failed and F_failed:
        return "both-failed"
    if my_failed or F_failed:
        return "one-failed"
    if not T1["t1_pass"]:
        return "disagree-centre"
    if T2 is not None and not T2["t2_pass"]:
        return "disagree-width"
    weak = (not T3["constraining"]) or poor_fit or (T2 is not None and T2.get("sigma_only"))
    return "agree-weak" if weak else "agree"
