"""Attack 2: label radius, chance alignment, membership rule. Own matcher (common.label) on ephemerides.csv vs raw meas.
Writes a2_variants.csv, a2_membership.csv, a2_shift_recoveries.csv."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *

SEEDS = [20261102, 1, 2, 3, 4]
M = meas(); L = linkages(); D05, D0, D1 = denominators(); ex = exposures()
eph = ephem(); E0 = eph_frame(eph)
DET271 = set(pd.read_csv(f"{TRUTH}/stage_attribution_delta0.5.csv").query("detectable_2arcsec").designation)  # reproduced in a1
REC_TRUE = None
rows, shift_rec = [], []


def run(name, E, **kw):
    global REC_TRUE
    lab = label(M, E, **kw)
    la = lab.merge(M[["measid", "expnum", "night"]], on="measid")
    S1 = nights_ge(la)
    r, REC, g = score(L, lab, D05, D0, D1, DET271)
    if name == "baseline (theirs, cap 2)":
        REC_TRUE = REC
    r.update(variant=name, labels=len(lab), label_objects=int(lab.designation.nunique()), S1_of_301=len(S1 & D05),
             eff_vs_S1=round(len(REC & D05 & S1) / max(1, len(S1 & D05)), 4),
             rec301_also_true=len(REC & D05 & REC_TRUE) if REC_TRUE is not None else None)
    rows.append(r); print({k: r[k] for k in ("variant", "labels", "rec301", "completeness", "pure", "purity", "mislink_multi_known", "known_plus_unlabelled", "S1_of_301")}, flush=True)
    return lab, REC, g


lab0, REC0, g0 = run("baseline (theirs, cap 2)", E0)
for cap in (0.5, 1.0, 3.0, 5.0):
    run(f"theirs, cap {cap}", E0, cap=cap)
run("theirs, cap 2, no-uncertainty objects 5", E0, cap=2.0, nounc=5.0)
run("theirs, cap 2, no-uncertainty objects 1", E0, cap=2.0, nounc=1.0)
run("theirs, no cap (cap 60)", E0, cap=60.0, nounc=2.0)
for f in (0.3, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0):
    run(f"fixed {f}", E0, radius="fixed", fixed=f)

# ---- spatial shifts: one random direction per object (constant over all exposures, so the shifted track keeps the object's motion)
objs = np.array(sorted(E0.designation.unique()))
for s in (2.0, 5.0, 10.0, 30.0, 60.0):
    for seed in SEEDS:
        rng = np.random.default_rng(seed); th = dict(zip(objs, rng.uniform(0, 2 * np.pi, len(objs))))
        t = E0.designation.map(th).values
        E = E0.copy(); E["ra"], E["dec"] = offset_radec(E0.ra.values, E0.dec.values, s * np.cos(t), s * np.sin(t))
        lab, REC, g = run(f"shift {s:g}\" seed {seed}", E)
        for d in sorted(REC & D05):
            shift_rec.append(dict(shift=s, seed=seed, designation=d, true_recovered=d in REC0))
    # fixed 2" radius too (the cap the 95 no-uncertainty objects get), one seed
    rng = np.random.default_rng(SEEDS[0]); th = dict(zip(objs, rng.uniform(0, 2 * np.pi, len(objs)))); t = E0.designation.map(th).values
    E = E0.copy(); E["ra"], E["dec"] = offset_radec(E0.ra.values, E0.dec.values, s * np.cos(t), s * np.sin(t))
    run(f"shift {s:g}\" seed {SEEDS[0]}, fixed 2\" radius", E, radius="fixed", fixed=2.0)

# ---- time shifts
ex["i"] = range(len(ex))
nxt = {}
for n, e in ex.groupby("night"):
    ids = list(e.expnum)
    for k, x in enumerate(ids):
        nxt[x] = ids[k + 1] if k + 1 < len(ids) else ids[k - 1]
Ei = E0.set_index(["designation", "expnum"])
E = E0.copy(); src = Ei.loc[list(zip(E0.designation, E0.expnum.map(nxt)))]
E["ra"], E["dec"] = src.ra.values, src.dec.values
run("time: neighbouring exposure's prediction (same night, ~4.6 min)", E)
# prediction moved along its own rate by dt seconds (dt = -20 s = exposure start)
rate_e, rate_n = eph.ra_rate_arcsec_h.values, eph.dec_rate_arcsec_h.values
for dt in (-120, -60, -20, 20, 60, 120):
    E = E0.copy(); E["ra"], E["dec"] = offset_radec(E0.ra.values, E0.dec.values, rate_e * dt / 3600, rate_n * dt / 3600)
    run(f"time: dt {dt:+d} s along rate", E)
# prediction from a different night at the same exposure index (whole-night shift: should destroy everything)
nights = sorted(ex.night.unique()); ex_by_n = {n: list(e.expnum) for n, e in ex.groupby("night")}
m2 = {}
for k, n in enumerate(nights):
    o = nights[(k + 1) % len(nights)]
    for a, b in zip(ex_by_n[n], ex_by_n[o] + ex_by_n[o][:1]):
        m2[a] = b
E = E0.copy(); src = Ei.loc[list(zip(E0.designation, E0.expnum.map(m2)))]; E["ra"], E["dec"] = src.ra.values, src.dec.values
run("time: next night's prediction", E)

V = pd.DataFrame(rows); V.to_csv(f"{OUT}/a2_variants.csv", index=False)
pd.DataFrame(shift_rec).to_csv(f"{OUT}/a2_shift_recoveries.csv", index=False)

# ---- membership rule
best = g0[(g0.nights >= 3)].sort_values("frac", ascending=False).drop_duplicates("designation")
best = best[best.designation.isin(D05)]
mem = {}
for fm in (1.0, 0.95, 0.90, 0.80, 0.75, 0.50):
    mem[f"rec301_frac>={fm}"] = int((best.frac >= fm - 1e-12).sum())
rec270 = best[best.frac >= 0.9]
mem["of_270_need_allowance_frac<1"] = int((rec270.frac < 1).sum())
mem["of_270_need_allowance_list"] = rec270[rec270.frac < 1][["linkage_id", "designation", "n_obj", "n_det", "frac"]].to_dict("records")
# nights rule
for mn in (2, 4):
    r, REC, _ = score(L, lab0, D05, D0, D1, DET271, min_nights=mn); mem[f"rec301_min_nights_{mn}"] = r["rec301"]
# objects split over >1 linkage
mm = g0[g0.designation.isin(D05)].groupby("designation").linkage_id.nunique()
mem["objects_301_in_>1_linkage"] = int((mm > 1).sum())
json.dump(mem, open(f"{OUT}/a2_membership.json", "w"), indent=1, default=str)
print(json.dumps(mem, indent=1, default=str))
