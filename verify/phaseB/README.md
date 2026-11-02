# Phase B inputs (check-recovery)

The lead's ruling (master-plan/milestone-1.md at d41923a) is followed exactly as written:

| File (in data/m1/verify/phaseB/, gitignored) | How it was made | sha256 |
|---|---|---|
| `observations_07ebb0e.psv` | `git show 07ebb0e:results/pipeline/linkages/observations.psv`. 385 linkages, 5482 obs | `0409e1dd25913742ad91abcf89e75eb52b56a801ca5cdaf75a5067feeb1bdbcf` (matches the freeze ticket) |
| `observations_floor0.1.psv` | `phaseB/make_floor.py`: rmsRA' = sqrt(rmsRA² + 0.1²), rmsDec' likewise, `%.4f`, every other byte unchanged | `a997fcab099d0ce066653a74664930bc7c5f42eeebdc5f519bb1675f2ec4d121` |

comp-floor's `results/pipeline/linkages/observations_floor0.1.psv` (commit d0409b5, on lead-recovery)
has the **same sha256**, `a997fcab…c4d121`. I checked it on 2026-11-01 by hashing `git show` of
that one file. No other file under `results/pipeline/` was opened.

Fits: `verify/fit_linkages.py`, common epoch MJD 56772 TT.

Run history:
- **2026-10-31 21:58: first start, 5 workers.** By mistake the driver was niced as well as the
  `oorb` calls, so `oorb` ran at nice 19 and was starved against the box's nice-0 load. Five
  fits that ran into the 1 h subprocess timeout were recorded as failed. Those rows were removed
  and refitted (a0aa8da raised the timeout to 8 h). The six finished fits were kept: L00001-4,
  L00007, L00009.
- **2026-11-01 restart, per the lead's ruling (tmvx8ky30gofw).** The remaining 379 floored
  linkages run in the order of `queue_order.txt`, `np.random.default_rng(20261102).permutation`,
  committed in 0fbdf54 before the restart, on 4 workers. The 15 true-σ linkages run on 1 worker
  in the declared order. The driver is un-niced; only `oorb` runs under `nice -n 10`, at
  absolute NI 10.
- The lead calls the cutoff by ticket. No comparison is run on partial results.
- `orbits/oorb.csv`: the 385 linkages on the floored file (route M, since the floored σ are all
  ≥ 0.1″).
- `orbits/oorb_truesigma.csv`: the 15 pre-declared linkages on the frozen file (route L).
No time shift is applied: obsTime is already the exposure midpoint, per the ruling.
- **2026-11-01 19:31 EST: PAUSED** for an admin-service deploy, on the owner's request (ticket
  tmvyivf0c4tpz). This is a pause, not a cutoff. At the pause:
  - Floored: 295 of 385 rows in `orbits/oorb.csv`, 270 fitted and 25 counted as failed under
    the committed rules (ESS < 50, or no samples).
  - True σ: 8 of 15 rows in `orbits/oorb_truesigma.csv`, 1 fitted and 7 failed, all on ESS < 50.
  - Discarded in flight (their work dirs were deleted; they will be refitted from scratch): floored
    L00022, L00289, L00071, L00016, L00228; true-σ L00001.
  - Resume only when the lead says so, with the same `queue_order.txt` (seed 20261102), the same
    rules and the same 4+1 workers. The runner resumes by skipping every linkage already in
    the csv.
- **2026-11-01 19:36 EST: RESUMED** on the lead's ticket tmvyj0908oyxe, after the deploy landed.
  Same `queue_order.txt`, same rules, 4 floored workers plus 1 true-σ worker, oorb at absolute
  NI 10. The six discarded in-flight linkages are refitted from scratch.
  **Cutoff, declared by the lead before any more results:** the run ends when all 385 floored
  rows are in `orbits/oorb.csv` (fitted or failed), or at the backstop of 2026-11-02 12:00 EST,
  whichever comes first. The true-σ worker stops at the same moment. Its finished rows are the
  true-σ sample, and the rest are recorded as `not run (cutoff)`, not as failed.
- **2026-11-01 23:56 EST: CUTOFF.** The floored queue is complete (385/385 rows), which is the
  declared condition, and it came before the backstop. The true-σ worker was stopped at that moment.
  - **Floored (`orbits/oorb.csv`, 385):** 350 fitted on route M. 35 failed:
    - 29 route M with ESS < 50;
    - 3 where route M failed, then the route-L fallback ran and gave ESS < 50;
    - 2 where route M failed and the route-L fallback found no samples (L00383, L00385);
    - 1 that was **my reader's bug, not the fitter's** (L00184). OpenOrb wrote an overflowing
      Fortran field (`*********`) in the `.orb` output, and `read_orb` could not parse it. It is
      recorded as failed under the rules. It would have to be re-scored, not refitted, if the lead
      wants it.
  - **True σ (`orbits/oorb_truesigma.csv`, 15 declared):** 10 run on route L. 1 fitted
    (L00064, ESS 69.6), and 9 failed on ESS < 50 (ESS 4.6-32.6). The other 5 are
    `not run (cutoff)`: L00171 (in flight, discarded), L00289, L00200, L00182, L00134.
- **2026-11-02 00:10 EST: comparison run** (`compare_orbits.py`, CRITERION unchanged), after the
  final fits were pushed at 3ad4cae. Results are in `../comparison.md`, `../comparison_floor.csv`
  and `../comparison_truesigma.csv`.
