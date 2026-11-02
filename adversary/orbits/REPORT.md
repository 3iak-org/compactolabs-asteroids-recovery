# Adversary report: orbit [C] claims of finding §8 (pr7 @ e6aa0e9)

All computation uses one implementation of my own (`advlib.py`, `adveph.py`, written from scratch; nothing imported from `verify/` or `search/`). So every count is [H], except the binomial tail statements, which are [S] with the trials factor given. Object identifiers are [K] (from `linkage_classification.csv` and `reference_orbits.csv`).

## Broke
- **B1. The letter-of-criterion fallback (48) is false, so "the ruling only narrows" misdescribes it.**
  - 28 of the 41 non-PD `agree-weak` rows have a JPL orbit with condition code ≤ 5.
  - OpenOrb's 99.73% intervals contain that orbit in all 6 elements in 0/28 (i 0, e 1, a 14, q 6).
  - 39/41 of these OpenOrb posteriors have NEO as top class; the JPL orbits are main-belt.
  - So the criterion as written licensed false [C] interval statements, and the ruling repairs it.
- **B2. "Verdict counts are [C]-criterion outputs" is not supported.**
  - Re-rounding each covariance entry by ±0.5 unit in its 12th significant digit (300 draws per row) makes 157/294 `disagree-width` covariances non-PD in at least one draw (PD fraction as low as 0.46).
  - In those draws the raw-solve T2 passes with f_in = 1, the same artefact as in the 41.
  - The expected number of raw T2 passes is 66.1 (48 as written), and 205 rows have P(pass) > 0.
  - The finding calls its own f_in recomputation "a reproduction, not [C]", which is inconsistent with labelling the counts [C].

## Weakened
- **W1. Only 3 of the 7 [C] orbits can be checked against good truth.**
  - All 7 have JPL inside OpenOrb's intervals (all 6 elements) and inside find_orb's per-element 3σ.
  - 4 of the 7 have JPL cc 9 on 2–5-day arcs, which are probably built on the same W84 data: L00138 (2014 HN594), L00233 (2014 HQ364), L00242 (2014 HF613), L00246 (2014 HB274).
  - L00138 and L00242 have JPL outside both fitters' 6-D 3σ regions: χ²_JPL − χ²_F = 90 and 194, SBDB `disagree-centre`. The finding does not say this.
  - L00075, L00129 and L00282 (cc 0/2/0) pass every test: 6-D D² 2.1/7.7/10.0, likelihood ratio 1.8/7.4/10.4.
- **W2. L00282 is flagged `convention-suspect`, and the finding does not report it, although CRITERION T1.3 requires it.**
  - find_orb used 21 of 23 observations; OpenOrb used all 23. OpenOrb's rms on F is 0.113″ against find_orb's 0.049″.
  - The two dropped observations are 0.49″ and 0.51″ off the JPL orbit (cc 0) as well, so they are bad detections.
  - The agreement is between fits to different observation sets.
- **W3. The 41 fail T2 robustly, but the quoted f_in 0.00–0.025 is specific to the 1e-14 floor.**
  - At a 1e-12 floor the maximum is 0.28 (0.35 on the correlation matrix).
  - At 1e-10, L00366 passes (0.997).
  - At 1e-8, 10/41 pass, and so do 12 `disagree-width` and 2 `disagree-centre` rows.
  - With my information matrix N = JᵀWJ from the floored observations and D² = dᵀNd (no inversion): 0/41 pass (max 0.103), 0/294 pass, exactly the 7 pass (0.928–0.995).
- **W4. §8.2 ("OpenOrb's samples do not describe the likelihood") needs restating.**
  - OpenOrb's samples have χ²_s − χ²_F ≤ 20.06 (check's own OpenOrb χ²) for ≥ 90% of their weight in 202/344 rows: 37/41, 158/294, 7/7.
  - The same samples have a linearised D² with median ~1e5, so T2 fails mostly because a Gaussian ellipsoid does not fit a curved χ² valley.
  - OpenOrb's fault is that its mass is displaced (prior/volume-dominated, away from the minimum and the truth), not only "far wider".
  - A likelihood-ratio T2 would have certified ~200 rows whose intervals mostly exclude the truth.
- **W5. find_orb's covariance is 10–20% too narrow for the 7.** Check's own diagnostic gives 0.68–0.82 for them (the 1.09 is a median over all rows). My eigenvalues of LᵀNL are 0.42–0.90. With the correct curvature their f_in rises.
- **W6. Two of the 7 are close to uninformative.**
  - L00242: a ∈ [2.09, 2.94] au, 63% main-belt and 37% Mars-crosser, 0.6 bits about a.
  - L00246: a ∈ [3.11, 3.92] au, i interval 18° wide, 0.7 bits.
  - L00129 (`agree`): i interval 23° wide, e interval 0.30 wide; "constraining" refers to a only.

## Survived
- **S1. The T2 pass of the 7 survives every variant.** Raw; floors 1e-14 to 1e-8 in raw and correlation units; 300 re-roundings (always PD, f_in 0.906–0.968, no flips); data-derived N (0.928–0.995).
- **S2. The trigger is confirmed (42/379 negative eigenvalues, 41 = the `F-cov-not-PD` rows).** The 42nd is L00314: residue, hyperbolic (e = 1.0015), `one-failed`, so T2 was never run and no verdict changes. §8.4 counts it among "75 of 76 converge" although its covariance is invalid, which is minor.
- **S3. The 5 `agree` are informative.**
  - Their a widths are 0.055–0.174 au (relative half-width 1.2–5.7%, 2.9–4.6 bits against the 1.3 au main belt), 1.2–3.2× find_orb's 3σ span, ≥ 99.6% main-belt.
  - Their intervals are still 10⁵–10⁷ times wider than JPL's σ_a.
  - Their Δχ²(F) of −0.49 to −1.56 is what a correct sampler produces.
- **S4. No [H] row is licensed [C] beyond the 48.** No other row passes T2 under N.

## A1 – truth coverage
Scripts: `a1_truth_coverage.py`, `a5_truth_fisher.py`, `a7_significance.py`. The sample is 273 linkages with an OpenOrb fit, a converged elliptic find_orb fit and a JPL orbit; 232 of these have cc ≤ 5. Counts below are for the 232:

| JPL orbit inside … | count | nominal |
|---|---|---|
| OpenOrb 99.73% interval, all 6 elements | 45 (19%); P ≤ 10^-287, ×6 trials [S] | ≥ 98.4% |
| OpenOrb interval of i / of a | 45 / 150 | 99.73% |
| find_orb per-element 3σ, all 6 | 222; P = 10^-2.3, ×6 trials → 0.03 [S] | ≥ 98.4% |
| find_orb 6-D 3σ, data-derived N | 179 | 99.73% |
| F's 3σ likelihood region | 208 | 99.73% |

For the 7 [C] orbits the same four tests give 7, 7, 4 and 4. Of the 24 good-truth objects outside F's likelihood region, 19 are cc 0 with a Horizons 3σ of 0.19–1.7″ at this epoch. So the 6-D and likelihood-ratio coverage is limited by JPL's own 2014 uncertainty (as §8.5 says); OpenOrb's miss is far larger than that.

## A2 – T2 robustness
Scripts: `a2_t2_robustness.py`, `a3_fisher_t2.py`. My raw f_in reproduces check's within 3e-3 on all 344 rows. The f_in ranges by group:

| group | raw | floor 1e-14 | floor 1e-12 | floor 1e-10 | floor 1e-8 | corr floor 1e-12 | 300 re-roundings (raw) | data-derived N |
|---|---|---|---|---|---|---|---|---|
| 5 `agree` | 0.906–0.968 | same | same | 0.929–0.995 | 0.937–0.998 | same | 0.906–0.968, always PD | 0.928–0.995 |
| L00242, L00246 | 0.960–0.961 | same | same | 0.972–0.981 | 0.972–0.983 | same | 0.954–0.965, always PD | 0.968–0.978 |
| 41 non-PD | 1.000 | 0–0.025 | 0–0.284 | 1 passes | 10 pass | 0–0.347 | 0–1; PD in 5–53% of draws | 0–0.103 |
| 294 `disagree-width` | 0–0.660 | same | same | 2 pass | 12 pass | 0–0.660 | 157 flip in some draw | 0–0.661 |

## A3 – audit
Covered by B1, B2, W1, W2 and S2. The finding's arithmetic is right: 337 = 385 − 48 and 378 = 385 − 7. My recomputed `constraining` flag matches check's on all 344 compared rows.

## A4 – informativeness
Script: `a4_informativeness_audit.py`. The median OpenOrb 99.73% a-width is 0.099 au for `agree`, 8.7 au for `agree-weak` and 3.7 au for `disagree-width`. The JPL population of the 306 reference objects spans 2.13–5.27 au. Relative to find_orb's 3σ span, the widths are 1.3× for `agree`, 32× for `agree-weak` and 21× for `disagree-width` (medians).

## Validation
`validate_lib.txt`, `a3_fisher_t2.txt`, `a6_cov_consistency.txt`.

| check | result |
|---|---|
| kep↔cart round trip (306 JPL orbits) | 2.5e-12°, 1.4e-14 au |
| two-body ±30 d round trip | 9e-16 au |
| find_orb elements at 56772 → my two-body → its `state_vect` at the covariance epoch | median 3.6e-9 au, max 7.0e-9 au (378 orbits) |
| my weighted percentiles vs `oorb.csv` | 0.24% median |
| n-body minus two-body after 1 d | 2.4e-9 au |
| my χ²(F) vs check's two-body χ² | median diff 0.003 |
| my sample χ² vs OpenOrb's `samples_chi2` | median diff 0.002 |
| my 1σ-ellipsoid Δχ² vs check's per-row diagnostic | e.g. 0.72 vs 0.735 |

Frames: OpenOrb samples are heliocentric ecliptic J2000 Cartesian at MJD 56772.0 TT. find_orb and JPL elements are at 56772.0 TDB. find_orb's covariance is Cartesian at `covar_epoch_jd`.

## Inputs (sha256)

| file | sha256 |
|---|---|
| `verify/CRITERION.md` | ec13bc48…a21c8d |
| `verify/comparison_floor.csv` | 32a4e93d…a62c |
| `verify/orbits/oorb.csv` | 4e142f31…c1cf |
| `results/pipeline/orbits_floor0.1/findorb.csv` | a8015a28…9017 |
| `results/pipeline/orbits_floor0.1/findorb_covar.jsonl` | 266c9998…da19 |
| `results/truth/F1/reference_orbits.csv` | eb59e34c…e027 |
| `results/truth/F1/linkage_classification.csv` | 08b1f8b4…d5d2 |
| `results/truth/F1/t2_covariance_check.csv` | fa178064…fbb |
| `results/pipeline/linkages/observations_floor0.1.psv` | a997fcab…4d121 |
| finding `.md` | ccda1b27…6fb9 |
| concatenation of the 385 `samples_state.npy` | 29ffa643…f673 |

## Limits
- My ephemeris is two-body over the arc, with Earth from ERFA epv00 (km level).
- My information matrix differs from find_orb's covariance by a near-constant factor of ~1.13 in σ.
- The JPL orbits are not exact at the 0.1″ level for ~10% of cc-0 objects.
