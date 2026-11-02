"""Adversary (labels strand): own loaders, matcher and scorer. Written from the definitions in
master-plan/asteroids.md 'Milestone 1 targets' (406afe4) and finding section 3; does not import the team's code."""
import os, glob, hashlib, pickle
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

PR7 = "/tmp/gp-scratch/asteroids/adv-recovery/pr7"
TAP = "~/dev/projects/asteroids/data/m1/pipeline/tap"
RUN = "~/dev/projects/asteroids/data/m1/pipeline/run"
OUT = os.path.dirname(os.path.abspath(__file__))
TMP = os.environ.get("TMPDIR", "/tmp")
TRUTH = f"{PR7}/results/truth/F1"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def exposures():
    ex = pd.read_csv(f"{PR7}/results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv")
    ex["jd_mid"] = ex.mjd + 2400000.5 + ex.exptime / 86400 / 2
    ex["jd_start"] = ex.mjd + 2400000.5
    return ex.sort_values("mjd").reset_index(drop=True)


def meas():
    cache = f"{TMP}/adv_meas.pkl"
    if os.path.exists(cache):
        return pd.read_pickle(cache)
    ex = exposures()
    fs = [f"{TAP}/meas_{e}.csv" for e in ex.exposure]
    m = pd.concat([pd.read_csv(f, usecols=["measid", "exposure", "ccdnum", "mjd", "ra", "dec", "raerr", "decerr",
                                           "mag_auto", "class_star", "flags", "ndet", "deltamjd"]) for f in fs], ignore_index=True)
    m["expnum"] = m.measid.str.split(".").str[1].astype(int)
    m["night"] = m.expnum.map(dict(zip(ex.expnum, ex.night)))
    m.to_pickle(cache)
    return m


def ephem():
    return pd.read_csv(f"{TRUTH}/ephemerides.csv")


def linkages():
    L = pd.read_csv(f"{PR7}/results/pipeline/linkages/linkages.csv")
    L["expnum"] = L.measid.str.split(".").str[1].astype(int)
    ex = exposures(); L["night"] = L.expnum.map(dict(zip(ex.expnum, ex.night)))
    return L


def denominators():
    d = pd.read_csv(f"{TRUTH}/denominator.csv")
    return set(d.designation[d["in_delta0.5"]]), set(d.designation), set(d.designation[d["in_delta1.0"]])


def xyz(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.c_[np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)]


def sep_arcsec(ra1, dec1, ra2, dec2):
    a, b = xyz(ra1, dec1), xyz(ra2, dec2)
    c = np.linalg.norm(a - b, axis=1)
    return np.degrees(2 * np.arcsin(np.clip(c / 2, 0, 1))) * 3600


def offset_radec(ra, dec, east_arcsec, north_arcsec):
    """move (ra,dec) by small on-sky offsets (arcsec) east/north."""
    return ra + east_arcsec / 3600 / np.cos(np.radians(dec)), dec + north_arcsec / 3600


def label(M, E, radius="theirs", cap=2.0, fixed=None, nounc=None, search=None):
    """Label each meas row with the nearest prediction whose radius contains it.
    E: DataFrame expnum, designation, ra, dec, unc (3-sigma arcsec, max of RA/Dec; NaN = none).
    radius: 'theirs' -> min(cap, 0.3 + hypot(unc, 3 max(raerr,decerr))), NaN unc -> nounc (default = cap);
            'fixed' -> fixed arcsec for all.
    Returns DataFrame measid, designation, sep, rad, n_cand (sparse)."""
    if nounc is None:
        nounc = cap
    rmax = (fixed if radius == "fixed" else max(cap, nounc)) if search is None else search
    out = []
    for expnum, e in E.groupby("expnum"):
        m = M[M.expnum == expnum]
        if len(m) == 0:
            continue
        xm = xyz(m.ra.values, m.dec.values)
        tree = cKDTree(xm)
        xe = xyz(e.ra.values, e.dec.values)
        chord = 2 * np.sin(np.radians(rmax / 3600) / 2)
        lists = tree.query_ball_point(xe, chord)
        ie = np.repeat(np.arange(len(e)), [len(l) for l in lists])
        im = np.concatenate([np.asarray(l, dtype=int) for l in lists]) if len(ie) else np.array([], int)
        if len(ie) == 0:
            continue
        s = sep_arcsec(m.ra.values[im], m.dec.values[im], e.ra.values[ie], e.dec.values[ie])
        if radius == "fixed":
            rad = np.full(len(s), fixed)
        else:
            err = np.maximum(m.raerr.values[im], m.decerr.values[im])
            u = e.unc.values[ie]
            rad = np.minimum(cap, 0.3 + np.hypot(u, 3 * err))
            rad = np.where(np.isfinite(u), rad, nounc)
        k = s <= rad
        out.append(pd.DataFrame(dict(measid=m.measid.values[im[k]], designation=e.designation.values[ie[k]],
                                     sep=s[k], rad=rad[k])))
    if not out:
        return pd.DataFrame(columns=["measid", "designation", "sep", "rad", "n_cand"])
    L = pd.concat(out, ignore_index=True).sort_values(["measid", "sep"])
    L["n_cand"] = L.groupby("measid").designation.transform("size")
    return L.drop_duplicates("measid").reset_index(drop=True)


def eph_frame(eph=None):
    eph = ephem() if eph is None else eph
    E = eph[["expnum", "designation", "ra", "dec"]].copy()
    E["unc"] = np.maximum(eph.ra3s_arcsec.values, eph.dec3s_arcsec.values)  # NaN where none
    return E


def nights_ge(df, minexp=2, minnights=3):
    """objects with >=minexp distinct exposures on each of >=minnights nights. df: designation, night, expnum."""
    g = df.dropna(subset=["designation"]).groupby(["designation", "night"]).expnum.nunique().reset_index()
    g = g[g.expnum >= minexp]
    n = g.groupby("designation").night.nunique()
    return set(n[n >= minnights].index)


def membership(L, lab):
    """per (linkage, object): n_obj, n_det, frac, nights."""
    j = L.merge(lab[["measid", "designation"]], on="measid", how="left")
    n_det = j.groupby("linkage_id").size().rename("n_det")
    g = j.dropna(subset=["designation"]).groupby(["linkage_id", "designation"]).agg(n_obj=("measid", "size"), nights=("night", "nunique")).reset_index()
    g = g.join(n_det, on="linkage_id"); g["frac"] = g.n_obj / g.n_det
    return j, g


def score(L, lab, D05, D0, D1, DET271=None, frac_min=0.90, min_nights=3):
    j, g = membership(L, lab)
    rec = g[(g.nights >= min_nights) & (g.frac >= frac_min - 1e-12)]
    REC = set(rec.designation)
    per = j.groupby("linkage_id").agg(n=("measid", "size"), nk=("designation", lambda s: s.notna().sum()), nobj=("designation", "nunique"))
    pure = int(((per.nk == per.n) & (per.nobj == 1)).sum())
    multi = int((per.nobj >= 2).sum())
    known_plus_unl = int(((per.nobj == 1) & (per.nk < per.n)).sum())
    nolab = int((per.nk == 0).sum())
    r = dict(recovered_all=len(REC), rec301=len(REC & D05), completeness=round(len(REC & D05) / len(D05), 4),
             rec354=len(REC & D0), rec245=len(REC & D1), pure=pure, purity=round(pure / len(per), 4),
             mislink_multi_known=multi, known_plus_unlabelled=known_plus_unl, no_label=nolab,
             linkage_dets_labelled=int(j.designation.notna().sum()), linkage_objects=int(j.designation.nunique()))
    if DET271 is not None:
        r["rec_in_271"] = len(REC & D05 & DET271)
        r["eff_vs_271"] = round(len(REC & D05 & DET271) / len(DET271 & D05), 4)
    return r, REC, g
