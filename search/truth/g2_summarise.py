"""Summarise g2 results: tau = along-track time offset (s after `mjd`) of the NSC detection relative to Horizons.
Cluster-robust: one mean per object (an object's ephemeris error is common to its 5 exposures)."""
import sys, numpy as np, pandas as pd
d = pd.read_csv(sys.argv[1])
s = d[(d.n_cand == 1) & (d.objcount <= 2) & (d.rate_arcsec_h >= 20) & (d.cross_arcsec.abs() < 0.5)]
print("detections", len(s), "objects", s.name.nunique(), "exptime", sorted(s.exptime.unique()))
t = s.tau_s
print("pooled: mean %.2f  median %.2f  std %.2f" % (t.mean(), t.median(), t.std()))
po = s.groupby("name").tau_s.agg(["mean", "count"])
print("per-object means: n=%d  mean %.2f  sem %.2f  std %.2f  median %.2f" % (len(po), po["mean"].mean(), po["mean"].std() / np.sqrt(len(po)), po["mean"].std(), po["mean"].median()))
rng = np.random.default_rng(1); b = [rng.choice(po["mean"].values, len(po)).mean() for _ in range(5000)]
print("bootstrap 95%% CI over objects: %.2f .. %.2f" % tuple(np.percentile(b, [2.5, 97.5])))
ex = s.groupby("exposure").tau_s.agg(["mean", "std", "count"]); print(ex.round(2).to_string())
print("hypothesis start: tau = %.1f ; midpoint: tau = 0 ; end: tau = %.1f" % (s.exptime.iloc[0] / 2, -s.exptime.iloc[0] / 2))
