"""Satellite-trail / streak test: in each exposure, a Hough transform over the INPUT detections (39,753) for lines on which >= 8 detections lie
within 1.5".  A linkage detection on such a line is flagged.  (A trail breaks into a string of detections along a great circle in one exposure.)"""
import os, numpy as np, pandas as pd
D = "~/dev/projects/asteroids/data/m1/truth"; R = os.path.join(os.path.dirname(__file__), "..", "..", "results", "truth", "F1")
RUN = "~/dev/projects/asteroids/data/m1/pipeline/run"
d = pd.read_csv(f"{RUN}/dets.csv", usecols=["measid", "ra", "dec", "exposure"])
dl = pd.read_csv(f"{R}/detection_features.csv", usecols=["linkage_id", "measid"])
flag = set(); lines = []
th = np.radians(np.arange(0, 180, 0.05))
for e, g in d.groupby("exposure"):
    k = np.cos(np.radians(g.dec.mean())); x = (g.ra.values - g.ra.mean()) * k * 3600; y = (g.dec.values - g.dec.mean()) * 3600
    rho = x[:, None] * np.cos(th)[None, :] + y[:, None] * np.sin(th)[None, :]     # n x ntheta
    bins = np.floor(rho / 1.5).astype(int) + 4000
    best = 0
    for j in range(len(th)):
        c = np.bincount(bins[:, j]); m = c.max()
        if m > best: best = m; jb = j; bb = c.argmax()
    sel = (bins[:, jb] == bb) | (bins[:, jb] == bb + 1)
    lines.append((e, len(g), best, int(sel.sum())))
    if best >= 8: flag |= set(g.measid.values[sel])
L = pd.DataFrame(lines, columns=["exposure", "n_dets", "max_collinear_in_1.5arcsec_bin", "n_in_best_2bin_line"]); L.to_csv(f"{R}/trail_hough.csv", index=False)
print(L.describe().round(1).to_string()); print("flagged detections", len(flag), "in linkages", int(dl.measid.isin(flag).sum()))
