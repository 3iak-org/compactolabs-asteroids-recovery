# Tools used by astro-truth (truth set, screening, scoring)

Python: `~/dev/projects/asteroids/.venv/bin/python` (3.12.3), run with `-I`.
Libraries (from the shared venv, versions as of 2026-10-31): astropy 8.0.2, astroquery 0.4.11, pyvo 1.9.1,
numpy / scipy / pandas / skyfield as installed by tools/astro/setup.sh (see requirements.txt).

Project-local env `.envs/truth/py` (python3.12 venv, gitignored): pypdf (reading the NSC DR2 paper), later difi.

Services, all read-only, one request at a time, User-Agent `asteroids-m1/truth (research; contact via repo)`:
- Astro Data Lab TAP, anonymous: `https://datalab.noirlab.edu/tap` (tables nsc_dr2.exposure / chip / meas).
- JPL SSD `sb_ident.api` v1.1 (2021 Dec), `horizons.api`, `sbdb.api`; cached on disk by sha256(URL) in
  `data/m1/truth/cache/`; every attempt (status, seconds) in `data/m1/truth/cache/request_log.jsonl`
  (a copy of the relevant lines is committed under `results/truth/`).
- MPC `get-obs` (Phase 2).

Own code (`search/truth/`): jplclient.py (polite cached client, flock so one JPL request at a time across processes),
sbident.py, nsc.py, footprint.py.

## Added 2026-11-01
- difi: PyPI `difi` 2.0.0 imports `quivr`, `ray` and `adam_core` that it does not declare (packaging defect), so it does not
  import in `.envs/truth/py` without installing adam_core. `difi` **1.1** (the pandas implementation, last 1.x on PyPI) is
  installed in `.envs/truth/difi1` (python 3.12, pandas 3.1.0, numpy 2.5.4) and is the scorer unless 2.0.0 is made to work.
  Quivr 0.8.1 / ray 2.59.0 are installed in `.envs/truth/py` from the failed attempt; harmless, unused.
- Horizons client `horizons.py` (TLIST in UTC JD, returns rows in chronological order, not request order).
- difi 1.1 under pandas 3.x: its column check rejects pandas' new string dtype; cast `truth`/`obs_id`/`linkage_id` to `object`
  (`.astype(object)`) before calling. Smoke test on the F1 labels (min_obs=6): 680 truths, 473 findable by min-obs alone.
