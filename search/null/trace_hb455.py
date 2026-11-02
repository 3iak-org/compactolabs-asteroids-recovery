#!/usr/bin/env python
"""Trace (2014 HB455) through the FROZEN heliolinx outputs (read-only) and re-run link_purify, with the frozen parameters
and -verbose 1, on (a) the subset of heliolinc clusters that contain any HB455 detection and (b) each such cluster alone,
to see at which step link_purify drops it. Truth labels (results/truth/F1/input_labels.csv) are read for this task only.

    trace_hb455.py --run <frozen run dir> --labels results/truth/F1/input_labels.csv --out results/null/hb455 --scratch <dir>
"""
import argparse, json, pathlib, subprocess, re
import numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--labels", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--scratch", required=True); ap.add_argument("--designation", default="HB455")
a = ap.parse_args(); R = pathlib.Path(a.run); O = pathlib.Path(a.out); Sx = pathlib.Path(a.scratch); O.mkdir(parents=True, exist_ok=True); Sx.mkdir(parents=True, exist_ok=True)
E = pathlib.Path("~/dev/projects/asteroids/.envs/pipeline")
rd = lambda f: pd.read_csv(R / f).rename(columns=lambda c: c.lstrip("#"))
il = pd.read_csv(a.labels); h = set(il[il.designation.fillna("").str.contains(a.designation)].measid)
dets = pd.read_csv(R / "dets.csv", dtype={"measid": str}); dh = dets[dets.measid.isin(h)]
pdets, trk, t2d, sm, c2d, lp, lpc = (rd(f) for f in ("pairdets.csv", "tracklets.csv", "trk2det.csv", "sum.csv", "clust2det.csv", "LPsum.csv", "LPclust2det.csv"))
rows = set(pdets.index[pdets.idstring.isin(set(dh.idx))])
out = {"n_labelled_detections": len(h), "n_in_input_dets": len(dh), "n_in_pairdets": len(rows),
       "nights": sorted({int(np.floor(m - (4.7204 + 12) / 24)) for m in dh.mjd_mid}), "exposures": int(dh.exposure.nunique())}
# tracklets
tl = {}
for tid, g in t2d[t2d.detnum.isin(rows)].groupby("trk_ID"):
    mem = t2d[t2d.trk_ID == tid].detnum.tolist()
    tl[int(tid)] = {"n_members": len(mem), "n_hb455": int(g.shape[0]), "pure": len(mem) == g.shape[0], "npts": int(trk.set_index("trk_ID").npts[tid])}
out["tracklets"] = tl
# heliolinc clusters
hc = c2d[c2d.detnum.isin(rows)]
cl = sorted(hc.clusternum.unique())
per = {int(c): {"hb455_dets": int(hc[hc.clusternum == c].shape[0]), "size": int((c2d.clusternum == c).sum())} for c in cl}
out["heliolinc_clusters_with_any_hb455"] = len(cl)
out["heliolinc_clusters_with_all_hb455_tracklets"] = int(sum(v["hb455_dets"] == len(rows) for v in per.values()))
out["max_hb455_dets_in_one_cluster"] = max(v["hb455_dets"] for v in per.values())
out["min_cluster_size_with_all_hb455"] = min((v["size"] for v in per.values() if v["hb455_dets"] == len(rows)), default=None)
out["pure_hb455_cluster_in_heliolinc"] = any(v["size"] == v["hb455_dets"] for v in per.values())
out["in_link_purify_output"] = int(lpc.detnum.isin(rows).sum())
# subset run of link_purify with the frozen parameters
sub = Sx / "all89"; sub.mkdir(exist_ok=True)
def run_subset(clusters, d):
    d.mkdir(exist_ok=True)
    m = {c: i for i, c in enumerate(clusters)}
    s = sm[sm.clusternum.isin(clusters)].copy(); s["clusternum"] = s.clusternum.map(m); s = s.sort_values("clusternum")
    c = c2d[c2d.clusternum.isin(clusters)].copy(); c["clusternum"] = c.clusternum.map(m); c = c.sort_values("clusternum", kind="stable")
    s.rename(columns={"clusternum": "#clusternum"}).to_csv(d / "sum.csv", index=False)
    c.rename(columns={"clusternum": "#clusterNum"}).rename(columns={"#clusterNum": "#clusternum"}).to_csv(d / "clust2det.csv", index=False)
    (d / "lflist").write_text("sum.csv clust2det.csv\n")
    p = subprocess.run([str(E / "bin/link_purify"), "-imgs", str(R / "outimgs.txt"), "-pairdet", str(R / "pairdets.csv"), "-lflist", "lflist",
                        "-maxrms", "100000.0", "-outsum", "LPsum.csv", "-clust2det", "LPclust2det.csv", "-verbose", "1"], cwd=d, capture_output=True, text=True)
    (d / "link_purify.log").write_text(p.stdout + p.stderr)
    return p, m
p, m = run_subset(cl, sub)
log = (sub / "link_purify.log").read_text()
out["subset_run_exit"] = p.returncode
acc = pd.read_csv(sub / "LPsum.csv").rename(columns=lambda c: c.lstrip("#")) if (sub / "LPsum.csv").stat().st_size else pd.DataFrame()
out["subset_accepted_clusters"] = int(len(acc))
# per-cluster outcome from the verbose log
res = {}
cur = None
for line in log.splitlines():
    mm = re.match(r"Fitting cluster (\d+) of \d+(?: minus (\d+) outliers)?: *astromrms = ([\d.eE+-]+) arcsec, dup=(\d)", line)
    if mm:
        res.setdefault(int(mm.group(1)), []).append((int(mm.group(2) or 0), float(mm.group(3)), int(mm.group(4)))); continue
    for key in ("Cluster became invalid, REJECTING", "Cluster became too small: REJECTED.", "Weird cluster case, REJECTING", "Cluster is too small: REJECTED."):
        if line.startswith(key) and res:
            res.setdefault("events", []).append(key)
out["subset_log_lines"] = len(log.splitlines())

# each heliolinc cluster alone (isolates the fit/rejection stage from the greedy duplicate-resolution stage)
import collections
lab = il.set_index("measid").designation
rowsd = []
for c in cl:
    d = Sx / f"one_{c}"; p, mp = run_subset([c], d)
    lg = (d / "link_purify.log").read_text().splitlines()
    first = None; last = None; end = "?"
    for l in lg:
        mm = re.match(r"Fitting cluster 0 of 1( minus (\d+) outliers)?:.*astromrms = ([\d.]+) arcsec, dup=(\d)", l)
        if mm:
            if not mm.group(1): first = (float(mm.group(3)), int(mm.group(4)))
            last = (float(mm.group(3)), int(mm.group(2) or 0))
        if l.startswith("Cluster became too small"): end = "rejected: rms still >1 arcsec (or time-duplicates) when the rejection budget ran out"
        elif l.startswith("Cluster became invalid"): end = "rejected: fell below 3 nights or 6 detections during outlier removal"
        elif "astromrms success" in l: end = "purified to rms<=1 arcsec"
        elif l.startswith("Writing out good cluster"): end = "good at first fit"
    row = {"heliolinc_cluster": int(c), "size": per[int(c)]["size"], "hb455_dets_in": per[int(c)]["hb455_dets"], "first_fit_rms_arcsec": first[0] if first else None,
           "first_fit_has_time_duplicates": first[1] if first else None, "last_rms_arcsec": last[0] if last else None, "n_rejected": last[1] if last else None, "outcome": end}
    acc1 = pd.read_csv(d / "LPclust2det.csv").rename(columns=lambda x: x.lstrip("#")) if (d / "LPclust2det.csv").exists() else pd.DataFrame(columns=["detnum"])
    if len(acc1):
        ids = pdets.loc[acc1.detnum.values, "idstring"].astype(int).values
        labs = collections.Counter(str(lab.get(dets.set_index("idx").measid[i])) for i in ids)
        row.update(final_n=int(len(acc1)), final_hb455=int(sum(1 for i in ids if dets.set_index("idx").measid[i] in h)), final_top=max(labs, key=labs.get), final_top_n=max(labs.values()))
    rowsd.append(row)
oc = pd.DataFrame(rowsd); oc.to_csv(O / "cluster_outcomes.csv", index=False)
out["per_cluster_alone_outcomes"] = oc.outcome.value_counts().to_dict()
out["per_cluster_alone_outcomes_for_clusters_with_all_hb455_tracklets"] = oc[oc.hb455_dets_in == len(rows)].outcome.value_counts().to_dict()
out["first_fit_rms_arcsec_quantiles_min_med_max"] = [float(oc.first_fit_rms_arcsec.min()), float(oc.first_fit_rms_arcsec.median()), float(oc.first_fit_rms_arcsec.max())]
out["purified_clusters_final_hb455_dets"] = oc[oc.final_n.notna()][["heliolinc_cluster", "final_n", "final_hb455", "final_top", "final_top_n"]].to_dict("records") if "final_n" in oc else []
# a synthetic PURE cluster: just the 14 HB455 pairdets, with the summary row of the smallest cluster that holds all three tracklets
best = min((c for c in cl if per[int(c)]["hb455_dets"] == len(rows)), key=lambda c: per[int(c)]["size"])
d = Sx / "pure"; d.mkdir(exist_ok=True)
srow = sm[sm.clusternum == best].copy(); srow["clusternum"] = 0
rr = sorted(rows); srow["uniquepoints"] = len(rr); srow["obsnights"] = 3; srow["pairnum"] = 3
srow.rename(columns={"clusternum": "#clusternum"}).to_csv(d / "sum.csv", index=False)
pd.DataFrame({"#clusternum": 0, "detnum": rr}).to_csv(d / "clust2det.csv", index=False)
(d / "lflist").write_text("sum.csv clust2det.csv\n")
p = subprocess.run([str(E / "bin/link_purify"), "-imgs", str(R / "outimgs.txt"), "-pairdet", str(R / "pairdets.csv"), "-lflist", "lflist", "-maxrms", "100000.0",
                    "-outsum", "LPsum.csv", "-clust2det", "LPclust2det.csv", "-verbose", "1"], cwd=d, capture_output=True, text=True)
(d / "link_purify.log").write_text(p.stdout + p.stderr)
pl = [l for l in p.stdout.splitlines() if "astromrms" in l or "Accepted" in l or "REJECT" in l]
out["synthetic_pure_hb455_cluster_through_link_purify"] = {"seeded_from_heliolinc_cluster": int(best), "log": pl}
(O / "trace.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
print(json.dumps(out, indent=1, default=str))
