# Phase A validation: is OpenOrb ranging/MCMC's uncertainty honest on short arcs?

`check-recovery`, 2026-10-31. Data are from MPC `get-obs` (read-only), fetched 2026-10-31, with the
sha256 of every response in `manifest.csv`. The truth is JPL Horizons: heliocentric ecliptic-J2000
state vectors (the SBDB orbit solution) at each fit epoch, fetched the same day.

## The answer

**On real archival observations, the 3σ region contained the JPL orbit in 11 of 15 usable arcs.
A calibrated region would contain it in 99.7%. So with σ as published, the stated uncertainty is
not honest. The evidence puts the fault in the σ and the timestamps, not in the sampler.**

In all four misses the *JPL orbit itself* fits the observations badly under their stated σ.
Its χ² is 106 for 16 measurements (Rubin X05, quoted σ ≈ 0.011″), 74/12 (D29, assumed 0.5″),
78/30 (LINEAR 704 in 2003, assumed 0.5″), and 37/20 (ZTF I41). The I41 χ² drops to 15 if every
obsTime is shifted by +15 s, half the 30 s exposure. For every other station except one, the
χ²-minimising time shift is within ±14 s and improves χ² only marginally. The exception is D29
(500000_1), at +64 s, which improves χ² from 74 to 68 (`timeshift.csv`).

My χ² machinery is not the cause. pyoorb's ephemeris of a Horizons state agrees with Horizons'
own astrometric RA/Dec to **0.2 mas** at W84, X05 and I41 (`ephem_check.py`). OpenOrb's internal
χ² and mine agree exactly (83.638 vs 83.638).

When the σ are too *large*, the region is too wide. That covers most "0.5″ assumed" arcs, and
ATLAS T05/R17's ADES σ, with χ²_min/dof of 0.16-0.38. That is safe for agreement tests, but it makes them weaker.

**What would make this wrong:**
- If the JPL orbits for these numbered objects were themselves off by ~0.03-0.5″ at these
  epochs. For multi-opposition numbered orbits that is implausible, though I did not check
  their covariances.
- If the sampler were miscalibrated *even with correct σ*. The synthetic test below checks this
  for route M.

## What this means for Phase B

1. **The σ in `observations.psv` decide whether T1 means anything.** If the NSC `raerr`/`decerr`
   go in without a systematic floor, expect the SBDB orbit to fail T1 for many linkages: the
   X05 and O18 behaviour above. Both fitters must use the same σ, and the choice is the lead's,
   made before the comparison. I recommend the pipeline add a systematic term in quadrature,
   and that the SBDB orbits' χ²/N on our linkages be reported as the check on it. I will report
   it per linkage regardless (CRITERION, "Against the SBDB reference orbits").
2. **Timing.** A half-exposure slip is many σ at NSC precision: DECam exposures are 30-200 s,
   and main-belt rates are 0.01-0.03″/s. The I41 arc shows the effect directly, so the `mjd`
   (start or midpoint) convention must be settled first. I scan for it in every T1 failure
   (CRITERION, amendment 1.4).
3. **Cost.** Route M (σ ≥ 0.1″) takes 1-25 min per linkage on one core. Route L (σ < 0.1″, needed
   because OpenOrb's MCMC burn-in cannot start from survey-grade σ; see `../TOOLS.md`) took
   26, 61 and 93 min on the three such arcs. At one core, 100 linkages is roughly 10-30 h on
   route M or 50-150 h on route L.

## Method

- **Arcs** (`select_arcs.py`, rule fixed before any fit). Objects: numbered main-belt asteroids
  (100000), (200000), (300000), (400000), (500000), chosen as round numbers rather than by orbit,
  plus the NEOs (68950) 2002 QF15 and (163249) 2002 GT. The fetch logged 1233, 639, 159, 133, 294,
  2950 and 1621 observations. For each object and a single station: windows of ≤ 14 days with
  3-4 nights of 2-5 CCD observations each, preferring observations with ADES `rmsRA`/`rmsDec`
  (otherwise σ = 0.5″ is assumed). Take the most recent window, then windows ≥ 300 days earlier,
  up to 3 per object. Result: 17 arcs, 6-15 observations, 3-15 days, all with 3 nights. 9 use
  ADES σ (R17, T05, M22, X05, O18, I41, T08); 8 assume 0.5″ (D29, W84, 691, F51, W88, H21, 704).
- **Fit:** `lib/oorbrun.py: fit`, the same code Phase B uses. Route M applies when σ_min ≥ 0.1″
  (two-night MC-ranging seed, then n-body MCMC ranging). Route L applies otherwise (an MC-ranging
  ladder). The epoch is round(mid-arc) MJD TT. The seed and route details are in `../TOOLS.md`.
- **Scoring** (`run_validation.py`): χ² of every sample and of the JPL state, through pyoorb's
  n-body DE430 ephemeris at the observation times and station. Δχ²(JPL) = χ²(JPL) − min over
  samples. "In 3σ" means Δχ² ≤ 20.06, exactly CRITERION T1 with the JPL orbit as "F".
  The credible level is the posterior weight with χ² < χ²(JPL), which is uniform on [0, 1] if
  calibrated. "f_in self-cov" is the posterior mass inside the 3σ ellipsoid of its own Keplerian
  covariance, the calibration for CRITERION T2's 0.90.
- Weights are OpenOrb's pdf column: MCMC repetition counts (route M) or importance weights
  (route L). Usable means ESS ≥ 50 (CRITERION amendment 1.2).

## Per-arc results (real data)

The table is generated by `summarize.py` (also written to `summary.md`).

| arc | stn | σ source | nobs | span d | route | ESS | χ²min/dof | Δχ²(JPL) | in 1σ | in 3σ | cred. level | a JPL | a 99.73% interval | σa/a | f_in self-cov | best Δt (s): χ²(JPL) 0 → best |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100000_0 | R17 | ADES | 12 | 8.039 | M | 783 | 0.36 | 1.02 | yes | yes | 0.025 | 1.9047 | [1.8967, 1.9097] | 0.0011 | 0.960 | -1: 7.46 → 7.44 |
| 100000_1 | T05 | ADES | 12 | 8.024 | M | 605 | 0.38 | 2.39 | yes | yes | 0.184 | 1.9047 | [1.8949, 1.9113] | 0.0014 | 0.983 | -11: 9.30 → 8.23 |
| 100000_2 | M22 | ADES | 12 | 10.979 | M | 696 | 0.68 | 4.18 | yes | yes | 0.427 | 1.9048 | [1.8996, 1.9100] | 0.00086 | 0.968 | 7: 16.43 → 16.29 |
| 200000_0 | X05 | ADES | 8 | 9.042 | L | 75 | 0.79 | 97.70 | **no** | **NO** | 1.000 | 2.7116 | [2.7095, 2.7121] | 0.00017 | 0.985 | 5: 105.62 → 62.17 |
| 200000_1 | T05 | ADES | 12 | 7.955 | M | 748 | 0.16 | 2.18 | yes | yes | 0.147 | 2.7120 | [2.6959, 2.7316] | 0.0023 | 0.967 | 7: 5.00 → 4.75 |
| 300000_0 | D29 | 0.5″ assumed | 10 | 14.041 | M | 686 | 1.39 | 12.37 | **no** | yes | 0.946 | 3.0958 | [3.0649, 3.1826] | 0.006 | 0.973 | 11: 31.90 → 31.54 |
| 300000_1 | W84 | 0.5″ assumed | 15 | 4.004 | M | 540 | 0.04 | 1.31 | yes | yes | 0.122 | 3.0935 | [2.7680, 500.8110] | 8.4 | 0.967 | -12: 2.31 → 1.76 |
| 300000_2 | 691 | 0.5″ assumed | 9 | 12.967 | M | 41 **(<50: my fit counts as failed)** | 0.16 | 2.63 | yes | yes | 0.180 | 3.1015 | [2.8640, 159.1770] | 5.2 | 0.982 | 14: 4.60 → 4.06 |
| 400000_0 | X05 | ADES | 7 | 11.222 | L | 52 | 1.08 | 8.70 | **no** | yes | 0.906 | 2.4019 | [2.3898, 2.4162] | 0.0019 | 0.975 | 7: 17.34 → 12.62 |
| 500000_0 | F51 | 0.5″ assumed | 10 | 13.76 | M | 698 | 0.06 | -0.24 | yes | yes | 0.000 | 3.1060 | [3.0769, 3.1330] | 0.0027 | 0.973 | 0: 0.53 → 0.53 |
| 500000_1 | D29 | 0.5″ assumed | 6 | 14.84 | M | 763 | 3.22 **poor-fit** | 55.06 | **no** | **NO** | 1.000 | 3.1053 | [3.0978, 3.1210] | 0.0013 | 0.966 | 64: 74.39 → 68.19 |
| 68950_0 | O18 | ADES | 8 | 6.003 | L | 67 | 5.68 **poor-fit** | 17.59 | **no** | yes | 0.999 | 1.0570 | [1.0228, 1.0719] | 0.0093 | 0.961 | 1: 74.40 → 68.18 |
| 68950_1 | I41 | ADES | 10 | 4.015 | M | 288 | 0.53 | 29.60 | **no** | **NO** | 0.999 | 1.0571 | [0.9513, 145.0100] | 8.9 | 0.990 | 15: 36.99 → 14.88 |
| 68950_2 | T08 | ADES | 12 | 8.009 | M | 45 **(<50: my fit counts as failed)** | 1.26 | 0.95 | yes | yes | 0.050 | 1.0571 | [0.9631, 1.4145] | 0.096 | 0.978 | 0: 23.55 → 23.55 |
| 163249_0 | W88 | 0.5″ assumed | 13 | 10.063 | M | 67 | 0.15 | 2.48 | yes | yes | 0.239 | 1.3444 | [1.1868, 1.5710] | 0.037 | 0.982 | 2: 5.57 → 4.26 |
| 163249_1 | H21 | 0.5″ assumed | 12 | 9.985 | M | 665 | 0.16 | 1.62 | yes | yes | 0.087 | 1.3443 | [1.3397, 1.3474] | 0.00092 | 0.966 | -7: 4.48 → 4.10 |
| 163249_2 | 704 | 0.5″ assumed | 15 | 3.047 | M | 612 | 0.89 | 56.27 | **no** | **NO** | 1.000 | 1.3444 | [1.1652, 1.8459] | 0.067 | 0.962 | -4: 77.73 → 77.40 |

- **all usable** (15 fitted arcs): JPL inside the 1σ (Δχ² ≤ 7.04) region in 8/15 (expected 68.3%, binomial p = 0.27); inside the 3σ (Δχ² ≤ 20.06) region in 11/15 (expected 99.7%). Median Δχ² = 4.18 (χ²₆ median 5.35). KS test of Δχ² against χ²₆: D = 0.35, p = 0.042. Mean credible level 0.54 (0.5 if calibrated).
- **usable, not poor-fit** (13 fitted arcs): JPL inside the 1σ (Δχ² ≤ 7.04) region in 8/13 (expected 68.3%, binomial p = 0.57); inside the 3σ (Δχ² ≤ 20.06) region in 10/13 (expected 99.7%). Median Δχ² = 2.48 (χ²₆ median 5.35). KS test of Δχ² against χ²₆: D = 0.41, p = 0.018. Mean credible level 0.47 (0.5 if calibrated).
- **usable, ADES σ** (8 fitted arcs): JPL inside the 1σ (Δχ² ≤ 7.04) region in 4/8 (expected 68.3%, binomial p = 0.27); inside the 3σ (Δχ² ≤ 20.06) region in 6/8 (expected 99.7%). Median Δχ² = 6.44 (χ²₆ median 5.35). KS test of Δχ² against χ²₆: D = 0.37, p = 0.18. Mean credible level 0.59 (0.5 if calibrated).
- **usable, assumed 0.5″** (7 fitted arcs): JPL inside the 1σ (Δχ² ≤ 7.04) region in 4/7 (expected 68.3%, binomial p = 0.69); inside the 3σ (Δχ² ≤ 20.06) region in 5/7 (expected 99.7%). Median Δχ² = 2.48 (χ²₆ median 5.35). KS test of Δχ² against χ²₆: D = 0.44, p = 0.093. Mean credible level 0.48 (0.5 if calibrated).
- f_in with each posterior's own Keplerian covariance: median 0.973, min 0.960 (Gaussian: 0.9973).
- my fit failed (no samples, or ESS < 50): 2 of 17 arcs (300000_2, 68950_2).

Seed sensitivity: arcs 100000_0, 100000_1, 100000_2 and 200000_1 were first fitted with a
different seed (n-body, or no σ floor; `results_seedvariants.csv`, equal-weight scoring). They
gave Δχ²(JPL) of 0.99, 2.20, 4.24 and 1.88, against 1.02, 2.39, 4.18 and 2.18 now. The seed does
not move the answer.

## Synthetic test (known error model, route M)

`run_synthetic.py`. The JPL state is propagated by OpenOrb to the real times and station of each object's second arc (a fixed rule), and seeded Gaussian noise at the arc's own σ is added. Then the arc is fitted exactly as above.

| arc | stn | nobs | σ med ″ | route | ESS | χ²min | χ²(truth) | Δχ²(truth) | in 1σ | in 3σ | cred. level |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 100000_1 | T05 | 12 | 0.6395 | M | 598.5 | 20.0894 | 20.8429 | 0.7535 | True | True | 0.0094 |
| 200000_1 | T05 | 12 | 0.4960 | M | 786.8 | 8.4313 | 15.6388 | 7.2074 | False | True | 0.6992 |
| 300000_1 | W84 | 15 | 0.5000 | M | 712.6 | 23.6716 | 32.7194 | 9.0478 | False | True | 0.9053 |
| 500000_1 | D29 | 6 | 0.5000 | M | 750.6 | 5.9217 | 19.8654 | 13.9437 | False | True | 0.9754 |
| 68950_1 | I41 | 10 | 0.3050 | M | 289.7 | 17.7482 | 22.6456 | 4.8974 | True | True | 0.5021 |
| 163249_1 | H21 | 12 | 0.5000 | M | 629.0 | 22.6686 | 26.1925 | 3.5239 | True | True | 0.3137 |

**The generating orbit was inside the 3σ region in 6/6 arcs and inside 1σ in 3/6 (68% expected).** The Δχ² values (0.7535, 7.2074, 9.0478, 13.9437, 4.8974, 3.5239; χ²₆ median 5.35) are consistent with χ²₆. With honest σ, route M's region is consistent with honest. Six arcs cannot detect miscalibration subtler than gross.

## What I could not establish

- **Route L's calibration with a known error model.** The synthetic test covers route M only,
  because route L costs about 1 h per arc. Route L's real-data arcs: X05 Δχ² = 98 (σ problem),
  X05 8.7, O18 17.6 (poor-fit, χ²_min/dof = 5.7).
- **Whether the misses are in the observations or in JPL's orbit at those epochs.** The test is
  of the combination. The 0.2 mas ephemeris check only rules out my code.
- **MCMC mixing on longer sparse arcs.** Two arcs hit OpenOrb's 10⁶-trial cap with ESS 41 and 45.
  Under the committed rule they count as my fit failing (300000_2, 68950_2), although the JPL
  orbit was inside both.
- 17 arcs is a small sample. A 99.7% coverage claim needs hundreds. With 17, the tests above can
  only detect gross miscalibration, which they did, and attribute it.
