# Re-run: grep 'Cerro Tololo-DECam' NumberedMPs.txt | cut -c1-9 > w84_numbered.txt
#         python3 -I credit-w84-scan.py w84_numbered.txt out.tsv
# NumberedMPs.txt: https://www.minorplanetcenter.net/iau/lists/NumberedMPs.txt (fetched 2026-10-31, sha256 56229cf0f045beb6...)
# Pulls OBS80 for each numbered object from the MPC get-obs API and keeps the asterisked (col 13) lines; col 14 = program code.
import json,sys,subprocess,time
nums=[l.split(')')[0].strip(' (') for l in open(sys.argv[1])]
out=open(sys.argv[2],'a')
for n in nums:
    try:
        r=subprocess.run(["curl","-sL","-X","GET","https://data.minorplanetcenter.net/api/get-obs","-H","Content-Type: application/json","-d",json.dumps({"desigs":[n],"output_format":["OBS80"]})],capture_output=True,timeout=180)
        d=json.loads(r.stdout)
        o=d[0].get('OBS80') or ''
    except Exception as e:
        out.write(n+'\tERR '+str(e)[:80]+'\n'); continue
    disc=[l for l in o.split('\n') if len(l)>14 and l[12]=='*']
    out.write(n+'\t'+(' || '.join(disc) if disc else 'NONE')+'\n'); out.flush()
    time.sleep(0.3)
