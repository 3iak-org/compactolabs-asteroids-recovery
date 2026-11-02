"""Diagnostic: for each validation arc, chi^2 of the JPL (Horizons) state vs a uniform shift of
all obsTimes (-120..+120 s, 1 s grid), at the arc's fit epoch. Writes timeshift.csv."""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import oorbrun as O
from fetch import horizons_vectors

rows = []
res = {r["arc"]: r for r in csv.DictReader(open(os.path.join(HERE, "results.csv")))}
for a in json.load(open(os.path.join(HERE, "arcs.json"))):
    obs = a["obs"]
    for o in obs:
        o["mjd_utc"] = O.iso_to_mjd_utc(o["obsTime"])
    ep = float(res[a["arc"]]["epoch_tt"])
    tr = np.array(horizons_vectors(a["desig"] + ";", ep + 2400000.5))
    grid = np.arange(-120, 121, 1.0)
    c = np.array([O.chi2(tr, ep, [dict(o, mjd_utc=o["mjd_utc"] + dt / 86400) for o in obs])[0][0]
                  for dt in grid])
    j = int(np.argmin(c))
    rows.append({"arc": a["arc"], "stn": a["stn"], "chi2_truth_dt0": "%.2f" % c[grid == 0][0],
                 "best_dt_s": "%.0f" % grid[j], "chi2_truth_best_dt": "%.2f" % c[j],
                 "nobs": len(obs)})
    print(rows[-1], flush=True)
with open(os.path.join(HERE, "timeshift.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
