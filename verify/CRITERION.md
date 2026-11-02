# When does another orbit agree with the OpenOrb ranging/MCMC solution?

Committed by `check-recovery` on 2026-10-31, **before** any output of the other fitter
(`results/pipeline/orbits/findorb.csv`) or of the SBDB reference set
(`results/truth/*/reference_orbits.csv`) has been seen. I have not opened `search/`, and the
harness denies me read access to it. Everything below is written from the interface
in `master-plan/milestone-1.md`: "per linkage: epoch (MJD TDB), heliocentric ecliptic J2000
elements, 1σ or covariance, RMS, nobs, arc, converged flag". The thresholds are fixed here and
will not be tuned after the comparison.

## The short answer

Another orbit **F** agrees with my solution **O** for a linkage when both of these hold:

- **T1, centre:** F, propagated by OpenOrb, fits that linkage's observations as well as an orbit
  inside my 3σ likelihood region does, i.e. **Δχ²(F) ≤ 20.06**.
- **T2, width:** F's stated covariance does not understate the uncertainty. **At least 90% of my
  posterior samples lie inside F's own 3σ ellipsoid** (Mahalanobis D² ≤ 20.06, in F's element
  space, with F's covariance as stated).

Every verdict also reports how informative the agreement is (T3). For a 1-2 week arc,
agreement on an uninformative orbit says almost nothing, so it is not presented as if it did.

What would make this criterion wrong: if my sampler's posterior were itself too narrow, T1 would
reject correct orbits. If it were too wide, T1 would accept wrong ones. That is why the Phase-A
validation in `verify/validation/` measures how often the JPL orbit of a known object passes T1,
on arcs cut to look like ours. The result is in "Calibration" below.

## Why not compare elements directly

On a 3-4 night, 1-2 week arc, a, e and the angles are strongly correlated and the posterior is
banana-shaped. A Gaussian ellipsoid in elements misdescribes it, and since the 1σ widths in a
and e can be tens of percent, "agrees within 1σ in each element" is nearly always true. That
holds even for an orbit with the wrong range, a frame error, or a time-scale slip. The quantity the data actually constrain is the sky
path over the observed arc. So the primary test (T1) is a likelihood-ratio test against the
observations themselves, evaluated with my propagator. A wrong frame, epoch or time scale in F,
or a wrong solution, shows up as a large Δχ² even when its elements "agree". T2 compares the
stated uncertainties. T3 shows what the agreement is worth.

## Definitions

For linkage L with observations {tᵢ, αᵢ, δᵢ, σα,ᵢ, σδ,ᵢ} (ADES `rmsRA` includes cos δ; both
used exactly as given, never rescaled):

- χ²(X) for any orbit X: X is turned into a heliocentric ecliptic J2000 Cartesian state, using
  my own conversion (`verify/lib/oorbrun.py`) for elements. It is propagated by OpenOrb (`pyoorb`
  `oorb_ephemeris_basic`, n-body, DE430, light-time corrected, station W84) to each tᵢ (UTC), and
  χ² = Σ[(Δα cos δ / σα)² + (Δδ / σδ)²].
- χ²_min = the minimum of χ² over my 2000 MCMC samples (all evaluated the same way).
- Δχ²(X) = χ²(X) − χ²_min. In the linear-Gaussian limit Δχ² of the true orbit follows χ² with 6
  degrees of freedom, so 7.04 is the 68.27% ("1σ") level and **20.06 the 99.73% ("3σ") level**.
- The epoch t_O of my solution is round(mid-arc) MJD TT. I treat TT and TDB as one time scale:
  |TT − TDB| < 2 ms, which moves a main-belt asteroid ~60 m.

## T1: F lies inside my 3σ region (centre)

1. Take F's elements at its epoch t_F (MJD TDB): (a, e, i, Ω, ω, M), or (q, e, i, Ω, ω, tp) if
   that is what is given. Convert them to a Cartesian state with GM = k² (Sun only, the
   heliocentric two-body convention) and propagate that state with OpenOrb to t_O, so that every
   other step uses my epoch.
2. Compute Δχ²(F). **T1 passes if Δχ²(F) ≤ 20.06.**
3. Also reported: the posterior credible level of F (the fraction of my samples with χ² < χ²(F)),
   and F's RMS as recomputed by OpenOrb next to the RMS F reports. **If they differ by more than
   50% and by more than 0.05″, the row is flagged `convention-suspect`.** That points at a frame,
   epoch, time-scale or element-convention mismatch between the two pipelines, and it is
   reported before any verdict is read.

## T2: F's uncertainty does not exclude my posterior (width)

1. Propagate all 2000 of my samples with OpenOrb to t_F, and convert each to F's element set with
   my own code. Angles are wrapped to within ±180° of F's value. A hyperbolic sample has no
   (a, M) and counts as outside.
2. Compute D²(s) = (x_s − x_F)ᵀ C_F⁻¹ (x_s − x_F) with F's covariance C_F exactly as stated.
3. **T2 passes if f_in = (samples with D² ≤ 20.06) / 2000 ≥ 0.90.** The ideal is 0.9973. The 0.90
   allows for a linearised least-squares covariance being somewhat narrower than a curved
   posterior. A failure means F's stated errors exclude more than a tenth of what the data allow.
4. If F supplies only 1σ per element (no correlations), C_F is taken as diagonal. Ignoring the a-e
   correlation of a short arc makes the ellipsoid the wrong shape, so the row is flagged
   `sigma-only` and its verdict cannot be better than `agree-weak` (below).
5. If F's uncertainty is much **wider** than mine (sqrt det C_F, compared in F's element space with
   the covariance of my samples there, more than 10 times larger), that is conservative rather
   than wrong. It is reported as `F-wider`, and does not fail.

## T3: what the agreement is worth (reported, not a pass/fail)

- My posterior 0.135 / 50 / 99.865 percentiles of a, e, i, q.
- σ_a / a, and the orbital classes my samples span: hyperbolic, NEO (q < 1.3 au), Mars-crosser,
  main belt (2.0-3.3 au), beyond.
- The predicted-position spread: my samples propagated to t_last + 30 d and to t_last + 365 d,
  their geocentric sky positions, and the radius around the median that holds 99.73% of them.
  F's prediction offset at the same times, in units of that radius.
- **Constraining** if the 99.73% interval of a is within ±10% of the median **and** at least 99%
  of the samples share one orbital class. Otherwise **weak**.

## Verdicts

| Verdict | Condition |
|---|---|
| `agree` | T1 and T2 pass, the posterior is constraining, and there is no `sigma-only` or `poor-fit` flag |
| `agree-weak` | T1 and T2 pass, but the posterior is weak, or the row has `sigma-only` or `poor-fit` |
| `disagree-centre` | T1 fails |
| `disagree-width` | T1 passes, T2 fails |
| `one-failed` | my fit failed (no samples), or F is missing or flagged not converged |
| `both-failed` | both failed |

`poor-fit`: χ²_min / (2N − 6) > 3 for my own solution. Then the stated σ do not describe the
residuals, which happens with a mislinked or bad detection, and the 20.06 threshold is not a 3σ
region.

**What I recommend for the evidence label (the lead decides).** `agree` earns [C] for the orbit
**to the precision of my 99.73% intervals**. `agree-weak` earns [C] only for the interval
statements in T3 (e.g. "a ∈ [2.1, 3.4] au, [C]"), never for best-fit values to many digits.
Every other verdict is [H].

## Against the SBDB reference orbits

An SBDB orbit is a multi-opposition fit whose uncertainty is orders of magnitude below a 2-week
arc's, so T2 against its covariance would always fail and means nothing. Against SBDB **only T1
applies**: the SBDB orbit (propagated by OpenOrb to t_O) must satisfy Δχ² ≤ 20.06. A failure
means one of three things: my fit is wrong; the linkage contains detections that do not belong to
that object (check the per-detection labels); or the data carry a systematic error, such as an
`obsTime` convention, a station or a time scale. As a cross-check I also report D² of the SBDB
orbit in F's covariance (SBDB inside find_orb's 3σ, 6 degrees of freedom, ≤ 20.06), though that
is find_orb's question, not mine.

## Trials

With N linkages, T1 at 99.73% gives about 0.0027 N false `disagree-centre` verdicts if both
fitters and the σ are honest: 0.3 in 100 linkages. Any more than that is a real disagreement
or a calibration failure, and the validation below says which to expect.

## Calibration (Phase A, known objects)

See `verify/validation/README.md`. That file holds the per-arc table, how often the JPL orbit
passes T1, and the credible level of the truth inside my samples. If the validation shows my
region to be too narrow, I will say so there. The thresholds above are **not** changed, and the
lead will read T1 failures with that in mind.

## Amendment 1 (2026-10-31, still before any find_orb or SBDB-reference output has been seen)

These changes were found while validating on known objects. None changes a threshold above.

1. **Weights.** OpenOrb's MCMC ranging stores each *accepted* state once, and writes
   pdf = (chain steps spent there) / (total steps). That is the `MCMCRanging` routine in
   `StochasticOrbit_class.f90`, comment "Compute pdf based on repetitions". So every "fraction of
   my samples" above (credible level, T2's f_in, the T3 percentiles, class fractions, the
   predicted-position radius) is **weighted by that pdf column**, never a plain count.
2. **My fit counts as failed** (verdict `one-failed`) if the Kish effective sample size
   (Σw)²/Σw² is **below 50**, because 99.73% quantiles from fewer effective draws are noise. It
   also counts as failed if OpenOrb stops with no samples or a failed burn-in after the annealing
   ladder (`TOOLS.md`). An arc that hits the 10⁶-trial cap with fewer than 2000 states but
   ESS ≥ 50 is used, and flagged `trial-capped`.
3. **Negative Δχ².** χ²_min is the minimum over the chain, so an orbit can fit slightly better
   than every sample, giving Δχ² < 0. That passes T1 and is flagged `F-better-than-chain`. If
   Δχ² < −2, the chain did not reach the minimum, and the row is flagged `chain-not-at-minimum`
   and reported first.
4. **Timing is the first suspect for a T1 failure.** In validation, the (68950) ZTF/I41 arc failed
   T1 against JPL (Δχ² = 29.6). Shifting all its obsTimes by +15 s, half the 30 s exposure, takes
   JPL's χ² from 37.0 to 14.9. The other stations are best at a 0 s shift. So every Phase-B T1
   failure is also reported with the χ²-minimising uniform time shift of the other orbit
   (±120 s scan). This is a diagnostic only. The verdict stays as computed.
