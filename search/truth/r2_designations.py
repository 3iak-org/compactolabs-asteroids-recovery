"""Round 2 (adversary item 2): the list of UNNUMBERED designations in the adversary's sb_ident census (adversary/known/census_T0.csv U census_T1.csv on origin/dev:
3x3 deg, any magnitude, comets included).  Unnumbered = '(YYYY XX..)' provisional with no number, or a non-periodic-numbered comet (C/, P/, D/...);
'238P/Read'-type numbered comets are excluded.  Usage: r2_designations.py census_T0.csv census_T1.csv out.txt"""
import sys, re, pandas as pd
a = pd.concat([pd.read_csv(f) for f in sys.argv[1:3]])
def un(n):
    n = n.strip()
    return bool(re.fullmatch(r'\(\d{4} [A-Z]{1,2}\d*\)', n) or re.fullmatch(r'\(?[A-Z]\d{4}[^)]*\)?', n) or re.match(r'^[CPDXAI]/', n))
names = sorted({n.strip() for n in a.name if un(n)})
open(sys.argv[3], 'w').write('\n'.join(n.strip('()') for n in names) + '\n')
print(len(names), 'unnumbered of', a.name.nunique())
