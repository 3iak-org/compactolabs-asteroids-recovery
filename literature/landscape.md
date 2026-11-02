# Landscape: archival moving-object linking. Who, with what, on what data, under what terms

Literature scout `lit-landscape`, 2026-10-31. Phase 0 scoping. No data were searched or downloaded.
The only network actions were reading documentation pages and abstracts, GitHub/PyPI/conda API
metadata, and `curl -I` header checks of MPC files.

**How this was read.** Five reader passes (MPC/JPL, tools, surveys ×2, state of the art) fetched
every page cited here on 2026-10-31. Their full notes, one sourced bullet per fact, are in
[`landscape-notes/`](landscape-notes/). This file is the synthesis. The scout re-fetched the
load-bearing sources itself the same day: the MPC Oct-2026 and Dec-2025 newsletters, the ITF
ReadMe and file headers, Holman et al. 2018 (arXiv and AJ abstracts), Rodríguez et al. 2024
results, and the Rubin data policy.

Tags: **[L, read 2026-10-31]** means the page was fetched and read today; "(abstract)" means only
the abstract was read, not the paper. **[L, cited by X]** means it was only mentioned by a page that
was read. **[HEAD]** means an HTTP header check. Anything else is marked *open*.

---

## Answer

Archival linking is a crowded field. None of the obvious stores is untouched. The MPC's
Isolated Tracklet File (ITF) still exists, and it has been mined continuously for years: the MPC
accepted 58,116 ITF-to-ITF linkages (new objects) in 2025 alone, most from a handful of
individuals. The NOIRLab Source Catalog DR2 has already been run end to end through THOR by the B612
Asteroid Institute: 1.7 billion detections and 27,500 claimed candidates, with no published count of
how many the MPC accepted. ZTF, Pan-STARRS, ATLAS, Catalina and NEOWISE each have their own moving-object
pipeline that reports to the MPC. The surveys' own documentation does describe what those pipelines
miss: single-night objects, sub-threshold detections, speed and motion limits, and cadences not
designed for asteroids. Those gaps are where any residue would be.

**Recommendation for the first milestone, recovering known asteroids end to end:**

- **Data: NSC DR2 `nsc_dr2.meas` via Astro Data Lab TAP, restricted to a few DECam (W84) nights in
  one field that has same-night repeats.** Query access is anonymous. Every row carries MJD, RA,
  Dec, errors and magnitude. Depth is about 23 mag. It is the archive the best-documented prior run
  (THOR) used, so results can be compared.
- **Fallback or cross-check: the Catalina Sky Survey PDS bundle.** It has 4 exposures per field per
  night, public per-field transient (`.tran`) and moving-detection (`.dets`) tables, and is updated
  to 2026.
- **Known-object truth:** JPL `sb_ident` per exposure (MPC code W84), with Horizons/SBDB for the
  reference orbits. Use MPC `get-obs` to confirm that each recovered tracklet's observations are
  already in the MPC.
- **Linking:** `heliolinx` (HelioLinC3D). It is BSD-3, on conda-forge and PyPI, and is Rubin's
  production linker. Score completeness and purity against the truth set with `difi` (BSD-3, PyPI).
- **Orbits, two implementations:**
  - **find_orb** in least-squares mode (C++, GPL-2.0, conda-forge `findorb`).
  - **OpenOrb** in statistical-ranging/MCMC mode (Fortran, GPL-3.0, `pyoorb` wheels).
  - They share no code and use different methods; both reading JPL DE files is acceptable.
  - Do **not** pair any two of find_orb, OrbFit, layup and adam_core as the [C] pair. They are
    separate code, but all are least-squares differential correctors.

That milestone produces only [K] results by construction, and that is the point: it proves the
pipeline.

**What would make this wrong:**
- NSC DR2 `meas` may hold only detections assigned to objects, or have too few same-night repeats
  in a small field. Both are *open*; check them in the first, small query.
- `sb_ident` may time out for 2013–2019 epochs. Its documentation warns about epochs "more than a
  decade in the past".
- find_orb's ranging mode may be the one the team ends up using. Then the method is no longer
  independent of OpenOrb.

**For anything beyond known-object recovery:**
- New-object claims from NSC DR2 or the ITF start with a heavy prior that the object is known, or is
  sitting unpublished in someone else's queue.
- The cleanest documented gaps in public data are NEOWISE's (details in Q3).
- Gaia DR4 (2 Dec 2026) is the newest large public release.
- Rubin data are closed to this team unless someone is a US/Chile data-rights holder.

---

## Q1. The MPC and JPL

### The Isolated Tracklet File (ITF)

- **It exists, as a flat file and as a database status.**
  - File: `https://minorplanetcenter.net/iau/ITF/itf.txt.gz`.
  - Header check: `Content-Length: 131057461`, `Last-Modified: Sat, 31 Oct 2026 16:26:35 GMT`.
    [HEAD, 2026-10-31; re-checked by the scout]
  - The MPC's operations docs link it ("The Isolated Tracklet File (ITF) containing Isolated
    Tracklets can be downloaded from here"). [L, read 2026-10-31,
    https://docs.minorplanetcenter.net/mpc-ops-docs/identifications/]
  - In the new database the ITF is a status flag in the main observation table: `obs_sbn`
    "Contains observations associated with designated objects and observations associated with the
    Isolated Tracklet File (ITF)", and `status` = "I for ITF observations". [L, read 2026-10-31,
    https://minorplanetcenter.net/mpcops/documentation/replicated-tables-schema/ ;
    https://minorplanetcenter.net/mpcops/documentation/obs-sbn/]
- **What it contains.** The ReadMe is dated "2015 October 22". It says the file holds "observations
  submitted to the MPC that were passed through several procedures but that failed to produce
  verifiable linkages to known objects", and warns that the file "also contains repeats (both exact
  and near) of observations that have already been extracted and published". The format is MPC
  80-column. [L, read 2026-10-31, https://www.minorplanetcenter.net/iau/ITF/ReadMe.txt; re-read by
  the scout]
- **Size: not established.** The figures disagree:
  - 2018: "about fourteen million observations grouped into nearly four million tracklets". [L, read
    2026-10-31, https://arxiv.org/abs/1805.02638 (full text via alphaxiv)]
  - The SBN status page lists `isolated_tracklets: 50791164` rows in the legacy MariaDB, unit not
    stated. [L, read 2026-10-31, https://sbnmpc.astro.umd.edu/MPC_database/statusDB.shtml]
  - Scout's arithmetic: 131 MB gzipped, at the MPC's own "roughly 20%" compression ratio, is
    about 650 MB, or about 8 M 80-column lines. This is *not established*.
  - The Dec-2025 newsletter's "including 9.5 million observations in the ITF" sits in a paragraph
    about the year's submissions ("46.9 million were published or sent to the ITF"). The scout
    reads it as a 2025 inflow, not the file's total. [L, read 2026-10-31,
    https://buttondown.com/MPC_newsletter/archive/newsletter-december-2025/]
- **Update cadence: not documented.** The Last-Modified time was today.
- **Access terms.**
  - Flat file: the MPCAT-OBS terms apply: "any use of these data, or of data derived from these
    data, requires you to maintain the reference information". [L, read 2026-10-31,
    https://minorplanetcenter.net/iau/ECS/MPCAT-OBS/MPCAT-OBS.html]
  - Database replica: much heavier. Roughly 32–48 GB RAM and a 4 TB SSD, online 24/7, initial sync
    within 3 days, licensed for "internal use only", requested by e-mail to SBN. Not appropriate
    for this team. [L, read 2026-10-31,
    https://sbnmpc.astro.umd.edu/MPC_database/replication-info.shtml]
- **Linkage submission rules.**
  - A new ITF-to-ITF object needs at least 3 nights over an arc of at least 3 days.
  - The pipeline handles about 1,000 linkages a day, and batches of 100 or fewer are asked for.
  - [L, read 2026-10-31, https://docs.minorplanetcenter.net/mpc-ops-docs/identifications/ ; …/acceptance-criteria/]
  - The ReadMe adds: "It is incumbent on those suggesting linkages to verify whether the linkage is
    already known."
- **How much it has been mined: heavily and continuously.**

  MPC accepted linkages per year, from the yearly statistics pages:

  | Year | ITF-ITF (new objects) | ITF-DES (added to known objects) |
  |---|---|---|
  | 2021 | 100,569 | 93,739 |
  | 2022 | 89,834 | 77,619 |
  | 2023 | 66,533 | 44,169 |
  | 2024 | 79,251 | 45,781 |
  | 2025 | 58,116 | 49,986 |

  [L, read 2026-10-31, https://minorplanetcenter.net/mpcops/documentation/identifications/stats/2021/ … /2025/]

  - 2025's top ITF-ITF contributors: A. Doppler 31,708; P. VanWylen 6,997; B. Engebreth 2,955;
    R. Weryk 2,932. [L, read 2026-10-31,
    https://buttondown.com/MPC_newsletter/archive/newsletter-december-2025/]
  - Holman et al. 2018 (HelioLinC) ran on the ITF:
    - The published AJ abstract says "establishing orbits for more than 200,000 new minor planets".
      [L, read 2026-10-31 (abstract), https://iopscience.iop.org/article/10.3847/1538-3881/aad69a]
    - arXiv v1 says "∼41,000". [L, read 2026-10-31 (abstract), https://arxiv.org/abs/1805.02638]
    - The scout re-read both. The gap and the MPC acceptance count are *open*.
  - Rodríguez, Gronchi, Baù & Jedicke 2024, on the Pan-STARRS F51 part of the ITF:
    - 3,760,777 observations in 1,072,171 tracklets gave 4,135 least-squares orbits.
    - Only a small fraction met MPC criteria; "only 112 had not already been identified"; "107
      were accepted by the MPC as new designations".
    - [L, read 2026-10-31 (results section), https://arxiv.org/html/2401.01202v1; re-read by the scout]
    - That is the clearest measured yield on the ITF: 2.6% of orbits became new designations.
  - B612 said in 2022 it was "currently working on incorporating" the ITF. The only trace found
    is "J. Moeyens" with 14 ITF-ITF linkages in 2024. [L, read 2026-10-31,
    https://b612foundation.org/?p=29069 ; …/identifications/stats/2024/]
  - There is a Zooniverse citizen-science ITF project, "Asteroid Connect". [L, read 2026-10-31,
    https://www.zooniverse.org/projects/06r2d206/asteroid-connect/about/research]

### Other MPC products for known-object checks

- **Flat files** [HEAD, 2026-10-31; descriptions from https://minorplanetcenter.net/data, read 2026-10-31]:

  | File | Size | Last-Modified | Notes |
  |---|---|---|---|
  | `MPCORB.DAT` | 320 MB (94 MB gz) | today | daily |
  | `mpcorb_extended.json.gz` | 183 MB | today | |
  | `NumObs.txt.gz` | 9.1 GB | 2026-06-03 | |
  | `UnnObs.txt.gz` | 456 MB | 2026-06-03 | |
  | `CmtObs.txt.gz` | 25 MB | | |
  | `obscodes_extended.json.gz` | 78 kB | | |

  - **The observation flat files lag by months.** The MPCAT-OBS page says the main files are
    complete through "the 2026 APR. 14 batch". [L, read 2026-10-31,
    https://minorplanetcenter.net/iau/ECS/MPCAT-OBS/MPCAT-OBS.html] For current observations, use
    the API.
- **APIs** (base `https://data.minorplanetcenter.net/api/`; 14 listed) [L, read 2026-10-31,
  https://docs.minorplanetcenter.net/mpc-ops-docs/apis/]:
  - `get-obs`: one designation per call; ADES XML, 80-column or dicts.
  - `query-identifier`: up to 100 designations.
  - `get-orb`: single object, with covariance.
  - `obscodes`.
  - `mpecs`.
  - `wamo`: submission status; "Astrometry will be suppressed for unpublished observations".
  - **No rate limits or licence are stated on any MPC API page read.**
- **MPC Explorer** (https://data.minorplanetcenter.net/explorer/) "is considered a replacement for
  db_search". [L, read 2026-10-31,
  https://buttondown.com/MPC_newsletter/archive/newsletter-august-2025/]
- **MPChecker:**
  - Radius 5–300′, default limit V=20.
  - It has a CPU limit and is not meant for checking many fields.
  - **This makes it unsuitable as the bulk known-object check.** Use JPL `sb_ident` instead.
  - [L, read 2026-10-31, https://minorplanetcenter.net/cgi-bin/checkmp.cgi]
- **NEOCP:** listings "are not to be promulgated via any medium". [L, read 2026-10-31,
  https://minorplanetcenter.net/iau/NEO/toconfirm_tabular.html]

### JPL

- **Fair use, across all JPL small-body APIs.**
  - "You agree to submit only one API request at a time (no simultaneous requests)".
  - Automated clients must send an application-specific User-Agent.
  - Heavy users may be throttled.
  - [L, read 2026-10-31, https://ssd-api.jpl.nasa.gov/]
  - **This governs any per-exposure loop. Run it serially, with backoff.**
- **`sb_ident.api`** (v1.1): "finding known small bodies contained within a specified field of view".
  - Input: an MPC site code (topocentric; "never 500") plus `obs-time`; the field as edges or
    centre ± half-widths.
  - Method: a two-body first pass, with an optional n-body refinement.
  - Queries for epochs "more than a decade in the past" may time out; JPL's advice is to split them
    with SBDB filters.
  - [L, read 2026-10-31, https://ssd-api.jpl.nasa.gov/doc/sb_ident.html]
- **`sbdb.api`:** one object, with optional covariance and discovery sections. **`sbdb_query.api`:**
  field selection plus constraints. [L, read 2026-10-31, https://ssd-api.jpl.nasa.gov/doc/sbdb.html ;
  …/sbdb_query.html]
- **Horizons API:**
  - Up to 10,000 discrete times per request.
  - Some errors still return HTTP 200, so check the response body.
  - [L, read 2026-10-31, https://ssd-api.jpl.nasa.gov/doc/horizons.html]

### Formats (as of 2026-10-31, re-read by the scout)

- "The IAU Astrometric Data Exchange Standard (ADES) is the preferred format". The MPC1992
  80-column format "may also be submitted". [L, read 2026-10-31,
  https://docs.minorplanetcenter.net/mpc-ops-docs/astrometry/reporting-observations/]
- **ADES v2017 is being retired.** "Starting December 30, 2026 (60 days from now), the MPC will
  accept only ADES v2022 submissions." Also: "Please note that we will continue to accept
  observations in the legacy MPC-1992 format". [L, read 2026-10-31,
  https://buttondown.com/MPC_newsletter/archive/newsletter-october-2026/]
- From the same newsletter: "Starting November 12, 2026, submissions containing tracklets with
  duplicated observation timestamps will be rejected at ingest."
- "The MPC does not plan to maintain support for the MPC 1992 80-column format indefinitely". No
  date is given. [L, read 2026-10-31,
  https://buttondown.com/MPC_newsletter/archive/newsletter-december-2025/]
- **Archival submissions now need prior review.** "everyone who wishes to submit observations from
  public archives will need to go through a verification process". This is the SARC committee
  (Singletons and Archival Observations), whose list covers DECam W84, PS1 F51/F52, ZTF I41,
  NEOWISE C51, SDSS 645, Subaru, NEAT and HST. The Sep-2026 newsletter requires "a clear scientific
  justification" and a sample in ADES. [L, read 2026-10-31,
  https://buttondown.com/MPC_newsletter/archive/newsletter-december-2025/ ;
  https://docs.minorplanetcenter.net/mpc-ops-docs/data-and-services/sarc/ ;
  …/newsletter-september-2026/]
- Any submission remains Aaron's decision. Credit and naming in depth belong to the `lit-credit` chat.

---

## Q2. Linking and orbit tools

Full per-tool notes, with every URL, are in [`landscape-notes/q2-tools.md`](landscape-notes/q2-tools.md).
Every row below is [L, read 2026-10-31]. The sources are the GitHub API (`repos/…`, `…/license`,
`…/commits`, `…/releases/latest`), PyPI JSON, the anaconda.org API and the project docs.

| Tool | Does | Lang | Licence | Latest | Install (Linux, Py3) |
|---|---|---|---|---|---|
| **find_orb** (Bill-Gray/find_orb) | IOD (Gauss, Herget, Väisälä) + least-squares DC; Monte Carlo; statistical ranging | C++ | GPL-2.0; project page adds "commercial use … without written permission" is forbidden | no tags; commit 2026-10-22 | conda-forge `findorb` 0.0.20251104; or build with jpl_eph, sat_code, lunar |
| **OrbFit** (Pisa; adams.dm.unipi.it/orbfit) | IOD + DC, ephemerides, impact monitoring | Fortran95 | GPL | 5.0.8 tarball; site updated 2024-10-24 | gfortran build; MPC Docker image `minorplanetcenter/orbfit` (updated 2026-10-30, contains DE441, about 3 GB). Not on PyPI or conda. **"adopted by the Minor Planet Center"** (SpaceDyS) |
| **OpenOrb** (oorb/oorb) | least squares + MC/MCMC **statistical ranging**; ephemerides | Fortran (+`pyoorb`) | GPL-3.0 | v1.3.0 (2023-07-17); commit 2026-08-20 | PyPI `pyoorb` wheels; conda-forge `openorb` |
| **heliolinx** (HelioLinC3D; heliolinx/heliolinx) | multi-night tracklet **linking** + Keplerian vetting fit (`link_purify`) | C++ (+Py) | BSD-3 | commit 2026-09-14; PyPI 0.0.2, conda-forge 0.0.3 | conda-forge linux-64. **Rubin production linker** ("Small body tracklet linking and orbit fitting is done with the HelioLinC3D package", dp2.lsst.io) |
| **THOR** (moeyensj/thor) | tracklet-less linking (test orbits + Hough) + IOD/DC via adam_core | Python | BSD-3 | v1.2 (2023-07-19); main is v2.0 dev; commit 2026-03-04 | pip from source / Docker; Py 3.11–3.12; ray, jax. PyPI name `thor` is an unrelated package |
| **adam_core** (B612) | astrodynamics library; Gauss/Gibbs IOD; least-squares DC | Py + Rust | MIT | PyPI 0.6.1 (2026-10-16) | wheels, CPython 3.11–3.13 |
| **difi** | completeness/purity scoring of linkages | Rust + Py | BSD-3 | 2.0.0 (2026-05-21) | PyPI wheels |
| **precovery** (B612) | precovery search over indexed observations | Py | BSD-3 | 1.0.0 (2024-12-09) | PyPI |
| **layup** (Smithsonian) | IOD (Gauss/BK) + Levenberg–Marquardt DC on ASSIST | Py + C++17 | MIT | v1.1.0 (2026-09-21) | sdist only; compiles C++; about 3.2 GB disk |
| **Sorcha** | LSST survey simulator / ephemerides (not OD) | Py | BSD-3 / GPLv3 dual (5 files GPLv3-only) | v1.2.1 (2026-08-12) | PyPI wheels, conda-forge |
| **KBMOD** | GPU shift-and-stack in **images** | C++/CUDA + Py | BSD-2 | v1.1.0 (2023); commit 2026-10-14 | needs CUDA; not on PyPI |
| **digest2** | short-arc NEO-likelihood **score** (not OD) | C + Py | old repo has MIT boilerplate text; new home (`Smithsonian/mpc-public`) and PyPI say public domain | 2.8.2 (2026-08-06) | PyPI wheels; old repo deprecated 2026-05-01 |
| **sbpy** | utilities; its propagation **is pyoorb** | Py | BSD-3 | v0.6.0 (2025-12-02) | PyPI, conda-forge |
| **ASSIST + REBOUND** | ephemeris-quality integrator with variational equations | C (+Py) | GPL-3.0 | ASSIST 1.2.3, REBOUND 5.2.2 | PyPI |
| **Fink-FAT** | ZTF-alert linking; orbits **via OrbFit** | Py | Apache-2.0 | v0.17.0 (2025-01-22) | PyPI is stale (0.6.3) |
| **empyrean** (new, 2026, J. Moeyens) | Rust propagation + OD + MC/LOV sampling | Rust | source BSD-3, **binaries proprietary** | v0.10.0 (2026-08-21) | wheels only |
| PUMA/PUMALINK (Tonry 2023, arXiv:2309.15344) | fast sky-plane fit + linking, ATLAS | ? | ? | ? | code availability *open* |
| Pan-STARRS MOPS, NEOWISE WMOPS, ZTF ZMODE | survey pipelines | – | – | – | no public code found |

### What counts as two independent orbit implementations

The test is different code **and** a different method.
- **Qualifies:**
  - find_orb (least-squares DC) vs OpenOrb (MC/MCMC ranging).
  - OrbFit (DC) vs OpenOrb (ranging).
  - layup (Levenberg–Marquardt DC) vs OpenOrb (ranging).
  - Method sources: Granvik et al. 2009 MAPS 44, 1853 for OpenOrb; projectpluto.com/find_orb.htm;
    Denneau et al. 2013 §OD for OrbFit; layup `orbitfit.py`. [L, read 2026-10-31]
  - **Caveat:** find_orb also offers statistical ranging. The method is only independent if find_orb
    is run in least-squares mode.
- **Different code, same method; a cross-check, not [C]:** any two of find_orb, OrbFit, layup and
  adam_core. All are least-squares differential correctors.
- **Not independent, because the code is shared:**
  - `adam_fo` wraps find_orb.
  - `adam-orbtfit` wraps the MPC's OrbFit Docker image.
  - `adam-layup` wraps layup.
  - Fink-FAT calls OrbFit.
  - sbpy calls OpenOrb.
  - THOR's OD imports adam_core.
  - layup, Sorcha, adam-assist and THOR all share the ASSIST+REBOUND integrator. That is more than
    a shared DE file.
  - [L, read 2026-10-31, each repo's README/pyproject via the GitHub API]
- **Existing harnesses worth reading before writing our own:**
  - `Empyrean-Dynamics/empyrean-validation` runs find_orb, OpenOrb, OrbFit and ASSIST as references.
  - `B612-Asteroid-Institute/adam_orbit_det_eval` (MIT).
  - [L, read 2026-10-31, GitHub API]

---

## Q3. Archival survey data

Full notes: [`landscape-notes/q3a-surveys.md`](landscape-notes/q3a-surveys.md) and
[`q3b-surveys.md`](landscape-notes/q3b-surveys.md). "Residue" is the scout's assessment from the
sourced facts; it is not a claim any source makes.

| Survey | Form | Same-night cadence | Already mined? | Access | Terms (quoted where found) | Residue |
|---|---|---|---|---|---|---|
| **NSC DR2** (Astro Data Lab) | per-detection table `nsc_dr2.meas`; 67.8 B measurements; 412,116 exposures; about 35k deg²; about 23 mag | heterogeneous PI programmes; some same-night repeats | **THOR on all of DR2** (1.7 B detections, 27,500 candidates, 2024); CANFind on DR1 (527,055 tracklets, MPC status unknown) | anonymous TAP / queryClient; account adds MyDB | acknowledgement text required ("This research uses services or data provided by the Astro Data Lab…"); **no licence or redistribution statement found** | moderate; but **the B612 queue is unpublished**, so "new" cannot be checked against it |
| NOIRLab Astro Data Archive | DECam images (about 2.2 PB total, 88% DECam) | – | – | `/api/find`, `/api/retrieve`, SIA; no account for public data | 18-month proprietary period; acknowledgement | pixel source for sub-catalogue depth |
| **ZTF** (IRSA) | DR24 (2026-01-22): single-epoch images, PSF catalogues, difference images, lightcurves; alert archive at ztf.uw.edu | g and r "at least 40 minutes apart" | **ZMODE** (needs a 2.5-day pair) + ZStreak report to the MPC as I41; Fink-FAT: 65 of 327 orbits unreported (2023) | IRSA APIs, no login for public data; alert tarballs up to about 33 GB/night | acknowledgement + Masci et al. 2019; no licence text | low–moderate: single-night objects, sub-alert detections |
| **Pan-STARRS1** (MAST) | DR2 Detection table (`obsTime` in TAI), warps; about 150 TB | TTI pairs 12–24 min apart; quads from 2012 | PS MOPS as F51 (1,097 discovery MPECs in 2016) | CasJobs (account needed), TAP, API | acknowledgement + 6 papers; licence not found | low at MOPS depth |
| **DES** | DR2 coadds + catalogue; single-epoch images | "specifically avoids repeat observations of the same filter/field combination on the same night" | Bernardinelli TNO searches (815 TNOs) | Data Lab `des_dr2` (no single-epoch table) | release pages are JavaScript-only; *open* | poor for asteroid tracklets |
| **SDSS** | Moving Object Catalog 4 (frozen since 2007; 471,569 entries, 220,101 matched) | 5-band scan, about 5 min baseline | MOC itself | PDS SBN (63 MB) | SDSS acknowledgement | re-identification / precovery of the 251k unmatched |
| **Catalina** (PDS SBN) | about 3 M images + per-field `.tran` (transients), `.dets` (moving detections, with digest2), `.mpcd` (`SUBMIT_FLAG`); updated 2026-10-30 | **4 exposures/field/night** | CSS's own pipeline; unsubmitted low-digest2 tracklets are flagged in the files | HTTP directory (sbnarchive.psi.edu) | citation (Seaman et al. 2022, DOI 10.26033/80fq-dn90); no terms stated | **the most tracklet-ready public archive**; leftovers are labelled |
| **ATLAS** (PDS SBN, CATCH) | reduced images + `.dph`/`.ddc` difference catalogues from 2015 | about 4 visits/night over 13,000 deg² | ATLAS is an NEO survey; SSCAT v3 has 200 M observations of about 700k objects | CATCH API, PDS bundles | acknowledgement text; no licence stated | shallow (r≈18–19) |
| **Gaia** | DR3 `sso_observation`; FPR (2023, "All objects … were already present in … DR3"); **DR4 on 2026-12-02**: 60.5 M SSO observations, 436,551 SSOs, plus a 154.8 B-row onboard-detection table | scan law | DPAC SSO pipeline | ESA TAP | **CC BY-NC 3.0 IGO** + acknowledgement | low; G≲20.7 objects are mostly known |
| **NEOWISE** (IRSA) | final release 2024-11-14; **199.76 B timestamped single-exposure detections** | 12 exposures per point per sky pass, 11 s apart | WMOPS: 45,597 objects confirmed; needs ≥5 detections at SNR>4.5, <3.3°/day, >2″ motion | Gator, bulk download, **AWS S3 without credentials**, Parquet | "Most data served by IRSA is public, with no usage restrictions"; acknowledgement + Mainzer et al. 2014 | **best documented gap**: Masiero et al. recovered 299 NEOs that WMOPS missed |
| **Subaru HSC** | PDR3 (2021): per-CCD source catalogues + single-visit images are public | not designed for moving objects (Chen et al. 2017) | Maeda/Terai 2021: >3,000 MBAs to r≈24.2 | registered account | "restricted to non-commercial, scientific/educational purposes" + acknowledgement | faint (r≈24) |
| **Rubin** | DP1 (2025-06-30), early DP2 (2026-07-27), full DP2 "Nov–Dec 2026" | LSST | Rubin SSP + heliolinx; all detections reported to the MPC | **RSP: data-rights holders only** | "Only Rubin data rights holders may have an account". Public: "Alert packets, data reported to the Minor Planet Center, and the contents of the Prompt Products Database". Two-year proprietary period. **Policy updated 2026-10-29** (re-read by the scout) | closed to us unless someone holds data rights |
| SkyMapper DR4; Spacewatch / NEAT / LONEOS (CATCH, PDS) | per-image detections / images | – | – | TAP / PDS | SkyMapper: "NO PROTECTIONS ARE ENFORCED" from DR4 | precovery only; NEAT/LONEOS WCS "up to ~5 arcmin off" |

Sources: one URL per cell, all [L, read 2026-10-31] in the notes files. Key ones:
https://datalab.noirlab.edu/nscdr2/index.php ; https://irsa.ipac.caltech.edu/Missions/ztf.html ;
https://outerspace.stsci.edu/display/PANSTARRS/ ; https://ar5iv.labs.arxiv.org/html/1909.01478 ;
https://faculty.washington.edu/ivezic/sdssmoc/sdssmoc.html ;
https://sbnarchive.psi.edu/pds4/surveys/gbo.ast.catalina.survey/ ;
https://catch.astro.umd.edu/about ; https://www.cosmos.esa.int/web/gaia/dr4 ;
https://www.cosmos.esa.int/web/gaia-users/license ;
https://irsa.ipac.caltech.edu/data/WISE/docs/release/NEOWISE/expsup/sec4_3.html ;
https://arxiv.org/abs/2003.14406 (abstract) ; https://hsc-release.mtk.nao.ac.jp/doc/index.php/data-access__pdr3/ ;
https://rubinobservatory.org/for-scientists/data-policy ; https://dp2.lsst.io/

---

## Q4. State of the art: new versus recovered

Full notes: [`landscape-notes/q4-state-of-art.md`](landscape-notes/q4-state-of-art.md). Ratios are
the scout's arithmetic on the quoted figures. All entries are [L, read 2026-10-31]; most are
abstracts only.

| Effort | Data | New / unknown | Known / recovered | New share | Source |
|---|---|---|---|---|---|
| MPC ITF linkages, 2025 | ITF | 58,116 ITF-ITF | 49,986 ITF-DES | 54% | MPC Dec-2025 newsletter |
| Rodríguez et al. 2024 | ITF (F51) | 107 designated | 4 known + 1 bad, of 112 submitted | 2.6% of 4,135 orbits | arXiv:2401.01202 (results) |
| Holman et al. 2018 | ITF | ">200,000" (AJ) or "∼41,000" (arXiv) orbits | – | acceptance *open* | AJ 156, 135; arXiv:1805.02638 |
| THOR / NSC 2022 | NSC, 30-day window | "first 104" "confirmed and added" by the MPC | 9 known (**unverified** snippet) | – | b612foundation.org press release |
| THOR / NSC 2024 | all of NSC DR2 | 27,500 "candidates" | – | **no MPC count published** | b612.ai/thor-nsc; THOR-on-ADAM fact sheet ("we have not confirmed the discovery of the NEAs") |
| Fink-FAT 2023 | ZTF alerts | 65 unreported, of 327 orbits | follow-up: 4 of 6 known | 20% | arXiv:2305.01123 |
| DES Y6 (Bernardinelli 2022) | DES | 461 TNOs | 354 | 57% | arXiv:2109.03758 |
| KBMOD (Smotherman 2021) | DECam difference images | 75 | 24 | 76% | arXiv:2109.03296 |
| PS1 distant search (Holman 2025) | PS1 | 109 not in MPC | 583 | 16% | arXiv:2506.02144 |
| KiDS (Mahlke 2018) | KiDS | 46.6% | 53.4% | 47% (candidates, no orbits) | arXiv:1711.02780 |
| Gaia FPR | Gaia | ~1% unmatched | ~99% | ~1% | cosmos.esa.int FPR page |
| ZTF prediscovery (Li 2025) | ZTF | 0 | ~3,000 NEAs | precovery only | arXiv:2510.07588 |
| Rubin First Look | Rubin | 2,104 announced as new | **600 later reclassified as "recovered"** | 29% downgraded | newswise.com Rubin release |

**Reading.**
- Raw "unknown" fractions run from 1% to 76% and fall sharply under MPC vetting.
  Rodríguez et al. is the cleanest end-to-end measurement on archival data: **4,135 orbits gave
  107 designations.**
- Rubin's own First Look lost 29% of its "new" objects to later MPC linkage.
- Expect most of anything we find to be [K].

**Where authors say the unmined territory is:**
- **Faint objects.** HST trails with no match are "on average 1.6 magnitudes fainter" than matched
  ones (arXiv:2202.00246). KBMOD reaches VR≈25 and DEEP about 26.
- **High ecliptic latitude.** KiDS, arXiv:1711.02780.
- **Cadences not designed for moving objects.** HSC (arXiv:1705.01722); DES (arXiv:1909.01478).
- **Near-Sun.** arXiv:2404.15195.
- **The Galactic plane, for distant planets.** arXiv:2506.02144.
- **Two practical limits:**
  - Manual vetting is "a major bottleneck" (B612).
  - "<1%" of recovered ITF orbits met MPC submission criteria (Rodríguez et al. 2024).

No review article mapping unmined archival parameter space was found.

**Credit, briefly; `lit-credit` owns this.**
- MPEC 2010-U20 makes discoverer assignment "entirely automatic", tied to the earliest-reported
  observations at the opposition with the earliest second night. It is defined only at numbering,
  and removes dependence on who made the linkage. [L, read 2026-10-31,
  https://www.minorplanetcenter.net/mpec/K10/K10U20.html]
- Example: in MPEC 2023-O26 (2022 SF289, found by HelioLinC3D in ATLAS data), the discovery
  asterisk sits on ATLAS T05. The linker, A. Heinze, appears as a measurer. [L, read 2026-10-31,
  https://minorplanetcenter.net/mpec/K23/K23O26.html]
- How the 104 THOR/NSC objects were credited was **not established**.

---

## Verdicts on what the team intends to claim

| Intended result | Verdict | Basis / what was searched |
|---|---|---|
| Milestone 1: known asteroids recovered end to end from archival detections | **known** by construction; a [K] result, not new | the method is done at scale by Rubin SSP (heliolinx), THOR/NSC, ZMODE and Fink-FAT |
| The *method* (heliocentric or test-orbit linking of archival catalogue detections) | **known** | Holman 2018 (AJ 156, 135); Moeyens 2021 (arXiv:2105.01056); heliolinx docs; Rodríguez 2024 |
| Any new object from **NSC DR2** | **cannot tell, with a strong prior toward known or queued** | B612's 27,500 candidates are unpublished; check every candidate against the MPC at every epoch, and accept that B612's private queue cannot be checked |
| Any new object from the **ITF** | **cannot tell, with a strong prior toward known** | about 58–100k ITF-ITF linkages accepted per year, 2021–2025; Rodríguez: 2.6% yield |
| Any new object from **ZTF / PS1 / ATLAS / CSS** at survey depth | **cannot tell, with a prior toward known** | each survey's own pipeline reports to the MPC |
| Any new object from **NEOWISE** sub-WMOPS-threshold detections | **partially known** | Masiero et al. 2020 manually recovered 299 NEOs that WMOPS missed; no systematic post-mission re-linking found |
| Any new object from **Gaia DR4** onboard detections (after 2026-12-02) | **cannot tell** | not released yet; whether unassigned transits remain is *open* |

---

## Corrections to `knowledge/astronomy/02-asteroids.md`

This is for whoever owns game-pipeline's knowledge shelf. The scout did not edit it.

1. *"The MPC is believed to keep a large file of isolated tracklets (the 'ITF') that nobody has
   linked"* **is wrong.**
   - The ITF exists: `iau/ITF/itf.txt.gz`, 131 MB gzipped, modified 2026-10-31. It is now also a
     `status='I'` flag in the MPC's `obs_sbn` table.
   - It is mined continuously: 58,116 ITF-ITF linkages were accepted in 2025 and 100,569 in 2021,
     and HelioLinC was run on it in 2018.
   - Sources: MPC identification statistics 2021–2025; MPC Dec-2025 newsletter; Holman et al.
     2018; Rodríguez et al. 2024.
2. *THOR "reportedly found 100+ new asteroids in archival NOIRLab data"* **is partly right, and out
   of date.**
   - 2022: the "first 104" were confirmed and added by the MPC, from a 30-day NSC window.
   - 2024: 27,500 candidates from all of NSC DR2. No MPC acceptance count has been published, and
     "we have not confirmed the discovery of the NEAs" (THOR-on-ADAM fact sheet).
   - The credit assigned for the 104 was not established.
3. *find_orb* is a C++ orbit-determination package using least-squares DC, Monte Carlo and
   statistical ranging.
   - Licence: GPL-2.0, but the project page forbids commercial use without written permission.
   - It is on conda-forge as `findorb`. It has no tagged releases; latest commit 2026-10-22.
4. *OrbFit* is Fortran95 and GPL, version 5.0.8, and was "adopted by the Minor Planet Center".
   The MPC ships it as the Docker image `minorplanetcenter/orbfit`. It is not on PyPI or conda.
5. *HelioLinC3D* is Rubin's production linker: repo `heliolinx`, BSD-3, on conda-forge. In February
   2026 Rubin submitted 19,630 candidate discoveries linked with it.
6. *Credit.* The note is broadly right that linkers do not get discovery credit.
   - MPEC 2010-U20: assignment is automatic, at numbering, from the earliest-reported observations
     at the opposition with the earliest second night. This removes dependence on who made the
     linkage.
   - 2022 SF289 went to ATLAS T05, with the HelioLinC linker listed only as a measurer.
   - The exact current text is `lit-credit`'s to quote.
7. **Add:** archival submissions now require **prior SARC verification** (MPC newsletter, Dec 2025;
   SARC page).
8. *Formats.*
   - ADES (XML, PSV) is preferred, and the MPC1992 80-column format is still accepted. The MPC "does
     not plan to maintain [it] indefinitely", but gives no date.
   - **New:** only ADES v2022 is accepted from 2026-12-30 (ADES v2017 retired).
   - **New:** duplicate-timestamp tracklets are rejected from 2026-11-12.
   - Source: MPC newsletter, Oct 2026.
9. **Data sources to add:**
   - Catalina's PDS bundle (tracklet-ready, labelled leftovers).
   - NEOWISE final release (S3, no credentials, documented WMOPS gaps).
   - Gaia DR4 on 2026-12-02 (CC BY-NC 3.0 IGO).
   - Rubin: data-rights holders only, except alerts and MPC-reported data.
10. **Add as a working rule:**
    - Use JPL `sb_ident` (one request at a time, with a User-Agent) for per-exposure known-object
      checks, not MPChecker, which has a CPU limit.
    - The MPC observation flat files lag by months; use `get-obs` for current observations.

---

## Could not establish

- **ITF:**
  - The current size in observations or tracklets: 50.8 M MariaDB rows, versus about 8 M lines
    implied by the file size, versus 14 M in 2018.
  - The update cadence.
  - Whether `get-obs` or MPC Explorer return ITF observations.
- **Holman 2018:** why the count is ~41,000 in arXiv v1 but >200,000 in AJ, and how many of those
  orbits the MPC designated.
- **THOR/NSC:** discovery credit for the 104; the 1,354 / 113 / 104 / 9 breakdown (GeekWire
  returned 403); how many of the 27,500 have since been submitted, designated or numbered. B612's
  2024 annual report PDF did not parse.
- **NSC DR2:**
  - Whether `meas` holds every detection or only object-assigned ones.
  - Whether `mjd` marks exposure start or midpoint.
  - Data Lab query limits.
  - Any licence or redistribution terms.
  - The status of NSC DR3: there is no public `nsc_dr3` schema today.
- **Fasbender & Nidever (CANFind):** whether the 527k NSC DR1 tracklets went to the MPC.
- **Licence and redistribution terms:** only acknowledgement texts were found for NSC, the Astro
  Data Archive, ZTF/IRSA, PS1/MAST, DES, CSS and ATLAS PDS.
- **MPC APIs:** no rate limits or terms are stated.
- **ZTF ZMODE:** the code, and its thresholds beyond the Masci et al. 2019 appendix.
- **Mining the NEOWISE archive:** no systematic post-mission re-linking project was found.
- **Rubin:** the verbatim RDO-013 (DocuShare error), the DR1 date, and whether alerts carry
  unassociated moving detections.
- **HSC:** the PDR4 date.
- **Tools:**
  - The PUMA/PUMALINK code and licence.
  - Whether OpenOrb's MCMC is exposed in `pyoorb`.
  - Whether OrbFit and OpenOrb share any code. None was found and none was ruled out; both
    contributed to Pan-STARRS MOPS.
  - Whether Rubin's "Method of Herget" fit runs find_orb code.
- **Literature:** a review mapping unmined archival parameter space. None was found.
