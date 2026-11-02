"""OpenOrb statistical-ranging driver and an OpenOrb-propagated chi^2 evaluator.

Runs under the verify env python (~/dev/projects/asteroids/.envs/verify/env/bin/python):
numpy, scipy and pyoorb (OpenOrb 1.3.0) only. No astropy, nothing shared with search/.

Fitting is done ONLY by the `oorb --task=ranging` binary (statistical orbital ranging,
Muinonen & Bowell 1993 / Granvik et al. 2009 MAPS 44 1853). pyoorb is used only to compute
ephemerides of given orbits (to score any orbit - ours, find_orb's, SBDB's - against the same
observations with the same propagator and the same light-time/aberration model).
"""
import datetime, os, subprocess, tempfile, time
import numpy as np

ENV = "~/dev/projects/asteroids/.envs/verify/env"
# OpenOrb 1.3.0 built from source with verify/oorb/burnin_max.patch (see TOOLS.md); pyoorb
# (ephemerides/propagation only) is the unpatched conda-forge build - the patch touches only
# the MCMC/random-walk burn-in limit, which pyoorb never calls.
OORB = "~/dev/projects/asteroids/.envs/verify/patched/bin/oorb"
OORB_DATA = "~/dev/projects/asteroids/data/m1/verify/oorb_data"  # built by oorb/build_data.py
CONF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "oorb", "oorb.conf")
CONF_2BODY = CONF.replace("oorb.conf", "oorb_2body.conf")  # seeds only
CONF_MCFINAL = CONF.replace("oorb.conf", "oorb_mcfinal.conf")  # ladder's last pass: sor.norb 6000
GM = 0.01720209895 ** 2  # Gaussian gravitational constant squared, au^3/d^2 (Sun only)
CHI2_6_1SIG = 7.0406  # scipy.stats.chi2.ppf(0.682689, 6)
CHI2_6_3SIG = 20.062  # scipy.stats.chi2.ppf(0.997300, 6)
os.environ["OORB_DATA"] = OORB_DATA


def iso_to_mjd_utc(s):
    """UTC ISO-8601 -> MJD(UTC) by calendar arithmetic (MJD UTC is defined that way)."""
    s = s.rstrip("Z")
    if "." in s:
        main, frac = s.split(".")
        frac = float("0." + frac)
    else:
        main, frac = s, 0.0
    dt = datetime.datetime.fromisoformat(main)
    d0 = datetime.datetime(1858, 11, 17)
    delta = dt - d0
    return delta.days + (delta.seconds + frac) / 86400.0


def write_des(obs, desig, path):
    """obs: list of dicts with mjd_utc, ra, dec (deg), rmsRA (arcsec, RA*cos dec), rmsDec, stn.
    OpenOrb's DES reader takes sigma_RA as given and multiplies the RA residual by cos(dec)
    (StochasticOrbit_class.f90), so the ADES rmsRA (which includes cos dec) is the right input."""
    with open(path, "w") as f:
        for o in obs:
            mag = o.get("mag")
            mag = float(mag) if mag not in (None, "") else 99.0
            band = (o.get("band") or "X")[:1]
            f.write("%s %.8f O %.9f %.9f %.3f %s %s %.4f %.4f 0.1 10 X\n" % (
                desig, o["mjd_utc"], o["ra"], o["dec"], mag, band, o["stn"],
                o["rmsRA"], o["rmsDec"]))


def read_orb(path):
    rows = [l.split() for l in open(path) if l.strip() and not l.startswith("#")]
    # id | x y z dx dy dz | epoch(TT) | inversion element type (text) | unnormalized pdf |
    # reduced chi2 | regularizing apriori | 3 Jacobian determinants | H | G
    a = np.array([[float(x) for x in r[1:8] + r[9:]] for r in rows])
    return {"state": a[:, 0:6], "epoch_tt": a[0, 6], "pdf": a[:, 7], "rchi2": a[:, 8],
            "raw": a}


def ranging(obs, desig, flavor="mcmc", epoch_tt=None, workdir=None, conf=CONF, extra=()):
    """Run oorb statistical ranging. Returns dict with samples, or {'failed': reason}."""
    workdir = workdir or tempfile.mkdtemp()
    os.makedirs(workdir, exist_ok=True)
    des = os.path.join(workdir, "obs.des")
    orb = os.path.join(workdir, "ranging_%s.orb" % flavor)
    write_des(obs, desig, des)
    cmd = ["nice", "-n", "10", OORB, "--conf=" + conf, "--task=ranging", "--flavor=" + flavor,
           "--obs-in=" + des, "--orb-out=" + orb] + list(extra)
    if epoch_tt is not None:
        cmd.append("--epoch-mjd-tt=%.6f" % epoch_tt)
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=workdir,
                       timeout=float(os.environ.get("VERIFY_OORB_TIMEOUT_S", 8 * 3600)))
    dt = time.time() - t0
    open(os.path.join(workdir, "oorb_%s.log" % flavor), "w").write(p.stdout + "\n" + p.stderr)
    if (p.returncode != 0 or "ERROR" in p.stdout + p.stderr or not os.path.exists(orb)
            or os.path.getsize(orb) == 0):
        err = [l for l in (p.stdout + p.stderr).splitlines() if "ERROR" in l]
        return {"failed": (err[0] if err else "rc=%d" % p.returncode)[:200], "runtime_s": dt}
    r = read_orb(orb)
    r["runtime_s"] = dt
    r["log"] = p.stdout + p.stderr
    return r


def ephem(states, epoch_tt, stn, mjd_utc, dyn="N"):
    """RA, Dec (deg) of ecliptic heliocentric cartesian states at UTC times seen from stn."""
    import pyoorb
    states = np.atleast_2d(states)
    n = len(states)
    orbs = np.zeros((n, 12))
    orbs[:, 0] = np.arange(n)
    orbs[:, 1:7] = states
    orbs[:, 7] = 1  # CART
    orbs[:, 8] = epoch_tt
    orbs[:, 9] = 3  # TT
    orbs[:, 10] = 15.0
    orbs[:, 11] = 0.15
    dates = np.column_stack([np.asarray(mjd_utc, float), np.ones(len(mjd_utc))])
    eph, err = pyoorb.pyoorb.oorb_ephemeris_basic(in_orbits=np.asfortranarray(orbs),
                                                 in_obscode=stn,
                                                 in_date_ephems=np.asfortranarray(dates),
                                                 in_dynmodel=dyn)
    if err != 0:
        raise RuntimeError("pyoorb ephemeris error %d" % err)
    return eph[:, :, 1], eph[:, :, 2]


_inited = [False]


def init():
    import pyoorb
    if not _inited[0]:
        e = pyoorb.pyoorb.oorb_init(os.path.join(OORB_DATA, "de430.dat"))
        if e != 0:
            raise RuntimeError("oorb_init %d" % e)
        _inited[0] = True


def chi2(states, epoch_tt, obs, chunk=500, dyn="N"):
    """chi^2 of each state against obs (all obs must share one station). Returns (chi2, rms")."""
    init()
    stns = {o["stn"] for o in obs}
    t = np.array([o["mjd_utc"] for o in obs])
    ra = np.array([o["ra"] for o in obs])
    de = np.array([o["dec"] for o in obs])
    sra = np.array([o["rmsRA"] for o in obs])
    sde = np.array([o["rmsDec"] for o in obs])
    states = np.atleast_2d(states)
    c2 = np.zeros(len(states))
    ss = np.zeros(len(states))
    for stn in stns:
        m = np.array([o["stn"] == stn for o in obs])
        for k in range(0, len(states), chunk):
            pra, pde = ephem(states[k:k + chunk], epoch_tt, stn, t[m], dyn=dyn)
            dra = ((ra[m] - pra + 180.0) % 360.0 - 180.0) * np.cos(np.radians(de[m])) * 3600.0
            dde = (de[m] - pde) * 3600.0
            c2[k:k + chunk] += ((dra / sra[m]) ** 2 + (dde / sde[m]) ** 2).sum(axis=1)
            ss[k:k + chunk] += (dra ** 2 + dde ** 2).sum(axis=1)
    return c2, np.sqrt(ss / (2 * len(obs)))


def kepler(state):
    """Heliocentric ecliptic cartesian (au, au/d) -> a, e, i, node, argperi, M (deg), q, tp(MJD offset
    from epoch, days). Two-body Sun-only (k^2), own implementation."""
    s = np.atleast_2d(state)
    r = s[:, :3]
    v = s[:, 3:]
    rn = np.linalg.norm(r, axis=1)
    v2 = (v ** 2).sum(1)
    h = np.cross(r, v)
    hn = np.linalg.norm(h, axis=1)
    inc = np.degrees(np.arccos(np.clip(h[:, 2] / hn, -1, 1)))
    nvec = np.column_stack([-h[:, 1], h[:, 0], np.zeros(len(s))])
    nn = np.linalg.norm(nvec, axis=1)
    ev = (np.cross(v, h) / GM) - r / rn[:, None]
    e = np.linalg.norm(ev, axis=1)
    energy = v2 / 2 - GM / rn
    a = -GM / (2 * energy)
    node = np.degrees(np.arctan2(nvec[:, 1], nvec[:, 0])) % 360
    argp = np.degrees(np.arctan2((np.cross(nvec, ev) * h).sum(1) / hn, (nvec * ev).sum(1))) % 360
    nu = np.arctan2((np.cross(ev, r) * h).sum(1) / hn, (ev * r).sum(1))
    q = a * (1 - e)
    M = np.full(len(s), np.nan)
    tp = np.full(len(s), np.nan)
    ell = e < 1
    E = 2 * np.arctan(np.sqrt((1 - e[ell]) / (1 + e[ell])) * np.tan(nu[ell] / 2))
    Mr = E - e[ell] * np.sin(E)
    M[ell] = np.degrees(Mr) % 360
    nmot = np.sqrt(GM / a[ell] ** 3)
    tp[ell] = -np.where(Mr > np.pi, Mr - 2 * np.pi, Mr) / nmot  # nearest perihelion
    hyp = e > 1
    if hyp.any():
        F = 2 * np.arctanh(np.sqrt((e[hyp] - 1) / (e[hyp] + 1)) * np.tan(nu[hyp] / 2))
        Mh = e[hyp] * np.sinh(F) - F
        tp[hyp] = -Mh / np.sqrt(GM / (-a[hyp]) ** 3)
    return {"a": a, "e": e, "i": inc, "node": node, "argperi": argp, "M": M, "q": q, "tp_rel": tp}


def wquantile(x, w, qs):
    o = np.argsort(x)
    cw = np.cumsum(w[o])
    cw = cw / cw[-1]
    return np.interp(qs, cw, x[o])


def weights(r, flavor=None):
    """Posterior weights of the samples = OpenOrb's p.d.f. column, for every flavor.
    MC ranging: importance weight.  MCMC ranging: OpenOrb stores each ACCEPTED state once and
    writes pdf = (number of chain steps spent there) / (total steps) (MCMCRanging,
    StochasticOrbit_class.f90: 'Compute pdf based on repetitions'), so equal weights are wrong."""
    w = np.clip(np.asarray(r["pdf"], float), 0, None)
    return w / w.sum()


def ess(w):
    """Kish effective sample size of normalised weights."""
    return float(1.0 / np.sum(np.asarray(w) ** 2))


def nights_of(obs):
    """Group observation indices into nights: a new night starts after a gap > 0.3 d."""
    order = sorted(range(len(obs)), key=lambda k: obs[k]["mjd_utc"])
    out = [[order[0]]]
    for a, b in zip(order, order[1:]):
        if obs[b]["mjd_utc"] - obs[a]["mjd_utc"] > 0.3:
            out.append([])
        out[-1].append(b)
    return out


def fit(obs, desig, workdir, epoch_tt=None, norb=None):
    """Sampling fit, no least squares anywhere.  Two routes, both OpenOrb `--task=ranging`:

    Route M (min sigma >= 0.1"):
      M1  MC statistical ranging (2-body, sigma floored at 0.3"; retried 1.0", then n-body) on
          the first two nights -> seed sample (it only sets MCMC start and range bounds);
      M2  MCMC ranging (n-body, true sigma, 2000 states) on ALL observations, seeded by M1.
          Weights = OpenOrb's repetition pdf.
    Route L ("ladder"; min sigma < 0.1", or route M failed): OpenOrb's MCMC start state lies
    several arcsec from the seed's best orbit and its burn-in walks in sigma-sized steps, so it
    cannot reach 4 sigma for survey-grade sigma (verify/TOOLS.md).  Instead:
      L1  MC ranging (2-body) on ALL nights with sigma floored at 1.0" (then 3.0") -> seed;
      L2  MC ranging (n-body) at floors 0.3", 0.1", 0.03" (those above the smallest sigma),
          each seeded (--orb-in: range bounds) by the previous;
      L3  MC ranging (n-body, true sigma, 2000), then a refinement pass seeded by it with 6000
          states.  Weights = OpenOrb's importance pdf.
    Returns dict: state (N,6) at epoch_tt, pdf, route info; or {'failed': ...}."""
    os.makedirs(workdir, exist_ok=True)
    t = np.array([o["mjd_utc"] for o in obs])
    if epoch_tt is None:
        epoch_tt = float(np.round(0.5 * (t.min() + t.max())))
    ns = nights_of(obs)
    smin = min(min(o["rmsRA"], o["rmsDec"]) for o in obs)
    info = {"epoch_tt": epoch_tt, "nights": len(ns), "nobs": len(obs), "stage1_runtime_s": 0.0,
            "stage2_runtime_s": 0.0, "stage2_ladder": "", "stage1": ""}

    def floored(f, sub=None):
        return [dict(o, rmsRA=max(o["rmsRA"], f), rmsDec=max(o["rmsDec"], f))
                for o in (sub if sub is not None else obs)]

    if smin >= 0.1:
        seed_obs = [obs[k] for n in ns[:2] for k in n]
        seed = None
        for dyn_conf, tag, floor in ((CONF_2BODY, "2body", 0.3), (CONF_2BODY, "2body", 1.0),
                                     (CONF, "nbody", 0.3)):
            key = "%s_floor%.1f" % (tag, floor)
            r1 = ranging(floored(floor, seed_obs), desig, "mc", epoch_tt,
                         os.path.join(workdir, "s1_" + key), conf=dyn_conf)
            info["stage1_runtime_s"] += r1["runtime_s"]
            if "failed" not in r1 and len(r1["state"]) > 1:
                seed = os.path.join(workdir, "s1_" + key, "ranging_mc.orb")
                info["stage1"] = key
                break
        if seed is not None:
            r2 = ranging(obs, desig, "mcmc", epoch_tt, os.path.join(workdir, "s2"),
                         extra=["--orb-in=" + seed])
            info["stage2_runtime_s"] += r2["runtime_s"]
            if "failed" not in r2:
                r2.update(info)
                r2["flavor"] = "mcmc"
                r2["route"] = "M"
                return r2
            info["stage2_ladder"] = "M failed: %s; " % r2["failed"][40:90]
        else:
            info["stage2_ladder"] = "M seed failed; "
    # Route L
    prev = None
    for floor in (1.0, 3.0):
        d = os.path.join(workdir, "L1_all_floor%.1f" % floor)
        ra = ranging(floored(floor), desig, "mc", epoch_tt, d, conf=CONF_2BODY)
        info["stage1_runtime_s"] += ra["runtime_s"]
        if "failed" not in ra and len(ra["state"]) > 1:
            prev = os.path.join(d, "ranging_mc.orb")
            info["stage1"] = "L1_floor%.1f" % floor
            break
    if prev is None:
        return dict(info, failed="route L seed failed: " + ra.get("failed", "")[:120])
    steps = [("L2_floor%.2f" % f, floored(f), CONF) for f in (0.3, 0.1, 0.03) if f > smin]
    steps += [("L3_true", obs, CONF), ("L3_refine", obs, CONF_MCFINAL)]
    r = None
    for name, ob, conf in steps:
        d = os.path.join(workdir, name)
        r = ranging(ob, desig, "mc", epoch_tt, d, conf=conf, extra=["--orb-in=" + prev])
        info["stage2_runtime_s"] += r["runtime_s"]
        info["stage2_ladder"] += "%s:%s;" % (name, "fail" if "failed" in r else "ok")
        if "failed" in r:
            return dict(info, failed="route L %s: %s" % (name, r["failed"][:120]))
        prev = os.path.join(d, "ranging_mc.orb")
    r.update(info)
    r["flavor"] = "mc"
    r["route"] = "L"
    return r


def cart_from_kep(a, e, inc, node, argp, M):
    """Own implementation: Keplerian (au, deg) -> heliocentric ecliptic cartesian (au, au/d),
    GM = k^2.  Elliptic orbits only (e < 1)."""
    a, e, inc, node, argp, M = [np.atleast_1d(np.asarray(x, float)) for x in
                                (a, e, inc, node, argp, M)]
    Mr = np.radians(M)
    E = Mr + e * np.sin(Mr)
    for _ in range(50):
        E = E - (E - e * np.sin(E) - Mr) / (1 - e * np.cos(E))
    xp = a * (np.cos(E) - e)
    yp = a * np.sqrt(1 - e * e) * np.sin(E)
    n = np.sqrt(GM / a ** 3)
    vxp = -a * n * np.sin(E) / (1 - e * np.cos(E))
    vyp = a * n * np.sqrt(1 - e * e) * np.cos(E) / (1 - e * np.cos(E))
    O, w, i = np.radians(node), np.radians(argp), np.radians(inc)
    cO, sO, cw, sw, ci, si = np.cos(O), np.sin(O), np.cos(w), np.sin(w), np.cos(i), np.sin(i)
    R = np.array([[cO * cw - sO * sw * ci, -cO * sw - sO * cw * ci],
                  [sO * cw + cO * sw * ci, -sO * sw + cO * cw * ci],
                  [sw * si, cw * si]])
    r = np.einsum("ijn,jn->ni", R, np.array([xp, yp]))
    v = np.einsum("ijn,jn->ni", R, np.array([vxp, vyp]))
    return np.hstack([r, v])


def cart_from_com(q, e, inc, node, argp, tp_mjd, epoch_mjd):
    """Cometary (q, e, i, node, argperi, tp) -> cartesian at epoch, elliptic case via M."""
    q, e = np.atleast_1d(np.asarray(q, float)), np.atleast_1d(np.asarray(e, float))
    a = q / (1 - e)
    M = np.degrees(np.sqrt(GM / a ** 3) * (np.asarray(epoch_mjd) - np.asarray(tp_mjd)))
    return cart_from_kep(a, e, inc, node, argp, M)


def propagate(states, epoch_tt, to_tt, dyn="N"):
    """Propagate ecliptic cartesian states with OpenOrb (pyoorb.oorb_propagation)."""
    import pyoorb
    init()
    states = np.atleast_2d(states)
    orbs = np.zeros((len(states), 12))
    orbs[:, 0] = np.arange(len(states))
    orbs[:, 1:7] = states
    orbs[:, 7] = 1
    orbs[:, 8] = epoch_tt
    orbs[:, 9] = 3
    orbs[:, 10] = 15.0
    orbs[:, 11] = 0.15
    out, err = pyoorb.pyoorb.oorb_propagation(in_orbits=np.asfortranarray(orbs),
                                              in_epoch=np.array([to_tt, 3.0]), in_dynmodel=dyn)
    if err != 0:
        raise RuntimeError("pyoorb propagation error %d" % err)
    return out[:, 1:7]
