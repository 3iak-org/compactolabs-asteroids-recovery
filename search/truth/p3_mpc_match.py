"""Ticket tmvx8b1hn0qft (1): match every detection of the residue / mislink / outlier / incoherent linkages, plus 20 randomly drawn pure_known control
linkages, against the MPC's own W84 observations for 2014-04-21..28 from the public flat files (data/m1/truth/mpc/): ITF (unlinked tracklets),
UnnObs (unnumbered designated), NumObs (numbered), CmtObs (comets).  Match: |t_MPC - t_mid| <= 3 s and sky separation <= 1.5".
t_mid = NSC mjd + exptime/2 (UTC).  obs80 columns: 1-5 number, 6-12 provisional/tracklet id, 16-32 date, 33-44 RA, 45-56 Dec, 78-80 station."""
import os, sys, re, json
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
MP = f"{D}/mpc"
def unpack_num(s):
    s = s.strip()
    try:
        if not s: return ""
        if s[0].isdigit(): return str(int(s))
        if s[0].isupper(): return str((ord(s[0]) - 55) * 10000 + int(s[1:]))
        if s[0].islower(): return str((ord(s[0]) - 61) * 10000 + int(s[1:]))
    except ValueError: pass
    return s
def b62(c): return int(c) if c.isdigit() else (ord(c) - 55 if c.isupper() else ord(c) - 61)
def unpack_prov(s):
    s = s.strip()
    if len(s) == 7 and s[0] in "IJK" and s[3].isalpha():
        yr = {"I": 1800, "J": 1900, "K": 2000}[s[0]] + int(s[1:3]); cyc = b62(s[4]) * 10 + int(s[5])
        return f"{yr} {s[3]}{s[6]}" + (str(cyc) if cyc else "")
    return s
FILES = [("ITF", "itf"), ("UnnObs", "UnnObs"), ("NumObs", "NumObs"), ("CmtObs", "CmtObs")]
rows = []
for src, name in FILES:
    fn = f"{MP}/{name}_W84_2014-04-21_28.obs80"
    if not os.path.exists(fn): print("MISSING", fn); continue
    for l in open(fn, errors="replace"):
        l = l.rstrip("\n")
        if len(l) < 80: continue
        try:
            y, mo, d = int(l[15:19]), int(l[20:22]), float(l[23:32])
            ra = (float(l[32:34]) + float(l[35:37]) / 60 + float(l[38:44]) / 3600) * 15
            dec = (abs(float(l[44:47])) + float(l[48:50]) / 60 + float(l[51:56]) / 3600) * (-1 if l[44] == "-" else 1)
        except ValueError: continue
        mjd = pd.Timestamp(year=y, month=mo, day=int(d)).to_julian_date() - 2400000.5 - 0.5 + d % 1 + 0.5 if False else (pd.Timestamp(year=y, month=mo, day=int(d)) - pd.Timestamp("1858-11-17")).days + (d - int(d))
        rows.append((src, l[:5], l[5:12], mjd, ra, dec, l[14:15], l[65:70], l[70:71]))
O = pd.DataFrame(rows, columns=["source", "num_packed", "id_packed", "mjd", "ra", "dec", "note2", "mag", "band"])
O["designation"] = np.where(O.source.isin(["NumObs"]), O.num_packed.map(unpack_num), np.where(O.source == "UnnObs", O.id_packed.map(unpack_prov), np.where(O.source == "CmtObs", O.num_packed.str.strip() + " " + O.id_packed.str.strip(), "")))
O.loc[O.source == "ITF", "designation"] = ""
print(O.source.value_counts().to_dict())
O.to_csv(f"{D}/mpc/mpc_W84_obs_window.csv.gz", index=False)
# ---- detections to match
C = pd.read_csv(f"{R}/linkage_classification.csv")
rng = np.random.default_rng(20261101)
ctrl = list(rng.choice(C.linkage_id[C.final_class == "pure_known"], 20, replace=False))
tgt = list(C.linkage_id[C.final_class != "pure_known"]) + ctrl
dl = pd.read_csv(f"{R}/detection_features.csv", usecols=["linkage_id", "measid", "expnum"])
M = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "ra", "dec", "mjd"]); dl = dl.merge(M, on="measid")
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv").set_index("expnum"); dl["tmid"] = dl.mjd + dl.expnum.map(ex.exptime) / 86400 / 2
dl = dl[dl.linkage_id.isin(tgt)].reset_index(drop=True)
k = np.cos(np.radians(-11.4))
tree = cKDTree(np.c_[O.mjd.values * 86400.0, O.ra.values * k * 3600, O.dec.values * 3600])
# null control: the same match with every detection displaced 30" east (chance coincidences with the ~383k MPC rows)
nulln = 0
for r in dl.itertuples():
    idx = tree.query_ball_point([r.tmid * 86400.0, r.ra * k * 3600 + 30.0, r.dec * 3600], r=40.0)
    for j in idx:
        o = O.iloc[j]
        if abs(o.mjd - r.tmid) * 86400 <= 3.0 and np.hypot((o.ra - r.ra) * np.cos(np.radians(r.dec)) - 30.0 / 3600, o.dec - r.dec) * 3600 <= 1.5: nulln += 1; break
print("null control (30 arcsec shift): matched", nulln, "of", len(dl), "detections")
out = []
for r in dl.itertuples():
    idx = tree.query_ball_point([r.tmid * 86400.0, r.ra * k * 3600, r.dec * 3600], r=40.0)   # coarse; refine below
    best = None
    for j in idx:
        o = O.iloc[j]
        dt = abs(o.mjd - r.tmid) * 86400; dd = np.hypot((o.ra - r.ra) * np.cos(np.radians(r.dec)), o.dec - r.dec) * 3600
        if dt <= 3.0 and dd <= 1.5 and (best is None or dd < best[0]): best = (dd, dt, o.source, o.designation, o.id_packed, o.num_packed)
    out.append(dict(linkage_id=r.linkage_id, measid=r.measid, matched=best is not None, sep_arcsec=best[0] if best else np.nan, dt_s=best[1] if best else np.nan,
                    source=best[2] if best else "", designation=best[3] if best else "", id_packed=best[4].strip() if best else "", num_packed=best[5].strip() if best else ""))
G = pd.DataFrame(out); G["is_control"] = G.linkage_id.isin(ctrl); G.to_csv(f"{R}/mpc_match_detections.csv", index=False)
def summ(g):
    m = g[g.matched]; n = len(g)
    desig = m[m.source != "ITF"]; itf = m[m.source == "ITF"]
    top = desig.designation.value_counts() if len(desig) else pd.Series(dtype=int)
    return pd.Series(dict(n_det=n, n_matched=len(m), n_designated=len(desig), n_itf=len(itf), n_unmatched=n - len(m),
                          top_designation=top.index[0] if len(top) else "", top_designation_count=int(top.iloc[0]) if len(top) else 0,
                          n_designations=len(top), itf_tracklets=";".join(sorted(set(itf.id_packed))), n_itf_tracklets=itf.id_packed.nunique()))
L = G.groupby("linkage_id").apply(summ).reset_index().merge(C[["linkage_id", "final_class", "top_object"]], on="linkage_id")
L["is_control"] = L.linkage_id.isin(ctrl)
def verdict(r):
    if r.n_designated >= 0.5 * r.n_det and r.top_designation_count >= 0.5 * r.n_det: return "designated_object"
    if r.n_itf >= 0.5 * r.n_det: return "itf_tracklets"
    if r.n_matched >= 0.5 * r.n_det: return "mixed_mpc_sources"
    if r.n_matched > 0: return "partial_match"
    return "unmatched"
L["mpc_verdict"] = L.apply(verdict, axis=1); L.to_csv(f"{R}/mpc_match_linkages.csv", index=False)
print(L.groupby(["final_class", "mpc_verdict"]).size().to_string())
