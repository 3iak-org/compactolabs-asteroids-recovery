#!/usr/bin/env python
"""One null realisation, end to end: make_null.py -> the FROZEN run_link.py (make_tracklets, heliolinc, link_purify, same
pipeline.json) -> a summary of what came out.

    run_null.py --name perm_13024 -- --perm 1,3,0,2,4              # everything after -- goes to make_null.py
    run_null.py --name sky_101 -- --sky-seed 101

Bulk intermediates go to data/m1/null/<name>/ (gitignored); the small committed record goes to results/null/runs/<name>/:
null.json (what was done to the input), commands.json (frozen run_link.py's exact command lines), LPsum.csv,
linkage_dets.csv (linkage_id,measid,src_idx,src_night,night), linkages.csv (one row per linkage), summary.json (funnel,
provenance, sha256 of the intermediates). Nothing here edits search/pipeline/; run_link.py is called as-is.
"""
import argparse, hashlib, json, pathlib, platform, shutil, subprocess, sys, time, datetime
import numpy as np, pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True)
ap.add_argument("--src", default="~/dev/projects/asteroids/data/m1/pipeline/run")
ap.add_argument("--config", default="results/pipeline/config/pipeline.json")
ap.add_argument("--data-root", default="data/m1/null"); ap.add_argument("--out-root", default="results/null/runs")
ap.add_argument("--taskset", default=None, help="CPU list for taskset, e.g. 3")
ap.add_argument("rest", nargs=argparse.REMAINDER)
a = ap.parse_args()
ROOT = pathlib.Path(__file__).resolve().parents[2]
P = sys.executable
mk = a.rest[1:] if a.rest and a.rest[0] == "--" else a.rest
D = ROOT / a.data_root / a.name; O = ROOT / a.out_root / a.name
D.mkdir(parents=True, exist_ok=True); O.mkdir(parents=True, exist_ok=True)
pre = ["taskset", "-c", a.taskset] if a.taskset else []

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def run(cmd):
    t0 = time.time(); p = subprocess.run(pre + cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"FAILED {' '.join(cmd)}\n{p.stdout}\n{p.stderr}")
    return round(time.time() - t0, 1), p.stdout

t_make, _ = run([P, str(ROOT / "search/null/make_null.py"), "--src", a.src, "--out", str(D), *mk])
t_link, out = run([P, str(ROOT / "search/pipeline/run_link.py"), "--config", str(ROOT / a.config), "--run", str(D)])

dets = pd.read_csv(D / "dets.csv", dtype={"measid": str})
idm = pd.read_csv(D / "idx_map.csv", dtype={"measid": str})
pdets = pd.read_csv(D / "pairdets.csv"); pdets.columns = [c.lstrip("#") for c in pdets.columns]
c2d = pd.read_csv(D / "LPclust2det.csv"); c2d.columns = [c.lstrip("#") for c in c2d.columns]
summ = pd.read_csv(D / "LPsum.csv"); summ.columns = [c.lstrip("#") for c in summ.columns]
fun = json.load(open(D / "commands.json"))
funnel = {x["file"]: x["data_lines"] for x in fun if "file" in x}

L = pd.DataFrame({"cluster": c2d.clusternum.values, "idx": pdets.loc[c2d.detnum.values, "idstring"].astype(int).values})
L = L.merge(dets, on="idx").merge(idm[["idx", "src_idx", "nk"]].rename(columns={"nk": "src_nk"}), on="idx")
order = {c: i for i, c in enumerate(summ.clusternum.values)}
L["linkage_id"] = L.cluster.map(lambda c: f"N{order[c] + 1:05d}")
L["night"] = np.floor(L.mjd_mid - (4.7204 + 12) / 24).astype(int)
g = L.groupby("linkage_id")
S = pd.DataFrame({"n_det": g.size(), "n_nights": g.night.nunique(), "n_src_nights": g.src_nk.nunique(),
                  "arc_days": g.mjd_mid.max() - g.mjd_mid.min(), "mag_median": g.mag_auto.median(),
                  "n_fake": g.measid.apply(lambda s: int(s.str.startswith("fake.").sum())),
                  "repeated_exposure": g.exposure.apply(lambda s: int(s.duplicated().sum()))})
S["cluster"] = g.cluster.first()
sm = summ.set_index("clusternum")
S["astromRMS_arcsec"] = S.cluster.map(sm.astromRMS); S["totRMS_km"] = S.cluster.map(sm.totRMS)
S["orbit_a"] = S.cluster.map(sm.orbit_a); S["orbit_e"] = S.cluster.map(sm.orbit_e)
S["heliohyp0"] = S.cluster.map(sm.heliohyp0)
S = S.reset_index()
dup = L.duplicated("idx", keep=False)
L[["linkage_id", "measid", "src_idx", "src_nk", "night", "exposure", "mag_auto"]].rename(columns={"src_nk": "src_night"}).to_csv(O / "linkage_dets.csv", index=False)
S.to_csv(O / "linkages.csv", index=False)
shutil.copy(D / "LPsum.csv", O / "LPsum.csv"); shutil.copy(D / "commands.json", O / "commands.json"); shutil.copy(D / "null.json", O / "null.json")
git = lambda *c: subprocess.run(["git", "-C", str(ROOT), *c], capture_output=True, text=True).stdout.strip()
sel = json.load(open(pathlib.Path(a.src) / "selection.json"))
summary = {
    "name": a.name, "null_args": mk, "n_linkages": int(len(S)), "n_linked_dets": int(len(L)),
    "n_linkages_by_nights": {int(k): int(v) for k, v in S.n_nights.value_counts().sort_index().items()},
    "n_linkages_with_fake": int((S.n_fake > 0).sum()),
    "detections_in_more_than_one_linkage": int(L[dup].idx.nunique()),
    "funnel": {"input_dets": int(len(dets)), "pairdets": funnel.get("pairdets.csv"), "tracklets": funnel.get("tracklets.csv"),
               "heliolinc_clusters": funnel.get("sum.csv"), "linkages": funnel.get("LPsum.csv")},
    "frozen_real_funnel": {"input_dets": 39753, "pairdets": 28513, "tracklets": 27070, "heliolinc_clusters": 8093, "linkages": 385},
    "seconds": {"make_null": t_make, "run_link": t_link},
    "sha256": {f: sha(D / f) for f in ("dets.csv", "imgs.txt", "pairdets.csv", "tracklets.csv", "sum.csv", "LPsum.csv", "LPclust2det.csv")},
    "provenance": {"command": " ".join(sys.argv), "git_sha": git("rev-parse", "HEAD"), "git_dirty": bool(git("status", "--porcelain", "search", "results/pipeline")),
                   "host": platform.node(), "kernel": platform.release(), "date_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                   "src_run": a.src, "src_dets_sha256": sha(pathlib.Path(a.src) / "dets.csv"), "config": a.config,
                   "config_sha256": sha(ROOT / a.config)},
}
(O / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
print(json.dumps({k: summary[k] for k in ("name", "n_linkages", "n_linked_dets", "n_linkages_by_nights", "funnel", "seconds")}))
