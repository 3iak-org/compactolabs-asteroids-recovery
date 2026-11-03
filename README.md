# 76 candidate moving objects, most of them probably real, from sightings the Minor Planet Center had never linked: our asteroid pipeline's first run on one archival DECam field

We ran our own moving-object search over five nights of archival 2014 Dark Energy Camera data of
one field (NOIRLab Source Catalog DR2, RA 207.24°, Dec −11.43°, 22–26 April 2014). Of the 385
linkages it built, **76 match no known asteroid. In 74 of them the detections are ones the Minor
Planet Center held, as of its Isolated Tracklet File of 1 November 2026, as reported but never
linked to any object** (41 almost entirely so). Runs on shuffled data predict that only one or
two such linkages arise by chance, and an adversary's independent check, not adopted by the team,
predicted 66 of them into exposures and nights the linker never used and found matching
detections for 15, against about 0.25 expected by chance. So most of the 76 are probably real
moving objects, though none has yet been shown to be a single object. They are candidate
linkages ([H]): no orbit is confirmed by two independent fitters, because the
second fitter (OpenOrb) failed its calibration on these 2-day arcs, and nothing has been
submitted to the Minor Planet Center. One further unmatched linkage turned out to be the known
(2025 OG675), whose catalogue orbit was 282″ off in 2014.

The same run is the pipeline's calibration against the known asteroids in the field:

| quantity | result | target, set before the full run | |
|---|---|---|---|
| Completeness: known asteroids recovered / 301 detectable in principle | 270 / 301 = 0.897 | ≥ 0.80 | met |
| Linking efficiency: recovered / 271 actually present in the catalogue | 270 / 271 = 0.996 | ≥ 0.90 | met |
| Strict purity: linkages that are wholly one known asteroid / all 385 | 302 / 385 = 0.784 (303 / 385 = 0.787 once one more is identified) | ≥ 0.95 | **missed**: the 76 candidate linkages count as impure under the strict rule |
| Mislinks: linkages mixing two known asteroids | 0 / 385 | ≤ 0.02 (reported) | within |
| Orbits: recovered objects with a converged find_orb least-squares fit | 269 / 270 | ≥ 0.90 (reported) | met |

This repository holds what that result needs: the linkages, the known-object truth set, the
scores, the Minor Planet Center matches, the reviews, and the code to check them.

**The full story, with the reviews, is the lab-notebook entry:
https://labs.compacto.land/results/asteroids-recovering-known-asteroids/**

## Prior work

Archival linking is a crowded field. The B612 Asteroid Institute has run all of NSC DR2 through
THOR; Rubin's linker heliolinx (HelioLinC3D), which we used, has found objects in survey archives;
and the MPC accepts tens of thousands of links between its own isolated tracklets every year
(`literature/landscape.md`). This is a calibration of our pipeline against known objects, not a new
method. Archival linking cannot earn discovery credit under the MPC's rules
(`findings/can-archival-linking-earn-us-discovery-credit.md`).

## What is in each folder

- `findings/does-our-pipeline-recover-the-known-asteroids.md` is **the authority**: every number
  above, with its evidence label and what would make it wrong. It starts with a post-merge
  erratum (the numbered-object flat-file extract behind its §7 was truncated; the corrected recall
  is 96%, not 2%; no score changes) and the table of revisions made after review.
- `master-plan/asteroids.md`: the programme plan. "Milestone 1 targets" holds the targets as
  committed and, under them, the erratum: they were set before the full run and before any output
  was compared with the truth, but not before a truth-free trial run on part of the field existed.
  "Standing rules for every milestone" is what milestone 1 taught about orbit claims.
  `master-plan/milestone-1.md` is the execution log.
- `results/pipeline/`: the field and exposures (`field/F1-…/`), the frozen ADQL provenance
  (`queries/meas_*.json`, `detections/manifest.csv` with the sha256 of every raw pull), the
  configuration (`config/`), **the linkages** (`linkages/linkages.csv`, `observations.psv`, and the
  0.1″-floored `observations_floor0.1.psv`), and both find_orb runs (`orbits/`, the registered run;
  `orbits_floor0.1/`, with find_orb's raw `elements.txt` for all 385).
- `results/truth/F1/`: the known-object truth set from JPL (`predicted.csv`, `ephemerides.csv`,
  `labels.csv`, `denominator.csv`), the stage-by-stage attribution of the 301, the classification
  of all 385 linkages (`linkage_classification_r2.csv`, after review), the MPC matches, and the
  orbit comparison and timing inputs. `results/truth/*.txt|jsonl|csv`: request logs and the sha256
  of every MPC file used.
- `results/null/`: the shuffled-data runs that estimate the linker's false-alarm rate.
- `search/`: the code, in three parts (`pipeline/`, `truth/`, `null/`).
- `verify/`: the second orbit implementation (OpenOrb), its pre-committed criterion
  (`CRITERION.md`), validation and comparison.
- `referee/recovery.md` and `referee/recovery/`: the referee's report and its independent re-scoring
  code. `adversary/recovery.md` and `adversary/{labels,orbits,residue,known}/`: the adversary's
  report and its four strands, including the identification of (2025 OG675) and the OpenOrb
  coverage test.
- `literature/`: prior work and the discovery-credit rules.

Paths inside the documents are the lab repository's paths, kept unchanged here.

## How to run the checks

The checks need only `python3` (3.10 or later) and the standard library, with no network. From the
repository root:

1. **Checksums.** The linkages, observations and floored orbit files match the sha256 recorded when
   they were frozen:

   ```sh
   printf "%s  %s\n" a16989890843398c4a68193bfd9708daf31cb8e4c7f3aa8029fdc134cdce0cfb results/pipeline/linkages/linkages.csv 0409e1dd25913742ad91abcf89e75eb52b56a801ca5cdaf75a5067feeb1bdbcf results/pipeline/linkages/observations.psv a997fcab099d0ce066653a74664930bc7c5f42eeebdc5f519bb1675f2ec4d121 results/pipeline/linkages/observations_floor0.1.psv a8015a28d76bedb82758843625dbdd9358aa80b8f957b631348093b586be9017 results/pipeline/orbits_floor0.1/findorb.csv | sha256sum -c -
   ```

2. **Rescore.** Every score in the table, recomputed from `linkages.csv` and the truth labels with
   code written for this repository (it shares nothing with `search/`): the denominators
   354 / 301 / 245, 270 recovered, 302 / 385 pure, 303 / 385 with (2025 OG675), 0 mislinks, 77
   linkages with no known-object detection, 269 / 270 converged orbits in both find_orb runs, and
   the shuffled-data rates. The 271 "detectable" flag needs the raw catalogue pull, so it is read
   from `results/truth/F1/stage_attribution_delta0.5.csv`, not recomputed. Save the block as
   `rescore.py` and run `python3 rescore.py`; it prints each quantity and exits 1 on any mismatch.

```python rescore
import csv, statistics as st, sys
from collections import Counter, defaultdict
R = lambda p: list(csv.DictReader(open(p)))
T = 'results/truth/F1/'
night = {r['expnum']: r['night'] for r in R('results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv')}
lab = {r['measid']: r['designation'] for r in R(T + 'labels.csv')}
den = R(T + 'denominator.csv'); D05 = {r['designation'] for r in den if r['in_delta0.5'] == 'True'}
det = {r['designation'] for r in R(T + 'stage_attribution_delta0.5.csv') if r['detectable_2arcsec'] == 'True'}
lk = defaultdict(list)
for r in R('results/pipeline/linkages/linkages.csv'):
    lk[r['linkage_id']].append((lab.get(r['measid']), night[r['measid'].split('.')[1]]))
rec, rec_link, cls = set(), {}, Counter()
for k, ds in lk.items():
    names = {d for d, _ in ds if d}
    cls['pure' if names and all(d for d, _ in ds) and len(names) == 1 else
        'none' if not names else 'mixed>=2' if len(names) >= 2 else 'known+unlabelled'] += 1
    for o, c in Counter(d for d, _ in ds if d).items():
        if c / len(ds) >= 0.9 and len({n for d, n in ds if d == o}) >= 3:
            rec.add(o); rec_link[o] = k
rD = rec & D05
l347 = {r['measid'] for r in R(T + 'r2_L00347_2025OG675_matches.csv')}
l347_ok = all(lab.get(m) is None for m in l347) and {m for m in l347} <= {r['measid'] for r in R('results/pipeline/linkages/linkages.csv') if r['linkage_id'] == 'L00347'}
def orbits(run):
    f = {r['linkage_id']: r for r in R(f'results/pipeline/{run}/findorb.csv')}
    ok = [o for o in rD if f[rec_link[o]]['converged'] == '1' and f[rec_link[o]]['sigmas_avail'] == '1' and f[rec_link[o]]['fo_mode'].startswith('least-squares')]
    return len(ok)
nul = R('results/null/null_counts.csv')
ms = {fam: [int(r['unlabelled_linkages']) for r in nul if r['family'] == fam] for fam in ('perm', 'sky')}
out = dict(denominators=(len(den), len(D05), sum(r['in_delta1.0'] == 'True' for r in den)),
           completeness=(len(rD), len(D05)), efficiency=(len(rD & det), len(det)),
           linkages=len(lk), classes=dict(cls), second_score=(cls['pure'] + l347_ok, len(lk)),
           orbits=(orbits('orbits'), orbits('orbits_floor0.1'), len(rD)),
           null_perm=(len(ms['perm']), round(st.mean(ms['perm']), 1), round(st.stdev(ms['perm']), 1)),
           null_sky=(len(ms['sky']), round(st.mean(ms['sky']), 1), round(st.stdev(ms['sky']), 1)),
           missed=sorted(det - rec))
for k, v in out.items(): print(f'{k:13s} {v}')
want = dict(denominators=(354, 301, 245), completeness=(270, 301), efficiency=(270, 271), linkages=385,
            classes={'pure': 302, 'none': 77, 'known+unlabelled': 6}, second_score=(303, 385),
            orbits=(269, 269, 270), null_perm=(10, 0.9, 0.9), null_sky=(10, 0.5, 0.7), missed=['(2014 HB455)'])
bad = [k for k in want if out[k] != want[k]]
print('mismatches:', bad or 'none'); sys.exit(1 if bad else 0)
```

3. **The classification after review** (302 pure known, 3 known plus one outlier detection, 3 known
   plus foreign detections, 1 known via the MPC, 76 residue) and the residue's matches to the MPC's
   unidentified tracklets (41 of the 76 with ≥ 90% of their detections matched, 74 with at least
   one):

```python classes
import csv, sys
from collections import Counter
c = list(csv.DictReader(open('results/truth/F1/linkage_classification_r2.csv')))
n = Counter(r['class_r2'] for r in c); res = [r for r in c if r['class_r2'] == 'residue']
f = [float(r['itf_det_frac'] or 0) for r in res]
got = (dict(n), len(res), sum(x >= 0.9 for x in f), sum(x > 0 for x in f))
print(got)
want = ({'pure_known': 302, 'residue': 76, 'known_with_outlier_detection': 3, 'mislink_known_plus_other': 3, 'known_via_MPC (2025 OG675)': 1}, 76, 41, 74)
sys.exit(0 if got == want else 1)
```

4. **The floored observations** are the frozen ones with 0.1″ added in quadrature to the stated
   errors, and nothing else changed:

```python floor
import math, sys
a = [l.rstrip('\n') for l in open('results/pipeline/linkages/observations.psv')]
b = [l.rstrip('\n') for l in open('results/pipeline/linkages/observations_floor0.1.psv')]
h = next(i for i, l in enumerate(a) if l.startswith('trkSub')); cols = [x.strip() for x in a[h].split('|')]
assert a[:h + 1] == b[:h + 1] and len(a) == len(b)
bad = 0
for x, y in zip(a[h + 1:], b[h + 1:]):
    x = [v.strip() for v in x.split('|')]; y = [v.strip() for v in y.split('|')]
    for i, c in enumerate(cols):
        if c in ('rmsRA', 'rmsDec'):
            bad += abs(float(y[i]) - math.hypot(float(x[i]), 0.1)) > 6e-5
        else:
            bad += x[i] != y[i]
print('rows', len(a) - h - 1, 'mismatched fields', bad); sys.exit(1 if bad else 0)
```

The referee's own scorer, `referee/recovery/rescore.py`, needs the raw pull and gives the same
numbers (`referee/recovery/out/rescore.json`).

### Re-running the orbits (not part of the automatic checks)

find_orb's floored run takes about 40 s and reproduces `results/pipeline/orbits_floor0.1/findorb.csv`
(sha256 `a8015a28…9017`) and `findorb_covar.jsonl` (`266c9998…cda19`) byte for byte. It needs the
pinned build: conda-forge `findorb` 0.0.20251104 (`h05d633b_0`, find_orb commit 8ac1a849) with
JPL DE440, set up as in `results/pipeline/TOOLS.md` and `results/pipeline/config/findorb/README.md`.
`search/pipeline/fit_orbits.py` expects that environment at a fixed path (`ENV` near its top); edit
that one line, then:

```sh
python search/pipeline/fit_orbits.py --config results/pipeline/config/pipeline.json --psv results/pipeline/linkages/observations_floor0.1.psv --summary results/pipeline/linkages/linkage_summary.csv --out out_floor
sha256sum out_floor/findorb.csv out_floor/findorb_covar.jsonl
```

OpenOrb (the second implementation) is built from source with one patch; see `verify/TOOLS.md` and
`verify/setup_env.sh`.

### Re-fetching the catalogue data

The raw catalogue pull (23 exposures, 1,584,452 rows) is not included. Each exposure's exact ADQL
is in `search/pipeline/queries/meas_<exposure>.adql`. Run each against the Astro Data Lab TAP
service (`https://datalab.noirlab.edu/tap/sync`, anonymous) and compare with the row counts and
sha256 in `results/pipeline/detections/manifest.csv`. One pull re-fetched on 2026-11-01 was
byte-identical. The MPC's isolated tracklet file is a rolling file and cannot be re-fetched
identically; the sha256 of the copies used are in `results/truth/mpc_sources.txt` and
`mpc_extract_sha256.txt`.

## Status

Every one of the 76 is a candidate linkage [H]. The Isolated Tracklet File confirms that their
detections are real reported moving-object sightings, unidentified as of the 2026-11-01 file; it
does not confirm the links between them, and 35 of the 76 have a night it cannot confirm, mostly
because the file holds almost nothing from the survey's last two nights (never reported, or
identified since). Confirming an orbit needs a second independent fitter that
works on 2-day arcs, which milestone 1 did not have. The known-object checks reach catalogued
asteroids predicted brighter than V ≈ 23.5 whose 2014 ephemeris is within about 1°. The targets
were blind to the truth set but not to the linker's output volume on part of the field. One
field, five nights, 40 s exposures; nothing is said about other fields or comets. Nothing has been
submitted to the Minor Planet Center or anyone else.

Exported from the lab repository at a pinned commit; see `PROVENANCE.md`.
