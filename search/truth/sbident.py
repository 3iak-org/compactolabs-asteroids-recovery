"""sb_ident for one DECam exposure -> DataFrame of predicted known objects (two-pass, W84).
FOV: box centred on the exposure centre; RA half-width is in degrees of RA COORDINATE (checked against the
`fov_offset` echo: 1.2 -> 00:04:48), so it is divided by cos(dec) to get a constant on-sky half-width.
Positions are 0.01 s of RA / 0.1" of Dec; offsets are printed to 1 significant figure when large, so positions
(not the offset columns) are what is used downstream."""
import json, math, re
import numpy as np, pandas as pd
import jplclient as j

def parse_name(n):
    m = re.match(r"^\s*(\d+)\s+(.*?)\s*\(([^)]*)\)\s*$", n)
    if m: return m.group(1), m.group(2), m.group(3)           # number, name, provisional
    m = re.match(r"^\s*\(([^)]*)\)\s*$", n)
    if m: return "", "", m.group(1)
    m = re.match(r"^\s*(\d+)\s+(.*)$", n)
    if m: return m.group(1), m.group(2), ""
    return "", "", n.strip()

def hms(s): h, m, x = s.split(":"); return (float(h) + float(m)/60 + float(x)/3600) * 15
def dms(s):
    m = re.match(r"^([+-])(\d+) (\d+)'([\d.]+)\"$", s.strip())
    sg = -1 if m.group(1) == "-" else 1
    return sg * (int(m.group(2)) + int(m.group(3))/60 + float(m.group(4))/3600)

def query(jd, ra, dec, hw=1.2, vlim=24.0, kind="a", extra=None, retries=4):
    """Returns (DataFrame|None, meta). jd = Julian date (UTC) of the exposure midpoint."""
    hw_ra = hw / max(0.2, math.cos(math.radians(dec)))
    ex = dict(extra or {})
    if kind: ex["sb-kind"] = kind
    url = j.sb_ident_url(jd, ra, dec, hw_ra, hw, vlim=vlim, two_pass=True, extra=ex)
    txt, meta = j.get(url, retries=retries)
    meta["url"] = url
    if meta["status"] != 200: return None, meta
    d = json.loads(txt)
    assert d["signature"]["version"] == "1.1", d["signature"]
    rows = []
    for r in d.get("data_second_pass") or []:
        num, name, prov = parse_name(r[0])
        rows.append(dict(raw_name=r[0], number=num, name=name, provisional=prov, ra=hms(r[1]), dec=dms(r[2]),
                         V=float(r[6]), ra_rate_arcsec_h=float(r[7]), dec_rate_arcsec_h=float(r[8])))
    df = pd.DataFrame(rows, columns=["raw_name","number","name","provisional","ra","dec","V","ra_rate_arcsec_h","dec_rate_arcsec_h"])
    meta["n"] = len(df); meta["declared_n"] = d.get("n_second_pass")
    return df, meta
