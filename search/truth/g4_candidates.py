"""G4 step 1: for each (pointing, night), the known asteroids sb_ident puts inside the pointing's 2.4 deg box at the
night's FIRST exposure (midpoint epoch = mjd + exptime/2, G2), W84, two-pass, sb-kind=a, V <= vlim.
sb_ident cannot serve the whole box in one request at these epochs (G3), so the request is split on semi-major axis
(SBDB filter sb-cdata, 0.1 au bins; a failing bin is halved, down to 0.0125 au; a bin that still fails is recorded as a GAP).
Output: data/m1/truth/g4/<F>_<night>.csv (objects, positions at the reference epoch, rates) and <F>_<night>_gaps.csv.
Usage: g4_candidates.py <Fname> <vlim>"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd, sbident
D = "~/dev/projects/asteroids/data/m1/truth"
F, vlim = sys.argv[1], float(sys.argv[2])
ex = pd.read_csv(f"{D}/fields/{F}_exposures.csv")
if "pointing" in ex.columns and len(sys.argv) > 3: ex = ex[ex.pointing == sys.argv[3]]
os.makedirs(f"{D}/g4", exist_ok=True)
EDGES = [-1e6, 0] + [0.0] + [round(x, 1) for x in np.arange(2.0, 3.5, 0.1)] + [1000]
bins = [("a|LT|0", None)] + [(f"a|RG|{lo}|{hi}", (lo, hi)) for lo, hi in [(0, 2.0)] + [(round(x, 1), round(x + 0.1, 1)) for x in np.arange(2.0, 3.4, 0.1)] + [(3.4, 1000)]]
def run_bin(r, jd, cons, span, depth=0):
    df, m = sbident.query(jd, r.ra, r.dec, hw=1.2, vlim=vlim, retries=4, extra={"sb-cdata": json.dumps({"AND": [cons]}, separators=(",", ":"))})
    tag = cons
    if df is not None: return [df], []
    if span is None or depth >= 3 or (span[1] - span[0]) > 50: return [], [(cons, m["status"])]
    lo, hi = span; mid = round((lo + hi) / 2, 4)
    d1, g1 = run_bin(r, jd, f"a|RG|{lo}|{mid}", (lo, mid), depth + 1)
    d2, g2 = run_bin(r, jd, f"a|RG|{mid}|{hi}", (mid, hi), depth + 1)
    return d1 + d2, g1 + g2
for night, g in ex.groupby("night"):
    out = f"{D}/g4/{F}_{night}.csv"
    if os.path.exists(out): print("have", out); continue
    r = g.sort_values("mjd").iloc[0]; jd = r.mjd + 2400000.5 + r.exptime / 2 / 86400
    parts, gaps = [], []; t0 = time.time()
    for cons, span in bins:
        d, gp = run_bin(r, jd, cons, span); parts += d; gaps += gp
        print(F, night, cons, "ok" if not gp else f"GAP {gp}", sum(len(x) for x in parts), round(time.time() - t0), flush=True)
    df = pd.concat(parts, ignore_index=True).drop_duplicates("raw_name")
    df["ref_exposure"] = r.exposure; df["ref_jd"] = jd; df["vlim"] = vlim
    df.to_csv(out, index=False); pd.DataFrame(gaps, columns=["constraint", "status"]).to_csv(f"{D}/g4/{F}_{night}_gaps.csv", index=False)
    print("DONE", F, night, len(df), "objects;", len(gaps), "gaps;", round(time.time() - t0), "s", flush=True)
