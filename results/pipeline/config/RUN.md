# RUN.md: how to re-run the pipeline

Status 2026-10-31: **RELEASED** on F1 (lead-recovery ticket tmvx30h0h16r2). The config below was frozen and pushed
before step 1. Steps 1–4 are done and the linkage files are frozen (`results/pipeline/linkages/README.md`). Steps 5–6
are recorded in `results/pipeline/orbits/README.md`.

Frozen config commit: `79693f3c0d272669aa216bdf7d6ec35ec2ca9b47` (field F1-c4d-2014apr-207.24-11.43; release = targets 406afe4 on lead-recovery, ticket tmvx30h0h16r2; mjd = exposure start; find_orb epoch MJD 56772 TT)
Python: `~/dev/projects/asteroids/.venv/bin/python` (written `$P` below). Tools are in
`~/dev/projects/asteroids/.envs/pipeline/`; see `results/pipeline/TOOLS.md`.

1. Detections: `$P search/pipeline/fetch_field.py --config results/pipeline/config/pipeline.json --execute`
   → `results/pipeline/detections/manifest.csv`. Each exposure's rows must equal its nmeas.
2. Input rule: `$P search/pipeline/select_dets.py --config results/pipeline/config/pipeline.json --exposures results/pipeline/field/<field>/exposures.csv --meas data/m1/pipeline/tap/meas_*.csv --out data/m1/pipeline/run`
3. Tracklets, linking and purification: `$P search/pipeline/run_link.py --config results/pipeline/config/pipeline.json --run data/m1/pipeline/run`
4. Contract files and certificate: `$P search/pipeline/write_linkages.py --run data/m1/pipeline/run --out results/pipeline/linkages`
   then check them against the raw pulls: `$P search/pipeline/check_contract.py --linkages results/pipeline/linkages --exposures results/pipeline/field/<field>/exposures.csv --meas data/m1/pipeline/tap/meas_<each F1 exposure>.csv > results/pipeline/linkages/check_contract.json` (must exit 0)
5. Orbits: `$P search/pipeline/fit_orbits.py --config results/pipeline/config/pipeline.json --psv results/pipeline/linkages/observations.psv --summary results/pipeline/linkages/linkage_summary.csv --out results/pipeline/orbits`
6. Orbit certificate: `$P search/pipeline/check_orbits.py --orbits results/pipeline/orbits/findorb.csv --psv results/pipeline/linkages/observations.psv --out results/pipeline/orbits/check.csv`

Paths in steps 2–3 are relative to `~/dev/projects/asteroids/`. No linkage is dropped after step 3;
flags only.

## Known tool defect: find_orb (`fo`) on a multi-object ADES PSV

`results/pipeline/linkages/observations.psv` stays one multi-object file, because that is the interface. But fo
(conda-forge findorb 0.0.20251104, find_orb 8ac1a849) does not fit such a file reliably. In the 274-linkage
prep file, every object after the 54th failed ("This shows very little motion and is probably a star … not
enough observations"), with or without `-N`. A 175-object subset aborted in `snprintf_append`. The same
linkages fit normally one per file, and the cause was not found.

`fit_orbits.py` therefore writes a single-linkage PSV for each fit: the same header and that linkage's rows
verbatim. Anyone re-running a fit by hand must do the same:
- split out the linkage;
- copy `results/pipeline/config/findorb/environ.dat` (MAX_SR_ORBITS=1) into the config dir;
- run `fo <one.psv> -V -i -j -N <id> -tE mjd<epoch> -O <dir>`;
- check `# Sigmas avail: 1` in elements.txt.

Run with fo's defaults instead, and statistical ranging is chosen for about half of 3–5-night linkages
(`config/findorb/README.md`).

## The F1 run (2026-10-31)

Steps 2–4 ran from code commit `bb0ceb4` on a clean tree. A run from the uncommitted fix gave byte-identical files. Intermediate sha256:

    8050cb149ec3a3c667d3064c456fb4e6f61ec987c75d03460f0659f935d7a003  data/m1/pipeline/run/dets.csv
    c04721a86199bb9297605012210cefc060f3850c122899a531dd3a024d6fb9a8  data/m1/pipeline/run/pairdets.csv
    c3f96bece8d9870c3850284e99b90041f270f83d7472b6da41f9764c05d89f19  data/m1/pipeline/run/LPsum.csv
    5e279c232b5e98b40727132e95110e0a657cd3f9a3a7aeb3797acd3ba8522d8a  data/m1/pipeline/run/LPclust2det.csv

Run 1 (at `79693f3`) linked the same 385 sets, with identical ids. Its obsTimes were rounded to 1e-7 d, because
`dets.csv` was written at `%.12g`. `check_contract.py` caught this and run 1 was superseded before anything was
frozen. Its counts are in `results/pipeline/run1-superseded/`.

Steps 5–6 ran 2026-11-01 00:38 UTC at `07ebb0e`. 377 of the 385 fits converged by least squares. `check_orbits.py`
found 0 mismatches. See `results/pipeline/orbits/README.md`.

## Known limitation: ADES `band` for DECam VR (noted 2026-10-31 at lead-recovery's request; the file is NOT changed)

`pipeline.json` `band_map` writes DECam's VR filter as ADES `band=V`. VR is a broad filter, and no ADES band code
matches it exactly. Its offset from V has been estimated at about −0.13 mag (astro-truth's assumption, recorded in
the milestone-1 targets). So the `mag` values in `results/pipeline/linkages/observations.psv` are NSC VR `mag_auto`
written under the label V.

This does not affect astrometry, linking or orbits: find_orb's fit does not use magnitudes. It does matter for any
photometric use, such as H magnitudes or anything outward-facing. The frozen PSV (sha256 `0409e1dd…`) stays as it
is. Any later re-export should choose the band code deliberately.
