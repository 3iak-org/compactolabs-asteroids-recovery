"""§8 / ticket tmvyta6yiettw: is the SBDB 'disagree-centre' offset a timing systematic or ephemeris-orbit quality?
(astro-truth, run 2026-11-02.)  Independent of check-recovery's code: it reads only the PSV (observations.psv, 07ebb0e),
the per-detection labels, and the list of linkage ids/verdicts in verify/comparison_floor.csv.

Groups (declared before any Horizons response was read):
  DC       = the 39 linkages with SBDB_verdict == 'disagree-centre' in verify/comparison_floor.csv
  CONTROL  = 39 linkages drawn at random (numpy default_rng(20261102).choice, sorted ids) from the 235 pure_known linkages
             with SBDB_verdict == 'agree'
  AGREE_ALL= all 235 (sensitivity)
For each linkage, the labelled detections of its SBDB member object (linkage_detection_labels.csv) are looked up in the PSV
(remarks = NSC measid) and JPL Horizons is asked for that object, observer W84, at exactly the PSV obsTimes (UTC JD),
QUANTITIES 1,3,9,19,20,36 (astrometric RA/Dec, rates, 3-sigma RA/DEC uncertainty).  Serial, cached via jplclient.
Output: results/truth/F1/timing_horizons_detections.csv ; failures in timing_horizons_failed.csv.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, horizons
from astropy.time import Time
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
cmp = pd.read_csv(f"{R}/verify/comparison_floor.csv")
cls = pd.read_csv(f"{R}/results/truth/F1/linkage_classification.csv")[["linkage_id", "final_class"]]
cmp = cmp.merge(cls, on="linkage_id")
dc = cmp[cmp.SBDB_verdict == "disagree-centre"]
ag = cmp[(cmp.SBDB_verdict == "agree") & (cmp.final_class == "pure_known")]
ctrl_ids = sorted(np.random.default_rng(20261102).choice(sorted(ag.linkage_id), 39, replace=False))
groups = {l: "DC" for l in dc.linkage_id}
for l in ag.linkage_id:
    groups[l] = "CONTROL" if l in ctrl_ids else "AGREE_OTHER"
member = dict(zip(cmp.linkage_id, cmp.SBDB_member))
lab = pd.read_csv(f"{R}/results/truth/F1/linkage_detection_labels.csv")
import io
psv = pd.read_csv(io.StringIO("".join(l for l in open(f"{R}/results/pipeline/linkages/observations.psv") if not l.startswith(("#", "!")))), sep="|", dtype=str)
psv["measid"] = psv.remarks
rows, fails = [], []
for k, (lid, g) in enumerate(sorted(groups.items())):
    des = member[lid]
    mine = lab[(lab.linkage_id == lid) & (lab.designation == des)]
    p = psv[(psv.trkSub == lid) & psv.measid.isin(mine.measid)].copy()
    if len(p) == 0:
        fails.append(dict(linkage_id=lid, why="no labelled PSV rows for " + str(des))); continue
    p["jd"] = Time(list(p.obsTime.str.replace("Z", "")), format="isot", scale="utc").jd
    p = p.sort_values("jd").reset_index(drop=True)
    num = des.split(" ")[0]
    cmd = f"{num};" if num.isdigit() else "DES=" + des.strip("()") + ";"
    eph, m = horizons.ephem(cmd, list(p.jd))
    if eph is None or len(eph) != len(p):
        fails.append(dict(linkage_id=lid, why=f"horizons {cmd} status={m.get('status')} {(m.get('error') or '')[:120]}")); continue
    eph = eph.sort_values("jd").reset_index(drop=True)
    assert np.allclose(eph.jd.values, p.jd.values, atol=2e-7), lid
    for i, r in p.iterrows():
        rows.append(dict(linkage_id=lid, group=g, designation=des, horizons_command=cmd, measid=r.measid, obsTime=r.obsTime,
                         jd_utc=r.jd, night=r.obsTime[:10], ra_psv=float(r.ra), dec_psv=float(r.dec),
                         rmsRA=float(r.rmsRA), rmsDec=float(r.rmsDec),
                         ra_H=eph.ra[i], dec_H=eph.dec[i], ra_rate=eph.ra_rate[i], dec_rate=eph.dec_rate[i],
                         ra3s=eph.ra3s[i], dec3s=eph.dec3s[i], V_H=eph.V[i]))
    if k % 25 == 0:
        print(k, len(rows), len(fails), flush=True)
pd.DataFrame(rows).to_csv(f"{R}/results/truth/F1/timing_horizons_detections.csv", index=False)
pd.DataFrame(fails, columns=["linkage_id", "why"]).to_csv(f"{R}/results/truth/F1/timing_horizons_failed.csv", index=False)
print("done", len({r['linkage_id'] for r in rows}), "linkages;", len(fails), "failed;", len(rows), "detections", flush=True)
