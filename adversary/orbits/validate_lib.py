"""Validate advlib: round trips, against OpenOrb's own element percentiles, against find_orb's
state at a second epoch (find_orb is unperturbed), and n-body vs two-body size over ~1 d."""
import json, sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advlib as A

PR7 = "/tmp/gp-scratch/asteroids/adv-recovery/pr7"
SAMP = "~/dev/projects/asteroids/data/m1/verify/orbits/floor"
out = []

ref = pd.read_csv(f"{PR7}/results/truth/F1/reference_orbits.csv")
X = A.kep_to_cart(ref.a, ref.e, ref.i, ref.node, ref.argperi, ref.M)
k = A.cart_to_kep(X)
err = {c: np.max(np.abs(A.wrap_to(k[c], ref[c].values) - ref[c].values)) for c in ("a", "e", "i", "node", "argperi", "M")}
out.append(("roundtrip kep->cart->kep, 306 JPL orbits, max abs err", err))

# propagate forward 30 d and back
Y = A.kepler_prop(A.kepler_prop(X, 30.0), -30.0)
out.append(("2-body +30 d / -30 d round trip, max |dr| au, |dv| au/d",
            (float(np.abs(Y[:, :3] - X[:, :3]).max()), float(np.abs(Y[:, 3:] - X[:, 3:]).max()))))
# 2-body propagation vs mean-anomaly advance
k30 = A.cart_to_kep(A.kepler_prop(X, 30.0))
Mexp = (ref.M.values + np.degrees(np.sqrt(A.GM / ref.a.values ** 3)) * 30.0) % 360
out.append(("2-body 30 d vs analytic M advance, max |dM| deg",
            float(np.max(np.abs(A.wrap_to(k30["M"], Mexp) - Mexp)))))

# find_orb: elements at MJD 56772 vs state_vect at covar epoch (find_orb fitted unperturbed)
fo = pd.read_csv(f"{PR7}/results/pipeline/orbits_floor0.1/findorb.csv").set_index("linkage_id")
cov = {json.loads(l)["linkage_id"]: json.loads(l) for l in open(f"{PR7}/results/pipeline/orbits_floor0.1/findorb_covar.jsonl")}
dr = []
for lid, j in cov.items():
    r = fo.loc[lid]
    if not (r.e < 1) or pd.isna(r.a):
        continue
    x = A.kep_to_cart(r.a, r.e, r.i, r.node, r.argperi, r.M)
    xs = A.kepler_prop(x, (j["epoch_jd"] - 2400000.5) - 56772.0)[0]
    dr.append(np.linalg.norm(xs[:3] - np.array(j["state_vect"][:3])))
dr = np.array(dr)
out.append(("find_orb elements@56772 -> 2-body -> covar epoch vs state_vect: n, median, max |dr| au",
            (len(dr), float(np.median(dr)), float(dr.max()))))

# OpenOrb: my weighted quantiles of a, e vs oorb.csv percentiles
oo = pd.read_csv(f"{PR7}/verify/orbits/oorb.csv").set_index("linkage_id")
rel = []
for lid in oo.index[oo.failed == 0][:60]:
    S = np.load(f"{SAMP}/{lid}/samples_state.npy"); w = np.load(f"{SAMP}/{lid}/samples_weight.npy")
    kk = A.cart_to_kep(S)
    m = kk["e"] < 1
    for el in ("a", "e", "i"):
        q = A.wquantile(kk[el][m], w[m], [0.00135, 0.5, 0.99865])
        ref3 = oo.loc[lid, [f"p00135_{el}", f"p50_{el}", f"p99865_{el}"]].values.astype(float)
        rel.append(np.max(np.abs(q - ref3) / np.abs(ref3)))
out.append(("my weighted 0.135/50/99.865% of a,e,i vs oorb.csv, 60 linkages: median, max rel diff",
            (float(np.median(rel)), float(np.max(rel)))))

# n-body vs 2-body over 1 d and 2 d for the JPL orbits (size of the perturbation term)
d1 = []
for dt in (1.0, 2.0):
    Xn = A.nbody_prop(X[:40], 56772.0, 56772.0 + dt)
    X2 = A.kepler_prop(X[:40], dt)
    d1.append((dt, float(np.median(np.linalg.norm(Xn[:, :3] - X2[:, :3], axis=1))),
               float(np.max(np.linalg.norm(Xn[:, :3] - X2[:, :3], axis=1)))))
# n-body round trip
Xb = A.nbody_prop(A.nbody_prop(X[:10], 56772.0, 56774.0), 56774.0, 56772.0)
out.append(("n-body minus 2-body position after dt (dt, median, max au), 40 JPL orbits", d1))
out.append(("n-body 2 d round trip max |dr| au", float(np.abs(Xb[:, :3] - X[:10, :3]).max())))

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "validate_lib.txt"), "w") as f:
    for k_, v in out:
        print(k_, ":", v)
        f.write(f"{k_}: {v}\n")
