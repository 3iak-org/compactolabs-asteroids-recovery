# Prep on gate data (2026-10-31): truth-free diagnostics only

This is not the run. The inputs are the F1 gate exposures already held: on each of the five nights, the first
two exposures (`g1s_*`, which lack `raerr` and `deltamjd`), plus both night-1 `g1_measall_*` files. No known-object
information was used. The time convention was provisional (`start`), and every output was stamped PROVISIONAL.
None of it is committed as a result.

| Step | Count |
|---|---|
| detections in (10 exposures) | 652,830 |
| kept: ndet ≤ 5 (`deltamjd` unavailable in `g1s`, so not applied) | 20,696 |
| kept with the full rule, night-1 pair only (`g1_measall`) | 1,256 of 138,359 (1,252 with ndet = 1) |
| make_tracklets pairs / tracklets | 6,171 / 3,546 |
| heliolinc clusters | 4,336 |
| link_purify linkages | 274 (1,710 detections; 0 shared between linkages; 5 from ndet > 1 objects) |
| heliolinx astromRMS, median (IQR) [max] | 0.051″ (0.031–0.077) [0.96] |
| find_orb least squares | 252 converged, 22 without covariance, 0 ranging |
| find_orb rms, median [max] | 0.027″ [0.29] |
| independent two-body check vs fo rms | median |Δ| 0.0000″, 0 mismatches |

Run times on this box: make_tracklets under 1 s, heliolinc 1.5 s, link_purify 20 s, 274 fo fits 17 s.

What this does and does not show:
- It shows the code path works and is certified at each hand-off:
  - NSC rows → heliolinx (`certificate.json`: every linked detection maps back to its NSC measid with
    identical time and position, to heliolinx's printed precision);
  - heliolinx → ADES PSV;
  - PSV → fo (single-linkage files);
  - fo → findorb.csv (`check_orbits.py`).
- It says nothing about completeness or purity. That needs the truth set, which this strand has not seen.
- With two exposures per night, the full field's 4–5 exposures per night will make longer tracklets.

`astrom_floor.txt`: static sources in two F1 night-1 exposures, and night 1 against night 3.
- Reported `raerr`/`decerr` are on-sky arcsec and exceed the observed scatter at every magnitude, for example
  0.10″ observed against 0.19″ reported at 22–23.5 mag.
- So `astrometry.floor_arcsec` is frozen at 0.
- No further truth-free tuning was needed. The heliolinx/make_tracklets values in `pipeline.json` are the
  package defaults, except imrad (DECam), mintime (consecutive exposures 4.6 min apart) and minarc (1″,
  stationary rejection).
