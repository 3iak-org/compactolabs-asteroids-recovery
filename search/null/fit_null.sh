#!/bin/bash
# find_orb (frozen least-squares recipe, via the frozen fit_orbits.py) on the linkages of the named null realisations.
# usage: fit_null.sh run1 run2 ...      (run from the repo root; PSVs go to data/m1/null/<run>/psv/, fits to results/null/orbits/<run>/)
P=~/dev/projects/asteroids/.venv/bin/python
for r in "$@"; do
  [ -f results/null/orbits/$r/findorb.csv ] && continue
  $P search/null/write_null_psv.py --run $r --out data/m1/null/$r/psv || exit 1
  nice -n 10 $P search/pipeline/fit_orbits.py --config results/pipeline/config/pipeline.json --psv data/m1/null/$r/psv/observations.psv \
      --summary data/m1/null/$r/psv/linkage_summary.csv --out results/null/orbits/$r
done
