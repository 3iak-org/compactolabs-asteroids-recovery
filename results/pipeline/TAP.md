# Astro Data Lab TAP: limits as measured (2026-10-31, anonymous)

The endpoint is `https://datalab.noirlab.edu/tap/{sync,async}` (the VOSI capabilities advertise
`http://datalab.noirlab.edu/ivoa-dal/tap/`). Helper: `search/pipeline/tap.py`. It caches each result, makes one
request at a time, and records UTC time, row count and sha256 per query.

| What | Measured | Evidence |
|---|---|---|
| Sync row cap | **None hit at 412,116 rows**: all of `nsc_dr2.exposure` (exposure, mjd) returned in 5.8 s | `queries/taplimit_exposure_all.json` |
| MAXREC | **Returns MAXREC + 1 rows, with no OVERFLOW flag.** MAXREC=1000 gave 1,001 CSV rows; MAXREC=5 gave a VOTable with `TableRows=6` and `QUERY_STATUS=OK`. Never use MAXREC as a completeness guard; compare row counts against an independent COUNT | `queries/taplimit_maxrec1000.json`; VOTable check run by hand |
| `meas` by exposure | **Indexed**: about 70k rows per exposure in 4–15 s; joining to `object` on `objectid = id` adds about 5–10 s | `queries/g1_*.json`, `g1s_*.json` |
| Async | Works, but **`PHASE=RUN` on job creation is ignored**: the job sits in PENDING. It must be started with a separate `POST <job>/phase PHASE=RUN`. Job `executionDuration` = 3600 s; destruction 7 days after creation | `queries/taplimit_async_small.json`; one stray PENDING job (gtjpjhonxsvyx0gr) was aborted |
| Sync timeout | **Not measured.** The longest sync query was 15 s. I did not probe with a heavy query, to stay polite. Data Lab's client docs expose a configurable sync timeout (`set_timeout_request`) but give no number [L, read: datalab.noirlab.edu/docs/manual/_sources/.../QueryClient.rst.txt] | none |
| Documentation of limits | No row-cap or timeout statement found in the Data Lab docs | landscape.md also lists "Data Lab query limits" under *Could not establish* |

Archive metadata (programme ids) comes from the NOIRLab Astro Data Archive, `https://astroarchive.noirlab.edu/api/adv_search/find/`
(POST JSON; `caldat`, `proc_type=instcal`, `prod_type=image`; one request per night). This is not a JPL or MPC
service. Responses are cached in `data/m1/pipeline/archive/`, with provenance in `queries/archive_*.json`.

**Phase-2 sizing:** F1 is 23 exposures × about 70k rows ≈ 1.6 M `meas` rows, roughly 23 sync queries of 5–15 s
each. Sync is fine.
