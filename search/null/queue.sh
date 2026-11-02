#!/bin/bash
# Queue of null realisations; any number of workers can run it at once (a job is claimed with an atomic mkdir).
# usage: queue.sh   (run from the repo root). Each run is single-threaded; the frozen run_link.py applies nice -n 10.
# Total CPU is kept well under 1 core by the number of workers started (see results/null/README.md).
P=~/dev/projects/asteroids/.venv/bin/python
mkdir -p data/m1/null/.claims
run() { name=$1; shift; [ -f results/null/runs/$name/summary.json ] && return 0
        mkdir data/m1/null/.claims/$name 2>/dev/null || return 0; $P search/null/run_null.py --name $name -- "$@" ; }
# permutation nulls: all 10 permutations of the 5 nights in which no pair of nights keeps its real time gap (see make_null.py)
for p in 1,3,0,2,4 2,0,3,1,4 3,0,2,4,1 4,2,0,3,1 0,2,4,1,3 0,3,1,4,2 1,4,2,0,3 2,4,1,3,0 3,1,4,2,0 4,1,3,0,2; do
  run perm_${p//,/} --perm $p
done
# sky-offset nulls: independent random draws
for s in 101 102 103 104 105 106 107 108 109 110; do run sky_$s --sky-seed $s; done
# positive control: 20 synthetic linear movers planted into the identity-permutation input
run plant_identity --identity --plant 20 --plant-seed 7
