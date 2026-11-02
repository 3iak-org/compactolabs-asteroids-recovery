"""Round 2 (adversary items 1 and 3): recompute the whole linkage classification from scratch after the two moves
(L00347 -> known (2025 OG675) [K], by MPC get-obs, results/truth/F1/r2_L00347_2025OG675_matches.csv; L00337 artifact -> residue).
Inputs: linkage_classification.csv (first classification, kept), mpc_match_linkages.csv, mpc_match_detections.csv, linkage_detection_labels.csv, findorb.csv.
Output: results/truth/F1/linkage_classification_r2.csv and linkage_classification_r2_summary.json (the first files are not edited)."""
import json, pandas as pd
R = 'results/truth/F1/'
c = pd.read_csv(R + 'linkage_classification.csv')
c['class_r2'] = c.final_class
c.loc[c.linkage_id == 'L00347', 'class_r2'] = 'known_via_MPC (2025 OG675)'
c.loc[c.linkage_id == 'L00337', 'class_r2'] = 'residue'
c['class_r2'] = c.class_r2.replace({'mislink': 'known_plus_foreign', 'known_plus_one_outlier': 'known_plus_one_outlier'})
m = pd.read_csv(R + 'mpc_match_linkages.csv')
d = pd.read_csv(R + 'mpc_match_detections.csv')
lab = pd.read_csv(R + 'linkage_detection_labels.csv')[['linkage_id', 'measid', 'night']]
x = d.merge(lab, on=['linkage_id', 'measid'], how='left')
frac = x.groupby('linkage_id').matched.mean().rename('itf_det_frac')
c = c.merge(m[['linkage_id', 'n_itf_tracklets', 'mpc_verdict']], on='linkage_id', how='left').merge(frac, on='linkage_id', how='left')
c.to_csv(R + 'linkage_classification_r2.csv', index=False)
res = c[c.class_r2 == 'residue']
out = dict(counts=c.class_r2.value_counts().to_dict(), n=len(c), residue=len(res),
           residue_itf_tracklets=res.n_itf_tracklets.value_counts().sort_index(ascending=False).to_dict(),
           residue_mpc_verdict=res.mpc_verdict.value_counts().to_dict(),
           residue_itf_frac_ge_0p9=int((res.itf_det_frac >= 0.9).sum()), residue_itf_frac_ge_0p5=int((res.itf_det_frac >= 0.5).sum()),
           strict_purity=f"{(c.class_r2=='pure_known').sum()}/{len(c)}",
           purity_with_known_via_MPC=f"{((c.class_r2=='pure_known')|(c.class_r2.str.startswith('known_via_MPC'))).sum()}/{len(c)}",
           night_itf_fraction_residue=(x[x.linkage_id.isin(res.linkage_id)].groupby('night').matched.agg(['sum', 'count']).assign(frac=lambda t: (t['sum'] / t['count']).round(3)).to_dict('index')))
print(json.dumps(out, indent=1, default=str)); json.dump(out, open(R + 'linkage_classification_r2_summary.json', 'w'), indent=1, default=str)
print(c[c.linkage_id.isin(['L00337', 'L00347'])][['linkage_id', 'n_itf_tracklets', 'mpc_verdict', 'itf_det_frac', 'class_r2']])
