"""Summarise verify/validation/results.csv -> verify/validation/summary.md (verify env python).
Also computes, per arc, f_in_selfcov: the fraction of my own samples inside the 3-sigma
ellipsoid of their own Keplerian sample covariance (how non-Gaussian the posterior is; the
ideal for a Gaussian is 0.9973) - this is the calibration of CRITERION T2's 0.90."""
import csv, os, sys
import numpy as np
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import oorbrun as O
import compare as Cm

W = "~/dev/projects/asteroids/data/m1/verify/validation"
rows = list(csv.DictReader(open(os.path.join(HERE, "results.csv"))))
ts = {r["arc"]: r for r in csv.DictReader(open(os.path.join(HERE, "timeshift.csv")))}
for r in rows:
    dof = 2 * int(r["nobs"]) - 6
    r["usable"] = (not r["failed"]) and float(r["ess"]) >= 50  # CRITERION amendment 1.2
    r["poor_fit"] = (not r["failed"]) and float(r["chi2_min"]) / dof > 3  # CRITERION poor-fit
ok = [r for r in rows if r["usable"]]
lines = []
P = lines.append
P("| arc | stn | σ source | nobs | span d | route | ESS | χ²min/dof | Δχ²(JPL) | in 1σ | in 3σ | cred. level | a JPL | a 99.73% interval | σa/a | f_in self-cov | best Δt (s): χ²(JPL) 0 → best |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
fself = []
for r in rows:
    if r["failed"]:
        P("| %s | %s | %s | %s | %s | %s | FAILED: %s |||||||||" % (
            r["arc"], r["stn"], "ADES" if r["rms_from_ades"] == "True" else "0.5″ assumed",
            r["nights"], r["nobs"], r["span_d"], r["failed"][:80]))
        continue
    S = np.load(os.path.join(W, r["arc"], "samples_state.npy"))
    wt = np.load(os.path.join(W, r["arc"], "samples_weight.npy"))
    ep = float(r["epoch_tt"])
    k = O.kepler(S)
    ref = np.array([np.median(k[n]) for n in Cm.KEP])
    X, h = Cm.sample_elements(S, ep, ep, "kep", ref)
    X, wt = X[~h], wt[~h] / wt[~h].sum()
    d = X - np.average(X, axis=0, weights=wt)
    D2 = np.einsum("ni,ni->n", d, np.linalg.solve(np.cov(X.T, aweights=wt), d.T).T)
    f = float(wt[D2 <= O.CHI2_6_3SIG].sum())
    fself.append(f)
    dof = 2 * int(r["nobs"]) - 6
    t = ts[r["arc"]]
    P("| %s | %s | %s | %s | %s | %s | %s | %s | %.2f | %s | %s | %.3f | %.4f | [%.4f, %.4f] | %.2g | %.3f | %s: %s → %s |" % (
        r["arc"], r["stn"], "ADES" if r["rms_from_ades"] == "True" else "0.5″ assumed",
        r["nobs"], r["span_d"], r["route"],
        ("%.0f" % float(r["ess"])) + ("" if r["usable"] else " **(<50: my fit counts as failed)**"),
        ("%.2f" % (float(r["chi2_min"]) / dof)) + (" **poor-fit**" if r["poor_fit"] else ""),
        float(r["dchi2_truth"]),
        "yes" if r["in_1sig_lr"] == "True" else "**no**", "yes" if r["in_3sig_lr"] == "True" else "**NO**",
        float(r["cred_level_truth"]), float(r["a_truth"]), float(r["a_p0135"]),
        float(r["a_p99865"]), float(r["sig_a_over_a"]), f, t["best_dt_s"], t["chi2_truth_dt0"],
        t["chi2_truth_best_dt"]))
P("")
for label, sel in (("all usable", ok),
                   ("usable, not poor-fit", [r for r in ok if not r["poor_fit"]]),
                   ("usable, ADES σ", [r for r in ok if r["rms_from_ades"] == "True"]),
                   ("usable, assumed 0.5″", [r for r in ok if r["rms_from_ades"] != "True"])):
    if not sel:
        continue
    d = np.array([float(r["dchi2_truth"]) for r in sel])
    cl = np.array([float(r["cred_level_truth"]) for r in sel])
    n = len(d)
    k1, k3 = int((d <= O.CHI2_6_1SIG).sum()), int((d <= O.CHI2_6_3SIG).sum())
    b1 = stats.binomtest(k1, n, 0.6827)
    ks = stats.kstest(d, stats.chi2(6).cdf)
    P("- **%s** (%d fitted arcs): JPL inside the 1σ (Δχ² ≤ 7.04) region in %d/%d (expected 68.3%%, "
      "binomial p = %.2g); inside the 3σ (Δχ² ≤ 20.06) region in %d/%d (expected 99.7%%). "
      "Median Δχ² = %.2f (χ²₆ median 5.35). KS test of Δχ² against χ²₆: D = %.2f, p = %.2g. "
      "Mean credible level %.2f (0.5 if calibrated)." % (label, n, k1, n, b1.pvalue, k3, n,
                                                        np.median(d), ks.statistic, ks.pvalue,
                                                        cl.mean()))
P("- f_in with each posterior's own Keplerian covariance: median %.3f, min %.3f (Gaussian: 0.9973)."
  % (np.median(fself), np.min(fself)))
P("- my fit failed (no samples, or ESS < 50): %d of %d arcs (%s)." % (
    len(rows) - len(ok), len(rows), ", ".join(r["arc"] for r in rows if not r["usable"])))
open(os.path.join(HERE, "summary.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
