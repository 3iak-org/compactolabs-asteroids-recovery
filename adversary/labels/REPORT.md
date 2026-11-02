# Adversary, labels strand: does the completeness/purity score of PR #7 survive attack on its truth labels?

Target: `findings/does-our-pipeline-recover-the-known-asteroids.md` §1-§6 at e6aa0e9. Run 2026-11-02 with my own code only (`common.py` plus the `a*.py` scripts in this directory). Ladder: my counts are [H] (one implementation), or [S] where I give a false-alarm probability with its trials factor; catalogue matches are [K].

## What broke, what got weaker, what survived

**Broke: nothing.** Every number in §1-§4 and §6 that I could recompute came out the same.

**Weaker (wording and provenance, not the scores):**
1. §1 says the targets "were set before any linkage existed". Not literally true:
   - comp's truth-free prep run made 274 linkages on 10 of the 23 F1 exposures (bb43bfe, 2026-10-31 19:12 UTC).
   - It was merged into the lead's branch at 50e9d77 (21:33 UTC), before the targets at 406afe4 (00:17 UTC).
   - Nothing shows those linkages were scored, and the linker settings did not change before the freeze.
   - Accurate wording: "before the full-field run".
2. The label-radius formula was first committed at c60c9c1 (01:26 UTC). That is 48 min after the freeze (07ebb0e, 00:37) and before the first scores (e807f71, 01:40). It doesn't matter: completeness is 270 for any radius from 1″ to 10″.
3. "Mislinks 3/385" is the finding's own class. The plan's metric (≥2 known objects in one linkage) gives 0/385 [H]. `phase2_scores.json` still says 0.0156 (6/385). All are within ≤0.02.
4. §2's claim that the ceiling is "if anything slightly pessimistic" is supported for none of the 30 objects lost at detection (attack 5).
5. §6's 204 + 101 + 1 adds to 306, not 305. The 101 includes 637835; the actual split is 204/100/1 [K].

**Survived:**
- Completeness 270/301 survives every label variant. Under a 100% membership rule it is 267/301 = 0.887.
- No recovery survives a 5-60″ displacement (0 in 20 runs) [S].
- Horizons positions reproduce to 0.00005″.
- The start-time convention is confirmed.
- The purity miss is robust: at most 305/385 = 0.792 for any radius.

## 1. Reproduction (`a1_reproduce.py`, `a1_extra.py`, `a1_getobs.py` → `a1_*.json`)

Inputs (sha256):

| file | sha256 |
|---|---|
| `linkages.csv` | a1698989…0cfb |
| `ephemerides.csv` | 85a22624…2857 |
| `labels.csv` | a496cc51…e322 |
| `predicted.csv` | a606374a…c9f2 |
| `denominator.csv` | 3a6b4022…9676 |
| `exposures.csv` | 778e9e91…3d |

All 23 `meas_*.csv` files match `manifest.csv` (`meas_sha256.txt`).

**Reproduced exactly [H]:**
- Detections and labels:
  - 1,584,452 rows.
  - 7,206 labels of 680 objects, identical to `labels.csv` row for row. 0 detections have two candidates.
  - Separation median 0.076″, 99th percentile 0.788″ (0.023″ at V<19, 0.167″ at V 23-24).
- Input and linkage counts:
  - 39,753 input rows (the same measids), 7,084 of them labelled (671 objects).
  - 385 linkages with 5,482 detections. By nights: 295 at 3, 71 at 4, 19 at 5.
  - 4,462 linkage detections labelled (306 objects).
- Denominator and stages:
  - 354/301/245, the same sets as `denominator.csv`.
  - Detectable 271, the same set as stage S1.
  - Stages S1-S4 = 271/271/271/270. Identical to `stage_attribution_delta0.5.csv`; the one linking loss is (2014 HB455).
- Scores:
  - Completeness 270/301, efficiency 270/271.
  - 302/354 and 221/245 for the other denominators.
  - 305 recovered over all objects; difi-equivalent findable 308 and 271.
- Linkage classes:
  - Pure 302 (distinct objects), no label 77, known plus unlabelled 6.
  - The outlier detections sit 0.42/0.56/0.89″ from the ephemeris (L00228, L00369, L00381).
  - The far detections sit 60-134″, 112″ and 252-295″ away (L00383, L00384, L00385).
  - Purity with outliers attached: 0.792.
- Controls and side numbers:
  - 30″ east shift: 98 labels.
  - Lost at detection 30: 9 with 3σ above 2″ or none, 5 with none.
  - 95 candidates with no uncertainty (median V 22.79).
  - Median mag of the 77 unlabelled linkages: 22.67.
  - sb_ident against Horizons: median 0.048″.
- get-obs [K]: 305 objects, 4,457 detections, 4,211 matched; 204/100/1.

**Recomputed from uncommitted files:**
- Stage S3, from comp's `dets/pairdets/trk2det.csv`. The sha256 values match RUN.md; I mapped `idstring` to `idx` (max offset 0.00025″).
- get-obs, from the team's cached MPC responses.

**Not recomputed:** `in_footprint` (needs the chip-vertex table), difi itself, SkyBoT, the offset-coherence test, the §4a nulls, and row-by-row TAP equality (I checked hashes only).

## 2. Label radius and chance alignment (`a2_radius_shift.py` → `a2_variants.csv`, `a2_membership.json`, `a2_shift_recoveries.csv`)

| variant | rec/301 | pure | ≥2-known | known+unl | no label |
|---|---|---|---|---|---|
| baseline (theirs, cap 2″) | 270 | 302 | 0 | 6 | 77 |
| cap 0.5 / 1 / 3 / 5″ | 264 / 270 / 270 / 270 | 284 / 301 / 302 / 302 | 0 | 21 / 6 / 6 / 6 | 80 / 78 / 77 / 77 |
| fixed 0.3″ / 0.5″ | 243 (0.807) / 264 | 235 / 285 | 0 | 64 / 20 | 86 / 80 |
| fixed 1, 2, 3, 5, 10″ | 270 | 304-305 | 0 | 3 | 77-78 |
| no cap | 270 | 302 | 0 | 6 | 77 |
| shift 2″ (5 seeds) | 3-9 | 2-9 | 0 | 33-36 | |
| shift 5/10/30/60″ (5 seeds each) | **0 in all 20** | 0 | 0 | 0-1 | 384-385 |
| neighbouring exposure / next night | 0 / 0 | | | | |
| dt −20 s / +20 s | 270 / 270 | 299 / 301 | 0 | 9 / 7 | 77 |
| dt ±60 s / ±120 s | 94-96 / 48-50 | | | | |

- **False-recovery rate [S].** 0 recoveries in 20 × 301 object-trials, so the 95% upper limit is 3/6,020. With 301 trials, the expected chance recoveries among the 270 is < 0.15.
  - Chance labels on linkage detections: 0.45 ± 1.05 per run.
  - Chance labels over the whole pull: 84 ± 9 per run (1.2%).
  - Caveat: this covers random alignment, not a mispredicted object sitting on another mover.
- **At 2″:** the 34 recoveries (16 objects) are all truly recovered 2014 H* objects with the 2″ no-uncertainty cap.
- **Sensitivity.**
  - Efficiency stays ≥ 0.94 throughout.
  - No residue linkage gets a label even at 10″, so the purity miss does not depend on the radius.
  - ±20 s does not change the score.
- **Membership rule.**
  - 3 of 270 need the 10% allowance, each with one outlier 0.42-0.89″ off.
  - By threshold: 100% → 267; 95% → 267; 75% → 270.
  - Two denominator objects also appear in a mislink linkage: (2015 PY133) in L00133 and L00385; 693986 in L00070 and L00384.

## 3. Horizons spot-check (`a3_draw.py`, `a3_horizons.py`, `a3_analyze.py`)

**Draw.** Written to `a3_draw.csv` before any query.
- RANDOM: 15 of the 1,225 candidates, `default_rng(51502)`.
- TIMING: 12 of 36 objects with V<20.5, 3σ<0.15″, rate ≥25″/h and ≥15 labels, `default_rng(51503)`.

**Queries.**
- 28 requests to the Horizons API, 2026-11-02 06:38:16-06:39:08 UTC, all HTTP 200.
- Serial, ≥1.5 s apart, User-Agent set. Cached in `cache/`, log in `request_log.jsonl`.
- Settings: W84; TLIST of 23 exposure starts plus 23 midpoints (UT); QUANTITIES 1,3,9,36; EXTRA_PREC.
- Control: one request with TIME_TYPE=TT and TLIST +67.184 s.

**Results [H].**
- Against `ephemerides.csv`: max difference 0.00005″ and identical 3σ. The TT control is identical (0.0″).
- This is the same JPL orbit solution, not an independent ephemeris. sb_ident and Horizons also agree to ≤ 0.096″ everywhere, so the denominator and the labels share one orbit database.
- **Time convention.** I picked the unique detection with ndet ≤ 5 within 1″ of the mean of the start and mid predictions, so selection favours neither. That gives 336 detections of 25 objects.
  - τ = 20.08 ± 0.92 s after `mjd` (bootstrap 95% CI 18.5-21.9 s); TIMING group alone 19.84 ± 0.73 s.
  - 97.3% are closer to the midpoint prediction; median separation 0.032″ against 0.199″.
  - So `mjd` is the exposure start. G2's 1.2 s shortfall is not confirmed at significance (1.4σ).

## 4. Truth leakage and post-hoc choices (UTC; monotonic across the −0400 → −0500 switch)

| UTC | commit | fixed |
|---|---|---|
| 10-31 18:19 | 0999ad7 | ≥3 nights and ≥90% rule; denominator definition |
| 10-31 19:12 | bb43bfe | linker parameters, input rule, prep run (274 linkages, truth-free) |
| 10-31 20:16 | bf0bc05 | `mjd` = start (the declared firewall exception) |
| 10-31 22:03 | 184bebf | V−VR 0.13; δ values; 354/301/245 |
| 11-01 00:17 | 406afe4 | targets, 301, the 271 ceiling |
| 11-01 00:20 | 79693f3 | config frozen (linker values unchanged since bb43bfe) |
| 11-01 00:37 | 07ebb0e | linkages frozen |
| 11-01 00:34-01:25 | team request log | ephemeris queries (2 of 1,227 before the freeze) |
| 11-01 01:26 | c60c9c1 | **label radius and labels.csv** (after the freeze); truth's linkage copy has mtime 01:26:47 |
| 11-01 01:40 | e807f71 | first scores |
| 11-01 02:42 | b038112 | classification and draft |

- **No truth in the linker.** No truth access in the pipeline code; parameters are defaults except imrad, mintime and minarc, and unchanged until the freeze.
- **No changes after the scores.**
  - `p2_attribution.py` was never revised.
  - `labels.csv`, `ephemerides.csv`, `predicted.csv` and `denominator.csv` were each committed once.
  - The `f1_labels.py` edit at b038112 does nothing: `min(2.0, nan)` already returned 2.0, and labels.csv was not regenerated.
  - The §1 table is unchanged since b038112.
- **Choices.** δ=0.5 is the more favourable denominator (0.897 against 0.853 at δ=0), but it was chosen before the freeze. Both pass 0.80.

## 5. The 30 lost at detection (`a5_lost30.py` → `a5_lost30.csv`, `a5_positive_control.csv`, `a5_summary.json`)

**Method.**
- Window: input-rule detections within 60″ (21 objects with 3σ ≤ 2″) or 600″ (9 with 3σ > 2″ or none).
- A real mispredicted track: the same offset in ≥2 exposures of a night (within 0.6″), and night offsets on a line in time (within 1.5″) on ≥3 nights.
- Positive control: 30 recovered objects (`rng 55`); all 30 found at 0.00-0.40″ in their own linkage.
- Chance control: predictions shifted 1,800″.

**Result [H].**
- 0 of the 21 well-predicted objects have such a track.
- 8 of the 9 poorly predicted ones match a track at 240-594″, but each is another known object's `pure_known` linkage (L00030, L00300, L00054, L00196, L00133, L00074, L00160, L00024). The control gets 5 of 9, so these are chance.
- No lost object hides in a residue linkage or in unlinked detections.

**Why they are lost.**
- 21 have labelled detections on exactly 2 nights with ≥2 exposures; 9 have fewer; 5 have no labelled detection at all.
- Three bright ones (175 Andromache V 13.6, 5498 V 17.2, 21819 V 17.9) are losses in the NSC data itself, not in the linker.
