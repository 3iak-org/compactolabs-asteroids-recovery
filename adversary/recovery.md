# Adversary report on PR #7: "Does our pipeline recover the known asteroids in DECam field F1?"

**`adv-recovery`, 2026-11-02.** Target: branch `lead-recovery` at **e6aa0e9**, `findings/does-our-pipeline-recover-the-known-asteroids.md`. Read only, from a detached worktree. I wrote nothing outside `adversary/`, and made no submissions or contact with the MPC, SARC or any author. The only MPC traffic was 862 read-only get-obs requests (see `known/`).

**Method.** Every check here is my own code. Nothing is imported from `search/`, `verify/` or `results/`; the team's files are read as data only, with sha256 recorded in each strand report. There are four strands:
- `labels/REPORT.md`: scores, labels, truth leakage.
- `orbits/REPORT.md`: orbit [C].
- `residue/REPORT.md`: chimeras, ITF, out-of-sample test.
- `known/REPORT.md`: known-object check of the residue.

**Ladder.** My counts are one implementation, so they are [H]. Significance statements are [S] and carry their trials factor. Catalogue identifiers are [K].

## Verdict

| # | claim | verdict | in one line |
|---|---|---|---|
| 1 | completeness 270/301 = 0.897 (≥0.80) | **survives** | reproduced exactly; 270 for every label radius 1-10″; 0 recoveries survive a 5-60″ shift of the predictions (20 runs) [S] |
| 2 | efficiency 270/271 = 0.996 (≥0.90) | **survives** | reproduced; ≥0.94 under every label variant |
| 3 | strict purity 302/385 = 0.784 misses ≥0.95 | **survives** | never above 305/385 = 0.792 under any radius; no residue linkage gains a label even at 10″ |
| 4 | 76 residue [H]; 71 match ITF, "so real moving objects"; none is a designated object | **broken (once) and weakened** | **L00347 is (2025 OG675) [K]**: 8 of its 10 detections are the MPC's own W84 observations of it (stale JPL orbit, 282″ off). So the second purity score is 303/385 = 0.787, not 0.784. The matched detections are real (0.03 chance matches expected [S]), but only 41 of 76 have ≥90% of their detections in the ITF; ~30 rest on one NSC-only tracklet (mostly night 4-5). L00337 is not an artifact. Net residue: 76 − 1 + 1 = 76, of which 75 are unknown |
| 5 | ≤ ~2 of the 76 by chance | **survives, with a broken argument** | the shuffled null cannot see chimeras (as admitted), and §8.4's "a wrong tracklet would not fit like this" is **false**: 506 of 506 orbit-compatible synthetic chimeras fit at 0.03-0.06″. Measured directly instead: 0 alternative tracklets fit any residue arc (0/462 tests), so ≈ 0.05 chimeras are expected among the residue [H]; 15 of 66 testable residue orbits are confirmed out of sample (0.25 false confirmations expected) |
| 6 | orbit [C] for only 5 + 2 | **weakened** | nothing more than the 7 deserves [C], but the 7 rest on a second implementation whose intervals contain the JPL orbit for only 19% of objects with good orbits (45/232, P ≤ 10⁻²⁸⁷ [S]). Only 3 of the 7 can be checked against a good JPL orbit and pass. L00138 and L00242 lie outside both fitters' 6-D 3σ against JPL (cc-9 orbits). L00282 is an unreported `convention-suspect` |
| 7 | §8.1 reclassification of 41 rows is "narrowing only" | **survives as a ruling; its fallback is false** | the ruling is right and truth confirms it: for the 28 of those 41 with a good JPL orbit, OpenOrb's intervals contain the truth in 0/28. But "a reader who rejects it falls back to the letter of the criterion (48)" is a fall-back to statements the truth shows are false. The verdict counts are also not determinate: 12th-digit re-rounding of the covariances gives 66 expected T2 passes, not 48 |

**No headline conclusion is overturned.** The scores stand and the purity miss stands. The residue is, on the evidence here, mostly real single objects. What broke:
- one factual claim: "no residue linkage is a designated object" (L00347 is (2025 OG675));
- two arguments: fit quality against chimeras, and the orbit-criterion fallback;
- one classification: L00337 is not an artifact. Two strengths are overstated: how much the ITF shows, and how much [C] the 7 orbits carry.

## What would make this report wrong

- **The out-of-sample hits are single NSC detections.** I inspected no images. A chance hit is priced by displaced centres, but an artifact correlated with the prediction would not be.
- **The chimera estimate assumes chance tracklets come from make_tracklets' own pool.** It also extrapolates a power law from 5-60″ down to 1″. The direct count is 0/462, with a 95% upper limit of ≤ 1.1 chimera partners over the residue's 168 tests.
- **Neighbouring pointings tested little.** Most residue objects never leave F1, so these pointings add only 11 residue nights to the out-of-sample test.
- **The orbit coverage numbers use JPL orbits as truth.** That is safe for condition code ≤ 5, and is why only 232 objects are used.

## Attacks, by claim

### Truth leakage and post-hoc choices (claims 1-3) — `labels/` §4

- **Linker.** No truth access in the pipeline code. Its parameters are package defaults except imrad, mintime and minarc, and are unchanged from bb43bfe to the freeze at 07ebb0e. No scoring script, label file or denominator changed after the first scores (e807f71, 2026-11-01 01:40 UTC).
- **Wording: "the numbers there were set before any linkage existed" is not literally true.** comp's truth-free prep run made 274 linkages on 10 of the 23 F1 exposures (bb43bfe), merged into lead-recovery before the targets (406afe4). Nothing shows they were scored. "Before the full-field run" is accurate.
- **The label-radius formula** was first committed 48 min after the freeze (c60c9c1). It is immaterial: completeness is 270 for any cap from 1″ to 10″ and with no cap.

### Chance alignment of labels (claims 1-3) — `labels/` §2

- **Shifts.** Predictions shifted 5, 10, 30 or 60″ in random directions (5 seeds each) give 0 recoveries in all 20 runs. Neighbouring-exposure and next-night predictions also give 0. So the expected number of chance recoveries is < 0.15 over 301 objects [S]. That covers random alignment, not a mispredicted object sitting on another mover.
- **Membership rule.** 3 of the 270 need the ≥90% allowance (L00228, L00369, L00381). At 100%, completeness is 267/301 = 0.887, still passing.
- **Radius.** At a fixed 0.3″ radius it is 243/301 = 0.807, still passing.
- **Horizons.** 28 of my own Horizons requests (2026-11-02 06:38-06:39 UTC) reproduce `ephemerides.csv` to 0.00005″. This is the same JPL orbit database, so it is not independent of the truth set.
- **Time convention.** `mjd` = exposure start is confirmed: 20.08 ± 0.92 s, 336 detections of 25 objects.

### Numbers that do not reproduce or are stale — `labels/` §1, `orbits/` S2

- §6 "204 objects fully covered; 101 … 1-9 detections not in the MPC; one … none" adds to 306, not 305. The 101 includes 637835; it should read 204 / 100 / 1 [K].
- "Mislinks 3/385" uses the finding's own class. The plan's definition (≥2 known objects in one linkage) gives 0/385, and `phase2_scores.json` still says 6/385. All of these are within the ≤0.02 limit.
- §2: "the data ceiling is, if anything, slightly pessimistic" is supported for none of the 30 objects lost at detection. 0 of the 21 well-predicted ones has a consistent track within 60″. The 9 poorly predicted ones match only other known objects' linkages, and a shifted control matches 5 of 9.
- §8.4 counts L00314 among "75 of 76 converge", although its covariance is the 42nd non-positive-definite one and it is hyperbolic.
- §4 says L00337 "find_orb did not converge". find_orb fitted it at rms 0.073″ on 7 of 7 observations, without a covariance (`Sigmas avail=0`).
- Everything else in §1-§4 and §6 that can be recomputed from committed files reproduces exactly. That includes 7,206 labels of 680 objects row for row, the stage table, δ = 0 and δ = 1.0, and the 30″ shift giving 98 labels. Not recomputed: difi itself, SkyBoT, `in_footprint`, the §4a null runs.

### The residue (claims 4-5) — `residue/`

**A third fitter.** My own two-body attributable-ranging fitter is a third method, and validated against Horizons to ≤0.08″ in-arc. It fits all 385 linkages.
- Residue: median rms 0.058″, max 0.130″, on bound main-belt orbits (median a 2.91 au).
- Known mislinks: 0.36-0.59″.

**ITF.**
- My own obs80 parser, on my own re-filter of `itf.gz` (byte-identical to the team's extract), reproduces 73 of 76 with ITF detections and 3 with none.
- **Only 41 have ≥90% ITF.** The night missing from the ITF is mostly night 4 (19) or night 5 (8). On those nights the MPC holds only 1-10 W84 ITF lines per F1 exposure, against 119-219 on nights 1-3.
- So the gap is W84's reporting, not evidence of a chimera, and §7(c)'s "identified after the snapshot" is not needed. But for ~30 linkages the third night is confirmed by no catalogue.
- Chance ITF match: ≤ 3.1×10⁻⁵ per detection, so 0.03 expected over 989 detections [S].

**Chimeras, the failure mode the null cannot see.**
- (i) **Injection.** Replacing one night of 96 known 3-night linkages by an orbit-compatible wrong tracklet gives 506 chimeras. **All 506 fit cleanly**, so fit quality has no power here, and §8.4's sentence is wrong.
- (ii) **Uniqueness.** Fit every arc with one night left out, and ask whether any *other* real tracklet in comp's 27,070 fits the orbit family within 1″.
  - Own tracklet recovered: 458 of 462.
  - Alternatives: **0 of 462**. Extrapolated from 5-60″, that is 3×10⁻⁴ per arc-night, ≈ 0.05 for the residue and ≈ 0.3 for the whole run.
  - The three known mislinks fail this test as chimeras should: their third night is 3-209″ outside the two-night family. None of the 76 does.
- (iii) **Out of sample.** Predict every linkage into the F1 exposures and nights it was not built from (full NSC pull on disk), and into 97 neighbouring DECam exposures (my own Data Lab TAP queries, 2026-11-02 07:42-08:13 UTC, `residue/tap_log.csv`).
  - Positive control: 445 of 462 known-object hits carry the right JPL label, and 0 the wrong one.
  - In F1 alone, 13 of the 61 testable residue linkages have a ≥2-exposure hit on an unlinked night, against 2.4 expected by chance.
  - Combined with the neighbours, **15 of 66 testable residue linkages are confirmed by data the linker never used**, with 0.25 false confirmations expected. 7 of the 15 are among the linkages with a non-ITF night.
  - Known-object control: 140 of 259.
  - Synthetic chimeras offset >5″ pass this test only 4% of the time.
  - Magnitude-matched, the residue's chance-corrected hit rate is 0.7-0.9 of the known-object rate.

**Duplicates.** No out-of-sample hit and no alternative tracklet belongs to another residue linkage, so no object is counted twice [H].

**Known objects.** See the next section.

### Known objects in the residue (claim 4) — `known/`

**Residue known objects: 1 of 76 is known [K], 75 have no candidate, 0 are [H].**

**L00347 = (2025 OG675) [K].**
- 8 of its 10 detections are the MPC's own W84 observations of that object: get-obs, 2026-11-02 07:56 UTC, trkSubs N051497 (04-23) and N024564 (04-25), rms 0.14″, all within 0.4 s.
- The remaining night (04-24, 2 NSC detections) is predicted at 0.08″ by the orbit family of the other two nights (`residue/alt_tracklets.csv`).
- Against JPL's ephemeris the linkage sits at a constant 281.8″ (scatter 0.38″), and V agrees to 0.05 mag. JPL's orbit is a 10-day 2025 arc (condition code 8). The MPC linked the 2004 and 2014 tracklets after the 2026-06 flat-file snapshot, so §7 saw nothing.
- The team itself flagged L00347 in §4 as "a possible known object, [H], not verified". It is verified here.
- **This breaks "none of the 76 residue linkages matches a designated object" (§7) and the second purity score (0.784).** Under the plan's rule it is 303/385 = 0.787. Still a miss.

**Method.**
- sb_ident census over a 3°×3° box at any magnitude, comets included, at two epochs: 1,429 / 1,365 objects. In the chip footprint the team's 1,225-object list is complete except for 25 objects, all predicted V ≥ 23.6; none follows a residue linkage.
- Two-epoch offset screen and Horizons residuals for 49 pairs.
- Read-only MPC get-obs for every unnumbered census object (644 designations), matched to every detection.
- **Positive control:** 20 of 20 pure-known linkages are identified correctly, with 0 false identifications. The team's SkyBoT control was 10/12.

**MPC requests.** The brief listed JPL and Data Lab. MPC get-obs (a read-only GET, as the team used in §6) was used 862 times in total. A wider second sweep was stopped by me after 612 of its 1,799 designations, as beyond what the brief anticipated. Nothing was sent to the MPC.

**Still open.** An object whose JPL ephemeris is more than 0.5° off, held by the MPC under a designation we did not query. L00347 is exactly this mode at a smaller offset, and 1,187 short-arc designations were never swept.

### Orbits (claims 6-7) — `orbits/`

**Coverage against JPL truth.** 232 linkages have a good JPL orbit (condition code ≤ 5).
- OpenOrb's 99.73% intervals contain the JPL orbit in all six elements for 45 (19%), against ≥98.4% nominal: P ≤ 10⁻²⁸⁷ with 6 trials [S].
- I re-checked this with a few lines of my own on `oorb.csv` and `reference_orbits.csv`. For the 28 `agree-weak` rows with good truth, the inclination interval contains the true i in **0/28**. For example, L00003: interval 27.9-97.1°, truth 12.3°.
- find_orb's per-element 3σ covers 222/232.
- So OpenOrb, as configured, is not a valid second implementation on these arcs. It is biased, not only wide.

**The 7 [C] orbits.**
- All 7 contain JPL in both fitters' per-element intervals.
- 4 of them have cc-9 JPL orbits that are probably built from the same W84 data: L00138, L00233, L00242, L00246.
- L00138 and L00242 lie outside both fitters' 6-D 3σ against JPL (χ² differences 90 and 194), so they are SBDB `disagree-centre`. The finding does not say so.
- L00282 is `convention-suspect`, which CRITERION.md requires to be reported: find_orb dropped 2 of 23 observations that OpenOrb kept. The two are 0.5″ off JPL too, so they are bad detections.
- L00242 and L00246 carry 0.6-0.7 bits about a.
- The T2 pass of the 7 is robust: every eigenvalue floor from 1e-14 to 1e-8, 300 re-roundings, and a covariance-free information-matrix version.

**§8.1.**
- The trigger is confirmed: 42 non-PD covariances, 41 of them the flagged rows. The 42nd is L00314, which is `one-failed` and unaffected.
- "The 41 fail T2" is robust under the information-matrix test (0/41 pass). The quoted "f_in 0.00-0.025" holds only at the 1e-14 floor: 0.28 at 1e-12, and 10 of 41 pass at 1e-8.
- **Recommended labelling.** [C] = none on the OpenOrb comparison; L00075, L00129 and L00282 "agree with JPL (cc 0/2/0) and both fitters". Or keep [C] for the 7 with the caveats above stated beside them.

## What I could not establish

- Image-level inspection of any residue detection or out-of-sample hit.
- Whether the 2 remaining ITF-unmatched residue linkages (L00157, L00280) are real. L00347 turned out to be (2025 OG675) (`known/`).
- Whether a re-tuned OpenOrb would be calibrated. That is follow-up for the team, not something an adversary should decide.

## Where the owners should look (no file outside `adversary/` was touched)

1. §8.4: drop "a linkage with a wrong tracklet would not fit like this". Use a uniqueness or out-of-sample argument instead (`residue/` attacks 3-4).
2. §4/§7: "71 of 76 match ITF tracklets" should say 41 of 76 are ≥90% ITF. Give the night-4/5 reporting gap (`residue/mpc_w84_per_f1_exposure.csv`) in place of "identified after the snapshot".
3. L00347 → known (2025 OG675) [K]: second purity score 303/385. L00337 → residue (artifact 0), and correct its "find_orb did not converge". Add a stale-ephemeris check: MPC get-obs for every census object, not only labelled ones (`known/`).
4. §8.1: delete the "falls back to … 48" sentence. Report OpenOrb's truth coverage (19%). Report the SBDB `disagree-centre` of L00138/L00242 and the `convention-suspect` of L00282 beside the [C].
5. §1 "before any linkage existed" → "before the full-field run"; §6 204/100/1; the mislink definition; §2 "slightly pessimistic".
