"""Phase 2 (4): reference orbits for every known object that appears in a labelled linkage detection (306), run 2026-11-01.
Elements: Horizons osculating, heliocentric ecliptic J2000 (ICRF-aligned ecliptic), at JD 2456772.5 TDB (= MJD 56772.0; TT-TDB < 2 ms,
negligible), from the current JPL orbit solution of each object.  Column names follow comp's findorb.csv (a e i node argperi M q tp_mjd_tdb).
SBDB (sbdb.api, cov=mat) supplies H, solution epoch, rms, condition code, arc, n_obs, 1-sigma and the 6x6 covariance AT THE SBDB EPOCH.
The covariance is NOT propagated to MJD 56772: no integrator is available here (stated limitation)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd, horizons, jplclient as j
R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
D = "~/dev/projects/asteroids/data/m1/truth"
lab = pd.read_csv(f"{R}/linkage_detection_labels.csv")
names = sorted(lab.designation.dropna().unique())
eph = pd.read_csv(f"{R}/ephemerides.csv", usecols=["designation", "number", "provisional"]).drop_duplicates("designation").set_index("designation")
rows, covs, fails = [], [], []
for n in names:
    num = str(eph.loc[n, "number"]).replace(".0", "") if pd.notna(eph.loc[n, "number"]) else ""
    prov = eph.loc[n, "provisional"] if pd.notna(eph.loc[n, "provisional"]) else ""
    sstr = num if num and num != "nan" else prov
    cmd = f"{num};" if num and num != "nan" else f"DES={prov};"
    e, m = horizons.elements(cmd, 2456772.5)
    if e is None: fails.append((n, "horizons", m.get("error"))); continue
    txt, mm = j.get(f"https://ssd-api.jpl.nasa.gov/sbdb.api?sstr={sstr.replace(' ', '%20')}&full-prec=true&cov=mat", retries=3)
    sb = json.loads(txt) if mm["status"] == 200 else {}
    o = sb.get("orbit", {}); el = {x["name"]: x for x in o.get("elements", [])}
    tp = float(e["Tp"]) - 2400000.5
    rows.append(dict(designation=n, number=num, provisional=prov, epoch_mjd_tdb=float(e["JDTDB"]) - 2400000.5,
                     a=float(e["A"]), e=float(e["EC"]), i=float(e["IN"]), node=float(e["OM"]), argperi=float(e["W"]), M=float(e["MA"]),
                     q=float(e["QR"]), tp_mjd_tdb=tp, source="Horizons osculating, current JPL solution",
                     sbdb_fullname=sb.get("object", {}).get("fullname"), H=next((float(p["value"]) for p in sb.get("phys_par", []) if p["name"] == "H"), np.nan),
                     sbdb_epoch_jd=o.get("epoch"), sbdb_condition_code=o.get("condition_code"), sbdb_rms=o.get("rms"), sbdb_n_obs=o.get("n_obs_used"),
                     sbdb_data_arc_d=o.get("data_arc"), sbdb_first_obs=o.get("first_obs"), sbdb_last_obs=o.get("last_obs"),
                     sbdb_sigma_a=el.get("a", {}).get("sigma"), sbdb_sigma_e=el.get("e", {}).get("sigma"), sbdb_sigma_i=el.get("i", {}).get("sigma"),
                     sbdb_sigma_node=el.get("om", {}).get("sigma"), sbdb_sigma_argperi=el.get("w", {}).get("sigma"), sbdb_sigma_q=el.get("q", {}).get("sigma")))
    if o.get("covariance"): covs.append(dict(designation=n, sbdb_epoch_jd=o["covariance"].get("epoch"), labels=o["covariance"].get("labels"), data=o["covariance"].get("data")))
pd.DataFrame(rows).to_csv(f"{R}/reference_orbits.csv", index=False)
with open(f"{R}/reference_orbits_sbdb_covariance.jsonl", "w") as f:
    for c in covs: f.write(json.dumps(c) + "\n")
pd.DataFrame(fails, columns=["designation", "where", "error"]).to_csv(f"{R}/reference_orbits_failed.csv", index=False)
print(len(rows), "reference orbits;", len(covs), "with SBDB covariance;", len(fails), "failed")
