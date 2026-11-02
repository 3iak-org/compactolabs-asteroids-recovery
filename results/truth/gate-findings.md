# Milestone 1 gate, astro-truth: G3 (sb_ident), G2 (NSC `mjd`), G4 (denominator)

Run 2026-10-31 (UTC) by `astro-truth`. Everything below was measured here; scripts are in `search/truth/`, outputs in
`results/truth/`, raw cached responses in `data/m1/truth/` (gitignored). Labels: [D] measured here in archive data,
[K] matched to a catalogue object, [L] literature, [H] candidate. Nothing here is [C]: each number comes from one
implementation. Nothing is new, and nothing has been submitted anywhere.

## 1. Answers

1. **G3 (kill rule c) does not fire, but sb_ident cannot be used as documented for these epochs.** The whole-field
   request fails every time at 2013-2019 epochs; the same request split on semi-major axis works about 99% of the time.
   Cost is about 20-30 min per (pointing, night). [D]
2. **G2: `meas.mjd` is the exposure START, not the midpoint.** The detections sit 18.8 ± 0.3 s after `mjd` on 40 s
   exposures (start predicts 20 s, midpoint predicts 0 s). The midpoint hypothesis is rejected at about 55σ. [D][K]
   Write ADES `obsTime` as `mjd + exptime/2`.
3. **G4 (kill rule b) does not fire, by a factor above 10.** Denominator on F1: 354 objects at the depth limit,
   301 at depth-0.5, 245 at depth-1.0. On F4: 336 / 285 / 220. [K] (identifiers in `predicted.csv`)
   F5 and the F1 3x3 block were **not** run, at the lead's instruction.

What would make these wrong is stated in each section.

## 2. G3: can `sb_ident` serve DECam W84 epochs of 2013-2019?

**Method.** API v1.1 (2021 Dec), parameters read from https://ssd-api.jpl.nasa.gov/doc/sb_ident.html on 2026-10-31
[L, read]: `mpc-code=W84`, `obs-time` = JD (UTC) of the exposure midpoint, `fov-ra-center/dec-center` +
`fov-ra-hwidth/dec-hwidth` (box 2.4° across, RA half-width divided by cos(dec); the RA half-width is in degrees of RA
coordinate, checked against the `fov_offset` echo), `two-pass=true`, `suppress-first-pass=true` (the one-pass output
carries error estimates of order 10^4 arcsec and 77,000 candidates, so it is not an identification), `mag-required=true`,
`vmag-lim`, `sb-kind=a`. The documentation has no separate "n-body" parameter; `two-pass` is the numerical
integration. Its warning that dates "more than a decade in the past" may time out is the documented failure mode.
Test exposures were real ones: F1, F4 and F5 first exposures (2014-04, from comp-recovery's `exposures.csv`) and one
exposure each from 2015-2019 drawn from `nsc_dr2.exposure` (seed 20261031, `pick_exposures.py`, `g3_run.py`).

**Result.** `results/truth/g3_summary.txt`, `g3_sbident_attempts.csv` (every attempt), `jpl_request_log.jsonl`.

| request type | epochs | distinct requests | succeeded | notes |
|---|---|---|---|---|
| whole 2.4° box, two-pass, up to 3-4 attempts | 2013-2019 | 18 | **0** | HTTP 500 ("unexpected error") or HTTP 400 with an empty message, 11-120 s each |
| same, 2021 control (same sky) | 2021-04 | 7 | 3 | 26-77 s; the same URL gave 400 on one attempt and 200 on the next; one 2025 control failed (0 of 1) |
| split on `a` (SBDB filter `sb-cdata`), 0.1 au bins | 2013, 2014, 2018 | 201 | **199 (99%)** | mean 1.16 attempts; the 2 failures (one F1 bin, 3.0-3.1 au, 4 attempts) succeeded when the bin was halved |
| split on `a`, my first exploratory bins | 2015 | 2 | 0 | both before the retry policy was fixed; a 2.4° box with `vmag-lim=24`, so probably too many objects per bin; not re-tried |

Latency of a successful split request: median 58 s, max 420 s including retries; it scales with the number of objects
in the bin (about 1.5 s per object at 2013-2014 epochs against about 0.1 s per object at 2021). One
(pointing, night) at V<23.5 is 17 bins and 20-30 min. F1, 5 nights: 2 h; F4, 4 nights: 1.7 h.

**Failures are intermittent and not always deterministic.** HTTP 400 with `"message":""` and HTTP 500 both occur on
requests that succeed on repetition. `vmag-lim=22` gave 400 on three of three tries at the 2021 control while 20, 23
and 24 worked; I did not find out why, and used other limits. The client therefore retries 400-with-empty-message as
well as 500, and never caches a failure.

**Workaround adopted.** Split on semi-major axis, bins [0,2.0), 2.0-3.4 in 0.1 au steps, [3.4,∞), plus `a<0`;
halve a failing bin up to three times. Zero gaps were recorded on F1 (5 nights) and F4 (4 nights).
Scope of what sb_ident then returns: asteroids only (`sb-kind=a`); comets are excluded.

**What would make this wrong / not established.**
- 99% is a count over my own requests on one afternoon, mostly at 2014 epochs. Service behaviour may differ at other
  times; I did not measure how it varies with load.
- I did not test the 2015-2019 epochs with the split request (only 2018 on two bins). The unsplit failure at 2015-2019
  is established, the split success is established only for 2013 and 2014.
- Whether sb_ident's candidate list is complete (it uses a two-pass filter of its own) is not tested here. The
  empirical check in section 4 (detections found at 88-93% of predictions well above the limit) bounds how many
  predictions are wrong, not how many real objects are missing from the list.
- Per-exposure sb_ident, as the plan states, would be about 23 × 25 min for F1. I used one request set per night (see
  section 4) and show it loses nothing measurable.

## 3. G2: is NSC `meas.mjd` the exposure start or the midpoint?

**Documentation [L].** The Data Lab column description reads "Observation Modified Julian Date" for `exposure.mjd`,
`chip.mjd` and `meas.mjd`, with `dateobs` "Observation timestamp". It does not say start or midpoint. The NSC DR2 paper
(Nidever et al. 2021, arXiv 2011.08868) text was searched (read via text extraction, 20 pages) and gives no definition.
`meas.mjd` is a per-exposure constant (I checked all 68,509 rows of F1 exposure 1: spread 0.0). comp-recovery
reports `mjd` equals `dateobs` to the millisecond.

**Method (`g2_mjd.py`, `g2_summarise.py`).** F1 night 1 (2014-04-22), five 40 s VR exposures. 162 numbered asteroids
that sb_ident places in the field with V≤20.5 and rate≥15"/h. For each, Horizons (W84, UTC, astrometric ICRF,
`EXTRA_PREC`) at `mjd` and `mjd+exptime/2` for each exposure. A detection is taken from `nsc_dr2.meas` if it lies within
1.5" of the predicted track across-track and between -30 s and +70 s along it (a window symmetric about both
hypotheses, so selection does not prefer either), is the only such candidate, and `objectid` appears at most twice in the
night (not a stationary source). The along-track offset divided by the speed is `tau`: seconds after `mjd` at which the
object stood at the detected position. Start predicts `tau` = exptime/2 = 20 s; midpoint predicts 0.

**Result.** 299 detections of 63 objects (rates 20-65"/h, median 36"/h): mean tau 18.84 s, per-object means
18.82 ± 0.34 s (bootstrap 95% CI 18.1-19.4), exposure by exposure 18.0-19.4 s, cross-track mean -0.003". No rate
dependence. This is START: tau=0 is excluded by 55σ, and tau=20 s is 3.5σ away, a 1.2 s (0.012" at 36"/h) shortfall
that is below anything that matters to astrometry.
Replicate on F4 night 1 (a different pointing, different objects), stopped early at the lead's request: 173 detections
of 38 objects, per-object mean 19.5 ± 0.5 s (bootstrap 95% CI 18.6-20.5), consistent with 20 s and with F1
(`g2_F4_night1_summary.txt`). Pooled F1+F4: about 19.0 ± 0.3 s.

**What would make this wrong / not established.**
- Only 40 s exposures of one programme (2013B-0536, VR). If NSC derived `mjd` differently for other exposure lengths,
  instruments or years, this does not show it. A 300 s test was attempted and failed for a reason I did not resolve
  (the NSC `exposure` strings returned by the exposure and chip tables lack the `_v1` suffix carried by `meas`, and
  the `meas` query for the long exposure returned zero rows under both spellings).
- The 1.2 s shortfall is unexplained (shutter timing, header latency, or Horizons-vs-observation light-time
  convention are candidates). It is 0.3% of an exposure and irrelevant for linking, but a fitted orbit that uses
  `mjd + 20.0 s` has a systematic along-track error of about 0.012" at main-belt rates.
- tau is a centroid statement: for a trailed source the detected position is the time-averaged one, which is why the
  expected value is exptime/2 and not exptime.

## 4. G4: the denominator

**Definition used** (the plan's, made precise): known asteroids predicted **inside the CCD footprint** (NSC `chip`
table vertices, chip gaps excluded), **brighter than the exposure's depth limit**, on **≥3 distinct nights with ≥2
exposures per night** on which both conditions hold.

**Positions.** For each night, sb_ident at the night's first exposure midpoint (split request above), then linear
extrapolation of its position and rate to every other exposure that night (4.7 min apart, 19 min total).
`check_extrapolation.py`, 162 objects × 5 exposures against Horizons: median 0.049", 95th percentile 0.08", max 0.09",
independent of the lag. That is the rounding of sb_ident's printed position, so the extrapolation is not a source of
error at the level that matters (chip gaps are several arcsec). sb_ident rate vs Horizons: median 0.026"/h.

**Brightness limit, and the V-to-VR transform (an explicit assumption).** NSC depth column used:
`nsc_dr2.exposure.depth95` (95th-percentile magnitude depth; the plan's field README gives 22.6-23.4 for F1).
`delta` = 0, 0.5, 1.0 mag brighter than it. The filter is `VR`, sb_ident gives V. Transform: **VR = V - 0.13**, with
no colour term, i.e. an object is above the limit if `V ≤ depth95 + 0.13 - delta`. The 0.13 is measured: the median of
(`mag_auto` - Horizons V) over the 299 G2 detections (-0.126). It comes from objects with V<20.5, a narrow range of
colour and magnitude, and it is not a calibrated photometric transform.

**Check of the depth definition against the data (`g4_depth_calibration.py`).** For every in-footprint prediction, is
there an NSC `meas` row within 2.0" of the predicted position? Control: displace the prediction 40" and repeat.

| V - depth95 (F1) | detected | control (chance) |
|---|---|---|
| < -1.0 | 0.88-0.93 | 0.02 |
| -1.0 to -0.5 | 0.88 | 0.02 |
| -0.5 to 0 | 0.66 | 0.02 |
| 0 to +0.5 | 0.17 | 0.01 |
| +0.5 to +1.0 | 0.03 | 0.01 |

F4 is similar (0.87, 0.77, 0.63 for the same last three bins). The 50% point is at V ≈ depth95 - 0.2 to +0.2, so
`depth95 + 0.13` is, if anything, a slightly generous limit, and the "depth" denominator includes objects with detection
probability 0.2-0.7. **I recommend the depth-0.5 denominator (detection about 0.88) as the scoring denominator** and
keep the other two as sensitivity. The plateau at about 0.9 rather than 1.0 is not explained here (S/N≥5 cut in NSC,
flags, saturation, ephemeris error, edge losses are all candidates).

**Counts** (`results/truth/<F>/summary.json`, `denominator.csv`, `predicted.csv`):

| field | exposures | nights | candidates (sb_ident, any exposure) | denominator depth / -0.5 / -1.0 | ≥2 nights (depth) | ≥4 nights (depth) |
|---|---|---|---|---|---|---|
| F1 | 23 | 5 | 1,225 | **354 / 301 / 245** | 513 | 212 |
| F4 | 20 | 4 | 1,189 | **336 / 285 / 220** | 490 | 171 |

Magnitude distribution of the F1 denominator (median V per object): V≤18: 6; 18-19: 5; 19-20: 27; 20-21: 65;
21-22: 117; 22-23: 112; 23-24: 22. Quantiles (0/10/25/50/75/90/100%): 13.6 / 20.0 / 20.9 / 21.7 / 22.4 / 22.9 / 23.4.
F4: 6 / 10 / 18 / 53 / 83 / 124 / 42 in the same bins. About 70% of the denominator is fainter than V=21.

**Diagnostic, not the scoring denominator.** Denominator objects with an NSC detection within 2" of the prediction in
≥2 exposures on ≥3 nights (`detected_denominator.json`): F1 305 of 354 (depth), 271 of 301 (-0.5), 217 of 245 (-1.0);
F4 299 of 336, 256 of 285, 202 of 220. So NSC `meas` holds a measurable detection set for 86-90% of the denominator.
This uses the prediction to find them and says nothing about whether a blind linker finds them.

**What would make this wrong / not established.**
- The counts are predictions from one service (sb_ident two-pass); they are not [C]. Orbit quality of the faintest
  objects is not propagated: sb_ident's second pass gives no uncertainty, and I assumed the match radius of 2" holds.
  For Phase 2 labels I will use Horizons 3σ uncertainties per matched object.
- Objects with unmeasured or poor orbits can be mispredicted by more than the field; the detection fractions above
  (0.88-0.93 well above the limit) bound this but include the other causes.
- The box was 2.4° across (half-width 1.2°) against a 2.2° circular field; objects entering from outside the box within
  a night's 19 minutes are missed only if they move faster than about 1,000"/h.
- Comets are excluded (`sb-kind=a`); a handful might sit in the field.
- Per-night first-exposure V is used for all of the night's exposures. V changes by ≤0.01 mag over 19 min.
- F5 (partial, abandoned at the lead's request) and the F1 3x3 block were **not counted**. Cost estimate for the block
  with this method: 8 further pointings × about 4.5 nights × 25 min ≈ 15 h of serial JPL requests, which is why it
  was not attempted without a go-ahead.
- Object designations in `predicted.csv` are sb_ident names as of 2026-10-31; MPC numbering has moved on since the
  2014 observations, so many objects that carry a provisional designation in 2014 data have a number now.

## 5. Reproduce

Data root `~/dev/projects/asteroids/data/m1/truth/` (cache of every response; re-running a script is free).
Python: `~/dev/projects/asteroids/.venv/bin/python -I`.
- G3: `search/truth/g3_run.py <unsplit.csv> <split.csv>` then `g3_summarise.py <out.csv>`.
- G2: `search/truth/g2_mjd.py F1 <objects.csv> <out.csv>`; objects = `g2_objects_F1.csv` built from the F1 night-1 sb_ident output; then `g2_summarise.py`.
- G4: `g4_candidates.py F1 23.5` (about 2 h cold, instant from cache), `g4_predict.py F1`, `g4_depth_calibration.py F1`.
- A sample for the lead: one bin of one night, e.g. F1 2014-04-23, `a|RG|2.6|2.7` (97 objects):
  `sbident.query(2456770.5816..., 207.2407, -11.4345, hw=1.2, vlim=23.5, extra={"sb-cdata": '{"AND":["a|RG|2.6|2.7"]}'})` (see `g3_run.py`).
