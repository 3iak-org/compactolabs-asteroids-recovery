"""Ticket tmvx8b1hn0qft (2): strict purity re-scored with the MPC matches, reported NEXT TO the first score (0.784 stays in the record).
purity_1  (first score, unchanged)  : pure-known / all, labels from JPL sb_ident + Horizons.
purity_2K                          : + linkages whose detections (>= 90%, all of them on >= 3 nights) match ONE designated MPC object.  [K]
purity_2R (NOT the plan's definition): + linkages >= 90% of whose detections match MPC ITF tracklets (a real moving object known to the MPC only
                                       as unlinked tracklets).  Under the plan's strict rule these stay impure; shown for information.
Also: why were these linkages unlabelled (sb_ident cut / no H / ephemeris)?  Tested against the MPC's own designations."""
import os, json
import numpy as np, pandas as pd
R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
L = pd.read_csv(f"{R}/mpc_match_linkages.csv"); C = pd.read_csv(f"{R}/linkage_classification.csv")
n = len(C); pk = int((C.final_class == "pure_known").sum())
nonpure = L[~L.is_control & (L.final_class != "pure_known")].copy()
nonpure["frac_desig"] = nonpure.top_designation_count / nonpure.n_det; nonpure["frac_itf"] = nonpure.n_itf / nonpure.n_det
add_K = nonpure[(nonpure.frac_desig >= 0.9)]; add_R = nonpure[(nonpure.frac_itf >= 0.9) & ~nonpure.linkage_id.isin(add_K.linkage_id)]
out = {"linkages": n, "purity_1_first_score": round(pk / n, 4), "pure_known": pk,
       "added_by_designated_MPC_match": int(len(add_K)), "purity_2K": round((pk + len(add_K)) / n, 4),
       "added_by_ITF_match_ge90pct": int(len(add_R)), "purity_2R_not_plan_definition": round((pk + len(add_K) + len(add_R)) / n, 4)}
r = nonpure[nonpure.final_class == "residue"]
out["residue_n"] = int(len(r)); out["residue_verdicts"] = r.mpc_verdict.value_counts().to_dict()
out["residue_with_designated_match_any"] = int((r.n_designated > 0).sum())
out["residue_itf_tracklets_per_linkage"] = r.n_itf_tracklets.value_counts().sort_index().to_dict()
out["residue_detections_matched_fraction"] = round(float(r.n_matched.sum() / r.n_det.sum()), 4)
ctrl = L[L.is_control]
out["control_pure_known"] = {"n": int(len(ctrl)), "designated_match": int((ctrl.mpc_verdict == "designated_object").sum()), "unmatched": int((ctrl.mpc_verdict == "unmatched").sum()),
                             "other": ctrl.mpc_verdict.value_counts().to_dict()}
json.dump(out, open(f"{R}/mpc_rescore.json", "w"), indent=1); print(json.dumps(out, indent=1))
print(nonpure[nonpure.final_class != "residue"][["linkage_id", "final_class", "n_det", "n_matched", "n_itf", "n_designated", "top_designation", "mpc_verdict"]].to_string())
