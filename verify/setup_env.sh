#!/bin/bash
# Rebuild the check-recovery OpenOrb environment (gitignored) at .envs/verify/ of the primary
# checkout.  Pins are in verify/TOOLS.md.  No conda/mamba on the box: a user-space static
# micromamba is downloaded into the env dir.
set -euo pipefail
E=~/dev/projects/asteroids/.envs/verify
mkdir -p "$E/bin"
if [ ! -x "$E/bin/micromamba" ]; then
  curl -sL https://micro.mamba.pm/api/micromamba/linux-64/2.10.0 -o "$TMPDIR/mm.tar.bz2"
  tar -xjf "$TMPDIR/mm.tar.bz2" -C "$TMPDIR" bin/micromamba && mv "$TMPDIR/bin/micromamba" "$E/bin/"
fi
export MAMBA_ROOT_PREFIX="$E/mamba"
nice -n 10 "$E/bin/micromamba" create -y -q -p "$E/env" -c conda-forge \
  "openorb=1.3.0=np2py311h1ed92eb_1" "openorb-data=1.0.1.20181028" "openorb-data-de430=1.0" \
  "python=3.11.18" "numpy=2.4.6" "scipy=1.16.3"
# refreshed OBSCODE / ET-UT tables (needs the project venv for astropy_iers_data):
HERE="$(cd "$(dirname "$0")" && pwd)"
~/dev/projects/asteroids/.venv/bin/python "$HERE/oorb/build_data.py"
# Patched oorb (verify/oorb/burnin_max.patch) built from the v1.3.0 source with conda-forge gfortran:
nice -n 10 "$E/bin/micromamba" create -y -q -p "$E/build" -c conda-forge "gfortran=14" make
mkdir -p "$E/src" && cd "$E/src"
curl -sL https://github.com/oorb/oorb/archive/refs/tags/v1.3.0.tar.gz -o oorb-1.3.0.tar.gz
echo "f725a4986e72a9e0ed5f2ca3a05ba17f3d5d6b39147e547e015c875281d4d018  oorb-1.3.0.tar.gz" | sha256sum -c
rm -rf oorb-1.3.0 && tar xzf oorb-1.3.0.tar.gz && cd oorb-1.3.0
patch -p1 < "$HERE/oorb/burnin_max.patch"
export PATH="$E/build/bin:$PATH"
./configure gfortran opt --prefix="$E/patched"
nice -n 10 make || true   # the final link fails on -llapack; relink against the env's LAPACK:
(cd build && gfortran -O2 -fPIC -std=f95 -fall-intrinsics -cpp -flto -pipe -funroll-loops \
   -fstack-arrays -fno-protect-parens oorb.o ../lib/liboorb.a -L"$E/env/lib" \
   -Wl,-rpath,"$E/env/lib" -llapack -o ../main/oorb)
mkdir -p "$E/patched/bin" && cp main/oorb "$E/patched/bin/oorb"
