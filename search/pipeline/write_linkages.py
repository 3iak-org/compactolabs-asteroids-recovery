#!/usr/bin/env python
"""Turn link_purify output into the contract files, and certify the mapping back to NSC.

    write_linkages.py --run <dir> --out <results/pipeline/linkages> [--provisional]

<dir> holds: dets.csv, selection.json (select_dets.py); pairdets.csv (make_tracklets);
LPsum.csv, LPclust2det.csv (link_purify).
Writes:
  linkages.csv       linkage_id,measid           (one row per detection; NSC measid verbatim)
  observations.psv   ADES PSV (version 2017): trkSub=linkage_id, stn, mode=CCD, obsTime = exposure
                     midpoint UTC ISO-8601 (ms), ra, dec (deg, NSC values verbatim to 1e-9 deg),
                     rmsRA (arcsec on sky, includes cos dec), rmsDec, mag (NSC mag_auto), band,
                     astCat=Gaia2 (NSC DR2 WCS is tied to Gaia DR2), remarks=measid
  linkage_summary.csv per linkage: heliolinx cluster number, n detections, n nights, arc (d),
                     heliolinx astromRMS (arcsec), n detections from ndet>1 objects, flags
  certificate.json   checks a much simpler reader can redo: every linked pairdet row maps (by idstring)
                     to a dets.csv row with identical MJD/RA/Dec to heliolinx's printed precision;
                     no detection in two linkages; per-linkage repeated-exposure count.
Linkage ids are L + 5 digits in link_purify output order. No linkage is dropped or filtered here.
"""
import argparse, json, pathlib
import numpy as np, pandas as pd
from astropy.time import Time

ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--provisional", action="store_true")
a = ap.parse_args(); R = pathlib.Path(a.run); O = pathlib.Path(a.out); O.mkdir(parents=True, exist_ok=True)
dets = pd.read_csv(R / "dets.csv", dtype={"measid": str, "exposure": str})
sel = json.load(open(R / "selection.json"))
pd_ = pd.read_csv(R / "pairdets.csv"); pd_.columns = [c.lstrip("#") for c in pd_.columns]
c2d = pd.read_csv(R / "LPclust2det.csv"); c2d.columns = [c.lstrip("#") for c in c2d.columns]
summ = pd.read_csv(R / "LPsum.csv"); summ.columns = [c.lstrip("#") for c in summ.columns]

# --- certificate: map pairdet rows back to dets rows and verify coordinates ---
row = pd_.loc[c2d.detnum.values]
idx = row.idstring.astype(int).values
d = dets.set_index("idx").loc[idx]
dmjd = np.abs(d.mjd_mid.values - row.MJD.values) * 86400
dpos = np.hypot((d.ra.values - row.RA.values) * np.cos(np.radians(d.dec.values)), d.dec.values - row.Dec.values) * 3600
cert = {"linked_rows": int(len(c2d)), "max_time_mismatch_s": float(dmjd.max()), "max_pos_mismatch_arcsec": float(dpos.max()),
        "time_tol_s": 0.01, "pos_tol_arcsec": 0.001}
cert["mapping_ok"] = bool(dmjd.max() <= cert["time_tol_s"] and dpos.max() <= cert["pos_tol_arcsec"])
assert cert["mapping_ok"], cert
L = pd.DataFrame({"cluster": c2d.clusternum.values, "idx": idx})
order = {c: i for i, c in enumerate(summ.clusternum.values)}
L["linkage_id"] = L.cluster.map(lambda c: f"L{order[c] + 1:05d}")
L = L.merge(dets, on="idx", how="left")
dup = L.duplicated("idx", keep=False)
cert["detections_in_more_than_one_linkage"] = int(L[dup].idx.nunique())
cert["linkages"] = int(L.linkage_id.nunique())
L["night"] = np.floor(L.mjd_mid - (4.7204 + 12) / 24).astype(int)
g = L.groupby("linkage_id")
S = pd.DataFrame({"n_det": g.size(), "n_nights": g.night.nunique(), "arc_days": g.mjd_mid.max() - g.mjd_mid.min(),
                  "n_from_ndet_gt1": g.ndet.apply(lambda s: int((s > 1).sum())),
                  "repeated_exposure": g.exposure.apply(lambda s: int(s.duplicated().sum()))})
S["cluster"] = g.cluster.first()
S["hl_astromRMS_arcsec"] = S.cluster.map(summ.set_index("clusternum").astromRMS)
S["flags"] = np.where(S.repeated_exposure > 0, "same-exposure-twice", "")
cert["linkages_with_same_exposure_twice"] = int((S.repeated_exposure > 0).sum())
cert["linked_detections_from_ndet_gt1"] = int((L.ndet > 1).sum())
cert["linked_detections"] = int(len(L))
cert["provisional_time"] = bool(sel.get("provisional_time")) or a.provisional
L = L.sort_values(["linkage_id", "mjd_mid", "measid"])
L[["linkage_id", "measid"]].to_csv(O / "linkages.csv", index=False)
S.to_csv(O / "linkage_summary.csv")
# --- ADES PSV ---
t = Time(L.mjd_mid.values, format="mjd", scale="utc").isot  # yyyy-mm-ddThh:mm:ss.sss
hdr = ["# version=2017", "# observatory", "! mpcCode W84", "# submitter", "! name asteroids-m1 comp-recovery (not for submission)",
       "# telescope", "! aperture 4.0", "! design Reflector", "! detector CCD", "# comment",
       "! line NSC DR2 nsc_dr2.meas re-measured by nobody: positions are NSC catalogue values. remarks = NSC measid."]
if cert["provisional_time"]:
    hdr.append("! line PROVISIONAL obsTime convention: NOT FOR ANALYSIS")
cols = "trkSub|mode|stn|obsTime|ra|dec|rmsRA|rmsDec|astCat|mag|band|remarks"
lines = hdr + [cols]
for lid, ti, r in zip(L.linkage_id, t, L.itertuples()):
    lines.append(f"{lid}|CCD|W84|{ti}Z|{r.ra:.9f}|{r.dec:.9f}|{r.sig_ra:.4f}|{r.sig_dec:.4f}|Gaia2|{r.mag_auto:.3f}|{r.band}|{r.measid}")
(O / "observations.psv").write_text("\n".join(lines) + "\n")
(O / "certificate.json").write_text(json.dumps(cert, indent=1) + "\n")
print(json.dumps(cert))
