"""Pick (target, object) pairs for the Horizons check from screen2.csv, by a rule fixed on the controls:
offset_T0 <= 1800" and drift <= 15" (controls: the true object has drift <= 3.0"; the nearest WRONG object within
1800" of any control drifts 6.0"), OR drift <= 3" at any offset.  Controls are run through the same rule (their wrong
objects measure the false-positive rate).  Then for each pair: Horizons at every detection time (constant-offset
statistics), the along-track time-shift fit, and the SBDB orbit quality.  Output: horizons_check.csv"""
import pandas as pd, verify
s = pd.read_csv("screen2.csv")
p = s[((s.offset_T0 <= 1800) & (s.drift <= 15)) | (s.drift <= 3)].copy()
print(len(p), "pairs;", p.groupby("kind").size().to_dict(), flush=True)
dets = pd.read_csv("target_detections.csv")
out = []
for _, r in p.iterrows():
    a = verify.run(pd.DataFrame([dict(target_id=r.target_id, name=r["name"])]), dets).iloc[0].to_dict()
    b = verify.timeshift(r.target_id, r["name"], dets); b.pop("history", None)
    c = verify.sbdb(r["name"])
    rec = dict(r); rec.update({f"hz_{k}": v for k, v in a.items() if k not in ("target_id", "name")})
    rec.update({f"ts_{k}": v for k, v in b.items() if k not in ("target_id", "name")}); rec.update(c)
    out.append(rec); print(r.target_id, r["name"], round(a.get("scatter_about_offset", -1), 2), round(b.get("rms_after_shift", -1), 2), c.get("U"), c.get("data_arc_d"), flush=True)
pd.DataFrame(out).to_csv("horizons_check.csv", index=False)
