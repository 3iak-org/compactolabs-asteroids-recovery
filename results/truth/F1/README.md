# F1 truth products (astro-truth), 2026-11-01

- `predicted.csv`, `denominator.csv`, `summary.json`, `depth_calibration.csv`, `detected_denominator.json`: G4 (see ../gate-findings.md).
  Scoring denominator ruled by the lead: the delta-0.5 set (301); delta 0 (354) and delta 1.0 (245) are sensitivity.
- `ephemerides.csv`: Horizons W84 topocentric astrometric RA/Dec (ICRF), V, rates and 3-sigma plane-of-sky uncertainty of all
  1,225 sb_ident candidates at the midpoint (mjd + exptime/2) of each of the 23 exposures (28,175 rows; 0 failed), run
  2026-11-01 (`search/truth/f1_horizons.py`). Candidate names are sb_ident's, resolved by Horizons by number or provisional designation.
- `labels.csv`: for every NSC `meas` row of the 23 exposures, the predicted known asteroid within R = 0.3" + sqrt((ephem 3 sigma)^2 + (3 max(raerr,decerr))^2),
  R capped at 2". 7,206 labelled detections of 680 objects; no detection had two candidates. Separation median 0.08", 90th pct 0.25", 99th 0.79"
  (median grows from 0.02" at V<19 to 0.17" at V 23-24). Control: the same procedure with every prediction displaced 30" east labels 98 detections
  (1.4% of the real number), so chance labels are ~1-2% and are checked per linkage in screening.
  **These are truth labels; they are not available to the pipeline strand.** Do not hand them to comp.
- `labels.csv` is sparse: detections not listed have no known object within R (they are stars' duplicates, artifacts, unknowns or faint known objects not in the candidate list).

## Phase 2 additions (2026-11-01), scored against comp's frozen linkages (07ebb0e)
- `input_labels.csv`, `linkage_detection_labels.csv`: labels for the 39,753 input and 5,482 linkage detections.
- `stage_attribution_delta0.5.csv`, `phase2_scores.json`: which stage lost each of the 301. `linkage_classes.csv`, `linkage_classification.csv`
  (`linkage_classification_summary.json`), `linkage_object_membership.csv`: per-linkage class and composition.
- `difi_scores.json`, `difi_linkages.csv`, `difi_truths.csv`: difi 1.1.
- `linkage_features.csv`, `detection_features.csv`, `trail_hough.csv`, `exposure_astrometric_offsets.csv`, `offset_match.csv`, `skybot_*.csv`: artifact screening.
- `mpc_getobs_confirmation.csv`: MPC get-obs. `reference_orbits.csv` (+ `_sbdb_covariance.jsonl`): reference orbits.
- Note: for the 95 candidates with no Horizons 3-sigma uncertainty the label radius is the 2" cap.
