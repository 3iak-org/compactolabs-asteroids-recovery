# F1 linkages: frozen contract files (phase-2 full run, 2026-10-31)

**FROZEN.** These files were written truth-blind. Nothing from `results/truth/`, `agent/astro-truth`, `verify/`,
JPL or the MPC was read before they were frozen. No linkage was dropped or filtered after link_purify.

Every linkage here is a **[H] candidate**: a set of NSC detections that heliolinx says move together. None is
[K] until it is matched to a catalogue, and none is [D] until it is through the adversary's checks.

## What is here

| File | What | sha256 |
|---|---|---|
| `linkages.csv` | `linkage_id,measid` (5,482 rows, 385 linkages; NSC measid verbatim) | `a16989890843398c4a68193bfd9708daf31cb8e4c7f3aa8029fdc134cdce0cfb` |
| `observations.psv` | ADES PSV 2017; trkSub = linkage_id, remarks = measid; obsTime = mjd + exptime/2 (UTC, 1 ms) | `0409e1dd25913742ad91abcf89e75eb52b56a801ca5cdaf75a5067feeb1bdbcf` |
| `linkage_summary.csv` | per linkage: n_det, n_nights, arc, heliolinx astromRMS, detections from ndet>1 objects, flags | `6fa8ceebaacbce0575a8ff50517246ab5ee36ee98c4baff48118b7f2934773fa` |
| `certificate.json` | write_linkages self-check: heliolinx rows map back to dets.csv rows; no detection in two linkages | |
| `check_contract.json` | `search/pipeline/check_contract.py`: the PSV and linkages.csv checked against the **raw TAP pulls** | |
| `tests/corrupt_contract.json` | the same checker on a deliberately corrupted copy (4 injected faults, all caught, exit 1) | |
| `selection.json`, `commands.json` | input-rule counts per exposure; exact heliolinx command lines, exit codes, timings | |

## Provenance

- **Data.** Astro Data Lab TAP (`https://datalab.noirlab.edu/tap/sync`), `nsc_dr2.meas` LEFT JOIN `nsc_dr2.object`.
  One frozen query per exposure (`search/pipeline/queries/meas_<exposure>.adql`), run 2026-11-01 00:20–00:27 UTC,
  from host PC2 (WSL2, Linux 6.6.87.2), at commit `79693f3`. There are 23 exposures; the list is
  `results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv`. Per-exposure row counts and sha256 are in
  `results/pipeline/detections/manifest.csv`, with per-query provenance in `results/pipeline/queries/meas_*.json`.
  Altogether 1,584,452 rows came back, and every exposure equals its `nsc_dr2.exposure.nmeas`.
- **Config.** `results/pipeline/config/pipeline.json` was frozen at `79693f3`: release = targets `406afe4` on
  lead-recovery, `mjd` = exposure start, and the find_orb epoch is MJD 56772 TT.
- **Code.** The files were produced at commit `bb0ceb4` (agent/comp-recovery), from a clean tree, on 2026-10-31
  (local time, EDT), on host PC2. Tools are heliolinx v0.0.3 C++ CLI and find_orb; see `results/pipeline/TOOLS.md`.
- **Intermediate data**, gitignored, under `~/dev/projects/asteroids/data/m1/pipeline/run/`:

  | File | sha256 |
  |---|---|
  | `dets.csv` | `8050cb14…` |
  | `pairdets.csv` | `c04721a8…` |
  | `LPsum.csv` | `c3f96bec…` |
  | `LPclust2det.csv` | `5e279c23…` |

  The full hashes are in RUN.md.

## Counts

- **Input rule** (ndet ≤ 5, deltamjd < 0.5): 1,584,452 rows came in and 39,753 were kept.
  - Kept rows by ndet: 38,680 (1), 829 (2), 190 (3), 39 (4), 15 (5).
  - No objectid lacked a match.
- **make_tracklets:** 28,513 pair-detections and 27,070 tracklets.
- **heliolinc:** 8,093 clusters. link_purify reduced them to **385 linkages, 5,482 detections**.
- **Nights per linkage:** 295 linkages span 3 nights, 71 span 4, and 19 span 5.
  - Detections per linkage run from 7 to 23 (median 14).
  - Arcs run from 1.94 to 3.97 d.
- **Detections from ndet > 1 objects:** 5 linked detections, in 5 linkages.
  This is the ruling-3 number: almost every linked detection is an ndet = 1 object.
- **heliolinx astromRMS:** median 0.073″, 99th percentile 0.25″, max 0.98″.
- **Quality checks:** no detection is in two linkages, and no linkage holds the same exposure twice.

## Run 1 (superseded before freezing, kept in `../run1-superseded/`)

Run 1 produced the **same 385 linkages, with identical membership and ids**. Its PSV obsTimes were up to 4.5 ms off:
`select_dets.py` wrote `dets.csv` with `%.12g`, which rounds MJD to 1e-7 d (8.6 ms). `check_contract.py` caught it
(4,930 rows outside 1 ms).

The fix is `%.15g`. Steps 2–4 were then re-run twice, once before and once after committing the fix, and both
re-runs produced byte-identical outputs. In the frozen PSV, the largest |obsTime − (mjd + 20 s)| is 0.49 ms, which is
the 1 ms rounding of the PSV.

## Reproduce one linkage end to end

Take `L00001`:

1. Find its rows: `grep '^L00001,' linkages.csv` gives the measids, and `grep '^L00001|' observations.psv` gives the
   ADES rows.
2. For each measid `c4d.<expnum>.<ccd>.<n>`, find its exposure through `expnum` in `exposures.csv`. Then read its
   row in `data/m1/pipeline/tap/meas_<exposure>.csv`, or re-fetch it with
   `SELECT ... FROM nsc_dr2.meas WHERE measid = '<measid>'` against Data Lab TAP.
3. Check the PSV row against the raw row:
   - ra and dec equal the raw values;
   - obsTime equals raw mjd + 20 s;
   - the object has ndet ≤ 5 and deltamjd < 0.5;
   - the detections fall on ≥ 3 distinct nights.

   `check_contract.py` does exactly this for all 5,482 rows.
4. To regenerate the whole set, run steps 1–4 of `results/pipeline/config/RUN.md` at `bb0ceb4`. They are
   deterministic: the four intermediate files and the three contract files come out byte-identical.
