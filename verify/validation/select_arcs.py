"""Cut short validation arcs from MPC get-obs data.

Rule (fixed before any fit was run):
  objects: numbered MBAs 100000, 200000, 300000, 400000, 500000 (round numbers, not chosen by
  orbit), NEOs (68950) 2002 QF15 and (163249) 2002 GT.
  For each object and single station, with optical CCD obs that carry ADES rmsRA/rmsDec:
  group by night (obsTime - station longitude, i.e. local date; approximated as UTC-12h floor
  for the stations in use), keep nights with 2-5 obs, and look for windows of <= 14 days holding
  3 or 4 such nights. Take the most recent window, then the most recent one starting >= 300 days
  earlier, up to 3 windows per object. Within a night keep the first 5 obs at most.
  Fallback when no rms-bearing window exists: use any CCD window and sigma = 0.5" (flagged).
"""
import sys, os, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from fetch import mpc_get_obs
from astropy.time import Time

OBJECTS = ["100000", "200000", "300000", "400000", "500000", "68950", "163249"]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arcs.json")


def nights(obs, need_rms):
    by = collections.defaultdict(list)
    for o in obs:
        if o.get("mode") != "CCD" or o.get("Obstype") != "optical" or o.get("deprecated"):
            continue
        if need_rms and not (o.get("rmsra") and o.get("rmsdec")):
            continue
        t = Time(o["obstime"].rstrip("Z"), scale="utc")
        by[(o["stn"], int(t.mjd - 0.5))].append((t.mjd, o))
    return by


def windows(by):
    out = []
    stations = sorted({k[0] for k in by})
    for stn in stations:
        ns = sorted(k[1] for k in by if k[0] == stn and 2 <= len(by[k]) <= 5)
        for i, n0 in enumerate(ns):
            sel = [n for n in ns[i:] if n - n0 <= 14]
            if len(sel) >= 3:
                sel = sel[:4]
                out.append((sel[-1], stn, sel))
    return sorted(out, reverse=True)


arcs = []
for d in OBJECTS:
    obs = mpc_get_obs(d)
    for need_rms in (True, False):
        by = nights(obs, need_rms)
        ws = windows(by)
        if ws:
            break
    chosen = []
    for end, stn, sel in ws:
        if all(sel[0] <= c[2][0] - 300 for c in chosen):
            chosen.append((end, stn, sel))
        if len(chosen) == 3:
            break
    for k, (end, stn, sel) in enumerate(chosen):
        rows = []
        for n in sel:
            for mjd, o in sorted(by[(stn, n)], key=lambda x: x[0])[:5]:
                rows.append({"obsTime": o["obstime"], "mjd_utc": mjd, "ra": float(o["ra"]),
                             "dec": float(o["dec"]),
                             "rmsRA": float(o["rmsra"]) if o.get("rmsra") else 0.5,
                             "rmsDec": float(o["rmsdec"]) if o.get("rmsdec") else 0.5,
                             "mag": o.get("mag"), "band": o.get("band"), "stn": stn,
                             "obsid": o.get("obsid")})
        arcs.append({"arc": "%s_%d" % (d, k), "desig": d, "stn": stn, "rms_from_ades": need_rms,
                     "nights": len(sel), "nobs": len(rows),
                     "span_d": rows[-1]["mjd_utc"] - rows[0]["mjd_utc"], "obs": rows})
        print(arcs[-1]["arc"], stn, need_rms, len(sel), len(rows), round(arcs[-1]["span_d"], 2),
              rows[0]["obsTime"][:10])
json.dump(arcs, open(OUT, "w"), indent=1)
