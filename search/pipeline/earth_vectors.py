#!/usr/bin/env python
"""Heliocentric Earth state vectors (geocentre relative to the Sun's centre, ecliptic & mean equinox of
J2000, km and km/s, TDB) from a local DE440 SPK kernel. Written in the Horizons CSV layout that
heliolinx reads for -earth / -obspos. No network, no small-body data.

    earth_vectors.py write <jd_start_tdb> <jd_end_tdb> <out.csv>     (1-day step, at 0h TDB)
    earth_vectors.py validate <horizons_file.csv> <report.txt>       (compare against a supplied file)

Frame: ICRF -> ecliptic J2000 by a rotation about x through eps = 84381.448 arcsec (the obliquity
Horizons uses for "Ecliptic of J2000.0").
Kernel: ~/dev/projects/asteroids/.envs/pipeline/ephem/de440s.bsp
        (NAIF generic_kernels/spk/planets/de440s.bsp, sha256 c1c7feea...a49f2, fetched 2026-10-31).
Chain: Sun = SSB->10; Earth = SSB->3 (EMB) + 3->399.
"""
import sys, numpy as np
from jplephem.spk import SPK

BSP = "~/dev/projects/asteroids/.envs/pipeline/ephem/de440s.bsp"
EPS = np.radians(84381.448 / 3600)
R = np.array([[1, 0, 0], [0, np.cos(EPS), np.sin(EPS)], [0, -np.sin(EPS), np.cos(EPS)]])  # ICRF -> ecliptic


def earth_helio(jd):
    k = SPK.open(BSP)
    jd = np.atleast_1d(np.asarray(jd, float))
    def pv(a, b):
        p, v = k[a, b].compute_and_differentiate(jd)
        return p, v / 86400.0  # km, km/s
    ps, vs = pv(0, 10); pm, vm = pv(0, 3); pe, ve = pv(3, 399)
    p = R @ (pm + pe - ps); v = R @ (vm + ve - vs)
    k.close()
    return p.T, v.T


HEAD = """*******************************************************************************
 Earth (399) heliocentric state vectors computed locally from DE440 (de440s.bsp) by
 asteroids/search/pipeline/earth_vectors.py. NOT a Horizons product; layout mimics it.
Center body name: Sun (10)                        {source: DE440}
Output units    : KM-S
Reference frame : Ecliptic of J2000.0
*******************************************************************************
            JDTDB,            Calendar Date (TDB),                      X,                      Y,                      Z,                     VX,                     VY,                     VZ,                     LT,                     RG,                     RR,
*******************************************************************************
$$SOE
"""
TAIL = "$$EOE\n*******************************************************************************\n"


def write(j0, j1, out):
    from astropy.time import Time
    jd = np.arange(float(j0), float(j1) + 0.5, 1.0)
    p, v = earth_helio(jd)
    c = 299792.458
    with open(out, "w") as f:
        f.write(HEAD)
        for t, (x, y, z), (vx, vy, vz) in zip(jd, p, v):
            rg = np.sqrt(x * x + y * y + z * z); rr = (x * vx + y * vy + z * vz) / rg
            cal = Time(t, format="jd", scale="tdb").strftime("A.D. %Y-%b-%d %H:%M:%S.0000")
            f.write(f"{t:.9f}, {cal}, " + ", ".join(f"{q: .15E}" for q in (x, y, z, vx, vy, vz, rg / c, rg, rr)) + ",\n")
        f.write(TAIL)
    print(f"wrote {len(jd)} rows {jd[0]}..{jd[-1]} -> {out}")


def read_horizons(fn):
    rows, on = [], False
    for line in open(fn):
        if line.startswith("$$SOE"): on = True; continue
        if line.startswith("$$EOE"): break
        if on:
            f = line.split(","); rows.append([float(f[0])] + [float(x) for x in f[2:8]])
    return np.array(rows)


def validate(fn, rep):
    h = read_horizons(fn)
    p, v = earth_helio(h[:, 0])
    dp = np.linalg.norm(p - h[:, 1:4], axis=1); dv = np.linalg.norm(v - h[:, 4:7], axis=1)
    au = 149597870.7
    # what 1 km at 1 AU means on the sky for a main-belt object at 1.5 AU from Earth: 1/(1.5*au) rad
    txt = (f"validate {fn}\nrows {len(h)}  JD {h[0,0]} .. {h[-1,0]}\n"
           f"|dr| km: max {dp.max():.4f}  median {np.median(dp):.4f}\n"
           f"|dv| km/s: max {dv.max():.3e}  median {np.median(dv):.3e}\n"
           f"max |dr| as a parallax for an object 1 AU from Earth: {dp.max()/au*206264.806:.2e} arcsec\n")
    open(rep, "w").write(txt); print(txt)
    return dp.max()


if __name__ == "__main__":
    if sys.argv[1] == "write": write(*sys.argv[2:5])
    elif sys.argv[1] == "validate": validate(*sys.argv[2:4])
    else: sys.exit(__doc__)
