#!/usr/bin/env python
"""Corruption test for check_contract.py: copy linkages.csv + observations.psv to <dir>, run this on <dir>,
then delete line 5 of <dir>/linkages.csv. check_contract.py must exit 1 and flag: pairs_differ, ra_mismatch,
obstime, fails_input_rule (the swapped measid c4d.303602.1.245 is a static star, ndet=121)."""
import sys; p=sys.argv[1]+"/observations.psv"; L=open(p).read().split("\n")
def row(lid): return [k for k,l in enumerate(L) if l.startswith(lid+"|")][0]
i=row("L00007"); f=L[i].split("|"); f[4]="%.9f"%(float(f[4])+1e-6); L[i]="|".join(f)          # ra +3.6 mas
j=row("L00100"); f=L[j].split("|"); ms=int(f[3][-4:-1]); f[3]=f[3][:-4]+"%03dZ"%((ms+2)%1000); L[j]="|".join(f)  # obsTime +-2 ms
k=row("L00200"); f=L[k].split("|"); f[11]="c4d.303602.1.245"; L[k]="|".join(f)                  # static star measid (ndet=121)
open(p,"w").write("\n".join(L))
