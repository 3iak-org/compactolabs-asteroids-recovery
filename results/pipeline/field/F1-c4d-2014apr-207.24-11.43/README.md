# F1: DECam pointing (207.24, −11.43), 2014-04-22 … 04-26 (local nights at CTIO)

This is the first-choice field. It is one DECam pointing, about 3 deg² (centre RA 207.240, Dec −11.434, ecliptic
latitude −0.20°, Galactic latitude +49.0°). It has 23 VR exposures of 40 s, spread over five consecutive nights
as 5, 5, 5, 4 and 4 exposures. On each night they are spaced about 4.7 min apart, so each night's arc is
13–19 min.

At about RA 212° the anti-solar point lay ~5° away, so this is near opposition and right on the ecliptic. That
is where known-asteroid density peaks. The field also has the best seeing of the three: median FWHM 0.8–0.9″ on
the first three nights, then 1.5–1.6″ on the last two. depth95 is 22.6–23.4.

Every exposure is in NOIRLab proposal 2013B-0536, which NOIRLab's approved-survey-programmes page lists as "The
DECam NEO Survey" (PI L. Allen, 2014–2016) [L, cited from a search snippet only, not read, 2026-10-31]. It is a
revisit programme, which is why the cadence suits linking.

`neighbours.csv` lists six adjacent pointings about 1.9° away that were observed on ≥3 of the same nights. Main
belt asteroids drift about 0.24°/day, so many of them leave a single 2.2°-wide pointing within the five nights. A
block of pointings would keep them in view, if the lead wants a bigger denominator.

Selected by `search/pipeline/find_fields.py` → `candidates.csv`, and written by `search/pipeline/make_field.py`
(query provenance is in `results/pipeline/queries/`, run 2026-10-31). `mjd` and `dateobs` are copied verbatim
from `nsc_dr2.exposure`. For this table, `mjd` equals `dateobs` to the millisecond, and I have not adjusted
either.
