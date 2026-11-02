"""Single-night targets (the non-known tracklets of the mislinks L00383/4/5, night by night): object positions at the
tracklet's mean time interpolated (or extrapolated) linearly between the two census epochs T1 and T0; offset and
within-night rate compared (sb_ident topocentric rates, averaged over the two epochs, against the tracklet's fitted
rate).  Lists every census object within 300".  Output: single_night.csv"""
import numpy as np, pandas as pd
T0, T1 = 2456772.607314, 2456770.588134
t = pd.read_csv("targets.csv"); d = pd.read_csv("target_detections.csv")
c0 = pd.read_csv("census_T0.csv").drop_duplicates("name").set_index("name"); c1 = pd.read_csv("census_T1.csv").drop_duplicates("name").set_index("name")
both = c0.index.intersection(c1.index); A, B = c0.loc[both], c1.loc[both]
rows = []
for _, r in t[t.kind.str.startswith("mislink")].iterrows():
    g = d[d.target_id == r.target_id]
    for n, h in g.groupby(np.floor(g.jd - 0.3)):
        tm = h.jd.mean(); f = (tm - T1) / (T0 - T1)
        ra = B.ra.values + f * (A.ra.values - B.ra.values); de = B.dec.values + f * (A.dec.values - B.dec.values)
        cd = np.cos(np.radians(h.dec.mean()))
        th = (h.jd.values - tm) * 24
        if len(h) > 1:
            vx = np.polyfit(th, (h.ra.values - h.ra.mean()) * cd * 3600, 1)[0]; vy = np.polyfit(th, (h.dec.values - h.dec.mean()) * 3600, 1)[0]
        else: vx = vy = np.nan
        x0 = h.ra.mean() + (np.polyfit(th, h.ra.values, 1)[1] - h.ra.mean() if len(h) > 1 else 0)
        y0 = np.polyfit(th, h.dec.values, 1)[1] if len(h) > 1 else h.dec.mean()
        off = np.hypot((ra - x0) * cd * 3600, (de - y0) * 3600)
        vr = (A.ra_rate.values + B.ra_rate.values) / 2; vd = (A.dec_rate.values + B.dec_rate.values) / 2
        for i in np.where(off <= 300)[0]:
            rows.append(dict(target_id=r.target_id, night_jd=int(n), n_det=len(h), name=both[i], V=A.V.values[i], mag=h.mag.median(),
                             offset=off[i], drate=np.hypot(vr[i] - vx, vd[i] - vy), trk_rate=(vx, vy)))
pd.DataFrame(rows).sort_values(["target_id", "night_jd", "offset"]).drop_duplicates(["night_jd", "name", "offset"]).to_csv("single_night.csv", index=False)
print(pd.DataFrame(rows).sort_values("offset").drop_duplicates(["night_jd", "name"]).round(2).to_string())
