# Phase B comparison: OpenOrb ranging/MCMC against find_orb least squares, and against SBDB

`check-recovery`, 2026-11-02. The criterion is `verify/CRITERION.md` (1a0e1da, with amendment 1 at cdd0277), applied unchanged. My fits were final and pushed at 3ad4cae before any find_orb or SBDB file was opened. The adapters (formats only) are in 0820f94. Per-linkage rows: `comparison_floor.csv` (385) and `comparison_truesigma.csv` (15).

## Answer

**At the 0.1″ floor, find_orb and OpenOrb agree under the committed criterion for only 5 of 385 linkages (`agree`), plus 43 `agree-weak`. The criterion therefore gives no [C] beyond those 48, and the floored orbits stay [H] (one fitter). On the evidence below, the failure is in my implementation, not in find_orb.**

- **T1 (centre) passes almost always: 342 / 344.** It passes for the wrong reason. find_orb's orbit fits the observations better than *every one* of my samples in 339 / 344 linkages (`F-better-than-chain`), and by more than Δχ² = 2 in 225 (`chain-not-at-minimum`). Median Δχ²(F) is -3.35, and the 5th percentile is -24.5. My chains do not reach the χ² minimum on these arcs.
- **T2 (width) fails almost always: f_in ≥ 0.90 in 49 / 344, median f_in = 0.00.** My posterior is far wider than find_orb's covariance: the volume ratio F/O has median 1.2e-03, and my median σ_a/a is 0.20.
- **find_orb's covariance is honest at the stated σ.** This is a diagnostic, not a verdict input: points on find_orb's own 1σ ellipsoid, scored by *my* propagator against the same observations, raise χ² by a median **1.09** (5th-95th percentile 0.69-13.34; 1.0 is expected). So its covariance matches the curvature of the likelihood. Mine does not describe the likelihood: its samples sit Δχ² ≈ 3-25 above the minimum find_orb finds.
- **T3 informativeness:** my posterior is `constraining` in only 8 of 344 rows.
- **Verdict counts (floored, 385):** disagree-width 294, agree-weak 43, one-failed 40, agree 5, disagree-centre 2, both-failed 1. `one-failed` is 35 of my failures plus find_orb's non-converged fits. `agree`: L00075 L00129 L00138 L00233 L00282.

**What would make this wrong:** a defect in my adapter or propagator that degrades my chains and nothing else. But F's χ² is computed by the same code, it is *lower* than any of my samples, and find_orb's own ellipsoid gives Δχ² ≈ 1 under that code. That points at the sampler, not at the scoring.

**Why, as far as I can tell [H].** Phase-A validation used 3-15 day arcs at 0.3-0.6″. The F1 linkages are mostly 2-day, 3-night arcs, with real residuals of ~0.01-0.04″ against a floored σ of ~0.1″. In that regime the likelihood is broad and curved, and OpenOrb's MCMC ranging (uniform prior in topocentric ranges and angles) puts its mass in a large-volume region several χ² units above the minimum. It is not a calibrated sample of the likelihood region. Phase A did not test this regime; it is a gap in my validation. Re-tuning the sampler after seeing this would break the commit-order discipline, so it is the lead's call.

## Against SBDB (T1 only, as committed)

- **Floored:** agree 237, no-orbit 77, disagree-centre 39, one-failed 32. The SBDB orbit is inside my 3σ likelihood region for 237 of 276 linkages with a reference orbit and a fit of mine.
  - Of the 39 failures, 37 are `pure_known` linkages (truth labels), not mislinks.
  - Because my χ²_min is above the true minimum, their true Δχ² is even larger.
  - Their χ²-minimising uniform obsTime shifts cluster at +10 to +25 s: 10 s ×6, 15 s ×5, 25 s ×4, 20 s ×3, -35 s ×2.
  - [H]: this may be a residual timing or astrometric systematic in the NSC positions, worth astro-truth's look. I have not established it.
- **True σ:** see the next section; one linkage only.

## True-σ sensitivity sample (15 pre-declared, route L, against the original find_orb fits)

- 10 run, 5 `not run (cutoff)` (L00171, L00289, L00200, L00182, L00134). The table shows these 5 as `one-failed`, because the verdict code only knows 'failed'. Read them as not run.
- Of the 10, 9 failed my ESS ≥ 50 rule (ESS 4.6-32.6). Only **L00064** fitted.
  - L00064 against find_orb: verdict `disagree-width`, Δχ² = -1.62, f_in = 0.61, volume ratio 0.26, Δχ² on F's 1σ ellipsoid 1.17.
  - L00064 against SBDB: `disagree-centre`, Δχ² = 119.5, at true σ.
- At true NSC σ, OpenOrb as configured does not produce usable posteriors on these arcs: 9 of 10 failed the ESS rule.

## What I could not establish

- Whether a differently configured OpenOrb would sample these 2-day arcs correctly, for example a different prior or regularisation (`reg.pdf`), observation sampling, or VoV. I did not try, because that would be tuning after seeing the comparison.
- The cause of the 37 pure-known SBDB T1 failures: timing, the NSC astrometry, or my chain's χ²_min.
- L00184 was recorded as failed because of my `.orb` reader, which cannot parse Fortran overflow `*********` fields. It could be re-scored without refitting.
