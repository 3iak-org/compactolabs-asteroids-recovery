#!/usr/bin/env python
"""Fit every linkage with find_orb's non-interactive `fo`, least squares only, and write findorb.csv.

    fit_orbits.py --config results/pipeline/config/pipeline.json --psv <observations.psv>
                  --summary <linkage_summary.csv> --out <results/pipeline/orbits> [--keep-raw <dir>]

How least squares is enforced (results/pipeline/config/findorb/README.md has the tests behind this):
  * a private find_orb config dir is built once per run from the env's ~/.find_orb, and before EVERY fit its
    environ.dat is overwritten with the frozen template results/pipeline/config/findorb/environ.dat
    (MAX_SR_ORBITS=1: statistical ranging can never be accepted as the initial orbit). fo rewrites
    environ.dat at exit and KEY=value command-line overrides persist into it, so the reset is per fit;
  * every call passes -j (force a final full least-squares improvement) and -i (ignore stored orbits);
  * each result's `# Sigmas avail:` is read from elements.txt: 1 = least-squares covariance. Anything else
    is reported with converged=0 and a flag, never dropped and never relabelled.
Output columns (one row per linkage, every linkage present):
  linkage_id, epoch_mjd_tt, epoch_mjd_tdb (= TT; |TDB-TT| < 2 ms, below the 1e-7 d precision written),
  a,e,i,node,argperi,M,q,tp_mjd_tdb with *_sigma (1-sigma from fo's LSQ covariance; heliocentric ecliptic
  J2000; angles deg, a/q AU), rms_arcsec (fo rms_residual), weighted_rms, nobs_used, nobs, nights, arc_days,
  sigmas_avail, converged, fo_mode, perturbers, covar_epoch_jd, flags
Full 6x6 covariance (state vector at fo's internal mid-arc epoch, as written in covar.json) goes to
findorb_covar.jsonl, one JSON object per linkage.
"""
import argparse, json, pathlib, shutil, subprocess, tempfile, re, socket, datetime
import pandas as pd, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--config", required=True); ap.add_argument("--psv", required=True); ap.add_argument("--summary", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--keep-raw"); ap.add_argument("--limit", type=int)
a = ap.parse_args()
ROOT = pathlib.Path(__file__).resolve().parents[2]
cfg = json.load(open(a.config)); fc = cfg["find_orb"]
ENV = pathlib.Path("~/dev/projects/asteroids/.envs/pipeline")
FO = ENV / "conda/bin/fo"; TEMPLATE = ROOT / "results/pipeline/config/findorb/environ.dat"
tmpl = TEMPLATE.read_text(); assert "\nMAX_SR_ORBITS=1\n" in tmpl
work = pathlib.Path(tempfile.mkdtemp(prefix="fo_run_")); home = work / "home"
shutil.copytree(ENV / "findorb-home/.find_orb", home / ".find_orb", symlinks=True)
envfile = home / ".find_orb/environ.dat"
psv = pathlib.Path(a.psv).resolve()
# fo is unreliable on a multi-object PSV (observed 2026-10-31 on the prep run: objects after the 54th fail
# with "very little motion ... probably a star", and one 175-object subset aborts in snprintf_append), so
# every linkage is fitted from its own single-linkage PSV (same header, that linkage's rows verbatim).
plines = psv.read_text().splitlines()
phead = [l for l in plines if l.startswith(("#", "!"))] + [next(l for l in plines if l.startswith("trkSub|"))]
prows = {}
for l in plines:
    if l and not l.startswith(("#", "!", "trkSub|")):
        prows.setdefault(l.split("|", 1)[0], []).append(l)
S = pd.read_csv(a.summary, index_col=0)
ids = list(S.index) if not a.limit else list(S.index)[: a.limit]
O = pathlib.Path(a.out); O.mkdir(parents=True, exist_ok=True)
rows, covs = [], []
for lid in ids:
    envfile.write_text(tmpl)
    od = work / "out" / lid; od.mkdir(parents=True)
    one = work / "out" / f"{lid}.psv"; one.write_text("\n".join(phead + prows[lid]) + "\n")
    cmd = [str(FO), str(one), *fc["args"], "-N", lid, "-tE", f"mjd{fc['epoch_mjd_tt']}", "-O", str(od)]
    p = subprocess.run(cmd, env={"HOME": str(home), "PATH": "/usr/bin:/bin"}, capture_output=True, text=True, timeout=600)
    assert "MAX_SR_ORBITS=1" in envfile.read_text(), "environ.dat lost the SR guard during a fit"
    r = {"linkage_id": lid, "nobs": int(S.loc[lid, "n_det"]), "nights": int(S.loc[lid, "n_nights"]),
         "arc_days": float(S.loc[lid, "arc_days"]), "fo_exit": p.returncode}
    flags = [] if not isinstance(S.loc[lid, "flags"], str) else [S.loc[lid, "flags"]]
    et = od / "elements.txt"; ej = od / "elements.json"
    sa = None
    if et.exists():
        m = re.search(r"# Sigmas avail: (\d+)", et.read_text()); sa = int(m.group(1)) if m else None
        m = re.search(r"# Perturbers: ([^\n]*)", et.read_text()); r["perturbers"] = m.group(1).strip() if m else ""
    r["sigmas_avail"] = sa
    if ej.exists():
        e = json.load(open(ej))["objects"][lid]; el = e["elements"]; ob = e["observations"]
        r["epoch_mjd_tt"] = el["epoch"] - 2400000.5; r["epoch_mjd_tdb"] = r["epoch_mjd_tt"]
        for k, n in (("a", "a"), ("e", "e"), ("i", "i"), ("asc_node", "node"), ("arg_per", "argperi"), ("M", "M"), ("q", "q")):
            r[n] = el.get(k); r[n + "_sigma"] = el.get(k + " sigma")
        r["tp_mjd_tdb"] = el["Tp"] - 2400000.5 if "Tp" in el else None; r["tp_sigma_d"] = el.get("Tp sigma")
        r["rms_arcsec"] = el.get("rms_residual"); r["weighted_rms"] = el.get("weighted_rms_residual")
        r["nobs_used"] = ob.get("used")
        # observations fo's least squares rejected (incl == 0), by obsTime (ISO, ms; unique within a linkage
        # unless the linkage carries the same-exposure-twice flag)
        r["excluded_obsTimes"] = ";".join(x["iso date"] for x in ob.get("residuals", []) if not x.get("incl", 1))
        if ob.get("used") != r["nobs"]:
            flags.append(f"fo-used-{ob.get('used')}-of-{r['nobs']}")
    else:
        flags.append("no-elements")
    r["converged"] = int(sa == 1 and ej.exists() and all(np.isfinite([r.get("a") or np.nan, r.get("e") or np.nan])))
    r["fo_mode"] = "least-squares (fo -j, SR disabled)" if sa == 1 else f"NOT least-squares: Sigmas avail={sa}"
    if sa != 1:
        flags.append(f"sigmas-avail-{sa}")
    cj = od / "covar.json"
    if sa == 1 and cj.exists():
        c = json.load(open(cj)); r["covar_epoch_jd"] = c.get("epoch")
        covs.append({"linkage_id": lid, "epoch_jd": c.get("epoch"), "state_vect": c.get("state_vect"), "covar": c.get("covar"),
                     "_frame": "as written by fo covar.json (see TOOLS.md 4.4)"})
    r["flags"] = ";".join(flags)
    rows.append(r)
    if a.keep_raw:
        shutil.copytree(od, pathlib.Path(a.keep_raw) / lid, dirs_exist_ok=True)
cols = ["linkage_id", "epoch_mjd_tdb", "epoch_mjd_tt", "a", "a_sigma", "e", "e_sigma", "i", "i_sigma", "node", "node_sigma",
        "argperi", "argperi_sigma", "M", "M_sigma", "q", "q_sigma", "tp_mjd_tdb", "tp_sigma_d", "rms_arcsec", "weighted_rms",
        "nobs_used", "nobs", "excluded_obsTimes", "nights", "arc_days", "sigmas_avail", "converged", "fo_mode", "perturbers", "covar_epoch_jd", "fo_exit", "flags"]
df = pd.DataFrame(rows).reindex(columns=cols)
df.to_csv(O / "findorb.csv", index=False)
with open(O / "findorb_covar.jsonl", "w") as f:
    for c in covs: f.write(json.dumps(c) + "\n")
meta = {"command": str(FO) + " <single-linkage psv> " + " ".join(fc["args"]) + " -N <id> -tE mjd" + str(fc["epoch_mjd_tt"]) + " -O <dir>",
        "environ_template": str(TEMPLATE), "fo_binary": str(FO), "host": socket.gethostname(),
        "run_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "linkages": len(df), "converged": int(df.converged.sum()), "sigmas_avail_counts": {str(k): int(v) for k, v in df.sigmas_avail.value_counts(dropna=False).items()}}
(O / "findorb_run.json").write_text(json.dumps(meta, indent=1) + "\n")
shutil.rmtree(work)
print(json.dumps(meta))
