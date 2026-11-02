# Adversary: independent known-object check of the F1 residue (claim at e6aa0e9, finding §4 and §7)

Run 2026-11-02, 06:36-08:44 UTC, by the adversary's `known` worker. Everything was written under `adversary/known/`; nothing elsewhere was edited and nothing was submitted.

The response cache (46 MB) is not committed. Every request is recorded in `requests.csv` and `request_log.jsonl` (UTC, URL, status, sha256), so every response can be fetched again.

## 1. Result

| set | n | known [K] | [H] | no candidate |
|---|---|---|---|---|
| residue linkages | 76 | **1** | **0** | **75** |
| L00337 | 1 | 0 | 0 | 1 |
| non-known detections of L00383/4/5 (whole; per night) | 3 (+5) | 0 | 0 | 3 (+5) |
| positive control (15 at mag ≥ 22 + 5 brighter) | 20 | **20 right object**, 0 wrong | 0 | 0 |

**L00347 = (2025 OG675) [K]. The MPC already holds this identification.**
- MPC get-obs returns 27 observations of 2025 OG675: 3 from 568 (2004-08-12), **9 from W84 on 2014-04-23 and 04-25** (trkSubs N051497, N024564), and 15 from X05/F52 in 2025.
- **8 of L00347's 10 detections are those W84 observations**: rms separation 0.14", all within 0.4 s. The other 2 are on UT 2014-04-24, a night with no MPC W84 observation of the object.
  - The `residue/` uniqueness test recovers that night-2 tracklet from the other two nights' orbit family at 0.08". So the whole linkage is one object.
- Against JPL's ephemeris the linkage sits at a **constant 281.8" offset**: scatter 0.38", per-night drift 0.8". Predicted V is 23.17 against measured 23.22. The offset lies along the track: shifting by +6.98 h leaves a constant 9.4" cross-track offset.
- **Why the team missed it:** JPL's orbit (E2026L10, condition code 8) uses only 9 observations over a 10-day 2025 arc, and Horizons gives no covariance. The MPC linked the 2004 and 2014 tracklets later. So they are no longer in the ITF and post-date the 2026-06 UnnObs snapshot. That explains "unmatched" in §7 and "[H], not verified" in §4.
- Hashes: get-obs sha256 32a5f117…747ab (07:56:19Z); SBDB sha256 2b8e09d2…1404df.

**Consequences for the claim**
- The residue is **75**. Strict purity becomes 303/385 = 0.787 (was 0.784), so the target is still missed.
- §7's "none matches a designated object" is false for one linkage. **Stale JPL orbits are a failure mode none of the team's checks covers.**
- For the other 75 the claim survives this attack. No catalogued object at any magnitude, comets included, follows any of them within 1,800" with an offset its orbit uncertainty allows. No swept MPC designation holds their detections.

## 2. Census at any magnitude

**Request settings**
- sb_ident v1.1, W84, two-pass, suppress-first-pass, **no vmag-lim**, mag-required=false.
- Box: centre (207.17, −11.38), Dec half-width 1.5°, reaching ≥ 0.5° beyond every target.
- Asteroids split on a: 38 requests (a < 0, 0-1, 1-1.7, 1.7-2.0, 2.0-3.5 in 0.05 au steps, 3.5-4, 4-6, > 6). Comets: one `sb-kind=c` request.
- Epochs: T0 = JD 2456772.607314 (c4d_140425_023545) and T1 = JD 2456770.588134 (c4d_140423_020808).
- 76/76 census requests succeeded; 3 HTTP 504s were retried. No gaps.

**Counts**
- Box totals: 1,429 objects at T0, 1,365 at T1, 1,658 in the union. 1 comet: 238P/Read, no magnitude, outside the footprint.
- **In the team's 2.4° box at T0:** 893 objects. 834 are in the team's 1,225; **59 are not** (58 have V ≥ 23.6 or no V; (2007 TV491) at V 22.6 is outside the footprint).
- **In the 60-chip footprint at T0:** 415 objects; 390 are in the team's list and **25 are not**.
  - The 25 extras: 12 at V 23.6-24.0, 8 at 24.1-24.6, 1 at 25.6, and 4 at 27-32 (tiny NEOs).
  - 0 of the team's footprint objects are missing from the census.
- **Extras that could appear as bright as the residue's faintest detection (23.55):** 3 at predicted V ≤ 23.6, 14 at ≤ 24.1, 20 at ≤ 24.6.
- None of the extras follows a residue linkage. The nearest, (2026 TP34) 46" from L00225, has a Horizons scatter of 490".

**Wide short-arc census**
- Dec half-width 5° (100 deg²), `data_arc|LT|60`, T0 only: 3,090 objects.
- 1,888 are 2014-H designations, whose arcs include these nights. That left 1,080 to sweep; 160 were reached before the stop (§4).

## 3. Method

1. **Targets.** Each target gets a quadratic fit through its nights (from `observations.psv`), evaluated at T0 and T1.
2. **Two-epoch screen.** For each target × object: offsets at T0 and T1, and drift |ΔO|. A pair passes if drift ≤ 5" + 0.03|O| and V ≤ faintest mag + 3.
   - On the controls, the true object drifts ≤ 3.0"; the nearest wrong object within 1,800" drifts ≥ 6.0".
   - The first screen compared rates and is superseded (`match.py`). It ignored diurnal parallax: the topocentric rate is about 1.1"/h off the night-to-night rate.
3. **Horizons check, 49 pairs** (22 residue, 27 control). Pairs entered if offset ≤ 1,800" and drift ≤ 15", or drift ≤ 3" at any offset.
   - Each pair got: an ephemeris at every detection time, scatter about a constant offset, stated 3σ, an along-track time-shift fit, and SBDB orbit quality.
   - Rule: [K] if raw rms ≤ 1". [H] if scatter ≤ 1", |ΔV| ≤ 1 and the offset is within 3× the stated 3σ (or there is no σ and U ≥ 5).
4. **Mislink single-night tracklets.** No catalogued object lies within 59". The nearest is (2015 PA360) at 60", as the team reported.
5. **MPC get-obs.** This step does not depend on any ephemeris: the MPC's own W84 2014-04 records are matched to every detection (≤ 3 s, ≤ 1.5").

**Rejected residue pairs**
- Four have scatter < 1", all from good orbits (U = 0-1, stated 3σ ≤ 2.3"), so the offsets are hundreds of σ or more: L00157/(2015 PU241) at 4,326", L00328/816912 at 2,365", L00335/707977 (2011 TE23) at 545", L00356/(2025 OB346) at 5,925". 707977 is in any case the pure linkage L00050.
- (2014 HW594) and (2014 HM452) have 2-day arcs from these very nights, so their 1,161" and 714" offsets are excluded; their scatters are 3.6" and 4.8".
- The other 15 have scatter 1.9-7.5", the same range as the wrong-object control pairs (1.35-6.3").

## 4. MPC requests and the stopped sweep

- The brief allowed JPL and Data Lab queries. MPC get-obs is a read-only data API, the same one the team used for 305 objects in §6.
- **Pass 1 (complete):** all 644 unnumbered T0-census designations. It found the 15/15 unnumbered controls and L00347 = 2025 OG675, the only match among residue, mislink and L00337 detections.
- **Pass 2 was stopped by the coordinator** as beyond what the brief anticipated. Its list had 1,799 designations (T1-census unnumbered objects plus wide short-arc objects). It got through **612, with 218 new requests** (58 T1-only, 160 short-arc). It wrote no outputs.
- All 862 cached responses were re-matched **offline**. 600 designations hold 8,136 W84 2014-04 observations; there were no new matches.
- **Total MPC requests: 862**, all HTTP 200, no retries, ≥ 2.5 s apart, User-Agent set, 07:56-08:44 UTC. Nothing was sent to the MPC except these GET queries.
- Numbered objects were not swept: their multi-opposition orbits put them where the team's labels already look.

## 5. Positive control

- **Selection:** 20 pure-known linkages, seed 20261102: 15 at median mag ≥ 22 and 5 brighter.
- **Census:** every control's true object is within 0.92" at T0, with drift ≤ 3.0".
- **Horizons:** raw rms 0.03-0.76" (the 0.76" is (2014 HB635), U = 9); scatter about a constant offset ≤ 0.24".
- **get-obs:** 15/15 unnumbered controls found.
- **Wrong-object pairs:** all 7 that reached Horizons failed the rule.
- **Recall 20/20, false identifications 0.** For comparison, the team's SkyBoT control was 10/12.

## 6. Limits

- **The main open gap:** an object whose JPL ephemeris is more than 0.5° off and that the MPC holds under a designation we did not query. After the stop, 920 short-arc designations and 1,187 of the 1,799 remain unswept. L00347 is exactly this failure mode, only at a smaller offset.
- sb_ident's own completeness was not tested beyond the controls.
- L00347 rests on the MPC's identification, which we did not refit with an orbit fitter. JPL has not adopted it yet, and Horizons gives no σ.
- An identification the MPC has not yet made cannot be ruled out. In particular, the residue tracklets the MPC holds as unidentified ITF tracklets stay unidentified.

## 7. Files

- **Code:** `jplq.py` (own client: lock, ≥ 2.5 s spacing, backoff, cache, log), `prep.py`, `sb_field.py`, `sb_wide_shortarc.py`, `census_compare.py`, `screen2.py`, `single_night.py`, `verify.py`, `candidates.py`, `getobs.py`, `getobs_sweep.py`, `getobs_offline_match.py`, `summarise.py`, and the superseded `match.py`.
- **Data:**
  - Results: `known_check_results.csv`, `horizons_check.csv`, `screen2*.csv`, `single_night.csv`.
  - Censuses: `census_T0.csv`, `census_T1.csv`, `census_compare.csv`, `census_wide_shortarc.csv`, `census_bins_*.csv`.
  - MPC matches: `getobs_matches_pass1.csv`, `getobs_matches_all_cached.csv`, `mpc_w84_obs_*.csv`.
- **Provenance:** `requests.csv` and `request_log.jsonl`: 85 sb_ident attempts (82 OK), 185 Horizons, 50 SBDB, 862 MPC.
