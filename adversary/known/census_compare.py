"""Compare the any-magnitude sb_ident census at T0 with the team's 1,225-candidate list (V<=23.5, asteroids only).
Footprint = NSC DR2 chip polygons of the T0 exposure (expnum 304947, c4d_140425_023545; chip table read from the
team's cached TAP pull, read-only).  Team box = their 2.4 deg box (centre 207.2408,-11.4345, hw 1.2 Dec).
Output: census_compare.csv (every census object: in_team_list, in_team_box, in_footprint, V), printed summary."""
import re
import numpy as np, pandas as pd

PR = "/tmp/gp-scratch/asteroids/adv-recovery/pr7/results/truth/F1"
CHIPS = "~/dev/projects/asteroids/data/m1/truth/nsc_cache/420d284b82563592ec688ccabb2ee8294e6a9e774a71a63caaeb359d1bd888f9.csv"
EXPNUM = 304947


def key(n):
    n = str(n).strip()
    m = re.match(r"^(\d+)\s", n + " ")
    if m and "/" not in n.split()[0]: return "N" + m.group(1)
    m = re.search(r"\(([^)]+)\)", n)
    return "P" + (m.group(1) if m else n)


def tan(ra, dec, ra0, dec0):
    ra, dec, ra0, dec0 = map(np.radians, (ra, dec, ra0, dec0))
    c = np.sin(dec0) * np.sin(dec) + np.cos(dec0) * np.cos(dec) * np.cos(ra - ra0)
    return np.cos(dec) * np.sin(ra - ra0) / c, (np.cos(dec0) * np.sin(dec) - np.sin(dec0) * np.cos(dec) * np.cos(ra - ra0)) / c


def in_quad(px, py, vx, vy):
    cx, cy = np.mean(vx), np.mean(vy); o = np.argsort(np.arctan2(vy - cy, vx - cx)); vx, vy = vx[o], vy[o]
    ok = np.ones(len(px), bool)
    for i in range(4):
        j = (i + 1) % 4; ok &= (vx[j] - vx[i]) * (py - vy[i]) - (vy[j] - vy[i]) * (px - vx[i]) >= 0
    return ok


c = pd.read_csv("census_T0.csv")
team = pd.read_csv(f"{PR}/predicted.csv")
tkeys = set(team.designation.map(key)); tfoot = set(team[team.in_footprint].designation.map(key))
c["key"] = c.name.map(key)
c["in_team_list"] = c.key.isin(tkeys)
c["in_team_box"] = (np.abs(((c.ra - 207.2408 + 180) % 360 - 180) * np.cos(np.radians(-11.4345))) <= 1.2) & (np.abs(c.dec + 11.4345) <= 1.2)
ch = pd.read_csv(CHIPS); ch = ch[ch.expnum == EXPNUM]
foot = np.zeros(len(c), bool)
for _, r in ch.iterrows():
    vx, vy = tan(np.array([r[f"vertex_ra{i}"] for i in range(1, 5)]), np.array([r[f"vertex_dec{i}"] for i in range(1, 5)]), r.ra, r.dec)
    px, py = tan(c.ra.values, c.dec.values, r.ra, r.dec)
    foot |= in_quad(px, py, vx, vy)
c["in_footprint_T0"] = foot
c.to_csv("census_compare.csv", index=False)
te = team[team.exposure == "c4d_140425_023545_ooi_VR_v1"]
print("chips:", len(ch))
print("census objects:", len(c), " in team box:", c.in_team_box.sum(), " in footprint at T0:", foot.sum())
print("team list at T0 exposure: rows", len(te), " in footprint", te.in_footprint.sum(), "; team unique overall", team.designation.nunique())
for lab, m in [("team box", c.in_team_box), ("footprint", c.in_footprint_T0)]:
    s = c[m]
    print(f"[{lab}] census {len(s)}: in team list {s.in_team_list.sum()}, NOT in team list {(~s.in_team_list).sum()}")
    x = s[~s.in_team_list]
    print("   extras by kind:", x.kind.value_counts().to_dict())
    print("   extras by V:", pd.cut(x.V, [0, 23.0, 23.5, 24.0, 24.6, 25.0, 26.0, 40]).value_counts(sort=False).to_dict(), " V unknown:", int(x.V.isna().sum()))
    y = s[s.in_team_list & (s.V > 23.5)]
    print("   in team list but V>23.5 at T0:", len(y))
miss = te[te.in_footprint & ~te.designation.map(key).isin(set(c.key))]
print("team footprint objects at T0 exposure missing from census:", len(miss), list(miss.designation)[:10])
