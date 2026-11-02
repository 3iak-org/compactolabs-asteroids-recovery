"""Attack 3, step 3: compare own Horizons positions with ephemerides.csv; timing (start vs mid) from NSC detections chosen with
MY Horizons positions (nearest meas within 1.0" of the mean of the start and mid predictions, so selection favours neither).
Writes a3_ephem_compare.csv, a3_timing_detections.csv, a3_summary.json."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *

H = pd.read_csv(f"{OUT}/a3_horizons_raw.csv"); eph = ephem(); M = meas(); ex = exposures()
S = {}
mid = H[(H.epoch == "mid") & (H.group != "CONTROL_TT")].merge(eph[["designation", "expnum", "ra", "dec", "ra3s_arcsec", "dec3s_arcsec", "V"]],
                                                             on=["designation", "expnum"], suffixes=("", "_t"))
mid["sep"] = sep_arcsec(mid.ra.values, mid.dec.values, mid.ra_t.values, mid.dec_t.values)
mid["d3s"] = np.hypot(mid.ra3s.fillna(0) - mid.ra3s_arcsec.fillna(0), mid.dec3s.fillna(0) - mid.dec3s_arcsec.fillna(0))
mid.to_csv(f"{OUT}/a3_ephem_compare.csv", index=False)
per = mid.groupby(["group", "designation"]).agg(sep_max=("sep", "max"), sep_med=("sep", "median"), d3s_max=("d3s", "max"), dV=("V", lambda s: 0)).reset_index()
S["ephem_compare"] = dict(n_objects=int(mid.designation.nunique()), n_epochs=len(mid), sep_median=round(float(mid.sep.median()), 5),
                          sep_max=round(float(mid.sep.max()), 5), d3sigma_max=round(float(mid.d3s.max()), 4),
                          per_object_sep_max=per.set_index("designation").sep_max.round(5).to_dict())
tt = H[H.group == "CONTROL_TT"].merge(H[(H.epoch == "mid") & (H.group == "TIMING")], on=["designation", "expnum"], suffixes=("_tt", "_ut"))
S["tt_control_sep_max_arcsec"] = round(float(sep_arcsec(tt.ra_tt.values, tt.dec_tt.values, tt.ra_ut.values, tt.dec_ut.values).max()), 5)

# timing
st = H[H.epoch == "start"].set_index(["designation", "expnum"]); md = H[(H.epoch == "mid") & (H.group != "CONTROL_TT")].set_index(["designation", "expnum"])
rows = []
for (d, e), a in st.iterrows():
    b = md.loc[(d, e)]
    m = M[M.expnum == e]
    ra0, de0 = (a.ra + b.ra) / 2, (a.dec + b.dec) / 2
    near = m[(np.abs(m.dec - de0) < 3 / 3600) & (np.abs((m.ra - ra0) * np.cos(np.radians(de0))) < 3 / 3600)]
    if len(near) == 0: continue
    s = sep_arcsec(near.ra.values, near.dec.values, np.full(len(near), ra0), np.full(len(near), de0))
    k = s <= 1.0
    if k.sum() != 1: continue
    r = near[k].iloc[0]
    if r.ndet > 5: continue
    c = np.cos(np.radians(a.dec))
    v = np.array([a.ra_rate, a.dec_rate]) / 3600  # arcsec/s
    sp = np.hypot(*v); u = v / sp
    dxs = np.array([(r.ra - a.ra) * c * 3600, (r.dec - a.dec) * 3600])   # detection - prediction(start)
    dxm = np.array([(r.ra - b.ra) * c * 3600, (r.dec - b.dec) * 3600])   # detection - prediction(mid)
    rows.append(dict(designation=d, group=a.group, expnum=e, measid=r.measid, rate_arcsec_s=sp, tau_after_start_s=dxs @ u / sp,
                     along_mid=dxm @ u, cross_mid=dxm[0] * -u[1] + dxm[1] * u[0], sep_start=np.hypot(*dxs), sep_mid=np.hypot(*dxm), V=a.V))
T = pd.DataFrame(rows); T.to_csv(f"{OUT}/a3_timing_detections.csv", index=False)
po = T.groupby("designation").tau_after_start_s.mean()
rng = np.random.default_rng(7); bs = [rng.choice(po.values, len(po)).mean() for _ in range(5000)]
tim = T[T.group == "TIMING"]; pt = tim.groupby("designation").tau_after_start_s.mean()
S["timing_all"] = dict(n_det=len(T), n_obj=int(T.designation.nunique()), tau_mean=round(float(T.tau_after_start_s.mean()), 2),
                       per_object_mean=round(float(po.mean()), 2), per_object_sem=round(float(po.std(ddof=1) / np.sqrt(len(po))), 2),
                       boot95=np.percentile(bs, [2.5, 97.5]).round(2).tolist(),
                       median_sep_mid=round(float(T.sep_mid.median()), 3), median_sep_start=round(float(T.sep_start.median()), 3),
                       frac_closer_to_mid=round(float((T.sep_mid < T.sep_start).mean()), 3), cross_mean=round(float(T.cross_mid.mean()), 4))
S["timing_TIMING_group"] = dict(n_det=len(tim), n_obj=int(tim.designation.nunique()), per_object_mean=round(float(pt.mean()), 2),
                                per_object_sem=round(float(pt.std(ddof=1) / np.sqrt(len(pt))), 2),
                                along_mid_median=round(float(tim.along_mid.median()), 4))
json.dump(S, open(f"{OUT}/a3_summary.json", "w"), indent=1)
print(json.dumps(S, indent=1))
