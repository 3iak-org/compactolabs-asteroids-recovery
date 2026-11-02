"""Fetch NSC DR2 meas rows in small boxes around every prediction, one exposure-indexed sync query at a time
(Astro Data Lab TAP).  Cache: $TMPDIR/tap/<exposure>.csv.  Provenance: tap_log.csv (UTC time, exposure,
n boxes, rows, sha256 of the response, sha256 of the query text).  The query texts are in tap_queries/."""
import os, time, hashlib, io, numpy as np, pandas as pd, requests
URL = 'https://datalab.noirlab.edu/tap/sync'
UA = {'User-Agent': 'asteroids-adversary/0.1 (read-only research; one query at a time)'}
CACHE = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'tap'); os.makedirs(CACHE, exist_ok=True)
os.makedirs('tap_queries', exist_ok=True)
P = pd.read_csv('predictions.csv')
F1 = set(pd.read_csv('/tmp/gp-scratch/asteroids/adv-recovery/pr7/results/pipeline/field/F1-c4d-2014apr-207.24-11.43/exposures.csv').exposure)
P = P[~P.exposure.isin(F1)]  # F1 exposures are on disk
P['half'] = np.clip(np.maximum(60.0, 8 * P.env_max), 60, 300)
log = []
if os.path.exists('tap_log.csv'):
    log = pd.read_csv('tap_log.csv').to_dict('records')
done = {r['exposure'] for r in log if r['status'] == 'ok'}
for exp, g in P.groupby('exposure'):
    if exp in done:
        continue
    conds = []
    for _, r in g.iterrows():
        hd = r.half / 3600; hr = hd / np.cos(np.radians(r.pred_dec))
        conds.append(f"(m.ra BETWEEN {r.pred_ra-hr:.6f} AND {r.pred_ra+hr:.6f} AND m.dec BETWEEN {r.pred_dec-hd:.6f} AND {r.pred_dec+hd:.6f})")
    q = ("SELECT m.measid, m.objectid, m.exposure, m.ccdnum, m.mjd, m.ra, m.dec, m.raerr, m.decerr, m.mag_auto, "
         "m.fwhm, m.class_star, m.flags, o.ndet, o.deltamjd FROM nsc_dr2.meas AS m LEFT OUTER JOIN nsc_dr2.object AS o "
         f"ON m.objectid = o.id WHERE m.exposure = '{exp}' AND (" + " OR ".join(conds) + ")")
    open(f'tap_queries/{exp}.adql', 'w').write(q + '\n')
    for attempt in range(4):
        t0 = time.time()
        try:
            resp = requests.post(URL, data=dict(REQUEST='doQuery', LANG='ADQL', FORMAT='csv', QUERY=q), headers=UA, timeout=600)
            txt = resp.text
            if resp.status_code == 200 and not txt.lstrip().startswith('<'):
                break
        except Exception as e:
            txt = str(e)
        time.sleep(10 * (attempt + 1))
    ok = resp.status_code == 200 and not txt.lstrip().startswith('<')
    if ok:
        open(f'{CACHE}/{exp}.csv', 'w').write(txt)
    nrows = len(pd.read_csv(io.StringIO(txt))) if ok else -1
    log.append(dict(utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), exposure=exp, n_boxes=len(g), rows=nrows,
                    seconds=round(time.time() - t0, 1), status='ok' if ok else 'fail',
                    response_sha256=hashlib.sha256(txt.encode()).hexdigest(), query_sha256=hashlib.sha256(q.encode()).hexdigest()))
    pd.DataFrame(log).to_csv('tap_log.csv', index=False)
    print(log[-1], flush=True)
    time.sleep(1.0)
