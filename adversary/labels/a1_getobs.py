"""Attack 1 (section 6): recompute the MPC get-obs confirmation counts from the team's cached get-obs responses (MPC data,
uncommitted: data/m1/truth/getobs/<sha256(designation)>.json), own parser and matcher, own labels (a1_labels_mine.csv).
Match: W84 observation with |obstime - (mjd + exptime/2)| <= 3 s and separation <= 1.5". Writes a1_getobs.json."""
import sys, os, json, hashlib
sys.path.insert(0, "~/dev/projects/.sessions/asteroids/adv-recovery/adversary/labels")
import numpy as np, pandas as pd
from common import *

G = "~/dev/projects/asteroids/data/m1/truth/getobs"
conf = pd.read_csv(f"{TRUTH}/mpc_getobs_confirmation.csv")
M = meas(); ex = exposures(); L = linkages()
lab = pd.read_csv(f"{OUT}/a1_labels_mine.csv")
D05, D0, D1 = denominators()
_, REC, _ = score(L, lab, D05, D0, D1)
R = dict(recovered=len(REC), conf_rows=len(conf), conf_set_equal_recovered=set(conf.designation) == REC)
tmid = dict(zip(ex.expnum, ex.mjd + ex.exptime / 86400 / 2))
ours = L.merge(lab[["measid", "designation"]], on="measid").merge(M[["measid", "ra", "dec", "expnum"]], on=["measid", "expnum"])
ours["t"] = ours.expnum.map(tmid)
tot = matched = full = part = none = 0; nowin = []
for _, c in conf.iterrows():
    p = f"{G}/{hashlib.sha256(str(c.mpc_designation_used).encode()).hexdigest()}.json"
    d = json.load(open(p))
    obs = pd.DataFrame(d[0]["ADES_DF"]) if isinstance(d, list) and d and "ADES_DF" in d[0] else pd.DataFrame()
    o = ours[ours.designation == c.designation]
    n = len(o); tot += n; k = 0
    if len(obs):
        obs = obs[obs.stn == "W84"].copy()
        obs["t"] = (pd.to_datetime(obs.obstime.str.rstrip("Z")) - pd.Timestamp("1858-11-17")).dt.total_seconds() / 86400
        obs = obs[(obs.t > 56768) & (obs.t < 56776)]
        if len(obs):
            ora, ode = obs.ra.astype(float).values, obs.dec.astype(float).values
            for _, r in o.iterrows():
                dt = np.abs(obs.t.values - r.t) * 86400
                s = sep_arcsec(np.full(len(obs), r.ra), np.full(len(obs), r.dec), ora, ode)
                k += int(((dt <= 3) & (s <= 1.5)).any())
        if len(obs) == 0: nowin.append(c.designation)
    else:
        nowin.append(c.designation)
    matched += k; full += k == n; part += 0 < k < n; none += k == 0
R.update(our_detections=tot, matched=matched, frac=round(matched / tot, 4), objects_full=full, objects_partial=part, objects_none=none,
         objects_without_W84_in_window=nowin)
json.dump(R, open(f"{OUT}/a1_getobs.json", "w"), indent=1); print(json.dumps(R, indent=1))
