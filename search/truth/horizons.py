"""Topocentric (W84) observer ephemerides from JPL Horizons for a list of UTC Julian dates, via jplclient
(cached, serial, polite).  Returns a DataFrame: jd, ra, dec (deg, astrometric ICRF), V, ra_rate, dec_rate ("/h;
RA rate is dRA*cos(dec)), ra3s, dec3s (3-sigma plane-of-sky uncertainty, arcsec), delta, r."""
import json, re, urllib.parse
import pandas as pd
import jplclient as j

def _command(name, number, prov):
    if number: return f"{number};"
    return f"DES={prov};"

def ephem(command, jds, code="W84", quantities="1,3,9,19,20,36", extra=None):
    p = {"format": "json", "COMMAND": f"'{command}'", "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'",
         "CENTER": f"'{code}'", "TLIST_TYPE": "'JD'", "TIME_TYPE": "'UT'", "TLIST": "'" + " ".join(f"{x:.7f}" for x in jds) + "'",
         "QUANTITIES": f"'{quantities}'", "ANG_FORMAT": "'DEG'", "CSV_FORMAT": "'YES'", "EXTRA_PREC": "'YES'", "CAL_FORMAT": "'JD'"}
    if extra: p.update(extra)
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(p, quote_via=urllib.parse.quote)
    txt, meta = j.get(url, retries=3)
    meta["url"] = url
    if meta["status"] != 200: return None, meta
    d = json.loads(txt)
    res = d.get("result", "")
    if "$$SOE" not in res: meta["error"] = res[:300]; return None, meta
    hdr = [l for l in res.split("$$SOE")[0].splitlines() if l.strip().startswith("Date_")][-1]
    cols = [c.strip() for c in hdr.split(",")]
    cols[0] = "jd"; cols[1:3] = ["flag1", "flag2"]
    body = res.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    rows = [[c.strip() for c in l.split(",")] for l in body]
    df = pd.DataFrame(rows).iloc[:, :len(cols)]; df.columns = cols[:df.shape[1]]
    ren = {"R.A.___(ICRF)": "ra", "DEC____(ICRF)": "dec", "dRA*cosD": "ra_rate", "d(DEC)/dt": "dec_rate", "APmag": "V",
           "RA_3sigma": "ra3s", "DEC_3sigma": "dec3s"}
    df = df.rename(columns=ren).drop(columns=["flag1", "flag2"])
    for c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df, meta

def elements(command, jd_tdb, center="500@10", extra=None):
    """Osculating heliocentric ecliptic J2000 elements at one TDB Julian date (Horizons ELEMENTS table)."""
    p = {"format": "json", "COMMAND": f"'{command}'", "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'ELEMENTS'",
         "CENTER": f"'{center}'", "REF_PLANE": "'ECLIPTIC'", "REF_SYSTEM": "'ICRF'", "TLIST_TYPE": "'JD'", "TLIST": f"'{jd_tdb:.6f}'",
         "CSV_FORMAT": "'YES'", "OUT_UNITS": "'AU-D'", "CAL_FORMAT": "'JD'"}
    if extra: p.update(extra)
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(p, quote_via=urllib.parse.quote)
    txt, meta = j.get(url, retries=3)
    meta["url"] = url
    if meta["status"] != 200: return None, meta
    res = json.loads(txt).get("result", "")
    if "$$SOE" not in res: meta["error"] = res[:300]; return None, meta
    hdr = [l for l in res.split("$$SOE")[0].splitlines() if l.strip().startswith("JDTDB")][-1]
    cols = [c.strip() for c in hdr.split(",")]
    row = [c.strip() for c in res.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()[0].split(",")]
    return dict(zip(cols, row)), meta
