# F1 orbits: find_orb least squares, one fit per linkage (phase-2 full run, 2026-10-31)

These orbits were fitted truth-blind, from the frozen `../linkages/observations.psv` (sha256 `0409e1dd…`, at 07ebb0e).
Each is a **candidate orbit** from one fitter. None is [C] until OpenOrb (the check chat), with no shared code,
agrees under `verify/CRITERION.md`.

## Files

| File | What | sha256 |
|---|---|---|
| `findorb.csv` | one row per linkage, all 385 present: elements and 1σ at MJD 56772 TT, rms, obs used, sigmas_avail, converged, flags | `7a149c41…` |
| `findorb_covar.jsonl` | fo's 6×6 covariance and state vector, one line per least-squares fit (377) | `4daefba2…` |
| `findorb_run.json` | the exact fo command line, binary, host and UTC run time | |
| `check.csv` | `search/pipeline/check_orbits.py`: residuals recomputed from the reported elements by an independent two-body ephemeris | `d04c2980…` |
| `tests/corrupt_orbits.txt` | the same check on deliberately corrupted elements | |

## Provenance

- The command is `fo <single-linkage psv> -V -i -j -N <id> -tE mjd56772 -O <dir>`. Before every fit, `environ.dat` is
  reset from `results/pipeline/config/findorb/environ.dat` (MAX_SR_ORBITS=1).
  - The binary is conda-forge findorb 0.0.20251104 (`.envs/pipeline/conda/bin/fo`), using JPL DE440.
  - fo's raw outputs are kept, gitignored, in `~/dev/projects/asteroids/data/m1/pipeline/fo_raw/<id>/`.
- It ran 2026-11-01 00:38 UTC on host PC2, at code commit `07ebb0e` (agent/comp-recovery), under `nice -n 10`,
  serially (one core). The whole run took under a minute.

## Counts

- **Converged least squares (`# Sigmas avail: 1`): 377 / 385.**
- **Not converged: 8** (`sigmas_avail = 0`, so fo produced elements but no least-squares covariance): L00228, L00265,
  L00314, L00323, L00337, L00379, L00383 and L00385.
  - They are kept in `findorb.csv` with `converged=0`, neither dropped nor relabelled.
  - Four of them also had observations rejected by fo. L00385 has rms 0.44″ with 7 of 9 obs used, and L00383 has
    9 of 14 used. Both are mislink suspects, but that is not tested here.
- **Converged fits:**
  - rms: median 0.042″, 90th percentile 0.072″, 99th percentile 0.125″, max 0.176″.
  - In 43 of the 377, fo rejected ≥ 1 observation (57 observations in all). They are listed by obsTime in
    `excluded_obsTimes`.
  - a ranges from 1.84 to 6.41 AU, and the median σ_a/a is 0.009.
  - 376 fits are unperturbed. L00384 (q = 0.96 AU) was fitted with Sun/Earth/Moon perturbations.
  - Two converged fits have q < 1.3 AU: L00369 (q = 1.25) and L00384 (q = 0.96). These are **[H] candidates for
    NEO-like orbits, on 2-day, 3-night arcs**. Nothing has been checked against any catalogue.

## The certificate (step 6)

`check_orbits.py` shares no code with find_orb. It propagates the reported elements as a two-body orbit, with light
time, from DE440 Earth and the W84 site, and recomputes each linkage's rms.

- **Real orbits:** there are 0 mismatches among the 377 converged fits. The median check rms is 0.0418″ against fo's
  0.0417″, and the median |difference| is 0.0000″.
  - L00384 is fit with perturbations but checked without them. It still agrees: 0.1549″ against 0.1549″.
- **Corrupted elements** (`tests/corrupt_orbits.txt`):
  - With M + 0.01°, 377 of 377 are flagged (median rms 38″).
  - With the epoch shifted by 69 s, 375 of 377 are flagged (median rms 0.66″). So the check is sensitive at the
    level of a timing or epoch convention error.

## What this does NOT establish

- **No known-object identification.** Every linkage and orbit here is [H] until it is scored against the truth set
  and through the adversary.
- **Not [C].** One fitter's agreement with its own certificate is not a second implementation.
- **Times.** The check uses the same PSV obsTimes as fo, so it cannot catch an error in the obsTime convention
  itself. That was ruled by the lead, from astro-truth's measurement against Horizons.
