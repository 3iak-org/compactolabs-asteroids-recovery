"""Binomial tail probabilities for the coverage counts (JPL condition code <= 5, n = 232)."""
from scipy.stats import binom
import numpy as np
tests = [("OpenOrb 99.73% intervals contain JPL in all 6 elements", 45, 232, 1 - 6 * 0.0027),
         ("OpenOrb 99.73% interval of i contains JPL", 45, 232, 0.9973),
         ("OpenOrb 99.73% interval of a contains JPL", 150, 232, 0.9973),
         ("find_orb per-element 3 sigma, all 6", 222, 232, 1 - 6 * 0.0027),
         ("find_orb 6-D 3 sigma (data-derived N)", 179, 232, 0.9973),
         ("JPL inside F's 3-sigma likelihood region", 208, 232, 0.9973)]
out = []
for name, k, n, p in tests:
    lp = binom.logcdf(k, n, p) / np.log(10)
    s = f"{name}: {k}/{n} = {k/n:.3f} vs nominal >= {p:.4f}; P(X <= {k}) = 10^{lp:.1f}; x {len(tests)} trials -> 10^{lp + np.log10(len(tests)):.1f}"
    print(s); out.append(s)
open("a7_significance.txt", "w").write("\n".join(out) + "\n")
