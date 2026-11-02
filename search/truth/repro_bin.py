"""Lead's G4 sample: F1 night 1, a in [2.6,2.7) au gave 97 objects here and 94 in the lead's re-request. Re-fetch the SAME URL
uncached (determinism of the service), then vary the centre/epoch rounding."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd, sbident, jplclient as j
D = "~/dev/projects/asteroids/data/m1/truth"
r = pd.read_csv(f"{D}/fields/F1_exposures.csv").sort_values("mjd").iloc[0]
jd = r.mjd + 2400000.5 + r.exptime / 2 / 86400
ex = {"sb-cdata": json.dumps({"AND": ["a|RG|2.6|2.7"]}, separators=(",", ":"))}
old = pd.read_csv(f"{D}/g3_split_F11_2.6_2.7.csv")
print("cached original:", len(old))
def go(label, jd_, ra, dec, hw=1.2, vlim=23.5, use_cache=False):
    hw_ra = hw / __import__("math").cos(__import__("math").radians(dec))
    url = j.sb_ident_url(jd_, ra, dec, hw_ra, hw, vlim=vlim, two_pass=True, extra={**ex, "sb-kind": "a"})
    txt, m = j.get(url, retries=4, use_cache=use_cache)
    d = json.loads(txt); names = {x[0] for x in d["data_second_pass"]}
    print(label, m["status"], len(names), "only-in-original:", sorted(set(old.raw_name) - names)[:6], "only-new:", sorted(names - set(old.raw_name))[:6], flush=True)
    return names
go("vlim 23.4", jd, r.ra, r.dec, vlim=23.4, use_cache=True)
go("vlim 23.3", jd, r.ra, r.dec, vlim=23.3, use_cache=True)
go("vlim 23.2", jd, r.ra, r.dec, vlim=23.2, use_cache=True)
go("hw 1.1 deg", jd, r.ra, r.dec, hw=1.1, use_cache=True)
go("hw 1.0 deg", jd, r.ra, r.dec, hw=1.0, use_cache=True)
