#!/bin/bash
# Read-only download of the MPC's public observation flat files, then filter to W84 and 2014-04-21..28 (obs80: date cols 16-25, station cols 78-80).
# ITF, UnnObs, CmtObs are kept whole (gz); NumObs (9.1 GB) is stream-filtered and only the filtered rows are kept.  One process, nice 10.
# Source headers (Last-Modified, ETag, Content-Length) and sha256 of the downloaded bytes are written to mpc_sources.txt.  Run 2026-11-01.
set -u
D=~/dev/projects/asteroids/data/m1/truth/mpc; cd $D
UA="asteroids-m1/truth (research; contact via repo)"
PAT='^.{15}2014 04 2[1-8].{52}W84$'
fetch() {  # name url keep
  name=$1; url=$2; keep=$3
  echo "== $name $url" >> mpc_sources.txt
  curl -sIL -A "$UA" "$url" | grep -i -E "^HTTP|content-length|last-modified|etag" >> mpc_sources.txt
  echo "download_start_utc $(date -u +%FT%TZ)" >> mpc_sources.txt
  if [ "$keep" = keep ]; then
    nice -n 10 curl -sL -A "$UA" "$url" -o $name.gz
    sha256sum $name.gz >> mpc_sources.txt
    nice -n 10 zcat $name.gz | nice -n 10 grep -a -E "$PAT" > ${name}_W84_2014-04-21_28.obs80
  else
    nice -n 10 curl -sL -A "$UA" "$url" | tee >(sha256sum >> mpc_sources.txt) | nice -n 10 zcat | nice -n 10 grep -a -E "$PAT" > ${name}_W84_2014-04-21_28.obs80
  fi
  echo "download_end_utc $(date -u +%FT%TZ) filtered_rows $(wc -l < ${name}_W84_2014-04-21_28.obs80)" >> mpc_sources.txt
}
fetch itf https://www.minorplanetcenter.net/iau/ITF/itf.txt.gz keep
fetch UnnObs https://www.minorplanetcenter.net/iau/ECS/MPCAT-OBS/UnnObs.txt.gz keep
fetch CmtObs https://www.minorplanetcenter.net/iau/ECS/MPCAT-OBS/CmtObs.txt.gz keep
fetch NumObs https://www.minorplanetcenter.net/iau/ECS/MPCAT-OBS/NumObs.txt.gz stream
echo ALLDONE >> mpc_sources.txt
