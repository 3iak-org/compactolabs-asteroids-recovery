# How find_orb is held to least squares (ruling 1), and the tests behind it (2026-10-31)

`environ.dat` here is the frozen template. It is the project env's find_orb config with one change:
`MAX_SR_ORBITS=1`. It also keeps `LINUX_JPL_FILENAME` pointing at DE440 and `MPC_GRAB_PROGRAM=/bin/false`, so
fo cannot download anything. `search/pipeline/fit_orbits.py` copies the env's config dir once per run, then
before **every** fit overwrites `environ.dat` with this template. It calls
`fo <single-linkage psv> -V -i -j -N <id> -tE mjd<epoch> -O <dir>` and reads `# Sigmas avail:` from each
`elements.txt`.

All tests were on the 274 prep linkages from F1 gate exposures (two exposures per night, five nights, truth-free),
first 40 linkages unless stated. `Sigmas avail` codes: 1 = least-squares covariance, 3 = statistical ranging
(SR), 0 = none.

| Setup | LSQ | SR | none |
|---|---|---|---|
| fo defaults (MAX_SR_ORBITS=100 in environ.dat), 3–5-night linkages | 19 | **21** | 0 |
| defaults, the same linkages cut to 2 nights | 0 | **40** | 0 |
| defaults, cut to 1 night | 0 | **40** | 0 |
| `MAX_SR_ORBITS=1` given **on the command line** | 19 | **21** | 0 |
| `-j` only | 39 | 0 | 1 |
| `MAX_SR_ORBITS=1` **in environ.dat** (no `-j`) | 39 | 0 | 1 |
| `-j` + `MAX_SR_ORBITS=1` in environ.dat (adopted), all 274 | 252 | 0 | 22 |

Findings:
- **Unforced, fo chooses statistical ranging for about half of our real 3–5-night linkages.** Forcing is
  required, not optional.
- **A `KEY=value` override on fo's command line does not take effect in that run. It is written back into
  `environ.dat` and so takes effect on the next run.** This contaminated my first "defaults" test, which is how
  it was found. Hence the per-fit reset from this template.
- `-j` alone and `MAX_SR_ORBITS=1` in the file each suffice. Both are used.
- Every fit's `Sigmas avail` is still checked. A fit with no covariance (Sigmas avail 0: 22 of 274, all 6
  observations on 3 nights) is reported with `converged=0` and a flag, and is never dropped.
- **fo is unreliable on a multi-object ADES PSV.** In the 274-linkage `observations.psv`, every object after the
  54th failed ("This shows very little motion and is probably a star … not enough observations"), whether or
  not `-N` was used. One 175-object subset aborted in `snprintf_append`. The same linkages fit normally from
  single-linkage files. I did not find the cause, and it does not track file length or position. So every fit
  reads its own single-linkage PSV, and **anyone re-running fo on `observations.psv` should split it the same
  way.**
- fo's own least squares may reject observations (`fo-used-4-of-6` etc.). The rejected obsTimes are recorded in
  `findorb.csv` (`excluded_obsTimes`), and nothing is removed from the linkage.

Certificate: `search/pipeline/check_orbits.py` recomputes every converged orbit's residuals with an independent
two-body + light-time model. It uses my own Kepler solver, DE440 Earth, and the W84 site via astropy, and shares
no code with find_orb.
- On the 252 converged prep fits it agrees with fo's rms to a median |Δ| of 0.0000″, with 0 mismatches. That
  confirms how the elements are reported: heliocentric ecliptic J2000, epoch in TT, obsTime UTC.
- Corrupted copies all fail it:
  - epoch +0.01 d: median rms 8.6″;
  - node and argperi swapped: 6235″;
  - i + 0.01°: 2.6″.
