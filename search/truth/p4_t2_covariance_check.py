"""§8 check of T2 on the agree / agree-weak linkages (astro-truth, 2026-11-02).

check-recovery's T2 (verify/lib/compare.py t2_cart) computes D2 = d' C^-1 d with np.linalg.solve on find_orb's
stated 6x6 Cartesian covariance (orbits_floor0.1/findorb_covar.jsonl, 12 significant digits).  Those matrices are
numerically singular (correlations ~1), and for 41 of the 43 agree-weak linkages the smallest eigenvalue is NEGATIVE
(the CSV flag F-cov-not-PD).  D2 then has no meaning and can be negative.

This script re-does T2 with different code from verify/: samples (OpenOrb MCMC output, data/m1/verify/orbits/floor/
<L>/samples_state.npy + samples_weight.npy) are moved to find_orb's covariance epoch with a plain two-body f-and-g
(universal variable) propagator instead of OpenOrb n-body, and D2 is evaluated (a) as check does (raw solve) and
(b) in the eigenbasis with eigenvalues floored at 1e-14 * the largest.  Nothing here changes a verdict; it reports.
Usage: python -I p4_t2_covariance_check.py <out.csv>
"""
import csv, json, sys
import numpy as np
K2 = 0.01720209895 ** 2
ROOT = "~/dev/projects/asteroids/data/m1/verify/orbits/floor/"


def stumpff(z):
    if abs(z) < 1e-8:
        return 1 / 2 - z / 24, 1 / 6 - z / 120
    if z > 0:
        s = np.sqrt(z)
        return (1 - np.cos(s)) / z, (s - np.sin(s)) / s ** 3
    s = np.sqrt(-z)
    return (np.cosh(s) - 1) / (-z), (np.sinh(s) - s) / s ** 3


def prop(x, dt):
    r0, v0 = x[:3], x[3:]
    R = np.linalg.norm(r0); rv = r0 @ v0
    alpha = 2 / R - (v0 @ v0) / K2; mu = np.sqrt(K2)
    chi = mu * dt / R
    for _ in range(100):
        z = alpha * chi * chi; C, S = stumpff(z)
        F = rv / mu * chi * chi * C + (1 - alpha * R) * chi ** 3 * S + R * chi - mu * dt
        dF = rv / mu * chi * (1 - z * S) + (1 - alpha * R) * chi * chi * C + R
        d = F / dF; chi -= d
        if abs(d) < 1e-13:
            break
    z = alpha * chi * chi; C, S = stumpff(z)
    f = 1 - chi * chi / R * C; g = dt - chi ** 3 / mu * S
    r = f * r0 + g * v0; rn = np.linalg.norm(r)
    return np.concatenate([r, mu / (rn * R) * chi * (z * S - 1) * r0 + (1 - chi * chi / rn * C) * v0])


def main(out):
    cmp = {r["linkage_id"]: r for r in csv.DictReader(open("verify/comparison_floor.csv"))}
    cov = {}
    for l in open("results/pipeline/orbits_floor0.1/findorb_covar.jsonl"):
        j = json.loads(l); cov[j["linkage_id"]] = j
    rows = []
    for lid, r in cmp.items():
        if r["F_verdict"] not in ("agree", "agree-weak"):
            continue
        j = cov[lid]; sv = np.array(j["state_vect"]); C = np.array(j["covar"])
        dt = j["epoch_jd"] - 2400000.5 - 56772.0
        S = np.load(ROOT + lid + "/samples_state.npy"); w = np.load(ROOT + lid + "/samples_weight.npy"); w = w / w.sum()
        d = np.array([prop(s, dt) for s in S]) - sv
        D2 = np.einsum("ni,ni->n", d, np.linalg.solve(C, d.T).T)
        lam, V = np.linalg.eigh(C)
        D2c = ((d @ V) ** 2 / np.clip(lam, lam[-1] * 1e-14, None)).sum(1)
        rows.append(dict(linkage_id=lid, verdict=r["F_verdict"], f_in_check=float(r["F_f_in"]),
                         f_in_raw_mine=w[D2 <= 20.06].sum(), frac_D2_negative=w[D2 < 0].sum(),
                         min_eig_over_max=lam[0] / lam[-1], f_in_eigfloor=w[D2c <= 20.06].sum()))
    with open(out, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1])
