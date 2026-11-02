"""Phase 2 (2): difi 1.1 findability and found/purity metrics on the F1 run.  Run with .envs/truth/difi1/bin/python -I.
observations = the 39,753 detections that passed comp's input rule (truth = Horizons label, or UNK_<measid> when unlabelled);
findable = difi 'nightly_linkages' metric: >=2 observations within 0.0625 d (1.5 h) on each of >=3 nights;
found/pure/partial/mixed = analyzeLinkages with min_obs=6 (3 nights x 2) and contamination_percentage=10 (the >=90% rule).
difi is a cross-check of the project's own definitions (p2_attribution.py), which count nights, not observations."""
import os, json, sys
import numpy as np, pandas as pd, difi
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
RUN = "~/dev/projects/asteroids/data/m1/pipeline/run"
dets = pd.read_csv(f"{RUN}/dets.csv", usecols=["measid", "mjd_mid"])
lab = pd.read_csv(f"{R}/input_labels.csv", usecols=["measid", "designation", "night"])
o = dets.merge(lab, on="measid")
o["truth"] = np.where(o.designation.notna(), o.designation, "UNK_" + o.measid)
obs = pd.DataFrame({"obs_id": o.measid.astype(object), "truth": o.truth.astype(object), "time": o.mjd_mid, "night": pd.factorize(o.night)[0]})
link = pd.read_csv(f"{D}/pipeline_in/linkages.csv"); link = link[["linkage_id", "measid"]].rename(columns={"measid": "obs_id"})
link["linkage_id"] = link.linkage_id.astype(object); link["obs_id"] = link.obs_id.astype(object)
den = pd.read_csv(f"{R}/denominator.csv"); D05 = set(den.designation[den["in_delta0.5"]])
cls = {"D05": sorted(D05)}
all_truths, findable_obs, summ = difi.analyzeObservations(obs, metric="nightly_linkages", linkage_min_obs=2, max_obs_separation=0.0625, min_linkage_nights=3,
                                                          column_mapping={"obs_id": "obs_id", "truth": "truth", "time": "time", "night": "night"})
print(summ.to_string())
all_truths["truth"] = all_truths.truth.astype(object)
all_link, all_truths2, summary = difi.analyzeLinkages(obs, link, all_truths=all_truths, min_obs=6, contamination_percentage=10.0)
print(summary.to_string())
all_link.to_csv(f"{R}/difi_linkages.csv", index=False); all_truths2.to_csv(f"{R}/difi_truths.csv", index=False)
t = all_truths2; t["in_D05"] = t.truth.isin(D05)
out = {"difi_version": difi.__version__, "findable_all": int(t.findable.sum()), "found_all": int(((t.findable == 1) & (t.found == 1)).sum()) if "found" in t else None}
for nm, s in (("D05_301", t[t.in_D05]), ("outside_D05", t[~t.in_D05 & ~t.truth.str.startswith("UNK_")])):
    out[nm] = {"truths": len(s), "findable": int(s.findable.sum()), "found": int(s.found.sum()), "found_and_findable": int(((s.findable == 1) & (s.found == 1)).sum())}
print(json.dumps(out, indent=1)); json.dump(out, open(f"{R}/difi_scores.json", "w"), indent=1)
print(all_link.columns.tolist()); print(all_link.linkage_class.value_counts() if "linkage_class" in all_link else "")
