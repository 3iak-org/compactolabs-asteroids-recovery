# F1 find_orb least-squares orbits on the 0.1" floored observations (comp-floor, 2026-11-01)

Purpose: the lead's ruling (d41923a) that both fitters use observations with a 0.1" floor added in quadrature.
Candidate orbits from one fitter; none is [C].

Input: `../linkages/observations_floor0.1.psv`, made by `search/pipeline/floor_psv.py` from the frozen
`observations.psv` (07ebb0e, sha256 0409e1dd…): rmsRA' = sqrt(rmsRA²+0.1²), same for rmsDec, 4 dp; all else untouched
(verified: all 5482 rows differ only in columns rmsRA/rmsDec). Orbit step exactly as RUN.md step 5 (frozen
`fit_orbits.py`, frozen environ.dat, `-j -i`, epoch MJD 56772 TT), `nice -n 10`, serial (fit_orbits is serial; ~40 s).
Run 2026-11-01 01:43 UTC, host PC2, from this branch (frozen pipeline code unchanged).

| File | sha256 |
|---|---|
| `../linkages/observations_floor0.1.psv` | a997fcab099d0ce066653a74664930bc7c5f42eeebdc5f519bb1675f2ec4d121 |
| `findorb.csv` | a8015a28d76bedb82758843625dbdd9358aa80b8f957b631348093b586be9017 |
| `findorb_covar.jsonl` | 266c99986d49b54adf7a41b7cdf1ae94abeb996bee66adc1fd9a3f66ff9cda19 |
| `findorb_run.json` | 50a7b2b26912ec62759bb1172335ffe596baa0d64878656420a6db1e05aa7d38 |
| `check.csv` | aa0857d408138b8a6450a0c9dbaafd00252f97e0af390e0e556a2e528a38fb05 |

## Results
- Converged (`Sigmas avail: 1`): **379 / 385** (original 377).
- Converged-fit rms_arcsec (fo's, unweighted arcsec): median 0.0425" (original 0.0417"), p90 0.0732", max 0.2298".
  Note fo's `weighted_rms` is the one that reflects the floor; rms_arcsec is the unweighted residual.
- Status changes vs original: **6 linkages**. Lost: L00207, L00261 (1→0). Gained: L00228, L00265, L00314, L00383 (0→1).
  Not converged now: L00207, L00261, L00323, L00337, L00379, L00385. 41 linkages have a different nobs_used.
- **L00314 converged but is hyperbolic** (a = -1340.9 AU, e = 1.0015). Kept as is, not relabelled.

## Orbit check
`check_orbits.py` (frozen) crashes on L00314: its Kepler solver is elliptic-only (sqrt(1-e²) → NaN → arctan2 TypeError).
Not fixed (told not to tune). `check.csv` is from running it on the other 384 linkages (L00314 removed from a scratch
copy of findorb.csv, not committed): **0 mismatches**, 378 converged checked, median check rms 0.0425" vs fo 0.0425".
L00314 is therefore **not independently checked** and its row is absent from `check.csv`.

## Raw elements re-run (lead-recovery, 2026-11-02, referee D8)
The original floored run did not keep raw output, because `fit_orbits.py` deletes its work dir unless `--keep-raw` is
given. The lead re-ran RUN.md step 5 on `observations_floor0.1.psv` with `--keep-raw`, using the same frozen code and
environ.dat (run_utc 2026-11-02T07:49:10Z, host PC2).
- `findorb.csv` (sha256 a8015a28…9017) and `findorb_covar.jsonl` (266c9998…cda19) reproduce **byte for byte**.
- 379 converged / 6 not, as before.
- `raw_elements/<id>.elements.txt` holds find_orb's elements.txt for all 385 linkages.
- No elements.txt mentions ranging, Väisälä or Monte Carlo.
- The 7 [C] linkages (L00075 L00129 L00138 L00233 L00282 L00242 L00246) all show `Sigmas avail: 1`.
- The not-converged six are those without `Sigmas avail: 1`.
