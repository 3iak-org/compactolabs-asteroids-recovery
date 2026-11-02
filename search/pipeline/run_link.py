#!/usr/bin/env python
"""Run make_tracklets -> heliolinc -> link_purify on a select_dets.py output dir, with every parameter taken
from pipeline.json; the exact command lines, exit codes and output line counts go to <dir>/commands.json.

    run_link.py --config results/pipeline/config/pipeline.json --run <dir> [--threads N]
"""
import argparse, json, pathlib, subprocess, time
ap = argparse.ArgumentParser(); ap.add_argument("--config", required=True); ap.add_argument("--run", required=True)
a = ap.parse_args()
ROOT = pathlib.Path(__file__).resolve().parents[2]
cfg = json.load(open(a.config)); R = pathlib.Path(a.run).resolve()
E = pathlib.Path("~/dev/projects/asteroids/.envs/pipeline"); T = E / "testdata/heliolinx-aux-03e3411"
earth = ROOT / cfg["earth_file"]; obscode = T / "ObsCodesNew.txt"
mt, hl, lp = cfg["make_tracklets"], cfg["heliolinc"], cfg["link_purify"]
steps = [
    ["nice", "-n", "10", str(E / "bin/make_tracklets"), "-dets", "dets.csv", "-imgs", "imgs.txt", "-outimgs", "outimgs.txt",
     "-pairdets", "pairdets.csv", "-tracklets", "tracklets.csv", "-trk2det", "trk2det.csv", "-colformat", "colformat.txt",
     *sum([[f"-{k}", str(v)] for k, v in mt.items()], []), "-earth", str(earth), "-obscode", str(obscode)],
    ["nice", "-n", "10", str(E / "bin/heliolinc"), "-imgs", "outimgs.txt", "-pairdets", "pairdets.csv", "-tracklets", "tracklets.csv",
     "-trk2det", "trk2det.csv", "-obspos", str(earth), "-heliodist", str(T / hl["hypotheses"]),
     *sum([[f"-{k}", str(v)] for k, v in hl.items() if k != "hypotheses"], []), "-outsum", "sum.csv", "-clust2det", "clust2det.csv"],
    ["nice", "-n", "10", str(E / "bin/link_purify"), "-imgs", "outimgs.txt", "-pairdet", "pairdets.csv", "-lflist", "lflist",
     *sum([[f"-{k}", str(v)] for k, v in lp.items()], []), "-outsum", "LPsum.csv", "-clust2det", "LPclust2det.csv"],
]
(R / "lflist").write_text("sum.csv clust2det.csv\n")
log = []
for cmd in steps:
    t0 = time.time(); p = subprocess.run(cmd, cwd=R, capture_output=True, text=True)
    name = pathlib.Path(cmd[3]).name; (R / f"{name}.log").write_text(p.stdout + p.stderr)
    log.append({"step": name, "cmd": " ".join(cmd), "exit": p.returncode, "seconds": round(time.time() - t0, 1)})
    if p.returncode:
        break
for f in ("pairdets.csv", "tracklets.csv", "sum.csv", "LPsum.csv", "LPclust2det.csv"):
    if (R / f).exists():
        log.append({"file": f, "data_lines": sum(1 for _ in open(R / f)) - 1})
(R / "commands.json").write_text(json.dumps(log, indent=1) + "\n")
print(json.dumps([x for x in log if "file" in x or x.get("exit")]))
