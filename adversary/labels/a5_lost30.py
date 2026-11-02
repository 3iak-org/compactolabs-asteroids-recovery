"""Attack 5: the 30 denominator objects lost at the detection stage. Are some in the data beyond the label radius?
For each lost object and exposure, take meas rows passing the input rule (ndet<=5, deltamjd<0.5) within W of the Horizons
prediction (ephemerides.csv). A real but mispredicted object shows the SAME offset (prediction -> detection) in every exposure
of a night (ephemeris error is constant over 19 min) and an offset that drifts smoothly (linear in time) over the nights.
Search: per night, offset vectors supported by >=2 exposures within 0.6"; then over nights, a linear offset(t) through
>=3 nights with all night-offset residuals < 1.5". W = 60" (objects with 3-sigma <= 2") or 600" (3-sigma > 2" or none).
Control: the same search for 30 objects drawn from the 270 recovered (must find their own track at ~0 offset) and the
lost objects' predictions displaced by 1800" (chance rate). Writes a5_lost30.csv, a5_tracks.csv, a5_summary.json."""
import sys, os, json, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *

M = meas(); ex = exposures(); eph = ephem(); L = linkages(); D05, D0, D1 = denominators()
INP = M[(M.ndet <= 5) & (M.deltamjd < 0.5)].copy()
in_link = dict(zip(L.measid, L.linkage_id))
st = pd.read_csv(f"{TRUTH}/stage_attribution_delta0.5.csv")
lost = sorted(st[~st.S1_labelled_in_pull].designation)
P = pd.read_csv(f"{TRUTH}/predicted.csv")
lab = pd.read_csv(f"{OUT}/a1_labels_mine.csv").merge(M[["measid", "expnum", "night"]], on="measid")
lc = pd.read_csv(f"{TRUTH}/linkage_classification.csv").set_index("linkage_id").final_class
tmid = dict(zip(ex.expnum, ex.mjd + ex.exptime / 86400 / 2)); night_of = dict(zip(ex.expnum, ex.night))
byexp = {e: g for e, g in INP.groupby("expnum")}


def search(d, W, displace=0.0):
    e = eph[eph.designation == d]
    offs = []
    for _, r in e.iterrows():
        m = byexp[r.expnum]
        ra0, de0 = offset_radec(r.ra, r.dec, displace, 0.0)
        c = np.cos(np.radians(de0))
        dx = (m.ra.values - ra0) * c * 3600; dy = (m.dec.values - de0) * 3600
        k = np.hypot(dx, dy) <= W
        for i in np.where(k)[0]:
            offs.append((r.expnum, night_of[r.expnum], tmid[r.expnum], dx[i], dy[i], m.measid.values[i]))
    O = pd.DataFrame(offs, columns=["expnum", "night", "t", "dx", "dy", "measid"])
    # per-night offset clusters supported by >=2 exposures
    nightc = []
    for n, g in O.groupby("night"):
        v = g[["dx", "dy"]].values; ee = g.expnum.values
        for i in range(len(g)):
            dd = np.hypot(*(v - v[i]).T); sel = (dd < 0.6)
            exps = set(ee[sel])
            if len(exps) >= 2:
                nightc.append((n, g.t.values[sel].mean(), v[sel, 0].mean(), v[sel, 1].mean(), len(exps), tuple(sorted(g.measid.values[sel]))))
    C = pd.DataFrame(nightc, columns=["night", "t", "dx", "dy", "nexp", "measids"]).drop_duplicates("measids") if nightc else pd.DataFrame()
    best = None
    if len(C) and C.night.nunique() >= 3:
        groups = [g for _, g in C.groupby("night")]
        # try every pair of clusters on two different nights as a seed line, count nights consistent
        for (a, b) in itertools.combinations(range(len(groups)), 2):
            for _, x in groups[a].iterrows():
                for _, y in groups[b].iterrows():
                    vx = (y.dx - x.dx) / (y.t - x.t); vy = (y.dy - x.dy) / (y.t - x.t)
                    if np.hypot(vx, vy) > 2 * W: continue
                    hit = []
                    for gg in groups:
                        px = x.dx + vx * (gg.t - x.t); py = x.dy + vy * (gg.t - x.t)
                        rr = np.hypot(gg.dx - px, gg.dy - py)
                        if rr.min() < 1.5: hit.append(gg.iloc[int(rr.argmin())])
                    if len(hit) >= 3 and (best is None or len(hit) > len(best)):
                        best = hit
    if best is None:
        return None
    H = pd.DataFrame(best)
    ms = [m for t in H.measids for m in t]
    links = sorted({in_link[m] for m in ms if m in in_link})
    return dict(n_nights=len(H), nexp=int(H.nexp.sum()), off_first=round(float(np.hypot(H.dx.iloc[0], H.dy.iloc[0])), 2),
                off_last=round(float(np.hypot(H.dx.iloc[-1], H.dy.iloc[-1])), 2), measids=";".join(ms), linkages=";".join(links),
                linkage_classes=";".join(lc.get(l, "?") for l in links))


rows, tracks = [], []
for d in lost:
    e = eph[eph.designation == d]; u = np.nanmax(np.maximum(e.ra3s_arcsec, e.dec3s_arcsec)) if np.isfinite(e.ra3s_arcsec).any() else np.nan
    W = 60.0 if (np.isfinite(u) and u <= 2) else 600.0
    p = P[(P.designation == d)]
    pin = p[p.in_footprint & (p.V <= p.depth95 + 0.13 - 0.5)]
    ll = lab[lab.designation == d]
    r = dict(designation=d, unc3s_max=u, V_med=round(float(p.V.median()), 2), margin_min=round(float((p.depth95 + 0.13 - 0.5 - p.V)[p.in_footprint].min()), 2),
             qual_exposures=len(pin), qual_nights=int(pin.groupby("night").size().ge(2).sum()), labelled=len(ll), labelled_nights=int(ll.night.nunique()),
             labelled_nights_ge2exp=int(ll.groupby("night").expnum.nunique().ge(2).sum()), W=W)
    res = search(d, W)
    r.update({f"track_{k}": v for k, v in (res or {}).items()})
    resc = search(d, W, displace=1800.0)
    r["control_1800_track_nights"] = (resc or {}).get("n_nights", 0)
    rows.append(r); print(d, r.get("track_n_nights"), r.get("track_off_first"), r.get("track_linkages"), "| ctrl", r["control_1800_track_nights"], flush=True)
R = pd.DataFrame(rows); R.to_csv(f"{OUT}/a5_lost30.csv", index=False)
# positive control: 30 recovered objects
rec = sorted(set(st[st.S4_recovered].designation)); pc = np.random.default_rng(55).choice(rec, 30, replace=False)
prow = []
for d in pc:
    res = search(d, 60.0); prow.append(dict(designation=d, **{k: v for k, v in (res or {}).items() if k in ("n_nights", "off_first", "off_last", "linkages")}))
PC = pd.DataFrame(prow); PC.to_csv(f"{OUT}/a5_positive_control.csv", index=False)
S = dict(lost=len(R), with_track=int(R.track_n_nights.notna().sum()) if "track_n_nights" in R else 0,
         control_1800_with_track=int((R.control_1800_track_nights >= 3).sum()),
         positive_control_found=int(PC.n_nights.notna().sum()) if "n_nights" in PC else 0, positive_control_n=len(PC))
json.dump(S, open(f"{OUT}/a5_summary.json", "w"), indent=1); print(S)
