"""Sampler calibration with a KNOWN error model (verify env python).

For the second arc of each validation object that has one ("<desig>_1", a fixed rule; all are
route M - route L costs ~1 h per arc and is not covered here), replace the observed
RA/Dec by the JPL Horizons state's OpenOrb ephemeris at the same UTC times and station, plus
Gaussian noise N(0, sigma) with each observation's own sigma (seeded, reproducible).  Then fit
exactly as for real data and ask where the generating state falls.  Here the stated sigma is
true by construction, so this isolates the sampler; the real-data run (run_validation.py)
measures sampler + archive error model together.  (pyoorb's ephemeris agrees with Horizons'
own astrometric RA/Dec to 0.2 mas at W84/X05/I41: ephem_check.py.)
Output: verify/validation/results_synthetic.csv
"""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import oorbrun as O
from fetch import horizons_vectors

WORK = "~/dev/projects/asteroids/data/m1/verify/validation_synthetic"
OUT = os.path.join(HERE, "results_synthetic.csv")
FIELDS = ["arc", "stn", "nobs", "sigma_med_arcsec", "epoch_tt", "failed", "route", "stage1", "stage2_ladder",
          "runtime_s", "nsamp", "ess", "chi2_min", "chi2_truth", "dchi2_truth", "in_1sig_lr",
          "in_3sig_lr", "cred_level_truth", "a_truth", "a_p00135", "a_p50", "a_p99865",
          "a_pct_truth"]
done = {r["arc"]: r for r in csv.DictReader(open(OUT))} if os.path.exists(OUT) else {}
arcs = [a for a in json.load(open(os.path.join(HERE, "arcs.json"))) if a["arc"].endswith("_1")]
rng = np.random.default_rng(20261031)
for a in arcs:
    obs = [dict(o) for o in a["obs"]]
    for o in obs:
        o["mjd_utc"] = O.iso_to_mjd_utc(o["obsTime"])
    t = np.array([o["mjd_utc"] for o in obs])
    ep = float(np.round(0.5 * (t.min() + t.max())))
    tr = np.array(horizons_vectors(a["desig"] + ";", ep + 2400000.5))
    O.init()
    ra, de = O.ephem(tr, ep, a["stn"], t)
    nra, nde = rng.standard_normal(len(obs)), rng.standard_normal(len(obs))  # drawn for every arc
    if a["arc"] in done:
        continue
    for k, o in enumerate(obs):
        o["dec"] = float(de[0, k] + nde[k] * o["rmsDec"] / 3600.0)
        o["ra"] = float((ra[0, k] + nra[k] * o["rmsRA"] / 3600.0 / np.cos(np.radians(o["dec"]))) % 360)
    r = O.fit(obs, "S" + a["desig"], os.path.join(WORK, a["arc"]), epoch_tt=ep)
    row = {"arc": a["arc"], "stn": a["stn"], "nobs": len(obs), "epoch_tt": ep,
           "sigma_med_arcsec": "%.4f" % np.median([o["rmsRA"] for o in obs]),
           "route": r.get("route", ""), "stage1": r.get("stage1"),
           "stage2_ladder": r.get("stage2_ladder", ""),
           "runtime_s": "%.1f" % (r.get("stage1_runtime_s", 0) + r.get("stage2_runtime_s", 0)),
           "a_truth": "%.6f" % O.kepler(tr)["a"][0]}
    if "failed" in r:
        row["failed"] = r["failed"][:150]
    else:
        S, w = r["state"], O.weights(r)
        c2, _ = O.chi2(S, ep, obs)
        ct = O.chi2(tr, ep, obs)[0][0]
        d = ct - c2.min()
        k = O.kepler(S)
        row.update(failed="", nsamp=len(S), ess="%.1f" % O.ess(w), chi2_min="%.4f" % c2.min(),
                   chi2_truth="%.4f" % ct, dchi2_truth="%.4f" % d, in_1sig_lr=d <= O.CHI2_6_1SIG,
                   in_3sig_lr=d <= O.CHI2_6_3SIG, cred_level_truth="%.4f" % w[c2 < ct].sum(),
                   a_p00135="%.6f" % O.wquantile(k["a"], w, .00135),
                   a_p50="%.6f" % O.wquantile(k["a"], w, .5),
                   a_p99865="%.6f" % O.wquantile(k["a"], w, .99865),
                   a_pct_truth="%.4f" % w[k["a"] < O.kepler(tr)["a"][0]].sum())
    done[a["arc"]] = row
    print(row, flush=True)
    with open(OUT, "w", newline="") as f:
        wr = csv.DictWriter(f, FIELDS)
        wr.writeheader()
        for x in arcs:
            if x["arc"] in done:
                wr.writerow({kk: done[x["arc"]].get(kk, "") for kk in FIELDS})
