"""Pick candidate DECam exposures for G3 (sb_ident serve test) and G2 (mjd convention).
Query: nsc_dr2.exposure, c4d, |ecliptic lat|<3, |galactic lat|>30, 30<=exptime<=300, one per year-ish.
Run date is printed. Output: data/m1/truth/g3_exposure_pick.csv"""
import pyvo, datetime, hashlib, sys
t = pyvo.dal.TAPService("https://datalab.noirlab.edu/tap")
out = sys.argv[1]
rows = []
for yr in range(2013, 2020):
    q = f"""select exposure, expnum, ra, dec, dateobs, mjd, filter, exptime, nchips, depth95, depth10sig, fwhm, elat, glat, nmeas
    from nsc_dr2.exposure where instrument='c4d' and abs(elat)<3 and abs(glat)>30 and exptime between 30 and 300
    and mjd >= {datetime.date(yr,1,1).toordinal()-678576} and mjd < {datetime.date(yr+1,1,1).toordinal()-678576}
    and nchips>=55 and depth95 is not null and depth95>0 order by mjd limit 2000"""
    r = t.run_sync(q).to_table().to_pandas()
    print(yr, len(r), file=sys.stderr)
    rows.append(r)
import pandas as pd
df = pd.concat(rows)
df.to_csv(out, index=False)
print(datetime.date.today(), len(df), hashlib.sha256(open(out,'rb').read()).hexdigest())
