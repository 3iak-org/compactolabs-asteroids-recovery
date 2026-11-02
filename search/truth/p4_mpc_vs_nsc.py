"""For the DC/CONTROL/AGREE objects of p4_timing_horizons.py: MPC-reported W84 position (cached get-obs, p2_getobs.py, 2026-11-01)
against the NSC/PSV position and against Horizons, for the detections matched within 3 s and 1.5 arcsec of an MPC observation.
Output results/truth/F1/timing_mpc_vs_nsc.csv (per detection) ; prints per-group means.  Reads the cache only, no new request."""
import os, json, hashlib, numpy as np, pandas as pd
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
d = pd.read_csv(f"{R}/results/truth/F1/timing_horizons_detections.csv")
eph = pd.read_csv(f"{R}/results/truth/F1/ephemerides.csv", usecols=["designation", "number", "provisional"]).drop_duplicates("designation").set_index("designation")
d["tmid"] = pd.to_datetime(d.obsTime.str.replace("Z", "")).map(lambda t: t.to_julian_date() - 2400000.5)
rows = []
for des, g in d.groupby("designation"):
    num = eph.loc[des, "number"] if des in eph.index else None
    prov = eph.loc[des, "provisional"] if des in eph.index else None
    key = str(int(num)) if pd.notna(num) and str(num) not in ("", "nan") else prov
    p = f"{D}/getobs/{hashlib.sha256(str(key).encode()).hexdigest()}.json"
    if not os.path.exists(p): continue
    j = json.load(open(p))
    try: ades = j[0]["ADES_DF"] or []
    except Exception: continue
    w = [o for o in ades if o.get("stn") == "W84" and "2014-04-21" <= str(o.get("obstime", ""))[:10] <= "2014-04-28"]
    wt = np.array([pd.Timestamp(o["obstime"].replace("Z", "")).to_julian_date() - 2400000.5 for o in w])
    for r in g.itertuples():
        if len(w) == 0: continue
        k = int(np.argmin(np.abs(wt - r.tmid)))
        if abs(wt[k] - r.tmid) * 86400 > 3: continue
        o = w[k]; ra, dec = float(o["ra"]), float(o["dec"])
        c = np.cos(np.radians(r.dec_psv))
        sep = np.hypot((ra - r.ra_psv) * c, dec - r.dec_psv) * 3600
        if sep > 1.5: continue
        rows.append(dict(linkage_id=r.linkage_id, group=r.group, designation=des, measid=r.measid,
                         mpc_minus_nsc_ra=(ra - r.ra_psv) * c * 3600, mpc_minus_nsc_dec=(dec - r.dec_psv) * 3600,
                         mpc_minus_H_ra=(ra - r.ra_H) * c * 3600, mpc_minus_H_dec=(dec - r.dec_H) * 3600,
                         nsc_minus_H_ra=(r.ra_psv - r.ra_H) * c * 3600, nsc_minus_H_dec=(r.dec_psv - r.dec_H) * 3600,
                         dt_s=(wt[k] - r.tmid) * 86400, mpc_prog=o.get("prog"), mpc_astcat=o.get("astCat")))
m = pd.DataFrame(rows); m.to_csv(f"{R}/results/truth/F1/timing_mpc_vs_nsc.csv", index=False)
print(len(m), "detections matched;", m.linkage_id.nunique(), "linkages")
pd.set_option("display.width", 200)
for gname, x in (("DC", m[m.group == "DC"]), ("CONTROL", m[m.group == "CONTROL"]), ("AGREE_ALL", m[m.group != "DC"])):
    print(gname, "n_det", len(x), "n_link", x.linkage_id.nunique(), "dt median %.2f s" % x.dt_s.median())
    for c in ("mpc_minus_nsc_ra", "mpc_minus_nsc_dec", "mpc_minus_H_ra", "mpc_minus_H_dec", "nsc_minus_H_ra", "nsc_minus_H_dec"):
        print("   %-18s median %+.3f  mean %+.3f  rms %.3f" % (c, x[c].median(), x[c].mean(), np.sqrt((x[c] ** 2).mean())))
# does the constant MPC-vs-NSC sky vector (median over the 234 AGREE linkages) account for the DC offsets?
v = np.array([m[m.group != "DC"].mpc_minus_nsc_ra.median(), m[m.group != "DC"].mpc_minus_nsc_dec.median()])
print("MPC-NSC vector from AGREE_ALL (RA*cosD, Dec arcsec):", v)
O = pd.read_csv(f"{R}/results/truth/F1/timing_horizons_objects.csv").set_index("linkage_id")
dd = d.copy()
dd["d_ra"] = (dd.ra_psv - dd.ra_H) * np.cos(np.radians(dd.dec_H)) * 3600; dd["d_dec"] = (dd.dec_psv - dd.dec_H) * 3600
out = []
for lid, g in dd[dd.group == "DC"].groupby("linkage_id"):
    ur = np.hypot(g.ra_rate, g.dec_rate)
    a0 = ((g.d_ra * g.ra_rate + g.d_dec * g.dec_rate) / ur).mean()
    a1 = (((g.d_ra + v[0]) * g.ra_rate + (g.d_dec + v[1]) * g.dec_rate) / ur).mean()
    c0 = ((-g.d_ra * g.dec_rate + g.d_dec * g.ra_rate) / ur).mean()
    c1 = ((-(g.d_ra + v[0]) * g.dec_rate + (g.d_dec + v[1]) * g.ra_rate) / ur).mean()
    out.append((lid, a0, a1, c0, c1, g.designation.iloc[0]))
q = pd.DataFrame(out, columns=["linkage_id", "along_before", "along_after", "cross_before", "cross_after", "designation"])
print("DC along-track |offset| median before %.3f after removing MPC vector %.3f ; cross-track |offset| before %.3f after %.3f"
      % (q.along_before.abs().median(), q.along_after.abs().median(), q.cross_before.abs().median(), q.cross_after.abs().median()))
print("DC mean along before %+.3f after %+.3f ; mean cross before %+.3f after %+.3f" % (q.along_before.mean(), q.along_after.mean(), q.cross_before.mean(), q.cross_after.mean()))
print("DC along>0 before %d after %d of %d; cross>0 before %d after %d" % ((q.along_before > 0).sum(), (q.along_after > 0).sum(), len(q), (q.cross_before > 0).sum(), (q.cross_after > 0).sum()))
h = q[q.designation.str.contains(r"\(2014 H")]
print("2014 H* in DC (%d): |along| median before %.3f after %.3f ; |cross| before %.3f after %.3f" % (len(h), h.along_before.abs().median(), h.along_after.abs().median(), h.cross_before.abs().median(), h.cross_after.abs().median()))
