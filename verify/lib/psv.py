"""Minimal ADES PSV reader (own code). Header lines start with "#" or "!"; the first non-'#' line of
each block is the '|'-separated column header; following lines are data until the next '#'."""


def read_psv(path):
    rows, cols = [], None
    for line in open(path):
        s = line.rstrip("\n")
        if not s.strip():
            continue
        if s.lstrip()[:1] in ("#", "!"):  # ADES header: "# group" and "! keyword value" lines
            cols = None
            continue
        parts = [p.strip() for p in s.split("|")]
        if cols is None:
            cols = parts
            continue
        rows.append(dict(zip(cols, parts)))
    return rows


def linkages(path):
    """-> {trkSub: [obs dict with mjd_utc, ra, dec, rmsRA, rmsDec, stn, mag, band, remarks]}"""
    from oorbrun import iso_to_mjd_utc
    out = {}
    for r in read_psv(path):
        o = {"obsTime": r["obsTime"], "mjd_utc": iso_to_mjd_utc(r["obsTime"]),
             "ra": float(r["ra"]), "dec": float(r["dec"]),
             "rmsRA": float(r["rmsRA"]), "rmsDec": float(r["rmsDec"]),
             "stn": r.get("stn", "W84"), "mag": r.get("mag") or None,
             "band": r.get("band") or None, "remarks": r.get("remarks", "")}
        out.setdefault(r["trkSub"], []).append(o)
    for k in out:
        out[k].sort(key=lambda o: o["mjd_utc"])
    return out
