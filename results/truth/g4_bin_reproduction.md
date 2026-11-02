# Why the lead's re-request of F1 night 1, a in [2.6, 2.7) au, gave 94 objects and mine 97

Run 2026-11-01 by `astro-truth` (`search/truth/repro_bin.py`, uncached requests, `sb_ident` two-pass, W84, `sb-kind=a`,
`sb-cdata={"AND":["a|RG|2.6|2.7"]}`, epoch = JD 2456770.58166 UTC = mjd + exptime/2 of `c4d_140423_015848_ooi_VR_v1`).

| change from my request | objects |
|---|---|
| none (same URL, fetched again uncached) | **97**, identical list |
| JD rounded to 1e-6 d (0.09 s) | 97, identical |
| box centre rounded to 4 decimals (0.4") | 97, identical |
| box centre = comp's `pointings.csv` P0 (207.2394, -11.4335) | 97, identical |
| `vmag-lim` 23.6 | 98 (adds 2016 UY179) |
| `vmag-lim` 23.4 | 95 |
| `vmag-lim` **23.3** | **94** (drops 1994 TN12, 2014 HD627, 2020 TW99) |
| `vmag-lim` 23.2 | 91 |
| box half-width 1.1 deg (was 1.2) | 77 |
| box half-width 1.0 deg | 67 |

Conclusion [D]: the service is deterministic for a fixed request and insensitive to centre, epoch rounding at the level
tried. The bin count depends on `vmag-lim` and on the box. A re-request with `vmag-lim=23.3` (or the 94 objects of a limit
close to it) reproduces 94; my 97 used `vmag-lim=23.5` and half-width 1.2 deg (RA half-width 1.2/cos(dec)). I cannot know
which parameter the lead used, so this is the most likely explanation, not a proven one.
For Phase 2 note: `vmag-lim=23.5` is a superset of every per-exposure limit used for the denominator
(depth95 + 0.13 <= 23.53 on F1), so the extra faint objects are removed by the per-exposure brightness cut.
