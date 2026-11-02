#!/usr/bin/env python
"""Build a null input for the frozen heliolinx chain from the frozen select_dets output.

    make_null.py --src <frozen run dir> --out <dir> (--perm 1,3,0,2,4 | --sky-seed N | --identity) [--plant N --plant-seed S]

--src holds the FROZEN select_dets.py output (dets.csv, imgs.txt, colformat.txt, selection.json). Nothing upstream of
that is touched: the detection rule is the frozen one, and every stage after it is run unchanged by run_null.py.

Nights are the 5 observing nights of F1 (night = floor(mjd_mid - (4.7204+12)/24), as in write_linkages.py).

Null "perm" (time permutation). Night k's detections are given the times of night perm[k]'s slot: every exposure of night k
is shifted by one constant dt_k = T[perm[k]] - T[k] (T = mean exposure mid-time of the night). Sky positions, magnitudes,
errors, measid and the intra-night time pattern (exposure spacing, hence every intra-night tracklet's rate/direction) are
untouched, so each night's detection density, tracklet population, noise, artifacts and static-sky structure are the real
ones. A real object's night-to-night displacement no longer matches the time gap it is given, so it cannot be linked.
The permutation is REFUSED unless, for every pair of nights (i,j), | |t'_j - t'_i| - |t_j - t_i| | > --min-gap-mismatch
(default 0.3 d): no pair of nights keeps its real time gap, forward or reversed, so no pair, hence no triple, of
detections of one real object stays kinematically consistent (for rates v, the mismatch is v*0.3 d >= 4.5' at v=0.25 deg/d,
against a ~1.6' clustering radius).

Null "sky" (sky offsets). Times, observer geometry and exposure structure are exactly the real ones. Each night's whole
detection set (and its image pointings) is translated on the sky by a random offset drawn uniformly from a disk of radius
--sky-radius deg (default 0.35), redrawn until all 10 night-pair separations exceed --sky-minsep (default 0.2 deg). Intra-night
structure is untouched; cross-night continuity of real objects is destroyed. Cost: the footprint shifts, so fewer detections
overlap across nights (biases chance linkages DOWN), and static-position structure (artifacts at fixed sky positions,
chip gaps) is decorrelated between nights (also biases DOWN).

--identity writes the real input unchanged (harness control: must reproduce the frozen linkages byte for byte).

--plant N adds N synthetic linear movers (positive control; 23 detections each, one per exposure, 0.05 arcsec noise,
rate 0.05-0.6 deg/d, random direction, VR~21.5) AFTER the null transformation, using the null's own exposure times. They
carry measid fake.<i>.<k>.
"""
import argparse, itertools, json, pathlib
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True); ap.add_argument("--out", required=True)
g = ap.add_mutually_exclusive_group(required=True)
g.add_argument("--perm"); g.add_argument("--sky-seed", type=int); g.add_argument("--identity", action="store_true")
ap.add_argument("--min-gap-mismatch", type=float, default=0.3)
ap.add_argument("--sky-radius", type=float, default=0.35); ap.add_argument("--sky-minsep", type=float, default=0.2)
ap.add_argument("--plant", type=int, default=0); ap.add_argument("--plant-seed", type=int, default=1)
a = ap.parse_args()
src = pathlib.Path(a.src); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

dets = pd.read_csv(src / "dets.csv", dtype={"measid": str, "exposure": str})
imgs = pd.read_csv(src / "imgs.txt", sep=r"\s+", header=None, names=["mid", "ra", "dec", "obs"], dtype={"obs": str})
NIGHT0 = (4.7204 + 12) / 24
dets["night"] = np.floor(dets.mjd_mid - NIGHT0).astype(int)
imgs["night"] = np.floor(imgs.mid - NIGHT0).astype(int)
nights = sorted(dets.night.unique()); assert nights == sorted(imgs.night.unique()), "image/detection night mismatch"
n = len(nights); N = {nt: i for i, nt in enumerate(nights)}
dets["nk"] = dets.night.map(N); imgs["nk"] = imgs.night.map(N)
T = np.array([imgs.mid[imgs.nk == k].mean() for k in range(n)])
meta = {"src": str(src), "nights": [int(x) for x in nights], "night_mean_mid_mjd": T.tolist(), "n_dets": int(len(dets))}


def pair_mismatch(p):
    tp = T[list(p)]
    return min(abs(abs(tp[j] - tp[i]) - abs(T[j] - T[i])) for i in range(n) for j in range(i + 1, n))


dets["dt"] = 0.0; imgs["dt"] = 0.0; dets["dra"] = 0.0; dets["ddec"] = 0.0; imgs["dra"] = 0.0; imgs["ddec"] = 0.0
if a.identity:
    meta["null"] = "identity"
elif a.perm is not None:
    p = [int(x) for x in a.perm.split(",")]
    assert sorted(p) == list(range(n)), f"perm must be a permutation of 0..{n-1}"
    mm = pair_mismatch(p)
    assert mm > a.min_gap_mismatch, f"perm {p}: smallest pair-gap mismatch {mm:.3f} d <= {a.min_gap_mismatch}: a pair of nights stays consistent"
    dtk = T[p] - T
    dets["dt"] = dets.nk.map(dict(enumerate(dtk))); imgs["dt"] = imgs.nk.map(dict(enumerate(dtk)))
    meta.update(null="perm", perm=p, night_shift_days=dtk.tolist(), min_pair_gap_mismatch_days=float(mm),
                fixed_nights=[k for k in range(n) if p[k] == k])
else:
    rng = np.random.default_rng(a.sky_seed)
    for _ in range(100000):
        r = a.sky_radius * np.sqrt(rng.uniform(size=n)); th = rng.uniform(0, 2 * np.pi, n)
        o = np.c_[r * np.cos(th), r * np.sin(th)]
        sep = min(np.hypot(*(o[i] - o[j])) for i in range(n) for j in range(i + 1, n))
        if sep > a.sky_minsep:
            break
    else:
        raise SystemExit("no sky offsets satisfy the separation constraint")
    for col, k in (("dra", 0), ("ddec", 1)):
        dets[col] = dets.nk.map(dict(enumerate(o[:, k]))); imgs[col] = imgs.nk.map(dict(enumerate(o[:, k])))
    meta.update(null="sky", sky_seed=a.sky_seed, offsets_deg_east_north=o.tolist(), min_pair_sep_deg=float(sep),
                sky_radius=a.sky_radius, sky_minsep=a.sky_minsep)

# apply: dec first, RA offset is on-sky east offset
for d in (dets, imgs):
    d["dec_n"] = d["dec"] + d.ddec
    d["ra_n"] = (d["ra"] + d.dra / np.cos(np.radians(d.dec_n))) % 360.0
    tcol = "mjd_mid" if d is dets else "mid"
    d["t_n"] = d[tcol] + d.dt
assert (dets.dec_n.abs() < 90).all()
nd = dets.copy()
nd["ra"], nd["dec"], nd["mjd_mid"] = nd.ra_n, nd.dec_n, nd.t_n
nd["src_idx"] = nd.idx

if a.plant:
    rng = np.random.default_rng(a.plant_seed)
    ex = imgs.sort_values("t_n").reset_index(drop=True)
    expname = nd.groupby("exposure").mjd_mid.mean()
    # map exposure name -> shifted mid-time via nearest image (same count, order preserved within the sort)
    exp_t = {e: nd.loc[nd.exposure == e, "mjd_mid"].iloc[0] for e in nd.exposure.unique()}
    exp_order = sorted(exp_t, key=exp_t.get)
    cx, cy = ex.ra_n.mean(), ex.dec_n.mean()
    rows = []; planted = []
    t0 = ex.t_n.min() + (ex.t_n.max() - ex.t_n.min()) / 2
    for i in range(a.plant):
        rate = rng.uniform(0.05, 0.6); pa = rng.uniform(0, 2 * np.pi)
        # start so that the mid-arc position is inside +-0.6 deg of the centre
        x0, y0 = rng.uniform(-0.6, 0.6, 2)
        for kk, e in enumerate(exp_order):
            t = exp_t[e]; dtd = t - t0
            x = x0 + rate * dtd * np.sin(pa) + rng.normal(0, 0.05 / 3600); y = y0 + rate * dtd * np.cos(pa) + rng.normal(0, 0.05 / 3600)
            dec = cy + y; ra = cx + x / np.cos(np.radians(dec))
            rows.append(dict(idx=-1, mjd_mid=t, ra=ra, dec=dec, mag_auto=21.5 + rng.normal(0, 0.1), band="V", obscode="W84",
                             sigmag=0.05, sig_ra=0.05, sig_dec=0.05, measid=f"fake.{i}.{kk}", exposure=e, ndet=1, src_idx=-1))
        planted.append(dict(i=i, rate_deg_d=rate, pa_rad=pa, x0=x0, y0=y0))
    nd = pd.concat([nd, pd.DataFrame(rows)], ignore_index=True)
    meta["planted"] = planted

nd = nd.sort_values(["mjd_mid", "measid"]).reset_index(drop=True)
nd["idx"] = np.arange(len(nd))
cols = ["idx", "mjd_mid", "ra", "dec", "mag_auto", "band", "obscode", "sigmag", "sig_ra", "sig_dec", "measid", "exposure", "ndet"]
nd[cols].to_csv(out / "dets.csv", index=False, float_format="%.15g")
nd[["idx", "measid", "src_idx", "nk"]].to_csv(out / "idx_map.csv", index=False)
im = imgs.copy(); im["ra"], im["dec"], im["mid"] = im.ra_n, im.dec_n, im.t_n
im = im.sort_values("mid")
with open(out / "imgs.txt", "w") as f:
    for r in im.itertuples():
        f.write(f"{r.mid:.8f} {r.ra:.6f} {r.dec:.6f} {r.obs}\n")
(out / "colformat.txt").write_text((src / "colformat.txt").read_text())
meta["rows_out"] = int(len(nd))
(out / "null.json").write_text(json.dumps(meta, indent=1) + "\n")
print(json.dumps({k: v for k, v in meta.items() if k not in ("planted", "night_mean_mid_mjd")}))
