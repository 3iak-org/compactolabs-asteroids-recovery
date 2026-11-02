# Pipeline tools: heliolinx (HelioLinC3D) and find_orb (`fo`)

Installed 2026-10-31 by the `comp-recovery` chat. Everything lives under the gitignored
env dir `ENV=~/dev/projects/asteroids/.envs/pipeline/`. Nothing was installed
into `~/dev/projects/asteroids/.venv`, `~/.find_orb` or any system path.

Box: Linux x86_64 (WSL2, Ubuntu 24.04), g++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU Make 4.3.

## 0. Layout of `$ENV`

| Path | What |
|---|---|
| `mm/bin/micromamba` | static micromamba **2.10.0** |
| `mamba/` | `MAMBA_ROOT_PREFIX` (package cache, cleaned after install) |
| `conda/` | conda-forge env: python 3.11.18, heliolinx 0.0.3 (Python bindings only), findorb 0.0.20251104 |
| `conda-explicit.txt` | `micromamba env export --explicit --md5` lock of `conda/` (45 lines) |
| `opt/heliolinx-v0.0.3/bin/` | heliolinx C++ CLI programs built from tag v0.0.3 (the **default**; symlinked into `bin/`) |
| `opt/heliolinx-e979817/bin/` | heliolinx C++ CLI programs built from `main` HEAD e979817 (newer, more programs) |
| `src/heliolinx/` (HEAD), `src/heliolinx-v0.0.3/` (git worktree at the tag) | heliolinx sources + build logs `src/build-heliolinx-*.log` |
| `bin/` | `fo-run` (find_orb wrapper) + symlinks to the v0.0.3 heliolinx programs |
| `findorb-home/.find_orb/` | find_orb config dir (fo sees this as `~/.find_orb` via `HOME=$ENV/findorb-home`) |
| `ephem/linux_p1550p2650.440` | JPL DE440 (plus `header.440`, `SHA256SUMS`) |
| `testdata/heliolinx-aux-03e3411/` | heliolinx's small README test files (plus `SHA256SUMS`) |
| `dl/micromamba.tar.bz2` | the downloaded micromamba archive |

## 1. micromamba

```
E=~/dev/projects/asteroids/.envs/pipeline
mkdir -p $E/mm $E/dl && cd $E && curl -Ls -o $E/dl/micromamba.tar.bz2 https://micro.mamba.pm/api/micromamba/linux-64/latest \
  && sha256sum $E/dl/micromamba.tar.bz2 && tar -xvjf $E/dl/micromamba.tar.bz2 -C $E/mm bin/micromamba && $E/mm/bin/micromamba --version
```
- Version: `2.10.0`. Archive sha256 `9a97976244929bbae28fb1fae504e74a3e7e6d1932870e3a03321f01b7fbd07b`.

## 2. conda env (heliolinx Python module + findorb)

Command as run (one env for both tools):
```
export MAMBA_ROOT_PREFIX=$E/mamba
cd $E && nice -n 10 $E/mm/bin/micromamba create -y -p $E/conda -c conda-forge --override-channels \
  python=3.11 "heliolinx=0.0.3" "findorb=0.0.20251104"
$E/mm/bin/micromamba env export -p $E/conda --explicit --md5 > $E/conda-explicit.txt
$E/mm/bin/micromamba clean -a -y
```

| Package | Version | Build | Channel | Archive sha256 |
|---|---|---|---|---|
| heliolinx | 0.0.3 | py311hed34c8f_1 | conda-forge | `bd6470f906537f9a93366abe3925869bdf8b9fc8e79de19f70829cbf6f0b429d` |
| findorb | 0.0.20251104 | h05d633b_0 | conda-forge | `2d2fed3b382c8c73a0b2497d2d81d742c774a0630ad06f207d67ca5ac5ec6869` |
| findorb-data-de430t | 1.0 | hfe9d6e3_0 | conda-forge | `9cc1bd0f9caa1b15a3c0bed74317d43c4f01862d87df047ee1f473ad345a6168` |
| python | 3.11.18 | h5f976f7_0_cpython | conda-forge | (see conda-explicit.txt, md5) |
| numpy 2.4.6, pybind11 3.1.0 | | | conda-forge | |

## 3. heliolinx (HelioLinC3D)

### 3.1 What the conda-forge package does NOT have

**conda-forge `heliolinx` 0.0.3 ships no executables.** Its file list (from
`conda/conda-meta/heliolinx-0.0.3-py311hed34c8f_1.json`) is only the Python package:
`heliolinx/__init__.py`, `_version.py`, `solarsyst_dyn_geo.py`, the pybind11 extension
`heliolinx.cpython-311-x86_64-linux-gnu.so`, and copies of `src/heliolinx.cpp`,
`src/solarsyst_dyn_geo01.cpp`. The recipe (conda-forge/heliolinx-feedstock @ 7ed3773, 2026-04-24)
just does `pip install .`. The module imports (`heliolinx.__version__ == '0.0.3'`) and exposes
`makeTracklets, heliolinc, linkPurify, linkPlanarity, linkRefineHerget, findGlints, findGlintsRadec,
observer_coords, observer_vel, MakeTrackletsConfig, HeliolincConfig, LinkPurifyConfig,
LinkRefineConfig, FindGlintsConfig, create_*`. Use: `$E/conda/bin/python -c "import heliolinx"`.

So the C++ command-line programs were **built from source** with the repo's plain Makefile.

### 3.2 Source builds

Repo `https://github.com/heliolinx/heliolinx.git` (BSD-3-Clause).

| Build | Commit | Commit date | Install dir |
|---|---|---|---|
| **v0.0.3** (default; same release as the conda Python module) | `700d6af7494b647720aa8d9652bd688fc05093a1` (tag v0.0.3, annotated tag object eaf3af5) | 2025-04-21 17:15:34 -0700 | `$E/opt/heliolinx-v0.0.3/bin`, symlinked into `$E/bin` |
| main HEAD | `e9798170327eb4f59a67d49182ec4a5c3c88ed6e` | 2026-09-14 11:25:41 -0700 | `$E/opt/heliolinx-e979817/bin` |

HEAD is 54 commits past v0.0.3: new programs, plus fixes to Herget orbit fitting
("Restrain unphysical distances...", "handle runaway cases..."), make_tracklets overlap handling, and
link_planarity robustness. Which build the pipeline uses is a choice for the parent; both pass the
README test identically (section 3.4).

Commands as run:
```
mkdir -p $E/src && cd $E/src && git clone -q https://github.com/heliolinx/heliolinx.git heliolinx
cd $E/src/heliolinx && git worktree add -q --detach ../heliolinx-v0.0.3 v0.0.3
cd $E/src/heliolinx-v0.0.3/src && nice -n 10 make -j4 CXX=g++ > $E/src/build-heliolinx-v0.0.3.log 2>&1   # 38 s, exit 0, 0 warnings
cd $E/src/heliolinx-v0.0.3/src && PREFIX=$E/opt/heliolinx-v0.0.3 make install
cd $E/src/heliolinx/src && nice -n 10 make -j4 CXX=g++ > $E/src/build-heliolinx-e979817.log 2>&1        # exit 0
cd $E/src/heliolinx/src && PREFIX=$E/opt/heliolinx-e979817 make install
for p in $E/opt/heliolinx-v0.0.3/bin/*; do ln -sf ../opt/heliolinx-v0.0.3/bin/$(basename $p) $E/bin/$(basename $p); done
```
Compiler flags come from the Makefile: `-O3 -std=c++11 -fopenmp`, static lib `libheliolinx.a`.

### 3.3 Executables (one-line purpose, from README / usage text / source header)

In v0.0.3 **and** HEAD:

| Program | Purpose |
|---|---|
| `make_tracklets` | Pairs detections within a night into pairs/tracklets (image-based); writes image, paired-detection, tracklet and trk2det files |
| `make_trailed_tracklets` | Like make_tracklets, but builds tracklets only from trailed detections whose trail length/PA agree with the tracklet's motion (needs `-exptime`) |
| `heliolinc` | HelioLinC3D linking: for each heliocentric (r, rdot, rddot) hypothesis, propagates tracklets to a reference MJD and clusters the state vectors with a k-d tree range query, giving candidate linkages |
| `heliolinc_omp` | Multi-threaded (OpenMP) heliolinc |
| `heliovane` | Alternative linker using heliocentric-longitude hypotheses, for objects inside Earth's orbit seen near 90 deg phase angle |
| `link_purify` | Post-processing: Keplerian (Herget) orbit fit to every linkage, one-at-a-time outlier rejection to an RMS threshold, then de-duplication to a non-overlapping set |
| `link_planarity` | link_purify with a coplanarity pre-screen before the orbit fit (a few times faster) |
| `parse_clust2det` | Turns heliolinc/link_* output into a readable hybrid file: one summary line per linkage, then its detections |
| `parse_clust2det_MPC80` | Same, but writes each linkage's detections as **MPC 80-column** astrometry (feeds straight into fo; see 3.4) |
| `parse_trk2det` | Expands a tracklet-to-detection file into detection lines |
| `modsplit_hlfile` | Splits heliolinc output (every n-th linkage) into parts to run link_purify/link_planarity in parallel |
| `merge_tracklet_files` | Merges make_tracklets outputs from separate runs into one consistent set (v0.0.3: exactly 2 inputs; HEAD: `-inlist` of many, `-matchtol`) |

Only in HEAD e979817:

| Program | Purpose |
|---|---|
| `heliolinc_lowmem` | Low-memory version of heliolinc (same arguments) |
| `link_purify_chisq` | link_purify with chi-square from resolved along-/cross-track uncertainties (added 2026-03-26) |
| `helio_highgrade` | Uses heliolinc's machinery to pre-filter ("high-grade") a detection set before a full heliolinc run |
| `calc_heliohypmat` | Builds a heliolinc hypothesis (r, rdot, rddot) matrix by interpolating a sampling file |
| `label_hldet` | Labels a big detection catalog with string IDs from a smaller labelling file by 4-D k-d tree matching |
| `analyze_linkage01a` | Orbit fit (Herget, then full 6-D fit with planetary perturbations) plus statistics for one linkage |

There is **no `link_refine_Herget` executable** in either version. Herget refinement is the Python
`heliolinx.linkRefineHerget` function. In C++ the Herget fitting lives inside `link_purify`/`link_planarity`
(the source says link_purify is "Based on link_refine_Herget_univar").
The HEAD Makefile also leaves out `make_tracklets8`, `analyze_linkage02a` and `glint_test_xypix`.

### 3.4 Evidence it runs

Usage text: every program prints usage and exits 1 when called with `-help` or with too few
arguments. All of them were captured (`$TMPDIR/hl-usage/usage-all.txt`, scratch). Excerpts (v0.0.3):
```
$ make_tracklets -help
Usage: make_tracklets -dets detfile -imgs imfile -outimgs output image file/
-pairdets paired detection file -tracklets tracklet file -trk2det output tracklet-to-detection file/
-colformat column format file -imrad image radius(deg)/
-maxtime max inter-image time interval (hr) -mintime min inter-image time interval (hr)/
-maxGCR maximum GRC -mintrkpts min. num. of tracklet points/
-max_netl maximum number of points for a non-exclusive (overlap permitted) tracklet/
-time_offset offset in seconds to be added to observations times to get UTC/
-minvel minimum angular velocity (deg/day) -maxvel maximum angular velocity (deg/day)/
-minarc minimum total angular arc (arcsec) -earth earthfile -obscode obscodefile -forcerun
or, at minimum
make_tracklets -dets detfile -earth earthfile -obscode obscodefile

$ heliolinc -help
Usage: heliolinc -imgs imfile -pairdets paired detection file -tracklets tracklet file -trk2det tracklet-to-detection file
 -mjd mjdref -autorun 1=yes_auto-generate_MJDref -obspos observer_position_file -heliodist heliocentric_dist_vel_acc_file
 -clustrad clustrad -clustchangerad min_distance_for_cluster_scaling -npt dbscan_npt -minobsnights minobsnights
 -mintimespan mintimespan -mingeodist ... -maxgeodist ... -geologstep ... -mingeoobs ... -minimpactpar ...
 -useunivar 1_for_univar_0_for_fgfunc -vinf max_v_inf  -outsum summary_file -clust2det clust2detfile -verbose verbosity
or, at minimum:
heliolinc -imgs imfile -pairdets ... -tracklets ... -trk2det ... -obspos observer_position_file -heliodist heliocentric_dist_vel_acc_file
```
(HEAD's make_tracklets also has `-matchrad` and `-trkfrac`. HEAD's link_purify/link_planarity also have `-ecc_penalty`.)

End-to-end README test (`heliolinx-aux/tests/README_test_TenObjects01a.txt`), using files from
`https://raw.githubusercontent.com/heliolinx/heliolinx-aux/03e34116fd247aa6ba15aae64c02be2a783c5797/tests/`
saved in `$E/testdata/heliolinx-aux-03e3411/` (sha256 in `SHA256SUMS` there). The commands are exactly
the README's, run in `$TMPDIR/hltest-<ver>/`. **Both builds reproduce the expected output exactly**:
```
make_tracklets: Output image catalog imgs_test_TenObjects01a.txt, with 123 lines, has been written
                Writing paired detection file pairdets_test_TenObjects01a.csv with 109 lines
                Writing tracklet file tracklets_test_TenObjects01a.csv with 42 lines
                Writing trk2det file trk2det_test_TenObjects01a.csv with 109 lines
heliolinc:      De-duplicating output set of 53 candidate linkages
                Final de-duplicated set contains 26 linkages
                Writing 26 lines to output cluster-summary file sum_test_TenObjects01a.csv
                Writing 269 lines to output clust2det file clust2det_test_TenObjects01a.csv
link_planarity: Writing 10 lines to output cluster-summary file LPLsum_test_TenObjects01a.csv
                Writing 105 lines to output clust2det file LPLclust2det_test_TenObjects01a.csv
link_purify:    Writing 10 lines ... / 105 lines ...   (same args minus -oop; not in the README, so no expected output to compare)
```
All exit 0. The test set has 10 objects and gives 10 final linkages, all rated `PURE`.

heliolinx-to-fo chain check (v0.0.3): `parse_clust2det_MPC80 -pairdet pairdets_... -insum LPLsum_... -clust2det LPLclust2det_... -trackdiv 1.5 -out lpl_mpc80.txt`.
Cluster 0's 80-column lines went to `fo-run c0.mpc80 -V -i -O fo_c0`, which fit them:
`a=2.380, e=0.221, i=5, 18 obs; 2026 Mar. 7-14`, `# Sigmas avail: 1`. This matches link_planarity's
own fit (orbit_a 2.379802, orbit_e 0.221716).

### 3.5 Input formats (README "Understanding the File Formats" + `make_tracklets.cpp`, `solarsyst_dyn_geo01.cpp`)

**make_tracklets `-dets`**: a CSV file. Its **one header line is skipped**, then one line per detection
(lines shorter than 30 characters are ignored). The columns can be in any order and extra columns are
allowed. A `-colformat` file names the columns, **1-based**, one `KEYWORD N` per line:
- Required: `IDCOL` (string ID, at most 19 chars), `MJDCOL` (time, MJD, treated as UTC; use
  `-time_offset <sec>` to convert, e.g. from TAI), `RACOL`, `DECCOL` (decimal degrees), `MAGCOL`, `BANDCOL`
  (one character), `OBSCODECOL` (3-character MPC code).
- Optional: `TRAILLENCOL` (arcsec), `TRAILPACOL` (deg E of N), `SIGMAGCOL`, `SIGACROSSCOL`, `SIGALONGCOL`,
  `KNOWNOBJCOL`, `DETQUALCOL` (integers 0-999).
- With no `-colformat`, the defaults are ID=1, MJD=2, RA=3, Dec=4, mag=5, band=6, obscode=7.
- `-forcerun` runs with only MJD/RA/Dec (ID becomes "null", mag 99.999, band V, obscode 500). The README calls dropping the obscode "generally inadvisable".
- Example: `colformat_LSST_02.txt` = `IDCOL 2 / MJDCOL 3 / RACOL 6 / DECCOL 7 / MAGCOL 11 / BANDCOL 9 / OBSCODECOL 16` for
  `#index,ObjID,FieldMJD_TAI,fieldRA,fieldDec,AstRA(deg),AstDec(deg),AstrometricSigma(deg),optFilter,observedPSFMag,...,OBSCODE`.

**make_tracklets `-earth`**: a JPL Horizons **vector table, CSV**, read between `$$SOE`/`$$EOE`: Earth (399)
relative to the Sun body centre, km and km/s, ecliptic J2000, 1-day steps. The shipped
`Earth1day2020s_02a.csv` (source DE441) spans 2019-12-01 to 2031-01-31 TDB. Anything
outside that range needs a new file (generating one means a Horizons query, so it is not done here).
**`-obscode`**: an MPC ObsCodes table (`Code Long. cos sin Name`, e.g. `ObsCodesNew.txt`). The raw MPC
`ObsCodes.html` is also accepted. Space-based lines must be removed (heliolinc.cpp header).
**`-imgs` (optional)**: a space-separated file with no header: `MJD RA Dec obscode`.
make_tracklets writes `-outimgs`, which adds observer X Y Z (km) and VX VY VZ (km/s) plus the start/end pairdet indices.

**make_tracklets outputs, which are heliolinc inputs**:
- `-pairdets` CSV `#MJD,RA,Dec,mag,trail_len,trail_PA,sigmag,sig_across,sig_along,image,idstring,band,obscode,known_obj,det_qual,origindex`
  (`origindex` is the 0-based data-line number in the input `-dets` file).
- `-tracklets` CSV `#Image1,RA1,Dec1,Image2,RA2,Dec2,npts,trk_ID`.
- `-trk2det` CSV `#trk_ID,detnum`.
- `-outimgs` image file (space-separated, as above), passed to heliolinc as `-imgs`.

**heliolinc** also needs:
- `-obspos`: the same Horizons Earth CSV.
- `-heliodist`: the hypothesis file. It is space-separated, not CSV, and `#` lines are comments. It has 3 columns:
  `r(AU) rdot(AU/day) mean_accel`, where mean_accel is d²r/dt² in units of -GM_sun/r². For example,
  `heliohyp_rmb00a.txt` has 6 hypotheses. heliolinx-aux also has `radhypo_mb02a.txt` (main belt, 213),
  `heliohyp_TNO_02a.txt`, `radhyp_NEOF_01b.txt` and `radhypo_ie01a.txt`, none downloaded. (The comment at the
  top of heliolinc.cpp describes an older 4-column layout. The README and the shipped files use 3.)
- `-mjd`: the reference MJD (or `-autorun 1`), plus `-clustrad` in km at 1 AU geocentric.

**Outputs**: `-outsum` is a 31-column CSV (`#clusternum,posRMS,velRMS,totRMS,astromRMS,pairnum,timespan,uniquepoints,obsnights,metric,rating,reference_MJD,heliohyp0..2,posX..velZ,orbit_a,orbit_e,orbit_MJD,orbitX..orbitVZ,orbit_eval_count`;
the orbit_* columns are filled only by link_purify/link_planarity). `-clust2det` is a CSV `#clusternum,detnum`
(detnum indexes the pairdets file). link_purify/link_planarity take `-lflist`, a text file of
`summary_file clust2det_file` pairs.

## 4. find_orb (`fo`)

### 4.1 Package and provenance

conda-forge `findorb 0.0.20251104` build `h05d633b_0` (feedstock conda-forge/findorb-feedstock @ 7064fc8c,
2026-04-25). Per its `recipe/meta.yaml` it is built from these Bill-Gray repos:

| Repo | Commit |
|---|---|
| find_orb | `8ac1a8491fb502a09628e687bdf6ecdcd630a4c5` (2025-10-30 13:00:58 -0400); fo reports `Find_Orb ver: 2025 Oct 21` |
| lunar | `d1de289519afd3960511bfbdeeeb23f8f7394491` |
| jpl_eph | `0c2782e86e42df69a55c2b2db0b72a40312c79c0` |
| sat_code | `9b54d33738358ad720fc946f47018b7cc8e0a5fd` |

The package ships `bin/fo`, `bin/find_orb` (interactive ncurses) and `bin/sat_id`, plus
`share/findorb/data/*` (default config: environ.def, ObsCodes.htm, rovers.txt, mu1.txt, sigma.txt,
etc.). The dependency `findorb-data-de430t` adds `share/findorb/jpl_eph/linux_p1550p2650.430t` (DE430t).
**No source build was needed.** For reading options I cloned find_orb into scratch and checked out
8ac1a849 (`$TMPDIR/src/find_orb`, not kept in the env).

### 4.2 Executable and config setup

- Binary: `$E/conda/bin/fo`. **Always call it through the wrapper `$E/bin/fo-run`.** There is deliberately no raw `fo` symlink in `$E/bin`.
- **Config dir.** fo has no environment variable or flag that fully relocates its config. The conda build
  (`CONFIG_DIR_AUTOCOPY`, `miscell.cpp: ensure_config_directory_exists()`) copies
  `$PREFIX/share/findorb/data` to `$HOME/.find_orb` on first run and symlinks the DE430t file into it. It then
  looks for `~/.find_orb/cospar.txt` (`default_config_dir_name()`). `-x <dir>` (alt config dir) exists, but the
  copy into `$HOME/.find_orb` happens regardless. So **`fo-run` sets `HOME=$E/findorb-home`**, and the config is
  `$E/findorb-home/.find_orb/`, created on the first run on 2026-10-31. The real `~/.find_orb` does not exist (checked).
- **Ephemeris.** Edited `$E/findorb-home/.find_orb/environ.dat` (the original is kept as `environ.dat.orig`):
  `LINUX_JPL_FILENAME=~/dev/projects/asteroids/.envs/pipeline/ephem/linux_p1550p2650.440`
  (key documented in environ.def; doc: https://www.projectpluto.com/find_orb.htm#de_eph).
  Effect checked: elements.txt changed from `# Perturbers: ... JPL DE-430` to `... JPL DE-440`.
  fo rewrites environ.dat at exit, and the edit survives (checked).
- **No network.** Appended `MPC_GRAB_PROGRAM=/bin/false` to environ.dat. fo's only download path is
  `download_a_file()`/`fetch_astrometry_from_mpc()` (`miscell.cpp`), which runs `system("$MPC_GRAB_PROGRAM file url")`
  (default `grab_mpc`, which is not installed). In fo it is triggered only for an unknown station code, to fetch
  `http://www.minorplanetcenter.org/iau/lists/ObsCodes.html` (`mpc_obs.cpp`). Setting it to /bin/false makes that
  fail at once. **Nothing was downloaded by find_orb.** Its support files (ObsCodes.htm, rovers.txt, mu1.txt, ...) all came
  from the conda package. X05 (Rubin) and I11 are present in the shipped ObsCodes.htm.
- **Output dir.** Without `-O`, fo writes outputs to `/tmp/find_orb<pid>` (`miscell.cpp: get_temp_dir()`).
  If the `-O` directory does not exist, fopen fails and fo **silently falls back to writing into the config dir**
  (observed). So `fo-run` creates any `-O` dir first, and appends `-O ${FO_OUTDIR:-./fo_out}` if none is given.
- **Unavoidable side effects** (hard-coded in find_orb, not configurable):
  - fo always opens and locks `/tmp/fo_lock` (`elem_out.cpp: check_for_other_processes()`). That 0-byte file exists now, created 14:29 by these runs, and was left in place.
  - Regardless of `-O`, fo writes `errors.txt`, `debug.txt`, `sof.txt` and `sofv.txt` into the config dir and rewrites `environ.dat` there.
  - Concurrent fo runs therefore share the config dir. Give each parallel job its own `HOME` copy if that matters (not tested).

### 4.3 How to run fo non-interactively

```
$E/bin/fo-run <astrometry-file> -V -i [-N <name>] [-tE <epoch>] [-j] -O <outdir> [VAR=value ...]
```
**The first argument must be the input file** (`fo.cpp` passes `argv[1]` to `find_objects_in_file()`). Options come after it.
An option's value may be attached (`-Odir`) or the next argument (`-O dir`), per `get_arg()` in fo.cpp. Input can be MPC 80-column,
ADES PSV, ADES XML, or a mix. Bare `KEY=value` arguments override environ.dat settings for that run
(fo.cpp calls `set_environment_ptr` for args without a leading '-').

Outputs in `<outdir>`: `elements.txt` (8-line MPC-style elements with sigmas, state vector, MOIDs,
`# Sigmas avail: N`, `# Perturbers: ...; JPL DE-440`), `elements.json` (elements + sigmas + obs + residuals),
`elem_short.json`, `total.json` (**all** objects), `mpc_fmt.txt` (MPCORB-style), `covar.txt`, `covar.json`,
`gauss.out` and `guide.txt`. `elements.json`, `covar.*` and `elem_short.json` hold **only the last object** when a file has several
(observed; the docs say use `%p` in the `JSON_ELEMENTS_NAME`-type environ keys to split per object, which was not tested). For per-object
covariance, run one object per call (`-N`/`-P` filter, or one file per object).

### 4.4 fo flags asked about

Sources: `fo.cpp` option switch (lines ~560-800) at find_orb 8ac1a849; https://www.projectpluto.com/fo_usage.htm
(fetched 2026-10-31); `environ.def`; `orb_func.cpp`/`elem_out.cpp`.

| Need | Flag / mechanism | Verified? |
|---|---|---|
| **Least squares only (no ranging / Monte Carlo)** | **There is no such flag.** Monte Carlo is never run by fo: `orbital_monte_carlo()` is called only from interactive `findorb.cpp`. Statistical ranging (SR) is used only inside `initial_orbit()` (`orb_func.cpp`) when the arc is ≤ `MAX_SR_SPAN` = 20 days (compiled-in), and is *accepted* only if it gives more than 10 "reasonable" SR orbits. Otherwise fo goes on to Gauss/Väisälä/Herget and then full least squares (`full_improvement`). **`-j`** sets `force_final_full_improvement`, forcing a final full least-squares fit even when the initial orbit came from SR (elem_out.cpp `fetch_previous_solution`). Which method was used is recorded per object as **`# Sigmas avail: N`** in elements.txt: 0 none, **1 = least-squares covariance**, 2 Monte Carlo, 3 SR (`mpc_obs.h`). `MAX_SR_ORBITS=0` does **not** disable SR (0 falls back to 500); `MAX_SR_ORBITS=1` would stop SR being accepted (by reading the code), but I could not make fo pick SR in a test, so this is unverified. | Code read. In tests (20-obs 13-day arc, 8-obs 5-day, 4-obs 2-night) fo gave `Sigmas avail: 1`; a 1-night 68-min arc gave `No sigmas`/0. SR was never seen chosen. |
| Skip stored solutions (reproducibility) | **`-i`** (`ignore_prev_solns`): don't start from a stored orbit in `orbits.sof` (config dir). Side effect, read from code: with `-i`, the "failed to get sigmas, retry with 5x SR orbits" fallback is also skipped. | Code read; used in all tests |
| **Output directory** | **`-O <dir>`** (`output_directory`). The dir must exist (fo-run creates it). | Yes |
| **Epoch selection** | **`-tE <date>`** (capital E) = epoch of the output elements, e.g. `-tEjd2450800.5`, `-tE mjd60782`, `-tE "2025 apr 17"`. Lowercase `-te` sets the *ephemeris end* (fo.cpp). The fo_usage.htm example writes `-te "2025 apr 17"` for the epoch, which per the source is wrong. | Yes: Example1 epoch moved from JDT 2450767.5 (default) to 2450800.5 |
| **Elements with covariance** | Covariance comes from the least-squares fit (`full_improvement`, `orb_func.cpp`), written to **`covar.txt`** (covariance, correlation, WtW, eigenvectors, "Covariance in 'traditional' elements", sigmas) and **`covar.json`** (`{"covar": 6x6, "state_vect": [x,y,z (AU), vx,vy,vz (AU/day)], "epoch": JD}`) in the `-O` dir, whenever sigmas were computed. There is **no `-C`/`-e` covariance switch**: `-C` sets the MPC code(s) for ephemerides and `-e` sets the ephemeris output file name. 1-sigma element uncertainties also appear in elements.txt and elements.json (`"a sigma"`, ...). The covar.json state vector is at the internal fit epoch (mid-arc, the second JD on the `epoch JD` line of covar.txt), **not** the `-tE` epoch. It appears to be heliocentric J2000 *ecliptic*: one hand check, rotating and propagating elements.txt's equatorial vector, agreed to ~1e-3 AU, but the source was not checked. `covar.txt` can exist even when `Sigmas avail: 0` (leftover from an internal attempt), so check `Sigmas avail`. | Yes for files and contents; frame partly checked |
| Other useful ones | `-N <names>` / `-P <packed desigs>` filter objects; `-R d1,d2` date window; `-D <file>` alternate environ file; `-x <dir>` alt config dir; `-V` no ANSI colours; `-q` quiet; `-c` combine all obs into one object; `-d <n>` debug; `-p <n>` fork n processes; `-r s1,s2` CPU limits; `-h[n]` planet-centric elements; `-y <n>` extra full-improvement steps; `-F <file>` computed obs; `-e <file>` / `-C <codes>` / `-E <opts>` / `EPHEM_START=` etc. ephemerides (not produced unless `-e` or `-m` is given). | Mostly code/docs read only. `-V`, `-i`, `-N`, `-O`, `-tE`, `-j` and `KEY=value` exercised |

### 4.5 Evidence it runs

Test 1: the feedstock's own test file `recipe/single.psv` (an ADES PSV, 20 obs of synthetic Rubin I11 object t0000000).
Copied to `$TMPDIR/fo-test1/` and run as `fo-run single.psv -V`. Output matches the feedstock's `fo.expected.out`:
```
Processing 1 objects
Process count 0
1: t0000000; a=2.706, e=0.562, i=18 MOID 0.338   20 obs; 2022 Oct. 4-17
Process 0 is done
```
elements.txt excerpt (after switching to DE440):
```
Epoch 2022 Oct 17.0 TT = JDT 2459869.5   Earth MOID: 0.3384   Ma: 0.0220
M 204.76042683 +/- 0.12             (J2000 ecliptic)             Find_Orb
n   0.22136182 +/- 5.4e-5           Peri.   70.06319 +/- 0.039
a   2.70645558 +/- 0.00044          Node    82.10826 +/- 0.009
e   0.5619047 +/- 0.000135          Incl.   17.56620 +/- 0.0007
From 20 observations 2022 Oct. 4-17; mean residual 0".04
# Perturbers: 00000020 ;  JPL DE-440
# Sigmas avail: 1
```
Test 2: find_orb's own `example.txt` (find_orb repo @ 8ac1a849, sha256 `8b3316691c0d81034a8baa7708e0a9b37b072231446200bc5c1a858b51934aa5`,
MPC 80-column). Run as `fo-run example.txt -V -i -O out_default`, exit 0, about 2 s:
```
Processing 4 objects
1: Mir; a=1.302, e=0.222, i=1 MOID 0.000No sigmas  2 /  10 obs; 1998 June 20 (9.0 min)
2: Example1; a=2.455, e=0.574, i=0 MOID 0.061  29 /  37 obs; 1997 Oct. 12-Nov. 15
3: Example2; a=1.211, e=0.375, i=1 MOID 0.000  13 /  20 obs; 1997 Apr. 21-22 (31.0 hr)
4: Jupiter IX = Sinope
4 observations were incorrectly formatted.  These observations will be ignored.
; a=5.267, e=0.102, i=3  11 /  28 obs; 1988 Nov. 3-1993 Apr. 17
```
(Mir is an artificial-satellite sample and "No sigmas" is expected for it. Sinope's 4 bad lines are in the sample itself.)
Test 3: the heliolinx linkage written as MPC80 and fit by fo (section 3.4).

## 5. JPL ephemeris

```
mkdir -p $E/ephem && cd $E/ephem && nice -n 10 curl -sSL --fail -o linux_p1550p2650.440 https://ssd.jpl.nasa.gov/ftp/eph/planets/Linux/de440/linux_p1550p2650.440 \
  && curl -sSL --fail -o header.440 https://ssd.jpl.nasa.gov/ftp/eph/planets/Linux/de440/header.440 && sha256sum linux_p1550p2650.440 header.440 | tee SHA256SUMS
```
| File | URL | Size | sha256 |
|---|---|---|---|
| `$E/ephem/linux_p1550p2650.440` (DE440, 1550-2650) | https://ssd.jpl.nasa.gov/ftp/eph/planets/Linux/de440/linux_p1550p2650.440 | 102272352 B | `29915576d0a6555766b99485ac3056ee415e86df4fce282611c31afb329ad062` |
| `$E/ephem/header.440` | https://ssd.jpl.nasa.gov/ftp/eph/planets/Linux/de440/header.440 | 22802 B | `0f4636b663e6f00af9efa2b605ef23635489f56b23dd1a5e3821d3acc6ac3359` |

Downloaded 2026-10-31. JPL publishes no checksum next to the file, so the sha256 above is our own
record, not checked against an official value. find_orb confirms it reads the file (`JPL DE-440` in output).
The conda DE430t (`$E/conda/share/findorb/jpl_eph/linux_p1550p2650.430t`, symlinked into the config dir)
is still present but is overridden by `LINUX_JPL_FILENAME`.

## 6. Not verified / open

- Neither heliolinx nor fo was checked for correctness against an independent truth (e.g. a JPL orbit). The tests
  only show that they run and reproduce their own reference outputs.
- How fo behaves when SR is chosen (Sigmas avail 3) was not seen in tests. Whether `MAX_SR_ORBITS=1` suppresses SR comes from reading code only.
- The heliolinx test detections are labelled `FieldMJD_TAI`, but the README invocation passes no `-time_offset`. That is a 37 s
  TAI/UTC offset, irrelevant for the test but it matters for real data.
- The JSON per-object naming via environ `%p` keys, parallel fo runs, and `-p` forking were not tested.

## Open for phase 2 (comp-recovery, 2026-10-31)

- **Earth/observer positions for heliolinx.** The `-earth` file that ships with the heliolinx test data covers
  only 2019-12 … 2031-01, and the candidate fields are from 2014. Horizons is off-limits to this strand (truth
  firewall). Plan: compute Earth's heliocentric ecliptic-J2000 state vectors locally from the DE440 file already
  in `ephem/` (or a DE440 SPK via skyfield/jplephem), in heliolinx's CSV layout. Before using them, check that
  they reproduce the supplied 2019–2031 file to well under 1 km. A planetary ephemeris contains no small-body
  information, so it does not breach the truth firewall; this is recorded here so the lead can object.
- **Time scale.** heliolinx treats MJD as UTC unless `-time_offset` is set (its test data are TAI). The
  exposure-midpoint convention comes from the lead.
- **Which heliolinx build.** The default is v0.0.3, which matches the conda Python module. Current main
  (e979817) has newer Herget-fit fixes. I will freeze one in `results/pipeline/config/` before the run.

## Added 2026-10-31 (prep, comp-recovery)

- **DE440 SPK** for Earth vectors: `ephem/de440s.bsp` from
  https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp, sha256
  `c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`. It is read with jplephem 2.24 from the
  project venv.
  - `search/pipeline/earth_vectors.py` reproduces heliolinx's supplied Horizons/DE441 Earth file
    (2019-12…2031-01, 4,080 days) to a max |Δr| of 0.0000 km and |Δv| of 1e-10 km/s
    (`results/pipeline/config/earth/validation.txt`).
- **heliolinx hypothesis file** `radhypo_mb02a.txt` (213 main-belt hypotheses), fetched from heliolinx-aux at
  commit 03e3411 (raw.githubusercontent.com), into `testdata/heliolinx-aux-03e3411/`, sha256
  `1daf4d245583dd2278030c85af02d70d82c8ae6b4aec998f21cb9fb845468cce`.
- **find_orb behaviour found in prep** (details and tests in `results/pipeline/config/findorb/README.md`):
  - by default it chooses statistical ranging for about half of the 3–5-night linkages;
  - command-line `KEY=value` overrides persist into environ.dat instead of applying to the run;
  - multi-object PSV files are unreliable.
  - The fit driver handles all three.
- **heliolinx parsing:** every mapped column is parsed with `std::stod`, so an empty CSV cell aborts
  make_tracklets ("terminate … stod"). `select_dets.py` maps SIGMAGCOL only when every value is finite.
- The `MAX_SR_ORBITS=1` that my earlier tests left in the env's `findorb-home/.find_orb/environ.dat` was reset to
  100 (the original). The pipeline never relies on that file's state.
