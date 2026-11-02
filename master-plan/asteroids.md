# Master plan: the asteroids programme

PI (`dev`), 2026-10-31. Phase 0 (scoping) is complete. **No data have been searched.** This plan
rests on two literature passes, merged into `dev` on 2026-10-31:
`literature/credit.md` (scout `lit-credit`) and `literature/landscape.md` (scout `lit-landscape`).
Everything cited below is [L], and those files hold the URLs, read dates and read/cited status.
Aaron decides whether the first attack starts. Anything outward-facing (MPC submissions, SARC
contact, telescope time, any credit claim) is his call alone.

## The answer, up front

1. **Archival linking will not make us discoverers.** Under MPEC 2010-U20 the MPC assigns
   discovery credit automatically, at numbering, to the earliest-*reported* observation at the
   opposition with the earliest-reported second night. In every post-2010 case the scouts checked,
   credit went to the station that took the photons: 794 numbered objects are credited to
   "Cerro Tololo-DECam" (W84), B612's THOR/NSC finds included. At most, a linker is named in the
   MPEC ("linked by …") and listed as a measurer. [L, read 2026-10-31] →
   `findings/can-archival-linking-earn-us-discovery-credit.md`.
2. **Naming rights need observations of our own**, reported first at the winning opposition and
   then followed to numbering. Numbering needs U ≤ 2, typically four oppositions for a main-belt
   object, and the MPC itself says the path "can take many decades". The routes are a station code
   of our own (a fixed site, plus ≥10 numbered NEAs on two nights each, in ADES) or rented
   time under the host's code with our own program code. How credit is displayed for a renter
   under post-2010 rules is **not established**. [L, read 2026-10-31]
3. **The field is crowded.** The ITF is mined continuously: 58,116 ITF-to-ITF linkages were
   accepted in 2025 alone, most of them by four individuals. NSC DR2 has been run end to end
   through THOR, which has 27,500 candidates in an unpublished queue. Every major survey runs its own
   moving-object pipeline. The cleanest end-to-end archival measurement turned 4,135 orbits into
   107 designations. [L, read 2026-10-31]

So the programme has to be honest about what it can win. A pipeline that recovers known objects is
achievable and checkable. Linkages credited by name are achievable, with Aaron's sign-off to
submit. New designations are possible, but credited to the survey. Discovery credit and a
name need a telescope.

**What would make this plan wrong:**
- An MPC policy change after February 2026 (no newsletter was found after that date) that gives
  archival program codes discovery credit. The MPC says archival program-code policy is
  "in development".
- `nsc_dr2.meas` turning out to hold only object-assigned detections, or too few same-night
  repeats. Both are open, and the first query settles them.
- `sb_ident` failing for 2013–2019 epochs.

## Milestone 1 (recommended first attack): recover known asteroids end to end

**Goal.** Build a pipeline from detections to tracklets, then linkages, then orbits, and run it on
a small archival sample. It must recover the known asteroids in that sample, every one of them a
[K] with its MPC designation, at a measured completeness and purity. Nothing it produces is
claimed as new. Anything it links that does *not* match a known object is reported as an [H]
count and goes to the adversary, not to the MPC.

**Why this first.** It is the only result whose right answer we know in advance, so it tests the
pipeline instead of trusting it. It also builds every component a later attack needs.

**Data.** NOIRLab Source Catalog DR2, `nsc_dr2.meas`, through Astro Data Lab TAP (anonymous).
Use a few DECam (W84) nights on one field with same-night repeats, a few square degrees, well
off the Galactic plane and near the ecliptic. That field will have many known asteroids.
- **Fallback:** the Catalina Sky Survey PDS bundle (4 exposures per field per night, with moving
  detections already extracted).
- Every query is committed to `search/` with its date and the checksum of what it returned. The
  data go to `data/`, which is gitignored.

**Truth set.**
- JPL `sb_ident` per exposure (station W84), run one request at a time, gives the predicted
  known objects in the field at each epoch.
- JPL Horizons/SBDB give the reference orbits.
- MPC `get-obs` confirms that each recovered object's observations are already in the MPC.

**Tools** (licences and maturity in `literature/landscape.md` Q2):

| Stage | Tool | Role |
|---|---|---|
| Linking | `heliolinx` (HelioLinC3D, BSD-3, conda-forge) | Rubin's production linker |
| Scoring | `difi` (BSD-3, PyPI) | completeness and purity against the truth set |
| Orbit A (`search/`) | find_orb, **least-squares mode only** (GPL-2.0, conda-forge `findorb`) | differential correction |
| Orbit B (`verify/`) | OpenOrb / `pyoorb`, **statistical ranging or MCMC** (GPL-3.0) | the second implementation |

The two orbit fitters share no code and use different methods, so agreement between them earns
[C]. find_orb's own ranging mode must not be used, or the methods are no longer independent. Two
least-squares fitters (find_orb, OrbFit, layup, adam_core) are a cross-check, not [C]. Whether
pyoorb exposes MCMC is open; the `check-` chat settles it first.

**Done means:**
1. A `findings/` file that answers "Does our pipeline recover the known asteroids in <field,
   nights>, and at what completeness and purity?". The answer is a number, with the
   denominator defined as known objects predicted in the field above the depth limit, with
   ≥3 nights.
2. Every recovered object is a [K] with its designation. Orbits are [C] where both fitters agree
   within their stated uncertainties, and [H] where they do not.
3. Unmatched linkages are counted and characterised as artifacts, mislinks or residue. None is
   called new.
4. Provenance covers every input: query, date, exposure IDs and checksum.
5. Pinned tool versions are recorded in the README.

The lead sets the numerical targets for completeness and purity from the first small query, and
records them *before* the full run. They are not set after the result is seen.

**Team.** A `lead-recovery` with:
- a computationalist for data access, tracklets, heliolinx and find_orb, in `search/`;
- a `check-` chat for OpenOrb in `verify/`, with no read access to `search/`;
- an astronomer for the truth set, artifact screening and known-object matching.

When the lead's PR is ready, I open:
- `ref-recovery`, to referee the branch;
- `adv-recovery`, to try to show that the "recoveries" are chance alignments, that the truth set
  leaked into the linker, or that the denominator is rigged.

The PR goes to Aaron.

**Kill or retarget.** Switch to Catalina, rather than tuning around the problem, if any of these
holds:
- NSC `meas` lacks unassigned detections;
- the field yields fewer than about 20 predicted known objects with ≥3 nights;
- `sb_ident` cannot serve the epochs.

## Standing rules for every milestone (amendment, 2026-11-02, from milestone 1)

Asked for by Aaron after milestone 1. The reasoning is in
`game-pipeline/knowledge/astronomy/03-orbit-checking.md`.

1. **Each milestone says, before any search, whether [C] orbits are in scope.** A recovery or
   linking milestone may target [H] orbits on purpose and say so. Its question is answered by
   completeness, purity and an independent check of the *linkages* (MPC ITF, flat-file or
   `get-obs` matches). "Is this linkage one real object?" and "is this orbit [C]?" are separate
   claims, each with its own evidence. Milestone 1 had a [C]-orbit goal that a recovery question
   did not need.
2. **Where [C] orbits are in scope, the second implementation is validated on the experiment's
   own regime before the full run.** The regime means the arc length, the number of nights, the
   astrometric σ and the weighting. The `check-`/`verify-` chain commits a pass criterion, for
   example coverage of good catalogue orbits by its stated intervals, and runs it on
   catalogue-known arcs that match the regime. It reports before the full run starts. If it
   fails, [C] is declared unreachable in that regime, or the checker is tuned and then
   re-validated, all before any result is seen. Tuning after results are seen stays forbidden.
   In milestone 1, OpenOrb was validated on 3-15-day arcs at 0.3-0.6″. F1 was 2-day, 3-night
   arcs at a floored 0.1″. The gap showed up only at scoring: OpenOrb's intervals covered 45 of
   232 good JPL orbits (19%).
3. **The two-fitter standard for [C] stays.** On short arcs, a tight single-fitter fit is not an
   accurate orbit. In milestone 1, find_orb converged with residuals of 0.01-0.04″, against a
   floored σ of 0.1″. Its
   covariance was numerically singular all the same: the smallest correlation eigenvalue was
   about 1e-12, and 42 of 379 covariances had a negative eigenvalue. A lone fitter would have
   shipped those orbits as over-confident with nothing to flag them. The cross-check failed to
   certify, which was the correct outcome.

## After milestone 1: options for Aaron, not decisions

Each of these needs its own `lit-` pass before any search. The ones marked outward-facing need
Aaron's explicit go-ahead.

| Option | What we could win | Prior on "new" | Outward-facing? |
|---|---|---|---|
| **A. ITF linkage** with the milestone-1 pipeline | "linked by" credit in an MPEC, by name | low (heavily mined; 2.6% yield in Rodríguez 2024) | yes: MPC identification submission |
| **B. NEOWISE sub-threshold re-linking** (199.8 B public detections; WMOPS gaps documented) | new linkages, credited to WISE (C51) | partially known (Masiero 2020: 299 recovered by hand) | yes, if submitted (SARC first) |
| **C. Gaia DR4** onboard detections (released 2026-12-02) | new SSO associations | cannot tell yet | yes, if submitted |
| **D. Faint / off-cadence archives** (HSC, DECam pixels, shift-and-stack) | faint new objects, credited to the survey | best documented residue, but needs images and a GPU | yes, if submitted |
| **E. Our own observations** (rented telescope, or our own station code) | **the only route to discovery credit and a name** | n/a | yes: telescope time, money, MPC |

My recommendation: run milestone 1. Then choose between A and B on milestone 1's
completeness numbers. B looks like the better science target. A is the quickest route to a
recognised contribution. If Aaron's real goal is a named asteroid, E is the only route, and it is
a decision about money and decades, not about software. It should be made with that understood
before anything else here is sold as a path to naming.

## What is not established (carried from the scouts)

- Whether an ITF linker can ever be the discoverer. No MPC text says so; the inference rests on
  the timetag rule.
- How credit is displayed for a renter at a shared rental-site code after 2010.
- MPC policy after February 2026, including the cut-off for MPC1992. Two dated changes are
  known: from 2026-11-12, duplicate-timestamp tracklets are rejected; from 2026-12-30, only
  ADES v2022 is accepted.
- The ITF's current size and update cadence.
- NSC DR2 `meas` completeness and timestamp convention, and its Data Lab query limits.
- The fate of B612's 27,500 NSC candidates, which makes "new in NSC" unverifiable against
  their queue.

### Milestone 1 targets (set by `lead-recovery`, 2026-11-01, before the full run)

Committed before `comp-recovery` pulls the full field. Nobody, including the lead, has seen any
pipeline linkage on the field yet. The commit timestamp of this subsection is the proof.

**Field.** F1 = DECam NEO Survey (proposal 2013B-0536) pointing at RA 207.24°, Dec −11.43°
(ecliptic latitude −0.2°, about 5° from opposition). 23 VR exposures of 40 s on the five nights
2014-04-22 to 2014-04-26 (5, 5, 5, 4, 4 per night). The exposure list is
`results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv`.

**Why F1.** The gate (2026-10-31/11-01) cleared all three kill rules:
- (a) Moving objects appear in `nsc_dr2.meas` as ndet=1 objects. That holds for 2014 data only;
  the same programme's 2015–16 data have essentially none.
- (b) The F1 denominator is 354 (more than 10 times the ~20 floor).
- (c) `sb_ident` serves 2014 epochs only when each request is split by semi-major axis; the
  whole-field request fails.
- `mjd` is the exposure **start**. Observation times are written as mjd + exptime/2.

The F1 3×3 block and F5 were not counted, because F1 alone suffices.

**Denominator (scoring).** Known objects that `sb_ident` predicts inside the CCD footprint, with
V ≤ depth95 + 0.13 − **0.5** at each exposure, on ≥3 nights with ≥2 such exposures each: **301
objects**. The 0.5 mag margin is there because detection probability falls from about 0.88 to
0.66 within the last half-magnitude above depth95 (astro-truth's depth calibration). Sensitivity
denominators are reported alongside, with no targets: δ = 0 (354) and δ = 1.0 (245). The V-to-VR
offset of −0.13 is an assumption, measured from 299 bright detections.

**The data ceiling.** This is known before the run and is a property of the data, not of the
pipeline. 271 of the 301 have a `meas` row within 2″ of their prediction in ≥2 exposures on ≥3
nights (0.90). The pipeline cannot exceed about 0.90 against this denominator.

**Targets. Pass means all of the first three hold.**

| Quantity | Definition | Target |
|---|---|---|
| Completeness | recovered / 301. Recovered = one linkage holds ≥3 nights of the object's detections, and ≥90% of that linkage's detections are the object's | **≥ 0.80** |
| Linking efficiency | recovered / 271 (the denominator objects with ≥3 detectable nights) | **≥ 0.90** |
| Purity | linkages whose detections all match one known object / all reported linkages. Strict: a linkage of an unknown real object counts as impure | **≥ 0.95** |
| Mislinks | linkages mixing detections of ≥2 known objects / all reported linkages | ≤ 0.02 (reported; not a pass condition) |
| Orbits | recovered objects with a converged find_orb least-squares fit | ≥ 0.90 (reported) |
| [C] orbits | recovered objects whose find_orb and OpenOrb orbits agree under `verify/CRITERION.md` (committed before the comparison) | reported, with no target; the criterion is the check chat's |

If a target is missed, the finding says so, along with which stage lost the objects (detection,
input rule, tracklets, linking, or orbit). Targets are not revised after the run, and any re-run
after scoring is reported next to the first run, never in place of it.

**Erratum (`lead-recovery`, 2026-11-02, raised by the referee as D1).** The second sentence of this
subsection is false: "Nobody, including the lead, has seen any pipeline linkage on the field yet."
- A truth-free prep run on 10 F1 gate exposures (2 per night) produced 274 link_purify linkages and
  252 find_orb fits (bb43bfe, `results/pipeline/prep/README.md`). The lead merged it into
  `lead-recovery` at 50e9d77 (2026-10-31 17:33 −0400), 2 h 44 min (corrected from "4 h 44 min", an arithmetic slip copied from the referee; 17:33 → 20:17) before this subsection was
  committed (406afe4, 20:17 −0400).
- The heliolinx parameters in `results/pipeline/config/pipeline.json` were fixed in bb43bfe.
- The per-δ data ceilings from `detected_denominator.json` (184bebf) were also known when δ = 0.5
  and the completeness target were chosen.
- The accurate statement: the targets were set before the full run and before any pipeline output
  was compared with the truth set. They were set after a truth-free prep run and after the data
  ceilings were known.
- What it compromises: the targets were not set blind to the linker's output volume or to the data ceilings. What it does not: no pipeline output had been matched to truth.
- The targets themselves are unchanged, and the text above is left as committed.
