"""Check my chi^2 machinery (pyoorb ephemeris of a Horizons state) against JPL Horizons'
own astrometric RA/Dec from the same site at the same UTC times. Differences here are
model differences (frame, light-time, topocentre, time scales, perturbers), not data errors."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import oorbrun as O
from fetch import horizons_vectors, horizons_observer

for arcname in sys.argv[1:]:
    a = [x for x in json.load(open(os.path.join(HERE, "arcs.json"))) if x["arc"] == arcname][0]
    t = np.array([O.iso_to_mjd_utc(o["obsTime"]) for o in a["obs"]])
    ep = float(np.round(0.5 * (t.min() + t.max())))
    tr = np.array(horizons_vectors(a["desig"] + ";", ep + 2400000.5))
    O.init()
    ra, de = O.ephem(tr, ep, a["stn"], t)
    hz = np.array(horizons_observer(a["desig"] + ";", a["stn"], t + 2400000.5))
    dra = ((ra[0] - hz[:, 0] + 180) % 360 - 180) * np.cos(np.radians(de[0])) * 3600 * 1000
    dde = (de[0] - hz[:, 1]) * 3600 * 1000
    print("%s %s  pyoorb - Horizons [mas]: dRA mean %.1f sd %.1f max %.1f | dDec mean %.1f sd %.1f max %.1f"
          % (arcname, a["stn"], dra.mean(), dra.std(), np.abs(dra).max(), dde.mean(), dde.std(),
             np.abs(dde).max()))
