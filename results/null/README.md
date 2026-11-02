# Null run: how many linkages the frozen F1 pipeline produces from data with no linkable real objects

comp-null, 2026-11-01. Every count here is **[H]**: one implementation (heliolinx v0.0.3 as frozen, plus my own
null generators), no second implementation. Nothing is outward-facing.

## Answer

The frozen chain (make_tracklets → heliolinc → link_purify, same `pipeline.json` at config 79693f3, same tools) was run on
20 null inputs, 10 of each of two nulls. The real run gives 385 linkages. Counts per realisation:

| | n realisations | linkages from the null (mean ± SD) | range | per realisation |
|---|---|---|---|---|
| **perm** (night times permuted) | 10 | **44.9 ± 6.6** | 37–58 | 45 41 41 37 50 58 47 39 40 51 |
| **sky** (per-night sky offsets) | 10 | **35.0 ± 9.1** | 25–55 | 33 35 25 29 29 35 27 45 55 37 |

All null linkages span exactly 3 nights (the real run has 295 / 71 / 19 on 3 / 4 / 5 nights). Names, in the same order, are
in `null_counts.csv`; per-run files are in `runs/<name>/`.

**What this number means for the 76 residue linkages.** The null total (~35–45) is NOT the number of residue-like linkages
that chance produces. Nearly all null linkages are made of real, known objects' tracklets stitched together wrongly:

| per realisation | perm | sky | real run |
|---|---|---|---|
| linkages with **no known-object detection** (truth label, read after the fact) | **0.9 ± 0.9** (0–2) | **0.5 ± 0.7** (0–2) | 77 (76 residue + 1 artifact) |
| linkages that are ≥80 % unlabelled | 1.4 ± 1.1 (0–3) | 1.2 ± 0.9 (0–3) | 77 |
| linkages that hold ≥2 *different* known objects | 37.5 ± 4.5 | 27.5 ± 7.3 | **0** |
| **find_orb-clean** (LSQ converged, ≤1 observation rejected, rms ≤ 0.2″) | 0.5 (5 of 449) | 0.3 (3 of 350) | 369 of 385 (74 of 77 residue) |
| ≥80 % unlabelled **and** find_orb-clean | 0.1 (1 of 10 runs) | 0 | 74 |

So **the linker, run on data where nothing real can be linked, yields on the order of one unlabelled linkage per field, and
about 0.05 that also fits cleanly as an orbit. That is 1–2 orders of magnitude below 76, and they look different**
(next section). Chance linkages are not an explanation for the bulk of the residue, unless the real data has a source of
chance linkages that neither null contains (see "What I could not establish").

### Chance linkages do not look like the residue

| | heliolinx astromRMS, q10 / median / q90 (″) | median n_det | median mag | heliolinx orbit bound (1<a<6, e<0.7) | find_orb: keeps ≥ nobs−1 obs | find_orb median obs rejected |
|---|---|---|---|---|---|---|
| real residue (77) | 0.065 / **0.096** / 0.151 | 13 | 22.69 | a median 2.9, e median 0.15 | 77 of 77 | 0 |
| null perm (449 linkages) | 0.55 / **0.88** / 0.98 | 11 | 21.9 | 32 % | 24 of 449 (5 %) | **5** |
| null sky (350) | 0.64 / **0.89** / 0.98 | 11 | 21.8 | 31 % | 20 of 350 (6 %) | **5** |

- A chance linkage is typically a poor fit that squeaks under link_purify's 1″ cut: 90 % of null linkages have astromRMS above 0.55″,
  and only 5 of 449 (perm) and 2 of 350 (sky) are below 0.3″ (1 of 350 below 0.15″, vs. the residue's q90 of 0.151″).
- find_orb's least squares then throws away about half of a null linkage's observations (median 5 rejected of 12–15).
  Its quoted rms (0.1″ median over the observations it keeps) is not comparable to the residue's, and in some null fits rms = 0.000
  because 3 observations were kept. **Do not compare fo rms alone; compare the number of observations kept.**
  (`orbits_summary.json`; fits in `orbits/<run>/findorb.csv`, produced by the frozen `fit_orbits.py` with the frozen recipe, single-linkage PSVs.)
- Some null linkages do look residue-like: the best is `perm_13024` N00001 (and the same 12 detections in `perm_24130`): 12 detections,
  mag 22.55, 0 labelled, astromRMS 0.19″, heliolinx a = 2.88, e = 0.37, and find_orb keeps 11 of the 12 at rms 0.095″, a = 3.00, e = 0.38 (perm_13024). It is
  three faint tracklets of three different objects that happen to line up if the nights are laid out with gaps of 1 d and 2 d.
  So a chance linkage *can* pass; the null says it happens about once per ten fields.

## What the null does, and what it preserves and destroys

Both nulls start from the **frozen select_dets output** (`data/m1/pipeline/run/dets.csv`, sha256 8050cb14…, 39,753 detections,
23 exposures, 5 nights). The input rule is not re-run or changed, and every stage after it is the frozen `search/pipeline/run_link.py`
called as-is with the frozen `pipeline.json` (sha256 2612af11…).

**perm** (`make_null.py --perm`; the suggested null). Each night's detections get another night's slot time: every exposure of night k
is shifted by one constant dt_k = T[π(k)] − T[k]. Sky positions, magnitudes, errors and the intra-night time pattern are unchanged.
- *Preserved:* per-night detection density and its dependence on position; every intra-night tracklet with its rate and direction
  (tracklet count is **27,070, identical to the real run, in all 10 realisations**; pairdets 28,513 too); noise and artifacts,
  including artifacts fixed on the sky; the exposure times, the set of five time slots, and the observer geometry at each slot.
- *Destroyed:* a real object's night-to-night displacement no longer matches the time gap it is given. A permutation is accepted
  only if no pair of nights keeps its real time gap, forward or reversed (| |t′j−t′i| − |tj−ti| | > 0.3 d for every pair of nights i, j; at the field's
  0.25°/d typical rate that is a 4.5′ mismatch against a ~1.5′ clustering radius). Of the 120 permutations, **exactly 10 pass**
  (`search/null/queue.sh` lists them); every one of them has one fixed night, because no derangement passes (fixed nights are harmless:
  no *pair* of nights stays consistent). All 10 were run.
- *Not independent:* the 10 perm realisations are the 10 distinct permutations, not random draws. They share structure: 24 of the 449
  perm linkages occur identically (same detections) in two realisations. Treat the perm SD as the spread across designs.
- *Over-estimates* chance linkages for slow or stationary objects, which a time shuffle cannot decorrelate. No known object appears
  on two source nights in any perm linkage, which bounds this for labelled objects, but not for unlabelled ones.

**sky** (`make_null.py --sky-seed`). Times, exposures and observer geometry are exactly the real ones. Each night's whole detection
set (and its pointing) is translated on the sky by an offset drawn uniformly from a disk of 0.35° radius, redrawn until every one of the
10 night pairs is ≥0.2° apart (seeds 101–110, all independent).
- *Preserved:* everything within a night (so tracklets, 27,067–27,273 of them, almost the real 27,070); the time structure and
  observer positions of the real run; the density of each night in its real time slot.
- *Destroyed:* cross-night continuity of every real object (a 0.2° mismatch is ≥7× the clustering radius); also the cross-night
  correlation of artifacts fixed on the sky and chip-gap geometry.
- *Under-estimates* chance linkages a little: the footprints no longer coincide, so ~7 % of detections (mean over the 10 draws; 90–96 %
  are retained) lie outside the overlap of three nights' footprints, which would cost roughly 20 % of linkages if the loss compounds over three nights (0.93³; an estimate, not corrected), and the
  decorrelated artifacts cost something I did not measure.

**Both** keep the competition effect absent, which is the main bias, and an over-estimate: in the real run, a true linkage has
astromRMS ~0.07″ and so a metric two orders of magnitude higher than a chance one (n·nights/rms²), and link_purify's greedy step takes the best
metric first and drops any cluster that shares a detection with it. Real objects' tracklets are therefore consumed in the real run
and are not free to form chance linkages (the real run has 0 linkages holding ≥2 different known objects; the nulls have 28–38 of
~35–45). The null removes the true linkages, so chance linkages get through with all the real tracklets as partners. The null
total is therefore an **upper bound** on chance linkages in the real run, and I would not quote it as "the number of false
linkages in the 385". [H] — I did not test the competition effect directly.

## Controls

1. **Identity null reproduces the frozen run byte for byte.** `control_identity` (`make_null.py --identity`, then the same driver):
   dets.csv, pairdets.csv, LPsum.csv and LPclust2det.csv have the same sha256 as the frozen run (8050cb14…, c04721a8…, c3f96bec…,
   5e279c23…); 385 linkages, 295/71/19.
2. **Corrupted null is caught.** `leaktest_cyclic` uses the cyclic shift (1,2,3,4,0), which `make_null.py` refuses unless the guard is
   disabled (`tests/refused_permutations.txt`: cyclic, reversal and a swap are all refused with the pair-gap mismatch of 0.000 d).
   With the guard off, the pipeline gives **340 linkages** and `leak_check.py` finds the same known object on ≥2 real nights in **261**
   of them; in all 20 proper realisations the number is **0** (`leak_check.csv`).
3. **The harness still finds what it should.** `plant_identity`: 20 synthetic linear movers (0.05–0.6°/d, V≈21.5, 23 detections each) added to the
   identity input: 404 linkages = 385 real + **19 with the planted object** (all 19 pure; 19 of 20 recovered; the missed one
   is at 0.55°/d), and nothing else changed.

## The (2014 HB455) question

Answer: **dropped inside link_purify, because the heliolinc cluster that holds it is contaminated.** Not the tracklet stage, not
a fit failure of HB455 itself. `hb455/trace.json`, `hb455/cluster_outcomes.csv`, `search/null/trace_hb455.py`. Labels from
`results/truth/F1/input_labels.csv` (truth read for this task only).

1. **Input and tracklets: fine.** 14 detections in 14 exposures, on the real nights 1, 3 and 4 (MJD 56770, 56772, 56773; it is
   absent from nights 2 and 5). make_tracklets built them into 3 **pure** tracklets (ids 653 / 392 / 1727: 5 + 5 + 4 detections).
2. **heliolinc: found it, but never alone.** 89 heliolinc clusters contain at least one of the 14 detections; **31 contain all 14**.
   **None is pure**: the smallest has 23 detections (9 foreign), sizes run 23–51. With 27,070 tracklets and a 100,000 km cluster
   radius, neighbours are pulled in. (heliolinc's `rating` is MIXED for all 89.)
3. **link_purify: all 89 fail to give HB455.** Run with the frozen parameters (`-maxrms 100000`, defaults for the rest: ≤1″ astrometric
   rms, ≤50 % of points rejected, ≥3 nights, ≥6 detections), each cluster alone: the first Herget fit has rms 24–178″ (median 52″) and, in 88 of 89,
   time-duplicates. link_purify then removes the single worst-residual point at a time, up to `rejmax = min(⌊n/2⌋, n−6, 50)`:
   - 76 of 89 run out of rejections with rms still above 1″; 5 fall below 3 nights or 6 detections; **8 reach ≤1″**.
   - Among the 31 all-14 clusters, **28 hold more foreign detections than the rejection cap allows** (n−14 > rejmax), so a pure result
     is impossible by construction. A further one (cluster 3504, cap = 14 needed 14) ends at 1.65″.
   - The 2 that purify (clusters 3663, 7139) go to rms 0.33″ but **on the wrong object**: they keep 14 detections that are 9 of
     (115840) 2003 UJ262 and only 5 of HB455 (the other 9 HB455 detections are the ones thrown out).
   - Of the 8 that purify, none has the 14 HB455 detections. The accepted ones are then resolved greedily by metric: the UJ262
     ones lose to the linkage that already holds UJ262's 14 detections (L00340 = heliolinc cluster 339); the other purified cluster
     is 2016 VA9 (18 detections, L00164).
4. **Control:** a synthetic cluster that holds only HB455's 14 detections (summary row from the smallest real cluster that has them)
   goes through the same link_purify binary and parameters and is **accepted, astromRMS 0.088″**. So HB455 itself is linkable under
   the frozen config; it is the contamination that costs it.

Nothing was changed to rescue it. A smaller `clustrad`, or a higher rejection cap, would test the cause; neither was tried.

## What I could not establish

- **The real-run chance rate.** The null total is an upper bound on chance linkages (competition, above), not an estimate. I did not
  find a null that keeps the true linkages and still shows chance ones; that needs the true linkages modelled or injected.
  Residue-like chance (~0.05 per field) is therefore an upper bound too, but only on chance *among the
  tracklets of this field*. A cause the nulls cannot see: **real faint objects wrongly joined** (two tracklets of a real
  faint object plus one chance tracklet). Time shuffling cannot generate that (a real pair of nights is always broken), and
  the 6 "mislink" linkages in the real run are of that kind. Whether any of the 76 residue is such a thing is not answered here.
- **Independence of the perm realisations** (24 shared linkages), so the 10-perm SD is a design spread, not a sampling error; the sky
  draws are independent and have a wider SD (9.1 vs 6.6) for no reason I identified. The pooled 20 (mean 40.0, SD 9.2) mix two different nulls and are given only as a range.
- **Labels.** The labelled/unlabelled split uses `results/truth/F1/input_labels.csv` (7,084 of the 39,753 input detections = 17.8 %, 671 known objects),
  read after all runs, so that "unlabelled" means "no object in the sb_ident candidate list within tolerance", not "no object". Counts that
  do not use labels: the totals, the astromRMS distribution and find_orb numbers.
- **Not tried:** any second implementation of the linker; a null in which the permutation also moves detections within a night.
- A caveat on the `n_linkages` totals: `analysis.json` rounds them to the figures above; the per-run files are the data.

## Reproduce one realisation

From the repo root (checkout of `agent/comp-null`; tools in `~/dev/projects/asteroids/.envs/pipeline/`; frozen inputs in
`~/dev/projects/asteroids/data/m1/pipeline/run/`). Single-threaded, about 3 minutes of CPU (it took 1–2 hours of wall clock when the box was loaded):

    P=~/dev/projects/asteroids/.venv/bin/python
    $P search/null/run_null.py --name perm_13024 -- --perm 1,3,0,2,4      # or:  --sky-seed 101
    # -> data/m1/null/perm_13024/ (bulk, gitignored) and results/null/runs/perm_13024/ (committed record, incl. summary.json with sha256s)

Everything else: `queue.sh` (all 10 + 10 + controls), `analyse.py` (counts, features → `null_counts.csv`, `analysis.json`),
`fit_null.sh <runs…>` (find_orb), `analyse_orbits.py` (→ `orbits_summary.json`), `leak_check.py` (→ `leak_check.csv`),
`trace_hb455.py` (→ `hb455/`). The run is deterministic: `repeat_perm_13024` is a second run of the same command and has identical sha256 for every intermediate (LPsum.csv 661b1d3a…). It is excluded from all statistics.

Each run's `summary.json` records the command, git sha (`b05bab2` for the first 18 runs, `bb81243` for the rest; the null code is the same in both),
host (PC2), UTC date (2026-11-01 03:45–05:31), the input/config sha256 and the sha256 of every intermediate.

## Files

| Path | What |
|---|---|
| `runs/<name>/` | summary.json, null.json (what was done), commands.json, LPsum.csv, linkages.csv, linkage_dets.csv |
| `null_counts.csv`, `analysis.json` | per-realisation counts and the comparison with the real run |
| `null_linkage_features.csv` | every null linkage, with post-hoc label composition |
| `orbits/<run>/`, `orbits_summary.json`, `orbits_per_run.csv` | find_orb fits of 20 realisations' linkages (frozen LSQ recipe) |
| `leak_check.csv`, `tests/refused_permutations.txt` | leak detector and refused permutations |
| `hb455/` | trace of (2014 HB455) |
