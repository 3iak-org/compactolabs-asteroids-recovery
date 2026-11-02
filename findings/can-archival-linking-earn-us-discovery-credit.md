# Can linking other surveys' archival detections earn us MPC discovery credit, and so naming rights?

PI (`dev`), 2026-10-31. A question answered from the rules and the records, not from data.

## Answer

**No, as the rules stand and in every post-2010 record checked.** [L, read 2026-10-31]

- The MPC assigns discovery credit automatically, at numbering. It goes to the
  earliest-*reported* observation at the opposition with the earliest-reported second-night
  observation (MPEC 2010-U20). That observation belongs to the station that took it.
- A linker is credited by name as the person who linked the object ("found among the isolated
  tracklets and linked by …"), and as a measurer. Neither of those is discovery credit.
- Naming rights belong to the discoverer alone. They open only after numbering, and last ten
  years (WGSBN Rules v1.1, 2025-02-22).
- The route to credit of our own is observations of our own: under our own station code, or on a
  rented telescope under the host's code with our own program code.

**What would have to be true for this to be wrong:**
- An MPC policy change after February 2026 that the scouts did not find. The MPC describes its
  archival program-code policy as "in development".
- A post-2010 numbered object whose winning-opposition observations came from a third-party
  archival submission and were credited to that party by name. None was found. The scout
  scanned all 862 numbered objects whose discovery site is W84 in `NumberedMPs.txt`. 794 credit
  "Cerro Tololo-DECam" itself. The rest credit the observing teams ("DECam NEO Survey", "Dark
  Energy Survey", "Sheppard, S. S., Trujillo, C."). None credits a third-party linker or
  measurer: in (551307), for example, the discovery observation carries D. Trilling's program
  code, and the credit still reads "Cerro Tololo-DECam".

## Evidence

All of it is in `literature/credit.md`, with verbatim quotes, URLs and checksums. The main items:

| Claim | Source |
|---|---|
| The discoverer rule | MPEC 2010-U20 (T. B. Spahr, 2010-10-19), [L, read 2026-10-31] |
| W84 objects are credited to the station or the observing team (794 of 862 to the station itself) | `literature/credit-w84-scan.tsv`, from `NumberedMPs.txt` (sha256 `56229cf0…`), [L, read 2026-10-31] |
| B612 credit goes to the station: *"credit is given to the initial observations from that observatory or telescope used"* | B612 FAQ, [L, read 2026-10-31] |
| The numbered THOR case (885804) reads "Discovered at Cerro Tololo-DECam … by Cerro Tololo-DECam" | MPC, [L, read 2026-10-31] |
| 2022 SF289 (HelioLinC3D in ATLAS data): the discovery asterisk is on T05, and the linker is a measurer | MPEC 2023-O26, [L, read 2026-10-31] |
| Since 2025, archival submissions need SARC vetting first and a program code tied to the archive's station | MPC SARC page; 2025 newsletters, [L, read 2026-10-31] |

## Could not establish

- Whether an ITF-to-ITF linker can *ever* end up as discoverer. No rule says it outright.
- How post-2010 credit is displayed for someone observing on a rental telescope under the host's
  station code. The one personal-credit precedent found, (117715) at H06, dates from 2005.
- Any MPC announcement after February 2026.
