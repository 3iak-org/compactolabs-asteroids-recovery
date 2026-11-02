"""Horizons check of (target, object) pairs: ephemeris at EVERY detection time (W84, UT JD), residuals
detection - prediction (arcsec; RA*cos dec, Dec).  Per pair: raw rms, mean offset, scatter about a constant offset,
per-night offsets, Horizons 3-sigma (RA, Dec), predicted V.
Usage: verify.py pairs.csv out.csv   (pairs.csv: target_id,name)"""
import re, sys
import numpy as np, pandas as pd
import jplq


def horizons_command(name):
    name = name.strip()
    m = re.match(r"^(\d+)\s", name + " ")
    if m and not re.match(r"^\d+[PDI]/", name): return f"{m.group(1)};"
    m = re.match(r"^\((.+)\)$", name)
    if m: return f"DES={m.group(1)};"
    m = re.match(r"^(\d*[PCDXAI]/\S+(?: \S+)?)", name)          # comets, e.g. C/2013 X1 (PANSTARRS), 29P/...
    if m: return f"DES={m.group(1).split(' (')[0]};CAP;NOFRAG"
    return name + ";"


def fetch(name, jds):
    url = jplq.horizons_url(horizons_command(name), jds)
    txt, m = jplq.get(url)
    if m["status"] != 200: return None, url, m, "http %s" % m["status"]
    out, hdr = jplq.parse_horizons(txt)
    if out is None: return None, url, m, hdr[:300]
    return out, url, m, ""


def num(x):
    try: return float(x)
    except Exception: return np.nan


def run(pairs, dets):
    res = []
    for _, p in pairs.iterrows():
        d = dets[dets.target_id == p.target_id].sort_values("jd")
        out, url, m, err = fetch(p["name"], list(d.jd.values))
        rec = dict(target_id=p.target_id, name=p["name"], url=url, sha256=m.get("sha256"), fetched_utc=m.get("fetched_utc"), error=err)
        if out is None or len(out) != len(d):
            rec["error"] = err or f"rows {0 if out is None else len(out)} != {len(d)}"; res.append(rec); continue
        R = [o["raw"] for o in out]
        kra = [k for k in R[0] if k.startswith("R.A.")][0]; kde = [k for k in R[0] if k.startswith("DEC_")][0]
        ra = np.array([num(r[kra]) for r in R]); de = np.array([num(r[kde]) for r in R])
        sra = np.array([num(r.get("RA_3sigma")) for r in R]); sde = np.array([num(r.get("DEC_3sigma")) for r in R])
        V = np.array([num(r.get("APmag", r.get("T-mag"))) for r in R])
        dx = ((d.ra.values - ra + 180) % 360 - 180) * np.cos(np.radians(de)) * 3600; dy = (d.dec.values - de) * 3600
        mx, my = dx.mean(), dy.mean()
        sc = np.sqrt(np.mean((dx - mx) ** 2 + (dy - my) ** 2))
        nights = np.floor(d.jd.values - 0.5 + 0.2)   # UT ~00-05h on each night -> same integer per night
        per = []
        for n in np.unique(nights):
            k = nights == n; per.append((dx[k].mean(), dy[k].mean()))
        per = np.array(per)
        rec.update(n_det=len(d), raw_rms=float(np.sqrt(np.mean(dx ** 2 + dy ** 2))), mean_dx=mx, mean_dy=my,
                   mean_offset=float(np.hypot(mx, my)), scatter_about_offset=float(sc),
                   night_offset_range=float(np.max(np.hypot(per[:, 0] - mx, per[:, 1] - my))) if len(per) else np.nan,
                   per_night=";".join(f"{a:.1f},{b:.1f}" for a, b in per),
                   sig3_ra=float(np.nanmedian(sra)) if np.isfinite(sra).any() else np.nan,
                   sig3_dec=float(np.nanmedian(sde)) if np.isfinite(sde).any() else np.nan,
                   V_horizons=float(np.nanmedian(V)) if np.isfinite(V).any() else np.nan, mag_med=float(d.mag.median()))
        res.append(rec)
    return pd.DataFrame(res)


if __name__ == "__main__":
    pairs = pd.read_csv(sys.argv[1]); dets = pd.read_csv("target_detections.csv")
    df = run(pairs, dets); df.to_csv(sys.argv[2], index=False)
    print(df.drop(columns=["url", "sha256", "fetched_utc"]).to_string())


def timeshift(target_id, name, dets, iters=3):
    """Along-track (timing) error test: find dt such that object(t + dt) matches the detections at t.
    Returns dt (h) and the residuals after the shift (rms, max, per-night means), plus the cross-track mean offset."""
    d = dets[dets.target_id == target_id].sort_values("jd")
    dt = 0.0; hist = []
    for it in range(iters + 1):
        out, url, m, err = fetch(name, list(d.jd.values + dt / 24))
        if out is None: return dict(error=err)
        R = [o["raw"] for o in out]
        kra = [k for k in R[0] if k.startswith("R.A.")][0]; kde = [k for k in R[0] if k.startswith("DEC_")][0]
        ra = np.array([num(r[kra]) for r in R]); de = np.array([num(r[kde]) for r in R])
        vx = np.array([num(r["dRA*cosD"]) for r in R]); vy = np.array([num(r["d(DEC)/dt"]) for r in R])
        dx = ((d.ra.values - ra + 180) % 360 - 180) * np.cos(np.radians(de)) * 3600; dy = (d.dec.values - de) * 3600
        v2 = np.mean(vx ** 2 + vy ** 2)
        step = np.mean(dx * vx + dy * vy) / v2           # hours
        hist.append(dict(dt_h=dt, rms=float(np.sqrt(np.mean(dx ** 2 + dy ** 2))), url=url, sha256=m.get("sha256")))
        if it < iters: dt += step
    vhat = np.array([vx.mean(), vy.mean()]) / np.sqrt(vx.mean() ** 2 + vy.mean() ** 2)
    along = dx * vhat[0] + dy * vhat[1]; cross = -dx * vhat[1] + dy * vhat[0]
    nights = np.floor(d.jd.values - 0.3)
    per = [(float(along[nights == n].mean()), float(cross[nights == n].mean())) for n in np.unique(nights)]
    return dict(target_id=target_id, name=name, dt_h=hist[-1]["dt_h"], rms_after_shift=hist[-1]["rms"],
                max_after_shift=float(np.max(np.hypot(dx, dy))), mean_along=float(along.mean()), mean_cross=float(cross.mean()),
                per_night_along_cross=";".join(f"{a:.2f},{b:.2f}" for a, b in per), history=json_hist(hist))


def json_hist(h):
    import json
    return json.dumps(h)


def sbdb(name):
    import json, urllib.parse
    s = name.strip()
    m = re.match(r"^(\d+)\s", s + " ")
    sstr = m.group(1) if m and "/" not in s.split()[0] else (re.search(r"\(([^)]+)\)", s).group(1) if "(" in s else s)
    url = "https://ssd-api.jpl.nasa.gov/sbdb.api?" + urllib.parse.urlencode({"sstr": sstr})
    txt, mm = jplq.get(url)
    if mm["status"] != 200: return dict(sbdb_error=mm["status"])
    o = json.loads(txt).get("orbit", {})
    return dict(sbdb_url=url, sbdb_sha256=mm["sha256"], U=o.get("condition_code"), data_arc_d=o.get("data_arc"),
                first_obs=o.get("first_obs"), last_obs=o.get("last_obs"), n_obs_used=o.get("n_obs_used"), orbit_id=o.get("orbit_id"))
