# Milestone 1: recover known asteroids end to end — execution plan

Lead `lead-recovery`, opened by `dev` on 2026-10-31. The spec is `asteroids.md`, section
"Milestone 1"; this file is how it is being executed. It is kept current as work lands: the
"What happened" log at the bottom records what actually occurred, including where this plan
turned out wrong.

## Acceptance condition

A `findings/` file answers "Does our pipeline recover the known asteroids in <field, nights>, and
at what completeness and purity?" with two numbers, each against targets committed to
`asteroids.md` **before** the full run, where:

- **denominator** = known objects that `sb_ident` predicts inside the CCD footprint, brighter than
  the per-exposure depth limit, on ≥3 distinct nights with ≥2 exposures per night;
- **completeness** = recovered denominator objects / denominator. A denominator object counts as
  recovered if one linkage holds ≥3 nights of its detections and ≥90% of that linkage's
  detections belong to it;
- **purity** = linkages whose detections all match one known object / all linkages reported.

Every recovered object is a [K] with its designation, confirmed in the MPC by `get-obs`. Orbits
are [C] where find_orb (least squares) and OpenOrb (ranging/MCMC) agree under a criterion
committed before the comparison, and [H] otherwise. Every unmatched linkage is classed as
artifact, mislink or residue; residue is an [H] count only and none is called new.

## The split, by file ownership

Nobody edits a path another strand owns. Data flow between strands is through committed, pushed
files: a strand reads another's file with `git fetch && git show origin/agent/<key>:<path>`, or
after I merge it into `lead-recovery`. Big data goes in the shared, gitignored data root
`~/dev/projects/asteroids/data/m1/<owner>/` (the primary checkout's `data/`, so it
survives a chat being closed); each strand writes only its own subdirectory. Tool environments
go in `~/dev/projects/asteroids/.envs/<owner>/` (gitignored).

| Strand | Key | Owns | Must not read |
|---|---|---|---|
| Pipeline | `comp-recovery` | `search/pipeline/`, `results/pipeline/`, `data/m1/pipeline/` | `results/truth/`, any JPL/MPC service, until its linkages and orbits are pushed and I release it |
| Truth & screening | `astro-truth` | `search/truth/`, `results/truth/`, `data/m1/truth/` | — |
| Second orbit | `check-recovery` | `verify/`, `data/m1/verify/` | `search/` (harness-enforced); `results/pipeline/orbits/` until its own orbits are pushed |
| Plan, targets, README pins, integration | `lead-recovery` (me) | `master-plan/`, `README.md`, `.gitignore` | — |

The finding (`findings/does-our-pipeline-recover-the-known-asteroids-...md`) is drafted by
`astro-truth` at the end, because it holds the scoring; I verify its numbers before merge.

### Why this split

- **The truth firewall.** The adversary will be asked whether the truth set leaked into the
  linker. The answer is structural: the strand that builds the linker never sees the truth set
  until its output is pushed, and the strand that scores it (difi) is the one that built the truth.
  The commit order on the branches is the evidence.
- **The method firewall.** `check-recovery` is briefed from the input format only. It fits
  orbits from the observation file, never from find_orb's output, which it may not open until its
  own fits are pushed.
- **One exception to the truth firewall:** the `mjd` convention (start or midpoint). It is
  established by astro-truth against known-object positions, and relayed to comp by me. It is a
  timing convention, not a label.

## Interfaces (the contract between strands)

| File | Producer | Contents |
|---|---|---|
| `results/pipeline/field/exposures.csv` | comp | NSC `exposure` id, `mjd` as stored, exptime, filter, pointing RA/Dec, night (local date), NSC depth column, programme/proposal if available |
| `results/pipeline/detections/` (query + sha256 + row count) | comp | the `nsc_dr2.meas` pull for the field; rows in `data/m1/pipeline/` |
| `results/pipeline/linkages/linkages.csv` | comp | `linkage_id, measid` — one row per detection in a linkage |
| `results/pipeline/linkages/observations.psv` | comp | ADES PSV, one block per linkage: `trkSub`=linkage id, `stn`=W84, `obsTime` (UTC, exposure **midpoint**), `ra, dec, rmsRA, rmsDec, mag, band`, plus `measid` in `remarks` or a sidecar |
| `results/pipeline/orbits/findorb.csv` | comp | per linkage: epoch (MJD TDB), heliocentric ecliptic J2000 elements, 1σ or covariance, RMS, nobs, arc, converged flag |
| `results/truth/*` | astro | predictions per exposure, denominator, per-detection labels (`measid → designation, separation`), reference orbits (SBDB), difi scores, artifact/mislink/residue classes, `get-obs` confirmations |
| `verify/orbits/oorb.csv` | check | same columns as findorb.csv, plus method and sample statistics |

## Order, with the reason for each edge

1. **Gate (now, in parallel).**
   - comp: G1 — does `meas` hold unassigned (non-object) detections? Choose up to three candidate
     fields with ≥3 nights of same-night repeats; push `exposures.csv` for each.
   - astro: G3 — can `sb_ident` serve these epochs (kill rule c)? G2 — is `mjd` the exposure start
     or the midpoint? Then, on comp's candidate fields: G4 — the denominator count (kill rule b).
   - check: install pyoorb, settle whether ranging and/or MCMC is exposed, validate on known
     objects using MPC `get-obs` observations vs SBDB orbits. *Independent of everything.*
   - *Edge:* G4 needs comp's `exposures.csv` (hard). G1–G3 need nothing.
2. **Targets (me).** From G1–G4: fix completeness and purity targets, commit and push them to
   `asteroids.md` before comp starts the full run. *Edge:* the timestamp is the proof they
   preceded the result (spec).
   - If kill rule a, b or c fires: stop, write `findings/` on the failed premise, retarget to
     Catalina. That re-plans strands 3–4.
3. **Full run (comp):** detections → tracklets → heliolinx → find_orb least squares. Parameters
   tuned only on truth-free diagnostics, frozen in a committed config, then run. *Edge:* needs
   targets pushed (2) and the `mjd` answer (G2).
4. **In parallel after 3 is pushed:**
   - astro: per-detection labels at the epoch of every observation, difi scoring, artifact
     screening, unmatched classification, `get-obs` confirmations, SBDB reference orbits.
   - check: OpenOrb fits of every linkage in `observations.psv`; push; *then* read findorb.csv
     and compare under its pre-committed criterion, and against the SBDB reference orbits.
   - *Edge:* both need comp's linkages (hard). check's comparison needs its own fits pushed first
     (method firewall).
5. **Finding (astro), verification (me), PR (me).** I re-run a sample of each hard step before
   each merge into `lead-recovery`: the gate queries, a sample of linkages against the truth,
   a sample of orbit fits in both fitters.

Merges into `lead-recovery`, one at a time with checks between: check's validation (any time) →
comp's gate → astro's gate → targets commit → comp's full run → astro's scoring → check's
comparison → finding. Then one PR to `dev`, and one ticket to `dev`.

## Limits

Compute under `nice`; at most 6 cores across the team (comp 4, astro 1, check 1). JPL APIs one
request at a time, with a User-Agent and backoff. Nothing outward-facing. No post-milestone
option (A–E) is started.

## What happened

- 2026-10-31: plan written; `comp-recovery`, `astro-truth`, `check-recovery` opened on the gate.
- 2026-10-31: comp-recovery gate (bd3c606) merged. **G1: kill rule (a) does not fire, but only for
  2014.** Every `meas` row has an objectid; movers appear as ndet=1 objects. In DECam NEO Survey
  data (2013B-0536) from April 2014 they are abundant. In the same programme's 2015-16 data they
  are essentially absent (cause unknown; comp guesses the CP transient mask). Fields F2/F3 (2015-16)
  rejected; candidates F1, F4, F5 are all April 2014. **Lead's check, independent method:**
  constant-rate collinear triplets of ndet=1 detections over three exposures of one night (≤1″
  match at the third epoch, rate 0.05-1 °/day) against a 180° rotation control.
  F1 2014-04-23: 363 triplets vs 0 (ndet=1 counts 516/736/488). 2015-04-18: 3 vs 0. Confirms comp's
  survey (230-510 pairs vs 0-24 control, 2014; 1-17, 2015-16). Observed in passing: NSC `mjd` equals
  `dateobs` to the millisecond (DECam DATE-OBS is the shutter-open time), which points to start, not
  midpoint; astro-truth's fit against known objects settles it.
- Rulings on comp's questions: find_orb least squares forced and verified per fit (any non-LSQ fit
  flagged, never [C]); Earth vectors from DE440 computed locally are allowed (planetary, not truth);
  input rule `ndet ≤ 5 and deltamjd < 0.5 d` accepted, frozen before the run, with the count of
  linked detections from ndet>1 objects reported.
- The 2015-16 dropout is itself a finding for later (it bounds what any NSC DR2 linker, THOR
  included, could have seen). Recorded here; not pursued in milestone 1.
- 2026-11-01: astro-truth gate (2ae0243, GitHub PR #4 into lead-recovery). G3: sb_ident whole-field
  requests fail at 2013–19 epochs, and splitting by semi-major axis works (199 of 201). G2: `mjd` is
  the START (18.8 ± 0.3 s along-track offset; 20 s predicted for start, 0 for midpoint). G4: F1
  354/301/245 (δ = 0/0.5/1.0); F4 336/285/220. **Lead's checks:**
  - G2 by my own script (own Horizons W84 queries and own TAP box queries; 8 numbered objects, 37
    detections): 21.05 ± 0.21 s, so start is confirmed and midpoint rejected. The ~2 s gap to
    astro's 18.8 s is unexplained and immaterial (≈0.02″).
  - G4, one split bin re-requested (F1 night 1, a 2.6–2.7 au): 94 objects against astro's 97. A 3%
    difference is immaterial to kill rule (b); astro-truth is asked to explain it in phase 2.
- **PR #4 is held, not merged, until comp's linkages are pushed.** This is the truth firewall:
  `lead-recovery` carries no truth labels while the linker is being built.
- 2026-11-01: targets committed (406afe4, before any full pull): F1; denominator 301; completeness
  ≥0.80, efficiency ≥0.90, purity ≥0.95. comp-recovery released.
- 2026-11-01: comp-recovery froze the F1 linkages before running orbits: 07ebb0e, merged as
  f2d4ca5. The funnel: 1,584,452 meas → 39,753 pass the input rule → 27,070 tracklets → 8,093
  heliolinc clusters → **385 linkages** (5,482 detections; 295 span 3 nights, 71 span 4, 19 span 5).
  Lead checked: both sha256 values match, the measids are unique, and a sampled obsTime equals
  dateobs + 20 s. comp's own contract checker caught MJD rounding (8.6 ms) before the freeze. The
  superseded run is kept. astro-truth and check-recovery were started on these files by ticket.
- 2026-11-01: comp-recovery phase 2 merged at ba6fd54 (PR #5). 377 of 385 linkages converged in
  find_orb least squares (Sigmas avail 1). The other 8 have no covariance and are kept with
  converged=0. Converged rms: median 0.042″, max 0.176″. An independent two-body check gave 0
  mismatches. **Lead reproduced** L00001 and L00200 by hand (isolated config dir, frozen
  environ.dat, `-V -i -j -N`): elements identical, Sigmas avail 1. The truth firewall is now
  lifted: astro-truth's gate was merged at 9e091f8 (PR #4). **comp-recovery closed.** The tool
  env `.envs/pipeline/` and the data `data/m1/pipeline/` stay for re-runs.
- 2026-11-01: check-recovery phase A (head 374a816).
  - **pyoorb 1.3.0's Python API has no orbit determination.** Ranging and MCMC exist only in the
    `oorb` CLI (`--task=ranging`, `--task=vomcmc`). The plan's open question is settled: we use
    the CLI.
  - Criterion committed before seeing either orbit file: 1a0e1da, amended at cdd0277. T1 is the
    centre test (dχ² ≤ 20.06), T2 the width test, T3 informativeness.
  - Validation on 17 MPC short arcs: the JPL orbit lies inside the 3σ region in 11 of 15 usable
    arcs. All 4 misses are the stations' error models; the JPL orbit's own χ² is poor at their
    quoted sigmas. Synthetic arcs: 4 of 4.
  - **Blocker:** every F1 linkage has σ < 0.1″, and OpenOrb's MCMC does not converge there. The
    ranging-ladder route costs about 1 core-hour per arc, so all 385 would be 200–400 core-hours.
- **Ruling (pre-declared, committed before phase B):**
  - **[C] comparison on floored errors.** A systematic floor of 0.1″ is added in quadrature to
    rmsRA and rmsDec of the frozen `observations.psv`, rounded to 4 dp. find_orb is re-run on the
    floored file, by a new mechanical chat `comp-floor`, and OpenOrb fits the same file. That
    gives identical data and weights, and OpenOrb's validated route M. The floor is chosen for
    tractability: 0.1″ is where the sampler is validated. It is also a plausible systematic for
    single-epoch DECam astrometry. It weakens T1, which is why T2 and T3 are reported, and the
    adversary should look at it.
  - **Sensitivity at true σ:** a pre-declared random subset of 15 linkages, drawn with
    `np.random.default_rng(20261101).choice(sorted ids, 15, replace=False)` (`replace=False` added 2026-11-02, referee D11; without it the draw repeats L00380 and does not give this list): L00205 L00044 L00172 L00376 L00221
    L00373 L00064 L00052 L00001 L00063 L00171 L00289 L00200 L00182 L00134. They go by route L at
    the frozen σ and are compared with comp's original find_orb fits.
  - **The pipeline's own orbits are not changed.** The unfloored find_orb fits at ba6fd54 remain
    the pipeline output. The floored pair is for the [C]/[H] label only.
  - Cores: comp is closed, so check-recovery gets 5, astro-truth keeps 1, and comp-floor runs only
    briefly beforehand.
- 2026-11-01: comp-floor merged (d0409b5). The floored PSV has sha256 a997fcab…; the lead re-applied
  the rule independently and got a byte-identical file. find_orb on the floored file: 379 of 385
  converged (the original run had 377), median rms 0.0425″. Six linkages changed status: L00207
  and L00261 were lost; L00228, L00265, L00314 and L00383 were gained. L00314 now converges
  hyperbolic (e = 1.0015, i = 111°); the lead reproduced it. comp's elliptic-only checker cannot
  check it, and it was left unchecked rather than the frozen checker being edited. [H]: most
  likely a mislink or junk, for astro-truth to classify. comp-floor closed.
- 2026-11-01: **astro-truth scored the run** (b038112, merged).
  - Completeness: **270/301 = 0.897 (target ≥0.80, met).**
  - Linking efficiency: **270/271 = 0.996 (target ≥0.90, met).**
  - **Strict purity: 302/385 = 0.784 (target ≥0.95, MISSED).**
  - Mislinks: 3/385.
  - Why purity was missed: 76 linkages are "residue" with no known-object label. They are
    artifact-clean, move at main-belt rates, and are faint (median NSC mag 22.7).
  - Where the 31 lost denominator objects went: 30 at detection (the data ceiling), 0 at the
    input rule, 0 at tracklets, 1 at linking ((2014 HB455)).
  - MPC `get-obs`: 305 recovered objects all have W84 observations from 2014-04 in the MPC, and
    94.5% of our detections match one of them.
  - **Lead checks:** completeness and purity recomputed from the membership files (identical). My
    own Horizons queries on 8 randomly drawn pure_known linkages match the labelled object, max
    separation 0.53″.
  - The 94-vs-97 bin difference is not resolved. astro-truth shows the service is deterministic,
    and 94 appears at vmag-lim 23.3. My request said 23.5, so the cause is unknown. It is
    immaterial.
- **Two gaps before the finding can stand.** Purity is not revised; both are reported next to the
  first score.
  1. **Residue against the MPC itself.** The standing rule says nothing is unknown until checked
     against the MPC, including the ITF. sb_ident candidates were cut at V≤23.5, which is close to
     where the residue sits. astro-truth matches every residue and mislink detection, read-only,
     against the MPC's W84 observations for 2014-04-21..28: ITF, UnnObs and NumObs.
  2. **A false-alarm measurement.** No null run of the linker has been done. New chat `comp-null`
     runs the frozen pipeline on null data in which no real object can link across nights, to get
     the expected number of chance linkages. It also looks at why (2014 HB455) was not linked.
- 2026-11-01: check-recovery phase B is CPU-starved. Other projects keep the box's load at 25–50 at
  nice 0, which leaves about 6–7 linkages/h and puts the full 385 at about 2.5 days. **Ruling
  (pre-declared, before any comparison):**
  - Keep `nice`. The box is shared, and dropping it would push our load onto other projects.
  - The remaining floored queue is re-ordered by a seeded random permutation
    (`np.random.default_rng(20261102).permutation(sorted remaining ids)`), committed before the
    fits continue. Whatever has completed when the lead calls the cutoff is therefore a random
    sample. The finding's [C] rate is measured on that sample.
  - Any recovered object without an OpenOrb fit at the cutoff is labelled [H]: one fitter only,
    never [C] by default.
  - Of the 5 workers, 4 go to the floored queue and 1 to the true-σ subset, in the declared order
    (L00205, L00044, …).
- 2026-11-01: **The residue is mostly ITF.** astro-truth (c184dca, interim) matched the residue
  against the MPC's own W84 observations for 2014-04-21..28 (ITF, UnnObs and CmtObs complete;
  NumObs still streaming).
  - Of the 76 residue linkages, 0 are designated objects. **71 match ITF tracklets**, one per
    night, at a median of 12 of 13 detections. 2 match partially (L00314, L00342) and 3 are
    unmatched (L00157, L00280, L00347).
  - Shifted control: 0 of 1,377 matched.
  - The MPC itself shows the mislinks L00383 and L00385 mixing a designated object with ITF
    tracklets.
  - **Lead check, own parser on the raw `itf.gz`:** 6 random residue linkages each match 2–3 ITF
    tracklets (10/14 to 14/14 detections), and L00157 and L00347 match nothing. Confirmed.
  - **Meaning.** Most of the residue is real moving objects that DECam/W84 reported to the MPC in
    2014 and that were never linked. Our linkages are *candidate* identifications of ITF
    tracklets. That is option A's product, arrived at by accident. They stay [H]: they are not
    submitted, not called new, and not pursued in milestone 1. Whether to verify them and submit
    is Aaron's call.
  - Strict purity is still 0.784 under the plan's definition. With ITF counted as "known to the
    MPC" it would be 0.891, reported for information only.
- 2026-11-01: astro-truth's MPC check is final (779995d, merged); the residue result is unchanged.
  The controls exposed a limit. The observation flat files (snapshot of 2026-06) hold W84
  observations for only 2% of the numbered recovered objects and 76% of the unnumbered ones,
  because most were identified after the snapshot. So "no designated match" carries weight only
  for unnumbered objects. ITF matches still stand, because the ITF file is current (2026-11-01).
  Still open: whether the missing third night in 24 two-tracklet residue linkages has since been
  identified. get-obs takes designations only, so this cannot be closed read-only from here.
- 2026-11-01: **comp-null merged** (cdaba07, PR #8). This is the linker run on null data, with the
  frozen chain unchanged.
  - Permuted-night null: 44.9 ± 6.6 linkages (10 realisations). Sky-offset null: 35.0 ± 9.1
    (10). The real run had 385.
  - Null linkages with **no** known-object detection: **0.9 ± 0.9** (perm) and **0.5 ± 0.7**
    (sky) per field. The real run has 77.
  - Null linkages that are also find_orb-clean and unlabelled: 1 in 10 perm runs, 0 in sky runs.
  - Chance linkages look different from the residue: heliolinx astromRMS median 0.88″ against the
    residue's 0.096″, and find_orb rejects a median 5 observations per null linkage against the
    residue's 0.
  - Controls: the identity null reproduces the frozen run byte for byte; 19 of 20 planted movers
    are recovered; a deliberately leaky permutation leaks as expected.
  - So at most ~2 of the 76 are expected to be WHOLLY chance linkages. [Corrected 2026-11-02 after
    referee D6 and D3. The null cannot make a real pair plus one chance tracklet, and the real run has
    3 such linkages; an estimated ~2 more (≤ 5 at 95%) are in the residue. The ITF confirms the
    detections, not the links. The original wording here, 'the residue is not chance linkage ... real,
    currently unidentified moving objects', overstated both points.] It remains [H].
  - (2014 HB455) was dropped inside link_purify. Every heliolinc cluster holding it was
    contaminated beyond the frozen removal cap; on its own it is accepted (astromRMS 0.088″). The
    config was not changed.
  - **Lead check:** I re-ran perm_13024 in my own scratch directory. dets, pairdets, tracklets and
    the heliolinc sum.csv sha256 all match the committed record. link_purify was still running
    at load 30 when I recorded this. comp-null closed.
- 2026-11-01: The finding draft has the false-alarm section (19d6a16, merged at 731dff9); only §8,
  the orbit comparison, is still to come. check-recovery's phase B was running at nice 19 instead
  of 10, because the nice was applied twice (once by the driver, once around each oorb call). It
  was restarted at nice 10, with the seeded queue order committed first (0fbdf54). It still gets
  only ~4% CPU per worker at a box load of ~30.
- 2026-11-01 19:21 EST: **Phase B PAUSED by Aaron for an admin-service deploy** (ticket
  tmvyinouuxt7k, from aaron/game-pipeline). The fit workers live in that service's cgroup, so the
  restart would kill them. This is a pause, not a cutoff: no comparison runs on partial results.
  - At the pause: floored 287 of 385 in the committed queue order (seed 20261102), including 63 of
    the 76 residue linkages; true-sigma 8 of 15. In-flight fits are lost and refitted from scratch.
  - Aaron's session will file a follow-up ticket when the deploy has landed. **On that ticket, the
    lead tells check-recovery (ticket, toSession check-recovery) to resume the same committed queue
    from where it stopped: same seed, same rules.** The cutoff is still the lead's call.
  - At 19:25 EST the fit_linkages.py drivers (floor, 4 workers; truesig, 1) were still running and
    check-recovery was still mid-turn, so the stop had not been processed yet.
- 2026-11-01 ~19:40 EST: **Phase B resumed** (Aaron's ticket tmvyiy0v60dox: the deploy landed at
  19:31:44). Before resuming I checked: no fit or oorb processes left, and the pause is committed at
  bacd529 (floored 295/385 rows, 270 fitted and 25 failed; true-sigma 8/15, 1 fitted and 7 failed
  on ESS < 50). Resume ticket to check-recovery: tmvyj0908oyxe.
  - **Cutoff, declared before any further results:** when all 385 floored rows are in oorb.csv,
    with a backstop of 2026-11-02 12:00 EST. The true-sigma worker stops at the same moment. Its
    unfinished linkages are recorded "not run (cutoff)", not "failed". Then push the final
    files, and only then run the CRITERION.md comparison.
  - Route L (true sigma) is failing ESS on 7 of 8 so far. That is itself a result for §8: with
    unfloored sub-0.1″ sigmas, OpenOrb's MCMC under-samples. It is not grounds to change the rule.
- 2026-11-01 23:56 EST: **Phase B cutoff reached** (all 385 floored rows done, before the
  backstop). Final fits at 3ad4cae, pushed before the comparison driver (0820f94) and the
  comparison (9c81901). CRITERION.md was last changed 2026-10-31 (cdd0277), before phase B.
  - Floored: 350 fitted, 35 failed. True-sigma: 10 run (1 fitted, L00064; 9 failed ESS), 5 not run.
  - **vs find_orb:** agree 5, agree-weak 43, disagree-width 294, disagree-centre 2, one-failed 40,
    both-failed 1. So [C] is 5 orbits, plus 43 at interval precision only; the rest stay [H].
  - check attributes this to its own sampler. find_orb beats every OpenOrb sample in 339/344, and
    find_orb's own 1σ ellipsoid gives a median Δχ² of 1.09 under OpenOrb's propagator. The arcs
    are 2-day, 3-night, which phase A never validated.
  - **vs SBDB (T1):** 237/276 agree; 39 disagree-centre (37 pure_known). The best-fit time shift
    for those is mostly +5..+35 s.
- 2026-11-02 00:20 EST: **Lead check.** I re-ran compare_orbits.py in my scratch directory from
  lead-recovery's own results/ inputs and oorb.csv @ 3ad4cae (sha256 4e142f31…). All 385
  verdicts and every Δχ² / f_in value are identical. That proves the scoring is deterministic
  and the inputs are right; it does not independently test the sampler claim.
- **Merged check-recovery** at 17356ae. check-recovery closed. The dashboard's first refusal
  cited PR #6, which GitHub shows as MERGED; the retry succeeded.
- **Ruling: OpenOrb is not re-tuned in milestone 1.** Re-tuning after seeing the result needs a
  new pre-declared criterion and short-arc validation first. That is follow-up work.
  - Known defects, documented rather than fixed: L00184's .orb reader overflow (it could be
    re-scored), and "not run" rows showing as one-failed in comparison_truesigma.csv.
- **SBDB time shift:** treated as [H]. My prior is that it is orbit quality, not timing.
  - G2 pinned the start convention to about 1 s; check_contract.py enforces mid = mjd + exptime/2.
  - About 25 of the 39 are 2014 H* short-arc designations.
  - Ticket tmvyta6yiettw asks astro-truth to test it against Horizons 3σ ephemeris
    uncertainties, with a control set, and then to write §8, including a breakdown for the
    residue linkages.
- 2026-11-02 01:22 EST (f1c85af; the earlier '~01:45' was a guess, corrected per referee D11): **§8 merged** (astro-truth @ 169ec71).
  - astro-truth had gone idle mid-task at 00:33 with uncommitted Horizons work; ticket
    tmvyv6cs865hu woke it.
  - **Lead checks:**
    - 77 unlabelled linkages (76 residue + 1 artifact): 60 disagree-width, 11 agree-weak,
      6 one-failed.
    - Exactly 7 rows survive T2 once the covariance eigenvalues are floored: the 5 agree, plus
      L00242 and L00246.
    - 42 of the 379 find_orb covariances have a negative eigenvalue. 41 of those are exactly
      the agree-weak rows flagged F-cov-not-PD.
  - **Ruling (post-result, narrowing only):**
    - Those 41 are [H], because T2 is undefined for a non-PD covariance (a failed precondition,
      not a threshold).
    - [C] = 5 agree, plus L00242 and L00246 for interval statements only.
    - The verify/ verdicts are unedited. Written into §8.1 by the lead (a 6-line edit), and the
      §8.2 "[C] for the arithmetic" label corrected to "reproduction".
  - **0 of the 76 residue linkages have a second-implementation agreement.** The find_orb fit is
    clean for 75 of 76 (unweighted rms median 0.056″).
  - **SBDB time shift: not a timing error** ([H]).
    - DC offsets are within the Horizons 3σ (28/28).
    - Well-determined orbits give a shift of −0.21 ± 0.56 s.
    - The sign bias is a sky-fixed MPC-vs-NSC W84 offset of (+0.104″, +0.054″).
- 2026-11-02 01:23 EST (e6aa0e9; earlier '~01:55', corrected): **astro-truth closed. PR #7 out of draft** (head f1c85af; dev is an
  ancestor), with its body rewritten for a cold reader. ONE ticket to asteroids/dev asks for
  ref-recovery and adv-recovery. All chats this lead opened are closed. What remains is the
  referee and adversary reports, then Aaron's merge.
- 2026-11-02 (ticket tmvyyfilbmga9): **Referee verdict: REVISE, accept with corrections**
  (`referee/recovery.md`, PR #9). No pass/fail result reverses. Defects D1–D11.
  - **D1 confirmed by the lead.** Commit ancestry check: a truth-free prep run (bb43bfe; 274
    linkages on 10 F1 exposures) was merged at 50e9d77, 2 h 44 min (corrected from "4 h 44 min", an arithmetic slip copied from the referee; 17:33 → 20:17) before the targets (406afe4).
    The 406afe4 sentence "nobody has seen any pipeline linkage" was false. A dated erratum is now
    below the targets in asteroids.md; the targets and their text are unedited. The per-δ data
    ceilings (184bebf) were also known when δ = 0.5 was chosen.
  - **Lead's own fixes:**
    - D6: the comp-null log line above is corrected. It said the residue was "not chance" and
      "real moving objects".
    - D11: the plan-log clock is corrected (two entries said ~01:45 and ~01:55, but the commits
      are at 01:22 and 01:23). The true-σ recipe now says `replace=False`; I checked that it
      reproduces the declared list and that the original text does not.
    - **D8, done by the lead.** I re-ran the floored find_orb step with `--keep-raw`. findorb.csv
      and findorb_covar.jsonl reproduce byte for byte. All 385 elements.txt files are committed
      under `results/pipeline/orbits_floor0.1/raw_elements/`. None mentions ranging, and all 7
      [C] linkages show `Sigmas avail: 1`.
  - The finding's corrections (D1–D4, D6, D7, D9–D11) go to a new chat, `fix-finding`. The
    adversary's report is still pending and will be added to that chat's list.
- 2026-11-02: **fix-finding round 1 merged** (5309c00, PR #10, at df235f6).
  - Lead checks:
    - worktree clean;
    - d11_orbit_fraction.py re-run: 269/270 = 0.996 in both runs;
    - the mislink row is 0/385 under the registered rule;
    - the revisions table maps D1–D11.
  - `dev` (tmvyyj29u6s7m) caught that 50e9d77 → 406afe4 is **2 h 44 min**, not 4 h 44 min. I had
    copied the referee's slip into the erratum and this log; now corrected in all three places.
  - Per dev, the finding and the erratum now say plainly what the prep run compromises: the targets
    were not blind to output volume or to the ceilings. They were blind to truth.
  - [C] ruling, with its reason: all 7 kept. Their centre agreement is untouched by the caveats,
    which bear on interval widths; L00282 is flagged as the one a conservative reader drops.
  - dev asked for D3/D4/D6 to be held for the adversary. They had already been applied in round 1;
    the adversary round revises those sections in place.
- 2026-11-02 (ticket tmvz0wi8bpvqr): **Adversary report** (`adversary/recovery.md`, on dev at
  fd3e8ea). The scores and the purity miss survive.
  - Breaks:
    - L00347 = (2025 OG675) [K]. JPL's 2025 10-day arc is 282″ off at 2014; dev confirmed the
      MPC's W84 observations. Second purity score: 303/385 = 0.787.
    - L00337 is residue, not artifact.
    - The §8.4 chimera argument is false: 506/506 synthetic chimeras fit at 0.03–0.06″.
    - The §8.1 "falls back to 48" sentence is wrong. I wrote it.
    - OpenOrb's 99.73% intervals cover good JPL truth in 45/232 (19%): biased, not just wide.
  - **Ruling changed: no orbit is [C].** My round-1 ruling kept the 7 on the criterion's letter.
    The 19% coverage is new evidence that the second implementation fails its own calibration in
    this regime, so agreeing with it does not make an orbit computed. All 7 are [H]. L00075, L00129
    and L00282 are stated as [K]-consistent with JPL orbits of cc 0/2/0.
  - Round 2 went to fix-finding (tmvz0zv9s3s1d). It includes the team's OWN MPC get-obs sweep of
    the unnumbered census designations, rather than adopting the adversary's.
- 2026-11-02: **fix-finding round 2 merged** (8a644f6, at 2013256).
  - Lead checks:
    - worktree clean;
    - linkage_classification_r2.csv recounted: pure_known 302, known + outlier 3, known + foreign
      3, known via MPC 1 (L00347), residue 76, artifact 0, total 385;
    - census sweep: 748 unnumbered designations, 1,420 matched detections. Outside the pure-known
      linkages, the only matches are L00347 (2025 OG675) and the already-known L00383/L00385. No
      residue linkage matches.
    - residue ITF recounted: 47/24/3/2 linkages with 3/2/1/0 tracklets, 74 with ≥ 1 matched
      detection, 41 ≥ 90%.
  - The lead fixed 3 leftover phrases that still called the seven "[C]" (§8.1, and the D7 row),
    and the "72 have at least one detection" wording (it is 74; 72 by whole tracklets).
- 2026-11-02: **fix-finding closed. PR #7 body and title rewritten** for Aaron (head c16ac16).
  dev's adversary ticket (tmvz0wi8bpvqr) is closed with one line per item. Every chat this lead
  opened is closed. PR #7 now waits only on Aaron's merge. The referee's and adversary's reports
  are already on dev.
