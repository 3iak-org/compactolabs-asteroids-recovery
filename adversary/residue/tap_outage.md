# Astro Data Lab TAP availability during this run (2026-11-02, UTC)

The neighbour-pointing extension of the out-of-sample test (`predictions.csv` rows outside the 23 F1 exposures:
1,585 predictions for 193 linkages in 97 other DECam VR exposures) needs `nsc_dr2.meas` rows that are not on disk.
`tap_boxes.py` was written for it (one exposure-indexed sync query at a time, boxes around each prediction).
It could not run:

| UTC | query | result |
|---|---|---|
| 06:3x | q3c_radial_query cone on meas | parse error (not ADQL); then the `'t' = q3c...` form hung (>3 min) |
| 06:44 | first tap_boxes.py exposure query | no response after ~10 min; killed |
| 06:49 | `meas WHERE exposure = ... AND ra/dec BETWEEN` (one tiny box) | empty response after 2 min 49 s |
| 06:52 | `SELECT TOP 2 ... FROM nsc_dr2.exposure WHERE exposure = ...` | no response, 120 s timeout |
| 07:00 | same | no response, 60 s timeout |
| 07:0x | same | HTTP 502 Bad Gateway |
| 07:10-07:22 | `SELECT TOP 1 exposure FROM nsc_dr2.exposure` | no response, 20-30 s timeout |

The datalab.noirlab.edu web front page answered HTTP 200 throughout. The test is therefore done on the 23 F1
exposures only (the team's full pull, sha256 checked against `results/pipeline/detections/manifest.csv` in
`../labels/meas_sha256.txt`). Re-running `tap_boxes.py` then `hit_test2.py`-style matching on the cached boxes would
extend it; nothing else in this report depends on it.

**Update 07:42 UTC: TAP came back** (`SELECT TOP 1` answered HTTP 200 at 07:42:19). `tap_boxes.py` then ran all 97
non-F1 exposures, one query at a time, 07:42:27-08:13:12 UTC, with 0 failures (`tap_log.csv`: UTC, rows and response
sha256 per exposure; query texts in `tap_queries/`). Responses are cached in the session's scratch directory and are
re-fetchable from those queries. The neighbour-pointing test is `hit_test_nb.py` → `hits_nb*.csv`, `confirm_all.csv`.
