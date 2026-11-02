# Tools used by `verify/` (check-recovery, the second orbit implementation)

Recorded 2026-10-31. The environment lives at `~/dev/projects/asteroids/.envs/verify/`
(gitignored) and is rebuilt by `verify/setup_env.sh`.

| Tool | Version / build | Channel / source | Checksum |
|---|---|---|---|
| micromamba (installer only) | 2.10.0, static linux-64 | https://micro.mamba.pm | — |
| **OpenOrb** (`oorb` binary + `pyoorb`) | conda pkg `openorb 1.3.0 np2py311h1ed92eb_1`; the binary self-reports `OpenOrb v1.0.2.post151+0f9b256.dirty` (a build-time version-string quirk; the package is upstream tag v1.3.0) | conda-forge | pkg sha256 `cfd0c858e2c2c3c6687163af758ae0209ac93db24b7f9bb265610c58633d613f`; `bin/oorb` sha256 `0eebce3988f648b8c83f353af9e4e56b33db0ed8473ffb69ec77bb1e714d123d` |
| openorb-data | 1.0.1.20181028 (OBSCODE, ET-UT, TAI-UTC) | conda-forge | pkg sha256 `3eae3d581362ad7503b1ec6d26ae32a83cf01b623288739be6e0fa5e7fea94a3` |
| openorb-data-de430 | 1.0 (JPL DE430 planetary ephemeris, OpenOrb binary format) | conda-forge | pkg sha256 `57e7cf5771f5674138999b3442c85cab56132fed293f2cfff3b688950ab7228e`; `de430.dat` sha256 `0d38e66c84473e5cb5a708e434d698e6233423d8cc093c766feab42c6e006ed7` |
| Python | 3.11.18 (conda-forge) | conda-forge | — |
| numpy / scipy | 2.4.6 / 1.16.3 | conda-forge | — |
| gfortran / make (to build the patched `oorb`) | conda-forge `gfortran` 14.4.0, `make` | conda-forge, in `.envs/verify/build` | — |
| OpenOrb source (read, and built with one patch: see below) | tag v1.3.0 | https://github.com/oorb/oorb/archive/refs/tags/v1.3.0.tar.gz | sha256 `f725a4986e72a9e0ed5f2ca3a05ba17f3d5d6b39147e547e015c875281d4d018` |

Licence: OpenOrb is GPL-3.0. We run it; we do not redistribute it.

## OpenOrb data tables (refreshed)

The 2018 tables are stale, and `oorb` refuses observatory codes created after 2018 (R17, X05, O18...).
`verify/oorb/build_data.py` writes `~/dev/projects/asteroids/data/m1/verify/oorb_data/`, and
`verify/lib/oorbrun.py` points `OORB_DATA` there:

| File | Content | sha256 (2026-10-31 build) |
|---|---|---|
| `OBSCODE.dat` | MPC ObsCodes.html fetched 2026-10-31, reformatted as upstream's `data/updateOBSCODE` does | `3dbf641c0dbdf9ed7bbebda4c4f4eafddb5fda6a822ece5529f7dd9403f8a8f4` |
| `ET-UT.dat` | upstream table, with the 2018-2049 rows replaced by yearly DeltaT = 32.184 s + 37 s − (UT1−UTC) from IERS finals2000A (`astropy_iers_data` 0.2026.10.12.1.3.27, local); 2026: 69.11 s. The old table gave ~77 s by 2026 | `64b047d71045a8c686090f16459e3b11ef5eb1795b55de2ec79415f81d30771f` |
| `TAI-UTC.dat` | unchanged (last leap second 2017-01-01) | `51d6c532e6b14e1d50ae046aeebe4c18f8e620c8bf9cf2b811b19e4cfd119614` |
| `de430.dat` | symlink to the package file | as above |

## Which OpenOrb interface does what (the question the plan left open)

Settled 2026-10-31 by reading the v1.3.0 source and running the build:

- **`pyoorb` 1.3.0 (the Python API) exposes NO orbit determination at all**: no ranging, no MCMC, no
  least squares. Its module contains only `oorb_init, oorb_element_transformation,
  oorb_propagation, oorb_ephemeris_basic, oorb_ephemeris_full, oorb_ephemeris_covariance,
  oorb_observer, oorb_memfree`. PyPI ships `pyoorb` 1.3.0 wheels only for CPython 3.8 to 3.11, and
  there is no wheel for this box's Python 3.12.
- **The `oorb` command-line binary does both.** `--task=ranging` with
  `--flavor=mc|stepwise-mc|random-walk|mcmc` (MC statistical ranging, stepwise ranging,
  random-walk ranging, MCMC ranging), plus `--task=vomcmc` (virtual-observation MCMC),
  `--task=vov`, `--task=observation_sampling` and `--task=lsl` (least squares, **not used here**).
- So the fitting is done only by the `oorb` binary. `pyoorb` is used only to compute
  ephemerides, from which `verify/lib/oorbrun.py` builds the χ² of any orbit against the
  observations. OpenOrb's own ML χ² for (100000) arc 0 is 83.638, and my pyoorb χ² for the same
  orbit is 83.638.

## The fitting binary: OpenOrb 1.3.0 built from source, with one patch

`oorb` used for all fits is `~/dev/projects/asteroids/.envs/verify/patched/bin/oorb`
(sha256 `275201ef5712894a228a3fee952b09208a697ed24e4642559ffecc835019e5cc`). It is built from the
v1.3.0 tarball above with `verify/oorb/burnin_max.patch`, using conda-forge `gfortran` 14.4.0
(`.envs/verify/build`), `./configure gfortran opt`, `make`, and a final link against the env's
LAPACK (`-L$E/env/lib -Wl,-rpath,$E/env/lib -llapack`, because the Makefile's `-llapack` finds
no system LAPACK). The commands are in `verify/setup_env.sh`.

**The patch** raises the hard-coded `burnin_max` from 50 to 2000 accepted states in
`MCMCRanging` and `randomWalkRanging`. It can only change a run whose burn-in needed more than 50
accepted states, and every such run had **failed** ("Burn in failed!"). Runs that succeeded
take an identical code path. Even so, the patch did not rescue the survey-grade-σ arcs (below),
which use route L. Nothing has been reported upstream: that would be outward-facing.

`pyoorb` (used only for ephemerides and propagation in χ² scoring) is the unpatched conda-forge
build. The patch does not touch any code pyoorb calls.

## Method as configured (`verify/oorb/*.conf`)

`oorb.conf` is the upstream default `oorb.conf` with five changes:
1. Per-observation σ is read from the DES file: `stdev.ra`/`stdev.dec` are commented out,
   because otherwise OpenOrb silently overrides every σ with 1″.
2. `n-body` dynamics: DE430, all planets plus the Moon and Pluto, no asteroid perturbers,
   relativity on.
3. Plotting off.
4. `pp.H_estimation: F`. OpenOrb logs an ERROR when fewer than 3 magnitudes exist, and the runner
   treats any ERROR as a failed fit.
5. `oorb_2body.conf` (2-body; seeds only) and `oorb_mcfinal.conf` (`sor.norb: 6000`; the last
   route-L pass) differ from `oorb.conf` in exactly that one line.

The fit is `verify/lib/oorbrun.py: fit`. It is sampling only, all of it `oorb --task=ranging`:
there is no least squares anywhere.

**Route M** (smallest σ ≥ 0.1″):
1. MC statistical ranging (`--flavor=mc`, 2-body, σ floored at 0.3″) on the first two nights
   gives a seed. It is retried with a 1.0″ floor, then with n-body dynamics. The seed only sets
   the MCMC start point and range bounds.
2. MCMC ranging (`--flavor=mcmc`, n-body, true σ, 2000 accepted states) on **all**
   observations, seeded by `--orb-in`. Weights are OpenOrb's pdf column, which for MCMC is the
   repetition count. Equal weights are wrong.

**Route L** (smallest σ < 0.1″, or route M failed):
1. MC ranging (2-body) on **all** nights with σ floored at 1.0″ (then 3.0″) gives the seed.
2. MC ranging (n-body) at floors 0.3″, 0.1″ and 0.03″, using only floors above the smallest σ.
   Each pass is seeded by the previous one, which narrows its range bounds.
3. MC ranging (n-body, true σ), then one refinement pass seeded by it, with 6000 states.
   Weights are the importance pdf.

The epoch is round(mid-arc) MJD TT.

**What failed, and why the routes look like this.** All of it is in the commits on
`agent/check-recovery`:
- Plain MC ranging on the whole 1-2 week arc finds 0-1 accepted orbits in 10⁶ trials.
- Stepwise ranging with n-body dynamics took more than 10 minutes per arc.
- MCMC ranging at survey-grade σ fails in two ways. The first chain state lies 1-8″ from the
  seed's best orbit, and the burn-in walks in steps of size σ, which the source caps at 50
  accepted steps. With the cap at 2000 it walked about 0.006″ per step and ran out of trials.
  Annealed MCMC (floors 0.3 → 0.1″) also failed at the 0.1″ rung.
- MC ranging accepts many trials and weights them, so it has no burn-in; its cost is a low
  effective sample size. On the Rubin X05 arc it reached ESS ≈ 30-41 from 2000 states, which is
  why the final route-L pass draws 6000.
