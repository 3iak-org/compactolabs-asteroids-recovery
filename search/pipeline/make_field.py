#!/usr/bin/env python
"""Write results/pipeline/field/<field_id>/exposures.csv for one candidate field.

    make_field.py <field_id> <ra> <dec> <first_night YYYY-MM-DD> <last_night YYYY-MM-DD>

Exposures: every c4d exposure in data/m1/pipeline/tap/exposures_c4d_ecliptic.csv (query
exposures_c4d_ecliptic.adql) whose centre is within 0.2 deg of (ra, dec) and whose night is in
[first, last]. `mjd` and `dateobs` are copied verbatim from nsc_dr2.exposure; nothing is adjusted.
night = calendar date of the evening the night began, local mean solar time at CTIO
(lon -70.806 deg): date(UTC - 4.7204 h - 12 h). Cross-checked against the archive's `caldat`.
Proposal id: NOIRLab Astro Data Archive adv_search (proc_type=instcal, prod_type=image), matched
by archive file basename == NSC exposure name + '.fits.fz'; one request per night, cached in
data/m1/pipeline/archive/, provenance in results/pipeline/queries/archive_<caldat>.json.
Also writes neighbours.csv: other pointings within 2.6 deg observed on >=3 of the same nights.
"""
import sys, json, hashlib, datetime, pathlib, socket, subprocess, time
import numpy as np, pandas as pd, requests

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = pathlib.Path("~/dev/projects/asteroids/data/m1/pipeline")
UA = "asteroids-m1/pipeline (research; contact via repo)"
fid, ra0, de0, n0, n1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5]

raw = pd.read_csv(DATA / "tap/exposures_c4d_ecliptic.csv", dtype=str, keep_default_na=False)  # verbatim text for output
e = pd.read_csv(DATA / "tap/exposures_c4d_ecliptic.csv")
assert (raw.exposure == e.exposure).all()
e["night"] = pd.to_datetime(e.mjd - (4.7204 + 12) / 24 + 2400000.5 - 2440587.5, unit="D").dt.strftime("%Y-%m-%d")
sep = np.degrees(np.arccos(np.clip(np.sin(np.radians(de0)) * np.sin(np.radians(e.dec)) + np.cos(np.radians(de0)) * np.cos(np.radians(e.dec)) * np.cos(np.radians(e.ra - ra0)), -1, 1)))
e["sep_deg"] = sep
win = (e.night >= n0) & (e.night <= n1)
x = e[(sep < 0.2) & win].sort_values("mjd").copy()


def archive_night(caldat):
    out = DATA / f"archive/archive_{caldat}.json"; prov = ROOT / f"results/pipeline/queries/archive_{caldat}.json"
    if out.exists():
        return json.loads(out.read_text())
    out.parent.mkdir(parents=True, exist_ok=True)
    body = {"outfields": ["archive_filename", "proposal", "caldat", "exposure", "ifilter", "md5sum"],
            "search": [["instrument", "decam"], ["caldat", caldat, caldat], ["proc_type", "instcal"], ["prod_type", "image"]]}
    url = "https://astroarchive.noirlab.edu/api/adv_search/find/?limit=20000"
    when = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    r = requests.post(url, json=body, headers={"User-Agent": UA}, timeout=300); r.raise_for_status()
    out.write_bytes(r.content); time.sleep(1)
    js = r.json()
    prov.write_text(json.dumps({"name": f"archive_{caldat}", "endpoint": url, "json_payload": body, "run_utc": when,
                                "http_status": r.status_code, "records": len(js) - 1, "sha256": hashlib.sha256(r.content).hexdigest(),
                                "data_file": str(out), "host": socket.gethostname(),
                                "commit": subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()}, indent=1) + "\n")
    return js


prop, cal = {}, {}
for night in sorted(x.night.unique()):
    for rec in archive_night(night)[1:]:
        b = rec["archive_filename"].rsplit("/", 1)[-1].replace(".fits.fz", "")
        prop[b] = rec.get("proposal"); cal[b] = rec.get("caldat")
x["proposal"] = x.exposure.map(prop); x["archive_caldat"] = x.exposure.map(cal)
bad = x[x.archive_caldat.notna() & (x.archive_caldat != x.night)]
cols = ["exposure", "expnum", "mjd", "dateobs", "exptime", "filter", "ra", "dec", "night", "depth95", "depth10sig",
        "fwhm", "airmass", "nmeas", "nchips", "ngaiamatch", "rarms", "decrms", "proposal", "archive_caldat", "elat", "glat"]
d = ROOT / "results/pipeline/field" / fid; d.mkdir(parents=True, exist_ok=True)
outp = raw.loc[x.index].copy()  # every NSC column written exactly as the TAP service returned it
for c in ("night", "proposal", "archive_caldat"):
    outp[c] = x[c].fillna("")
outp[cols].to_csv(d / "exposures.csv", index=False)
assert (pd.read_csv(d / "exposures.csv", dtype=str).mjd.values == raw.loc[x.index].mjd.values).all()
# neighbours: other pointings (>0.2 deg away, <2.6 deg) with exposures on >=3 of this field's nights
nb = e[(sep >= 0.2) & (sep < 2.6) & win & (e["filter"] == x["filter"].iloc[0])]
nights = set(x.night)
g = nb.assign(rr=nb.ra.round(1), dd=nb.dec.round(1)).groupby(["rr", "dd"]).agg(
    nexp=("exposure", "size"), nights=("night", lambda s: len(set(s) & nights)), sep_deg=("sep_deg", "median")).reset_index()
g[g.nights >= 3].sort_values("sep_deg").to_csv(d / "neighbours.csv", index=False)
print(fid, len(x), "exposures;", x.night.nunique(), "nights;", "proposals", x.proposal.value_counts(dropna=False).to_dict(),
      "; night/caldat mismatches", len(bad), "; neighbours(>=3 nights)", int((g.nights >= 3).sum()))
print(x.groupby("night").agg(n=("exposure", "size"), first=("mjd", "min"), last=("mjd", "max"), fwhm=("fwhm", "median"), depth95=("depth95", "median")).to_string())
