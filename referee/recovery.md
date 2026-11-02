# Referee report: milestone 1, "Does our pipeline recover the known asteroids in field F1?"

Referee `ref-recovery`, opened by `dev` (PI) on 2026-11-02. Reviewed: PR #7, `lead-recovery` at **e6aa0e9**,
read in a detached worktree. Deliverable reviewed: `findings/does-our-pipeline-recover-the-known-asteroids.md`.
Re-derivation code is in `referee/recovery/` and shares no code with `search/` or `verify/`. The small
outputs are in `referee/recovery/out/` (`rescore.json`, `itf_rematch.csv`, `residue_itf_nights.csv`,
`sweep_0423.csv`, `sbident_request_log.jsonl`).

## Verdict: **REVISE** (accept with corrections)

The headline numbers are right. I re-derived the 301 / 271 / 270 / 302 / 385 / 76 with my own scorer, from the
committed inputs and the raw TAP pulls, and every one matches exactly. The completeness and efficiency targets
pass at every denominator margin. Strict purity misses, as the finding says.

What does not hold is part of the story around those numbers:

- **The pre-registration statement is false as written.** A truth-free linkage run on F1 itself (274 linkages)
  was merged into the lead's branch 4 h 44 min before the targets commit. That commit says nobody had seen any
  linkage on the field.
- **The residue argument claims more than the evidence gives.**
  - ITF matches confirm detections, not linkages.
  - Only 46 of the 76 residue linkages have ITF tracklets on 3 nights.
  - One "not a catalogue gap" argument in §7 is circular.
  - The null is blind to exactly the failure mode the data show happening: two real tracklets plus one foreign
    tracklet.
- **The [C] label is earned under the letter of the criterion, with undisclosed caveats.**
  - Two of the seven [C] orbits disagree with the JPL reference orbit.
  - One [C] orbit compares fits to different observation sets.
  - All seven ran on a patched OpenOrb code path that no successful validation run exercised.

On the other side, my own catalogue sweep finds no catalogued object following any residue linkage, with no
V cut, no magnitude requirement and comets included (D5). So "not a known object" is better supported than
the finding argued it.

None of this reverses a pass or fail. All of it must be corrected in the finding before it is merged as
evidence.

### Claims (1)–(7)

| # | Claim | Ruling | Reason |
|---|---|---|---|
| 1 | Completeness 270/301 = 0.897 (≥ 0.80) | **holds, with correction** | Re-derived exactly. It passes at every margin: δ = 0 gives 302/354 = 0.853, δ = 1.0 gives 221/245 = 0.902. Correction: the finding must withdraw "set before any linkage existed" (D1) and say that δ = 0.5 was chosen after the data ceilings for all three δ had been seen (D1). |
| 2 | Efficiency 270/271 = 0.996 (≥ 0.90) | **holds** | Re-derived exactly: 271 detectable, 270 recovered, the one loss is (2014 HB455). It is 0.99 at every δ. |
| 3 | Strict purity 302/385 = 0.784, misses ≥ 0.95 | **holds** | Re-derived exactly. The rule never changed after 406afe4. The miss is real and robust: attaching the three one-outlier linkages gives only 0.792. |
| 4 | 76 residue linkages are [H]; 71 match ITF, so they are real moving objects | **holds as [H], with correction** | The ITF match is reproduced with my own parser and matcher (D3). But only 46 of 76 have ITF tracklets on 3 nights, 24 on 2, 3 on 1, and 3 on none. Only 41 have ≥ 90 % of their detections in the ITF. "Real moving objects" holds for the matched detections, not for the linkages. The "not ephemeris gaps / not the V cut" paragraph in §7 does not follow (D4). My own catalogue sweep (no V cut, no magnitude requirement, comets included, 890 objects) finds no catalogued object following any residue linkage (D5), so the [H] "not a known object" stands on better grounds than the finding gave it. |
| 5 | At most about 2 of the 76 expected by chance (null) | **holds only for wholly chance linkages; correction needed** | The null numbers are reproduced from `null_counts.csv`. The null cannot produce a "two real tracklets plus one foreign tracklet" linkage, and the real run demonstrably makes them: all 3 real-run mislinks are of that type, all faint. Scaling from them gives about 1–5 more contaminated residue linkages (D6). The finding states the blind spot but still prints the ≤ 2 bound as the headline. The plan log says "the residue is not chance linkage". |
| 6 | Orbit [C] for 5 + 2 (interval) only; the rest [H] | **holds by the letter of the criterion, with correction** | The fitters share no code and no method, find_orb was least squares only, and all 385 verdicts re-derive. But the finding omits four things: L00138 and L00242 are `disagree-centre` against SBDB; L00282 is `convention-suspect` (the fitters used 21 and 23 observations); the `trial-capped` flag the criterion requires is never emitted (4 of the 7); and every [C] run used the patched burn-in path beyond the stock limit, which no successful validation arc used (D7, D8). |
| 7 | §8.1 moves 41 non-PD rows to [H]; "narrowing only" | **holds, with correction** | The trigger is reproduced: 42 of 379 covariances have a negative eigenvalue, and 41 are exactly the flagged rows (the 42nd is L00314, `one-failed`). The ruling does only narrow the claim. But §8.1 says "under the criterion as committed", and T2 was actually computed by `t2_cart`, a Cartesian implementation written after find_orb's files were opened. That is the step that produced the non-PD artefact, and it is a second post-hoc element §8.1 should name (D9). |

## Defects, most severe first

**D1. The pre-registration claim is false (undisclosed). Severity: high for the record; no effect on the numbers.**

- The claim:
  - `master-plan/asteroids.md:150-151` (406afe4) says: "Nobody, including the lead, has seen any pipeline linkage
    on the field yet."
  - The finding (line 14) says the targets "were set before any linkage existed".
- The record:
  - bb43bfe (2026-10-31 15:12:54 −0400) added `results/pipeline/prep/README.md`: a truth-free run on the F1 gate
    exposures (2 per night, all 5 nights) giving "link_purify linkages | 274" and 252 find_orb fits.
  - The lead merged it into `lead-recovery` at 50e9d77 (17:33:31), 4 h 44 min before 406afe4 (20:17:36). I
    confirmed that bb43bfe is an ancestor of 406afe4.
  - The heliolinx parameters in `results/pipeline/config/pipeline.json` were fixed in that same commit. 79693f3
    changed only the field, release, time and epoch.
- Mitigation, which I accept:
  - The prep run was truth-free. I found no cross-match of its output against truth.
  - Only three parameters differ from the heliolinx v0.0.3 defaults (imrad, mintime, minarc), each justified by
    DECam geometry and cadence.
  - The targets for completeness and efficiency are about the truth, which the prep run never touched.
- Also before the targets, and admitted only implicitly: astro-truth's `detected_denominator.json` (184bebf)
  gave data ceilings of 0.862, 0.900 and 0.886 for δ = 0, 0.5 and 1.0. The lead chose δ = 0.5, the highest
  ceiling, and set completeness ≥ 0.80 knowing the ceiling was 0.90.
- Fix:
  - The finding must replace "set before any linkage existed" with an accurate statement: before the full run and
    before any truth comparison; after a truth-free prep run on 10 F1 exposures (bb43bfe) and after the data
    ceilings per δ were known.
  - The plan log should record the prep run.
  - `asteroids.md` must not be edited (targets are not revised). A dated erratum note below it is the right form.

**D2. The mislink count is against a rule that is not the pre-registered one (undisclosed). Severity: medium.**

- `asteroids.md` (406afe4) defines Mislinks as "linkages mixing detections of ≥2 known objects". Under that
  rule the count is **0/385**: no linkage contains two different labelled objects (my scorer and
  `linkage_classification.csv` agree).
- The finding's table (line 21) reports "3 / 385 = 0.008 ≤ 0.02". Those 3 are "a known object plus other
  (unlabelled) detections", a class created in b038112 after the first scores (e807f71 had 6 under an earlier
  rule).
- Fix: report 0/385 under the registered rule, and the 3 (or 6) as a separately labelled diagnostic. Also
  correct §4a line 87, "the six real-run mislinks", which uses the superseded count.

**D3. "71 of the 76 match ITF, i.e. they are real moving objects" overstates (§1 line 25, §4a, §7). Severity: medium.**

- I re-matched every linkage detection against `itf_W84_2014-04-21_28.obs80` with my own obs80 parser and
  matcher (`referee/recovery/itf_rematch.py`), using the same 1.5″ / 3 s window.
  - Reproduced: the same three residue linkages match nothing (L00157, L00280, L00347).
  - The per-linkage ITF tracklet counts are identical to astro-truth's: 3 tracklets in 46 linkages, 2 in 24,
    1 in 3, 0 in 3.
  - The 30″-displaced control gives 2 chance detection matches over all 5,482 linked detections.
  - 0 of the 302 pure-known linkages match the ITF, as expected, since identified tracklets leave the ITF.
- But **only 41 of 76 have ≥ 90 % of their detections in the ITF**. In 35 residue linkages at least one night is
  not ITF-confirmed (`residue_itf_nights.csv`, reproducible from the committed `mpc_match_detections.csv`).
- The missing nights are mostly the last two: ITF match fractions for residue detections by night are 0.87,
  0.94, 0.90, **0.17, 0.00**.
  - I traced this to W84's reporting. In the field box, the ITF holds 1,155 / 1,734 / 1,645 W84 lines for UTC
    04-23/24/25 but only **55 and 19** for UTC 04-26/27 (local nights 04-25/26).
  - Yet `get-obs` holds 751 and 621 W84 observations of our 305 known objects on those UTC dates.
  - So unidentified W84 tracklets from the last two nights are almost absent from the ITF. Either they were
    never reported, or they were identified since. Absence there is uninformative.
- The consequence is that the ITF confirms the matched **detections** as real movers reported by an independent
  pipeline on the same pixels. It confirms neither the **link** between them nor the unmatched night.
- Fix:
  - State "46 linkages have ITF tracklets on 3 nights, 24 on 2, 1 on 1, 2 partial and 3 on none".
  - Say that a 2-tracklet match leaves the third night unconfirmed.
  - Drop "i.e. they are real moving objects" for the linkages.

**D4. A circular "not a catalogue gap" argument (§7, "Where the missing labels did not come from"). Severity: medium.**

- The paragraph argues the residue labels are missing for none of three reasons: not the V ≤ 23.5 cut, not
  objects without H, and not ephemeris gaps. The reason given is that none of the 76 matches a designated
  object in UnnObs/CmtObs.
- But the residue detections *are* ITF tracklets, which are by definition the W84 tracklets the MPC has not
  identified. So the UnnObs non-match follows from the ITF match. It is not independent evidence about whether
  a catalogued object with a poor 2014 ephemeris, or with a predicted V > 23.5, is there.
- Specific gaps the paragraph does not address:
  - **The V cut is on predicted V.** The cut is `vmag-lim 23.5` on sb_ident's prediction, and an object observed
    at V ≈ 23 can be predicted fainter than 23.5 because of H errors.
  - **`mag-required=true`** in `search/truth/jplclient.py:77` drops every object without a magnitude.
  - **Comets were excluded** (`sb-kind=a`).
  - **The offset-coherence test only saw the candidate list.** It covered only the 1,225 candidates, within
    1,800″.
  - **SkyBoT is weak.** Its cones were 60″, one per night.
- The only non-circular known-object checks are therefore the sb_ident candidate list, the coherence test, and
  SkyBoT. All are limited as just listed.
- Fix: delete the circular inference, and state the known-object check's actual reach. D5 is my independent
  extension of it.

**D5. Independent catalogue sweep of the residue: no defect found; it extends the known-object check.**

- **The query.** My own client (`referee/recovery/sbq.py`, `sweep.py`) ran JPL `sb_ident` for the first
  exposure of local night 2014-04-23. Exposure `c4d_140424_022735_ooi_VR_v1`, JD(UTC) 2456771.6016589,
  W84, the full 2.4° box, two-pass. Unlike the team's list it set `vmag-lim 30`, `mag-required=false` and no
  `sb-kind` filter, so comets were included.
- **Execution.** It was split on a in 17 bins as G3 requires, with four failing bins halved. There were no
  gaps. The requests were sent one at a time, 2026-11-02 06:38–07:40 UTC.
  - The request log is `referee/recovery/out/sbident_request_log.jsonl`; it records successful requests only.
  - The output is `out/sweep_0423.csv`, sha256 `abdc415c…`.
- **What it returned.**
  - 890 objects, a strict superset of the team's 836 for that night.
  - 52 objects are not among the team's 1,225 candidates: 51 with predicted V 23.5–28.6, and one with no
    magnitude, (2010 OB40).
  - There is no comet in the box.
- **The screen** (`coherence.py`): every object within 3,600″ of each of the 77 unlabelled linkages, moved
  linearly from the sweep epoch, tested for a constant offset.
  - **None of the 52 extra objects follows any residue linkage.** The best constant-offset scatter is 8.0″
    ((2014 HW293) against L00375, at 2,790″). Within 600″ every pair scatters by ≥ 41″.
  - Among objects on the team's list, the coherent ones at < 1,800″ are parallel neighbours that have their own
    pure-known linkage: L00225–(2014 HP347)=L00187 at 386″, L00264–(2014 HW265)=L00094, L00150–157977=L00032.
    The one exception is (2022 UK161), at 1,293″ from L00226 with a 36″ linear drift over 2 days. Horizons gives
    it a 3σ of 1.5″, so it is not an identification.
- **Conclusion.** This test is my own, with no V cut, no magnitude requirement, comets included, and a radius of
  3,600″. On it, the residue's "no catalogued object" status survives the gaps listed in D4, for this night.
  The finding may cite this as the referee's check. It does not repair the circular sentence in D4, which
  should still go.
- **Limits.**
  - It covers one night's catalogue (the other nights' detections were screened by linear extrapolation
    over ≤ 3 days).
  - It cannot see an object whose 2014 ephemeris is more than 1° wrong.
  - Constant-offset coherence cannot discriminate between parallel neighbours, only exclude objects.

**D6. The false-alarm bound omits the failure mode the data show (§1, §4a; claim 5). Severity: medium.**

- The null (time permutation, sky offset) breaks every real cross-night pair, so it can only produce linkages
  made entirely of chance. Of those it gives 0.9 ± 0.9 and 0.5 ± 0.7 per field. I reproduce the means from
  `null_counts.csv`, and the ≈ 2 upper bound is fair for this mode.
- The real run, though, contains three linkages where a foreign tracklet joined a real object, and all three
  are faint:
  - L00384 (mag 22.1): 2 nights of 693986, 1 foreign.
  - L00383 (23.0) and L00385 (22.8): 1 night of a known object, 2 foreign.
- In L00383 and L00385 the two foreign nights are ITF tracklets (§7). From the unknown object's side, those two
  are exactly a real pair plus one chance tracklet that happened to be a *known* object, so it was caught.
- When the chance tracklet is itself unknown, the result is invisible and sits in the residue.
- Estimate:
  - Let f_K be the fraction of faint linked tracklets that are known. From the faint linkages it is about
    92 / (92 + 76) ≈ 0.55.
  - The expected number of invisible cases is about 2 × (1 − f_K) / f_K ≈ 1.6 (Poisson 95 % upper ≈ 5).
- That is the same size as the headline "≤ 2", and it adds to it.
- Fix:
  - Restate the bound as "≈ 1–2 wholly chance linkages, plus an estimated ≈ 2 (≤ 5 at 95 %) real-pair-plus-chance
    linkages, which the null cannot see".
  - Remove "the residue is not chance linkage" from the plan log's summary.
  - Since these are [H] counts, keep them [H]. The estimate rests on 2 events and on f_K.

**D7. Undisclosed caveats on the seven [C] orbits (§8.1). Severity: medium.**

All of the following are re-derived from `verify/comparison_floor.csv` and the OpenOrb run directories.

- **L00138 (2014 HN594, full [C])** has `SBDB_verdict = disagree-centre`, with Δχ² = 91.2. **L00242 (2014 HF613,
  interval [C])** has Δχ² = 192.4.
  - Both are short-arc 2014 H* objects with no Horizons 3σ, so the JPL orbit may be the poor one.
  - But the finding presents the 7 as [C] without saying that 2 of them conflict with the catalogue orbit.
  - L00246 passes SBDB at 19.98 against the 20.06 limit.
- **L00282** carries `convention-suspect`: find_orb rejected 2 of 23 observations (`fo-used-21-of-23`), while
  OpenOrb used all 23 (χ²_min 38).
  - `verify/CRITERION.md:63-66` requires such rows to be reported before any verdict is read.
  - §8.1 lists L00282 as `agree` with no note.
- **`trial-capped` is never emitted.** `CRITERION.md:150-152` (amendment 1.2) requires the flag. `grep` finds it
  only in CRITERION.md.
  - 4 of the 7 [C] runs hit the trial cap at ESS 72–91: L00129, L00282, L00242, L00246.
  - At that ESS the 99.73 % interval ends rest on single extreme samples. The finding's "to the precision of
    OpenOrb's 99.73 % intervals" claims more than they support.
  - L00129 passes T2 at f_in 0.906, about 0.2 binomial SE above 0.90.
- **The patched path is unvalidated.**
  - In all 7 [C] runs OpenOrb's burn-in counter reached 110–195. I checked L00075 myself: 165.
  - The stock 1.3.0 limit is 50, which is why the `burnin_max.patch` exists.
  - No successful Phase-A validation run exceeded 49. The Phase-A real-arc fits ran on the unpatched conda binary,
    before 112460e.
  - So `verify/TOOLS.md`'s "runs that succeeded take an identical code path" is not true of the [C] runs.
- **OpenOrb cannot sort good runs from bad on its own.**
  - Of the 8 posteriors OpenOrb marks `constraining`, 5 agree and 3 (L00158, L00191, L00214) have f_in = 0 with the
    chain not at the minimum.
  - T2 also passes for the known mislink L00384 (f_in 0.905; it fails only T1).
- These do not make the 7 wrong. The centre agreement is ≤ 0.35σ in a, e and i, which is unlikely to be chance.
  They do make the [C] weaker than the finding's wording.
- Fix: one paragraph in §8.1 listing these, and the `trial-capped` flag added to the 4 rows' reading.

**D8. The [C] verdicts cannot be audited per fit on the find_orb side. Severity: low–medium.**

- `search/pipeline/fit_orbits.py:108` deletes the work directory, and the floored run (the one §8 uses) was not
  run with `--keep-raw`.
- So "least squares only" for the 379 floored fits rests on the script's own `sigmas_avail` column.
- For the unfloored run the raw outputs exist (`data/m1/pipeline/fo_raw/`). They confirm 377 fits with
  Sigmas avail 1, and no ranging, Väisälä or Monte Carlo strings.
- Fix: re-run the 7 [C] linkages' floored fits with raw output kept, and commit their `elements.txt`.

**D9. T2 was implemented after find_orb's output was opened (§8.1 "as committed"). Severity: low.**

- `verify/compare_orbits.py:160-170` (`t2_cart`, Cartesian, 0820f94) replaced the pre-committed `lib/compare.py`
  `t2`, which works on "F's element set" (`CRITERION.md:18-19, 70-73`). No threshold changed.
- It is this Cartesian Mahalanobis on a 12-digit near-singular matrix that produced the 41 non-PD passes.
- Separately, `compare_orbits.py` already named `findorb_covar.jsonl` at 938751e (2026-10-31 23:12), a day before
  the final OpenOrb fits (3ad4cae). That file name was not in the interface spec. It is weak evidence that check
  knew find_orb's output format early. It is not evidence that check read find_orb's numbers: the OpenOrb seeds
  come from OpenOrb's own ranging.
- Fix: §8.1 should say T2 was computed by a post-hoc Cartesian implementation, and the method-firewall note
  should mention 938751e.

**D10. Provenance gaps. Severity: low–medium.**

- **The MPC provenance record is not committed.** `mpc_sources.txt`, which the finding cites in §7, exists only in
  the gitignored `data/m1/truth/mpc/` (`git ls-files` does not list it).
- **The ITF is a rolling file.** The `*_W84_2014-04-21_28.obs80` extracts the match ran on have no committed
  sha256, so the ITF match cannot be re-fetched identically.
- **The committed JPL request log is stale.** `results/truth/jpl_request_log.jsonl` ends 2026-11-01 00:09 and
  lacks the 276 Horizons requests behind §8.5. The live log in `data/m1/truth/cache/` has them. The committed
  log also has no timezone and no response hashes.
- **The reference orbits cannot be re-fetched identically.** `reference_orbits.csv` records no SBDB solution
  identifier or date.
- Fix: commit `mpc_sources.txt`, the sha256 of each filtered extract, the current request log, and the
  SBDB solution identifiers.

**D11. Internal inconsistencies and an unreported pre-registered quantity. Severity: low.**

- §5 line 92 says NumObs "was not finished when this was written", while §7 says it is complete. §5 should be
  updated.
- `asteroids.md` registers "Orbits: recovered objects with a converged find_orb least-squares fit, ≥ 0.90
  (reported)". The finding never reports this number.
- The plan log gives "~01:45 EST" and "~01:55 EST" for events committed at 01:22:57 and 01:23:39
  (f1c85af, e6aa0e9). This is cosmetic, but a log whose clock runs ahead of its commits is a weak witness.
- The true-σ subset recipe in d41923a, `default_rng(20261101).choice(sorted ids, 15)`, does not reproduce
  the declared list under numpy 2.5.4: it draws with replacement and repeats L00380. The declared list comes out
  only with `replace=False`. The recipe text should be corrected.

## What I checked and found sound

- **Scores** (`referee/recovery/rescore.py`; own labelling of all 1,584,452 raw `meas` rows against the committed
  Horizons ephemerides; own denominator from `predicted.csv`):

  | quantity | result |
  |---|---|
  | labelled detections | 7,206 (680 objects) |
  | denominator, δ = 0 / 0.5 / 1.0 | 354 / 301 / 245 |
  | detectable | 271 |
  | recovered | 270 in the denominator (305 overall) |
  | only detectable loss | (2014 HB455) |
  | pure-known | 302 |
  | residue (incl. L00337) | 77 |
  | linkages with one known object plus unlabelled detections | 6 |
  | linkages with ≥ 2 known objects | 0 |

  All match the finding and difi.
- **The targets text is unchanged since 406afe4.** The denominator rule, the −0.13 offset, the recovery rule,
  strict purity and the 271 rule were each defined once and never changed.
- **The CRITERION thresholds** have been unchanged since cdd0277, which predates every F1 orbit.
- **The truth firewall:** the comp-recovery branch never contained truth files, and its code makes no JPL/MPC
  calls (history audit).
- **Two implementations:**
  - DE440 against DE430, two-body against n-body, separate readers, observer code and time tables.
  - OpenOrb never reads find_orb output and is seeded from its own ranging.
  - find_orb's flags (`-V -i -j`, `MAX_SR_ORBITS=1`, asserted per fit) force a final least-squares fit.
  - The fitters do share the floored observation file, so their agreement cannot detect a data systematic. Only
    SBDB can.
- **All 385 verdicts re-derive** from the CSV columns and the CRITERION thresholds. The 42/41 non-PD count is
  reproduced.
- **Pins:** find_orb 8ac1a849, heliolinx 700d6af, the OpenOrb source and patched-binary sha256, the DE kernels
  and `requirements.txt` all match files on disk.
- **Detection manifest:** the sha256 of 3 of 23 raw pulls match. Minor: micromamba came from a "latest" URL,
  difi 1.1 is pinned by version only, and pypdf is unpinned.
- **The ITF match** is reproduced with independent code (D3).
- **Re-fetch from the recorded query.** I re-ran the committed ADQL
  `search/pipeline/queries/meas_c4d_140426_005321_ooi_VR_v1.adql` against Data Lab TAP sync with my own `curl`
  call, at 2026-11-02 07:44 UTC.
  - It returned 52,581 rows with sha256 `d1e1b59c…26097`, **byte-identical** to the manifest entry of
    2026-11-01.
  - That is a second exposure re-fetched (the team re-fetched `c4d_140423_015848`). The first three attempts
    (06:41–06:50 UTC) got HTTP 502 from Data Lab.

## What I could not check

- **More than one Data Lab re-fetch.** I re-fetched one exposure of 23 (see "found sound"); the other 22 rest
  on the manifest sha256 matching the files on disk.
- **The Horizons ephemerides.** I used the committed Horizons ephemerides (`ephemerides.csv`) for my labels and did
  not re-query them. My scorer is independent code, but not an independent truth source. The lead's 8-object
  Horizons spot check is the only external one.
- **Re-running either fitter.** I did not re-run find_orb or OpenOrb, and did not recompute any χ² with an
  independent propagator.
- **Whether the residue links are right.** Nothing available here can test whether any residue linkage joins one
  object. Doing so needs a longer arc: recovery at another opposition, or other surveys' data.
- **Whether the 2+1 estimate in D6 is calibrated.** It rests on 2 events.
- **Off-git activity.** Reads of the shared data root, and ticket contents, are invisible to git. The firewalls
  are honour-based: all strands share one `.git` and one data root.
- **The 2015–16 NSC dropout and the 94-versus-97 bin difference.** Neither was examined: not load-bearing.
