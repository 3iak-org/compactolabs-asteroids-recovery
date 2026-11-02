#!/usr/bin/env python
"""Does any null linkage still hold the SAME known object on two different source nights (real cross-night continuity leaking
through the null)? Counted per realisation from the linkage_dets.csv files (src_night = the real night of the detection),
using the truth labels (results/truth/F1/input_labels.csv) after the fact. Also: the number of linkages that hold >=2
different known objects, and the number holding one.

    leak_check.py [--runs results/null/runs] [--out results/null/leak_check.csv]
"""
import argparse, pathlib
import pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--runs", default="results/null/runs"); ap.add_argument("--out", default="results/null/leak_check.csv")
ap.add_argument("--labels", default="results/truth/F1/input_labels.csv"); a = ap.parse_args()
lab = pd.read_csv(a.labels, dtype={"measid": str}).set_index("measid").designation
rows = []
for d in sorted(pathlib.Path(a.runs).iterdir()):
    f = d / "linkage_dets.csv"
    if not f.exists():
        continue
    D = pd.read_csv(f, dtype={"measid": str}); D["des"] = D.measid.map(lab); D = D.dropna(subset=["des"])
    nn = D.groupby(["linkage_id", "des"]).src_night.nunique()
    n_total = len(pd.read_csv(d / "linkages.csv"))
    per = D.groupby("linkage_id").des.nunique()
    rows.append({"run": d.name, "n_linkages": n_total, "linkages_with_same_object_on_2plus_src_nights": int(nn[nn >= 2].reset_index().linkage_id.nunique()),
                 "linkages_with_exactly_1_known_object": int((per == 1).sum()), "linkages_with_2plus_known_objects": int((per >= 2).sum()),
                 "linkages_with_no_known_object": n_total - int(len(per))})
R = pd.DataFrame(rows); R.to_csv(a.out, index=False); print(R.to_string())
