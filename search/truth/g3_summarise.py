"""Summarise every sb_ident request attempt in request_log.jsonl (all attempts, incl. retries) by epoch, split/unsplit, outcome."""
import json, sys, re, urllib.parse, collections
import pandas as pd
L = [json.loads(l) for l in open("~/dev/projects/asteroids/data/m1/truth/cache/request_log.jsonl")]
rows = []
for l in L:
    if "sb_ident" not in l["url"] or "two-pass=false" in l["url"]: continue   # first-pass-only probes excluded
    q = urllib.parse.parse_qs(urllib.parse.urlparse(l["url"]).query)
    ot = q["obs-time"][0]
    yr = int(ot[:4]) if ot[:2] == "20" and "-" in ot else int((float(ot) - 2451544.5) / 365.25 + 2000)
    rows.append(dict(t=l["t"], year=yr, split="sb-cdata" in q, status=l["status"], seconds=l["seconds"], attempt=l["attempt"], vlim=q.get("vmag-lim", [""])[0],
                     key=(q["obs-time"][0], q.get("fov-ra-center", q.get("fov-ra-lim", [""]))[0], q.get("sb-cdata", [""])[0], q.get("vmag-lim", [""])[0])))
d = pd.DataFrame(rows)
d["ok"] = d.status == 200
print("sb_ident attempts logged:", len(d), "ok:", int(d.ok.sum()))
print(d.groupby(["split", "year"]).agg(attempts=("ok", "size"), ok=("ok", "sum"), median_s_ok=("seconds", lambda s: s[d.loc[s.index, "ok"]].median())).to_string())
# per distinct request (key): did it eventually succeed, and after how many attempts
g = d.groupby("key").agg(split=("split", "first"), year=("year", "first"), attempts=("ok", "size"), ok=("ok", "max"), total_s=("seconds", "sum"))
print("\ndistinct requests (all retries of one URL grouped):")
print(g.groupby("split").agg(n=("ok", "size"), succeeded=("ok", "sum"), mean_attempts=("attempts", "mean"), median_total_s=("total_s", "median"), max_total_s=("total_s", "max")).to_string())
print("\nstatus codes of failed attempts:", d[~d.ok].status.value_counts().to_dict())
d.drop(columns="key").to_csv(sys.argv[1], index=False)
