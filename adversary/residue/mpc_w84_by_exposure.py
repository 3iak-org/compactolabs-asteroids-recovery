"""Count MPC W84 observations (ITF and UnnObs/NumObs flat files, the team's read-only downloads, sha256 in
data/m1/truth/mpc/mpc_sources.txt) inside the F1 footprint at each F1 exposure mid-time (+-3 s)."""
import numpy as np, pandas as pd
from common import *
def parse(fn):
    rows = []
    for l in open(fn):
        if len(l) < 80 or l[77:80] != 'W84': continue
        try:
            y, mo, d = l[15:32].split(); d = float(d)
            h, m, s = l[32:44].split(); ra = 15 * (int(h) + int(m) / 60 + float(s) / 3600)
            sd, dm, ds = l[44:56].split(); sg = -1 if sd.startswith('-') else 1
            dec = sg * (abs(int(sd)) + int(dm) / 60 + float(ds) / 3600)
        except Exception:
            continue
        mjd = pd.Timestamp(f'{y}-{mo}-01').to_julian_date() - 2400000.5 + d - 1
        rows.append((mjd, ra, dec, l[5:12].strip()))
    return pd.DataFrame(rows, columns=['mjd', 'ra', 'dec', 'id'])
def _main():
    E = pd.read_csv(f'{PR7}/results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv')
    E['mid'] = E.mjd + 20 / 86400
    out = []
    for name in ['itf', 'UnnObs', 'NumObs']:
        M = parse(f'{DATA}/truth/mpc/{name}_W84_2014-04-21_28.obs80')
        for _, e in E.iterrows():
            s = M[(abs(M.mjd - e.mid) < 3.5 / 86400)]
            sep = np.degrees(np.arccos(np.clip(np.sin(np.radians(e.dec))*np.sin(np.radians(s.dec)) + np.cos(np.radians(e.dec))*np.cos(np.radians(s.dec))*np.cos(np.radians(s.ra - e.ra)), -1, 1)))
            out.append(dict(file=name, exposure=e.exposure, night=e.night, n_in_footprint=int((sep < 1.1).sum())))
    df = pd.DataFrame(out).pivot_table(index=['night', 'exposure'], columns='file', values='n_in_footprint').reset_index()
    df.to_csv('mpc_w84_per_f1_exposure.csv', index=False)
    print(df.to_string())

if __name__ == '__main__':
    _main()
