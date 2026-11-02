"""D11 (referee, 2026-11-02): the registered quantity 'Orbits: recovered objects with a converged find_orb
least-squares fit, >= 0.90 (reported)', computed for the 270 recovered objects of the delta=0.5 denominator
(truth membership: linkage_object_membership.csv, >=3 nights and >=90% the object; recovered flag from
stage_attribution_delta0.5.csv) against both find_orb runs. Writes results/truth/F1/orbit_fraction.json."""
import json, pandas as pd
R = 'results/truth/F1/'
s = pd.read_csv(R + 'stage_attribution_delta0.5.csv')
m = pd.read_csv(R + 'linkage_object_membership.csv')
rec = set(s[s.S4_recovered].designation)
mm = m[(m.nights >= 3) & (m.frac >= 0.9) & m.designation.isin(rec)]
assert mm.designation.nunique() == len(rec) == 270 and mm.linkage_id.nunique() == 270
out = {}
for name in ['orbits', 'orbits_floor0.1']:
    f = pd.read_csv(f'results/pipeline/{name}/findorb.csv')
    d = mm.merge(f, on='linkage_id', how='left')
    ok = (d.converged == 1) & (d.sigmas_avail == 1) & d.fo_mode.fillna('').str.startswith('least-squares')
    out[name] = dict(recovered=len(d), converged_ls=int(ok.sum()), fraction=round(ok.sum() / len(d), 4),
                     not_converged=sorted(d[~ok].linkage_id))
    print(name, out[name])
json.dump(out, open(R + 'orbit_fraction.json', 'w'), indent=1)
