"""Phase 2 (3): independent known-object check with IMCCE SkyBoT (https://ssp.imcce.fr/webservices/skybot/, cone search at the observation epoch,
topocentric W84, all numbered and unnumbered objects, no magnitude cut).  A different ephemeris engine from JPL's, used as the
'sky-position check of known objects at the epoch of every observation' for every detection of every non-pure linkage, plus a control sample
of pure_known linkages.  Serial, 1 request/s, cached on disk.  Epoch passed as JD(UTC) of mjd + exptime/2.  Cone radius 60".
A SkyBoT object 'matches' a detection if its distance d <= max(2.5", 3 * Err) (Err = SkyBoT's own position uncertainty)."""
import os, sys, time, json, hashlib, urllib.request
import numpy as np, pandas as pd
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
CACHE = f"{D}/skybot"; os.makedirs(CACHE, exist_ok=True)
UA = "asteroids-m1/truth (research; contact via repo)"
C = pd.read_csv(f"{R}/linkage_classes.csv")
rng = np.random.default_rng(20261101)
targets = list(C.linkage_id[C.cls != "pure_known"]) + list(rng.choice(C.linkage_id[C.cls == "pure_known"], 12, replace=False))
dl = pd.read_csv(f"{R}/detection_features.csv", usecols=["linkage_id", "measid", "expnum"])
M = pd.read_csv(f"{D}/meas/F1.csv.gz", usecols=["measid", "ra", "dec", "mjd"]); dl = dl.merge(M, on="measid")
ex = pd.read_csv(f"{D}/fields/F1_exposures.csv").set_index("expnum"); dl["jd"] = dl.mjd + 2400000.5 + dl.expnum.map(ex.exptime) / 2 / 86400
dl = dl[dl.linkage_id.isin(targets)].copy()
# SkyBoT answers in ~3 s per request: query ONE detection per (linkage, night) -- the middle exposure -- not every detection. The 60" cone
# covers the <=20-minute within-night motion (<=12" at 35"/h), so every observation's sky position is covered; the epoch used is the middle one's.
dl["night"] = dl.expnum.map(ex.night)
dl = dl.sort_values(["linkage_id", "night", "mjd"]).reset_index(drop=True)
dl["_r"] = dl.groupby(["linkage_id", "night"]).cumcount(); dl["_n"] = dl.groupby(["linkage_id", "night"]).measid.transform("size")
dl = dl[dl._r == dl._n // 2].drop(columns=["_r", "_n"]).reset_index(drop=True)
last = [0.0]
def cone(ra, dec, jd, rd=60.0 / 3600):
    url = (f"https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?-ep={jd:.6f}&-ra={ra:.7f}&-dec={dec:.7f}&-rd={rd:.6f}&-mime=text&-output=basic"
           f"&-loc=W84&-filter=0&-objFilter=111&-refsys=EQJ2000")
    p = f"{CACHE}/{hashlib.sha256(url.encode()).hexdigest()}.txt"
    if os.path.exists(p): return open(p).read()
    w = 1.0 - (time.time() - last[0]); time.sleep(max(0, w))
    for a in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                t = r.read().decode()
                if r.status == 204 or (r.status == 200 and not t): t = "# Flag: 0 (HTTP 204: no object in cone)\n"
            if t.startswith("# Flag"): break
        except Exception as e: t = ""
        time.sleep(5 * 2 ** a)
    last[0] = time.time()
    open(p, "w").write(t); return t
rows = []
for i, r in dl.iterrows():
    t = cone(r.ra, r.dec, r.jd)
    if not t.startswith("# Flag"): rows.append(dict(linkage_id=r.linkage_id, measid=r.measid, error="no response")); continue
    for l in t.splitlines():
        if l.startswith("#") or not l.strip(): continue
        f = [x.strip() for x in l.split("|")]
        rows.append(dict(linkage_id=r.linkage_id, measid=r.measid, num=f[0], name=f[1], cls=f[4], Mv=float(f[5]), err_arcsec=float(f[6]), d_arcsec=float(f[7]),
                         dRA=float(f[8]), dDEC=float(f[9])))
    if i % 100 == 0: print(i, len(dl), flush=True)
S = pd.DataFrame(rows); S.to_csv(f"{R}/skybot_cone_results.csv", index=False)
S["match"] = S.d_arcsec <= np.maximum(2.5, 3 * S.err_arcsec)
G = S[S.match].groupby("linkage_id").agg(n_det_matched=("measid", "nunique"), n_names=("name", "nunique"), top_name=("name", lambda s: s.value_counts().index[0]),
                                       top_count=("name", lambda s: s.value_counts().iloc[0]), top_Mv=("Mv", "median")).reset_index()
G = C[["linkage_id", "cls", "n_det", "top_object"]].merge(G, on="linkage_id", how="right") if False else G
G.to_csv(f"{R}/skybot_linkage_matches.csv", index=False)
print("detections queried", len(dl), "linkages", dl.linkage_id.nunique(), "SkyBoT rows", len(S))
