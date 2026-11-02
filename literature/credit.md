# Discovery credit, naming and submission: the rules as they stand

Literature scout `lit-credit`, for `dev`. All sources read 2026-10-31 unless stated.
Phase 0, rules only: no data searches were run, nothing was submitted, emailed or posted.

Tags: **[L, read 2026-10-31]** = I fetched and read the primary text that day (raw HTML/PDF
fetched with `curl`, quotes copied from it verbatim). **[L, cited by X]** = I saw it only
referenced by X and did not read it. **[inference]** = my own reading of sources that do not
say it outright. Treat an inference as a question for the referee, not as a rule.

What I searched: the MPC legacy pages (Astrometry guide, ADES, ObsNote, obs_status,
ObsCodes, ProgramCodes, NumberedMPs). The whole MPC Public Documentation Hub, crawled (98
pages). MPC newsletters Jan 2024–Feb 2026 (26 issues). MPEC 2010-U20. The WGSBN site, rules
v1.1, and the discoverer-checking page. The ADES-Master `submit.xsd` and its Description. Web
search for MPC1992 deprecation and the archival program-code policy. For precedent (§2), a
sub-agent read B612/Asteroid Institute pages and press releases, the THOR, HelioLinC, link2,
Hubble Asteroid Hunter, IASC and Kilonova Seekers papers, about 20 MPECs, MPC object pages, and
the MPC get-obs API. Not searched: NASA ADS (no access token here), rental-telescope terms of
service, MPC Explorer.

---

## Short answers

**1. Who gets discovery credit when a third party links someone else's archival detections or
ITF tracklets?**
The MPC does not decide who discovered an object until it is **numbered**. At numbering the
discoverer is the observer of *"the earliest-reported observation at the opposition with the
earliest-reported second-night observation"* (MPEC 2010-U20, 2010 Oct. 19; the rule is still
current). "Reported" means when the MPC *received* the observation (a receipt timetag), not
when the photons were taken. Nothing I read gives a *linker* discovery credit, in the rules or
in the records:
- **ITF tracklets** were reported years ago by the station that took them, so their timetags
  are older than any linkage. Credit stays with that station. The MPC records the person who
  submits an identification by name, as the identifier, which is a separate thing from credit.
- **Never-reported archival detections**, measured and submitted by a third party, do get the
  third party's receipt date, so that party's batch can contain the discovery observation.
  But the record names the original station. In the MPC's list of numbered minor planets,
  **794 objects** have "Cerro Tololo-DECam" (station W84) in the discoverer column, mostly
  dated 2013–2015. A typical row is `(551307) 2013 AW148 2013 01 04* Cerro Tololo-DECam
  Cerro Tololo-DECam`. The measurer is not named as discoverer, even where the asterisked
  observation carries a named program code (§2).
- Since mid-2025, archival submissions also need **SARC vetting and a program code tied to the
  archive's own station code**. The MPC says program-code assignment *"for archival
  observations and non-historical stations"* is still *"in development"*. Treat this area as
  **moving**.

**2. Precedent.** Every case I could check gave discovery credit to the **original station or
survey**, not to the linker:
- **B612 / Asteroid Institute (THOR / ADAM on NSC data).** B612 says so in writing: *"Since
  the Asteroid Institute is submitting discoveries found in other observational datasets,
  credit is given to the initial observations from that observatory or telescope used."* On
  MPECs the team is listed as **Measurers** under *"W84 Cerro Tololo-DECam. Observer D. E.
  Survey"*. The one numbered case, (885804), reads *"Discovered at Cerro Tololo-DECam … by
  Cerro Tololo-DECam"*. There, the Asteroid Institute's 2016 designation became secondary to
  a 2019 tracklet that had been *reported* earlier.
- **ITF linkers** (A. Doppler, O. Rodriguez, B. Gray and others) get a separate MPEC sentence:
  *"found among the isolated tracklets and linked by …"*. The observers stay the original team.
- **IASC students** on Pan-STARRS: the matched numbered objects are credited to
  "Pan-STARRS 2".
- **Daily Minor Planet volunteers** are listed as measurers.
- **Open:** Holman et al. 2018 (HelioLinC on the ITF) and Hubble Asteroid Hunter.
- **The one counter-precedent** is old: before 2010, A. Lowe was credited by name for
  measuring Palomar DSS plates, e.g. (55755) Blythe.

All of this is in §2 and `credit-precedent.md`.

**3. What would it take for *us* to hold credit, and so the right to name?**
Our own observations, reported first, at the opposition that wins under the 2010-U20 rule,
followed through to numbering. There are two routes, both current:
- **Our own station code.** It needs a fixed site, plus one ADES submission measuring ≥10
  *numbered* NEAs fainter than mag 16, each on two nights with 3–5 positions per night, sent
  under code `XXX`. Then the request form. Codes are assigned by hand, roughly weekly.
- **A rented/hosted telescope under the host's code with a program code of our own.** The MPC
  says *"If you go and observe at a friend's observatory, you must use their observatory
  code"*. Rental sites already carry many observers this way: H06 iTelescope Mayhill has 108
  program-code entries, Q62 iTelescope Siding Spring 98, G40 Slooh Canaries 35. Credit still
  goes to whoever is earliest-reported under 2010-U20. There is a precedent for personal credit:
  (117715) Carlkirby was found at H06 under program code "H06 2 R. Hutsebaut" and is credited
  "Hutsebaut, R.". But it is a 2005, likely pre-2010-rules case. Current practice for renters is
  not established.
- **Archival re-measurement has not been a route to personal credit since 2010** in any
  record checked. Post-2010 records show the archive's station as discoverer. The one
  personal-name case, A. Lowe on DSS plates, is from the pre-2010 regime.
- **Naming.** Only the discoverer may propose, only after numbering, and only for **ten years**
  after it. Proposals go through the MPC `submit_name` form after registering with the WGSBN.
  Rules: ≤16 characters, Latin script, not the proposer's own surname, citation ≤360
  characters. A name is official when published in the WGSBN Bulletin; Bulletins currently
  come out about monthly. **Numbering** is automatic and needs uncertainty parameter U ≤ 2:
  typically four oppositions for a main-belt object, two or three for an NEO. The MPC's own
  phrase is that the full path *"can take many decades"*.

**4. What a submission must contain.**
- **Formats.** ADES (XML or PSV): *"The use of the ADES format is not mandatory at the moment, but the MPC
  strongly prefers submission in this format"*.
  MPC1992 80-column is still accepted for ordinary submissions, but the MPC calls it
  "obsolete" and *"does not plan to maintain support… indefinitely"* (Jan 2026 newsletter). No
  cut-off date has been announced. ADES is **mandatory** for observatory-code requests.
- **Channels.** ADES goes only through the web forms or cURL (`submit_xml`, `submit_psv`), not
  by email. MPC1992 goes by email to obs@cfa.harvard.edu or by cURL.
- **Required ADES fields** (submit.xsd, last changed 2026-03-17):
  - Context: `observatory/mpcCode`, `submitter/name`, `measurers`, and `telescope`
    (`design`, `aperture`, `detector`). `observers` is optional.
  - Per observation: an ID (`permID`, `provID` or `trkSub`), `mode`, `stn`, `obsTime` (UTC,
    ISO 8601 with a trailing `Z`), `ra`, `dec` and `astCat`. A `mag` must have a `band`.
  - `rmsRA` and `rmsDec` are optional in the schema. They are 1σ *random* error only, with
    catalogue systematics left out. The MPC rejects measurements whose fit residuals exceed
    the reported uncertainty.
- **Reference catalogue.** The MPC recommends migrating to the Gaia catalogues (DR2, DR3…);
  UCAC4 and UCAC5 remain acceptable; DSS FITS-header WCS and B1950 catalogues are banned.
- **Times.** Mid-exposure UTC, uncorrected; no parallax or TT corrections.
- **Re-derived from someone else's archival images?** Yes, this is accepted, under the
  **original station's code**. Since 2025 it also needs a **program code** issued after
  **SARC** review: contact the SARC member for that archive *before* submitting. Unvetted
  submissions get status *"W - waiting for program code (see SARC webpage)"* (MPC
  observation-status codes, https://www.minorplanetcenter.net/iau/obsalt/obs_status.html,
  [L, read 2026-10-31]). The Jan 2025 newsletter also asks:
  *"if you are not part of the original team, please coordinate with them before submitting"*.

---

## 1. Discovery credit: the governing text

### Sources

| # | Source | URL | Status |
|---|---|---|---|
| 1a | MPEC 2010-U20, Editorial Notice (T. B. Spahr), issued 2010 Oct. 19 | https://www.minorplanetcenter.net/mpec/K10/K10U20.html | [L, read 2026-10-31] sha256 `0fdd7c4699c1e7ec…` |
| 1b | MPC *Guide to Minor Body Astrometry* (legacy page) | https://www.minorplanetcenter.net/iau/info/Astrometry.html | [L, read 2026-10-31] sha256 `e4ea841dd27e35d0…`; no last-modified date on the page |
| 1c | MPC Public Documentation Hub, "Discoveries, Credit and Naming" | https://docs.minorplanetcenter.net/mpc-ops-docs/astrometry/discoveries-and-credit/ | [L, read 2026-10-31]; same text as 1b, newer hub |
| 1d | MPC Hub, "How Are Minor Planets Named?" | https://docs.minorplanetcenter.net/mpc-ops-docs/designations/how-asteroids-are-named/ | [L, read 2026-10-31] |
| 1e | MPC Hub, Identifications; Criteria for accepting identifications; Submission format | https://docs.minorplanetcenter.net/mpc-ops-docs/identifications/ (+ `acceptance-criteria/`, `submission-format/`) | [L, read 2026-10-31] |
| 1f | MPC Hub, Singletons and Archival Observations Committee (SARC) | https://docs.minorplanetcenter.net/mpc-ops-docs/data-and-services/sarc/ | [L, read 2026-10-31] |
| 1g | MPC Hub, Program Codes; and legacy "Program Codes Policy" page | https://docs.minorplanetcenter.net/mpc-ops-docs/observatory-and-program-codes/program-codes/ ; https://www.minorplanetcenter.net/mpcops/documentation/program-codes-policy/ | [L, read 2026-10-31] |
| 1h | MPC Newsletters Jul, Sep, Oct, Dec 2025; Jan 2025 | https://www.minorplanetcenter.net/media/newsletters/MPC_Newsletter_{Jul,Sep,Oct,Dec}2025.pdf, `…Jan2025.pdf` | [L, read 2026-10-31] |
| 1i | MPC list of numbered minor planets with discovery circumstances | https://www.minorplanetcenter.net/iau/lists/NumberedMPs.txt | [L, read 2026-10-31] 80,686,609 bytes, sha256 `56229cf0f045beb6…`; last entry (895910) |
| 1j | MPC program code list | https://minorplanetcenter.net/iau/lists/ProgramCodes.txt | [L, read 2026-10-31] 2,108 lines, sha256 `68d94b79d1cc487d…` |
| 1k | MPC Circulars 4845–4846 (1979 Commission 20 resolution); MPC 24597 (1995, no designations for single nights) | — | [L, cited by 1a]; not read |
| 1l | MPC "Observation notes" (definition of note Z) | https://minorplanetcenter.net/iau/info/ObsNote.html | [L, read 2026-10-31] |

### The rule (1a, verbatim)

> "Effective immediately, the MPC will separate the concept of discovery credit from the
> assignment of asterisks. Asterisks will revert to being simply an indication of the initial
> assignment of a new designation and will not be associated with any discoverer."

> "the MPC will begin adding timetags to all archived and newly-received observations, to
> indicate when they were received at the MPC. … For newly-submitted observations, the
> timetags will indicate when the observation was accepted by the AUTOACK routine."

> "Discoverers will be defined only when an object is numbered. At that time, the timetags on
> all the observations included in the solution will be examined. The discovery observation
> will be that observation which is the earliest-reported observations at the opposition with
> the earliest-reported second-night observation. The discovery observation will then define
> the discoverer. This scheme, which will be entirely automatic, is consistent with the
> following resolution adopted by Commission 20 at the 1979 IAU General Assembly: 'The
> Commission defines the discovery as the earliest apparition at which an orbit useful in the
> establishment of identifications was calculated'"

> "The new scheme removes one common complaint with the current scheme: that the assignment of
> discovery credit depended, to some degree, on the ability of either the MPC or the observer
> to make the initial night-to-night linkages."

> "Objects that have multiple-opposition orbits as of now will be grandfathered into the old
> scheme of assigning discovery credit."

The MPC's current naming page (1d) restates the rule, so it is still in force in 2026:

> "For objects that became multi-opposition after that MPEC, the discoverer of the numbered
> object is the observer who made the earliest-reported observation at the opposition with the
> earliest-reported second-night observation."

### Linking single-nighters (1b/1c, verbatim)

> "Who gets credit when single nighters are linked? The credit for the assignment of a new
> designation is given to the chronologically earliest observation that is identifiable at the
> time the designation is to be assigned. If earlier undesignated observations are
> subsequently located (these will often be isolated observations), the assignment credit does
> not change. Note that this linking process requires the earlier observations be on a
> different night (at least 12 hours separation) and to be of good quality."

> "Note that following the Editorial Note on MPEC 2010-U20 the assignment of a new provisional
> designation does not mean that you will be credited with the discovery of the object when it
> is numbered."

> "If someone does follow up for your new objects, you will get credit for the discovery even if
> you have obtained only one night's observations. However, there is nothing preventing your
> colleague from getting two nights on your new object and then reporting it to us as a new
> object. In such a case, credit will be given to your colleague."

> "If the object is not an NEO and it cannot be identified with any known objects, then the
> observations are sent to the Isolated Tracklet File (ITF). ITF is regularly checked against
> new orbits and matches are extracted and published under the assigned designations."

Note the two different kinds of credit. "Assignment credit" is for the *designation*.
"Discovery credit" is decided at *numbering* by the 2010-U20 rule. The FAQ uses both.

### Linking ITF tracklets: identifier, not discoverer (1e)

The MPC invites external linkers: *"The MPC allows and encourages external users to submit
suggested identifications, which are then processed by an automated Identifications
Pipeline."* The submission must carry a name *"consistent with how your name appears in Minor
Planet Electronic Circulars (MPECs) e.g. P. Veres"*. None of the identification pages mention
discovery credit.

**[inference]** Under 2010-U20, an ITF tracklet's timetag is when its station reported it.
Linking it later does not change that timetag. So an ITF-to-ITF linkage gives its submitter
an identification by name, while the discoverer stays the station whose report is
earliest-reported at the winning opposition. I have not found an MPC sentence that says this
outright for ITF linkers. That is the thing to confirm (see Could not establish).

The ITF-to-ITF acceptance thresholds the team's linker must clear before a submission is even
fitted are verbatim in 1e. Rejected unfitted if: *"less than 3 distinct nights"*; *"arc length
… less than 3 days"*; *"number of nights is 3 and the arc length is larger than 15 days"*; a
second apparition with only a single tracklet; or *"The arc starts and ends with a single
detection tracklet"*. After fitting, they need RMS ≤ 0.25″ unless orbit quality is sufficient.
A 3-nighter's 1σ must be within a < 0.05 AU, q < 0.05 AU, i < 0.5°, e < 0.05, with e < 0.5.
Multi-opposition linkages need 3+2 nights for two oppositions, and so on. *"New apparitions
are counted by gaps between subsequent nights being longer than 237 days."* The pipeline takes
*"up to approximately 1,000 linkages per day."*

### Archival measurements by third parties: what changed in 2024–2025 (1f, 1g, 1h)

SARC (1f), verbatim:

> "One concern is that occasional erroneous measurements of images from public archives might
> be submitted by third party users."

> "the MPC and the MPC User Group (MUG) have formed a committee of impartial external experts
> to help review individual cases … The committee and the peer-review process will only provide
> recommendations to the MPC: the MPC will always have the ultimate decision."

> "in the near future the committee will be more involved in how the MPC will plan to assign
> (or re-assign) program codes."

> "If you are planning to submit archival observations from one of these archives, please
> contact the corresponding SARC member before submitting the data to the MPC."

The SARC archive table lists each archive *with its observatory codes*. For the archives this
project is likely to touch: DECAM W84 and Cerro Tololo 807 (Tyler Linder); SDSS 645 (Tyler
Linder); Pan-STARRS F51, F52 (Rob Weryk); ZTF I41 (Joe Masiero); Catalina 703, G83, G96, I52,
V06, V00 (David Rankin); ATLAS M22, R17, T05, T08, W68 (Larry Denneau); Kitt Peak 695 (SARC
Chair); Hubble 250 (SARC Chair); Rubin/LSST X05 (Mario Jurić). Archival measurements are
therefore filed under the station that *took* the images.

MPC Newsletter, July 2025 (1h), verbatim:

> "Starting with the submission of archival data, everyone who wishes to submit observations
> from public archives will need to go through a verification process. … Once users have been
> confirmed to have satisfied the required training standards, they will be assigned a program
> code (specific to that observatory code), and will be able to freely submit observations from
> that observatory code's archive. The MPC will apply that program code to all observations
> from that user."

September 2025 (1h): *"the use of the note Z to identify the astrometry from a survey reported
by a non-survey measurer/pipeline will be deprecated."* Note Z is still defined in 1l as
*"astrometry from F51, F52, G96 (deprecated), I41, 703 (deprecated) reported by a non-survey
measurerer/pipeline"*.

October 2025 (1h): *"Program codes have now been assigned to all the archives in Table 1."*
The same issue gives the submission pathway: if the observatory code is on the SARC page and
your program code is not verified, contact the SARC member. If it is not on the page, *"open a
Jira ticket for the MPC and contact the SARC Committee at sarc_committee@googlegroups.com"*.

Program Codes page (1g), current: *"Effective August 4th, 2025, a program code will be assigned
by default to all new observatory codes. Additional refinements regarding program code
assignments for archival observations and non-historical stations are in development, with
further details to be announced."*

January 2025 newsletter (1h): *"For archival observations, if you are not part of the original
team, please coordinate with them before submitting any data to the MPC."* (The context was the
2024 YR4 campaign. It reads as general advice, but it appeared in that context.)

**What the records show (1i, 1j).** Program codes held by known third-party archival measurers
*under the original station*, verbatim lines from ProgramCodes.txt: `W84 | J. Moeyens`,
`695 G J. Moeyens`, `W84 U M. Juric`, `W84 8 S. Sonnett`, `W84 4 A. N. Heinze`,
`F51 9 P. S. IASC`, `703 0 A. Zooniverse`.

In NumberedMPs.txt, 862 numbered objects have the discovery site "Cerro Tololo-DECam". In 794
of them the discoverer field is also just "Cerro Tololo-DECam". Their discovery dates are
2013 (301), 2014 (223), 2015 (183), 2016 (36), 2017 (3), 2019–2023 (48). The rest are 62
"DECam NEO Survey", a few named teams (Sheppard & Trujillo; Bernardinelli, Bernstein & Sako)
and one "Dark Energy Survey". **[inference]** When credit goes to the station for archival
DECam data, the station name is what appears as discoverer. §2 ties particular objects to
particular third-party measurers.

---

## 2. Precedent: third-party linkers and who got credit

The full working notes for this section, with every URL, verbatim quote and record line, are
in [`credit-precedent.md`](credit-precedent.md). A sub-agent of this chat compiled them on
2026-10-31. I re-fetched the three quotes this section leans on most, independently, the
same day, and all three matched. They are marked ✔ below.

### 2.1 B612 Asteroid Institute / ADAM / THOR: credit goes to the station, not to B612

- B612's own FAQ, *"Sponsor an ADAM Discovery"*, https://b612foundation.org/sponsor-an-adam-discovery/
  [L, read 2026-10-31] ✔. Under the heading *"Why doesn't the discovery credit say
  'B612/Asteroid Institute'?"*: *"Discovery credit on the Minor Planet Center (MPC) website is
  given to the individuals or teams who submit the initial observations of an asteroid, along
  with the observatory or telescope used. … Since the Asteroid Institute is submitting
  discoveries found in other observational datasets, credit is given to the initial
  observations from that observatory or telescope used."*
- Moeyens et al. 2021, *THOR: An Algorithm for Cadence-Independent Asteroid Discovery*,
  arXiv:2105.01056 [L, read 2026-10-31, by sub-agent]. The paper claims no credit. Of its own
  comet recovery it says: *"Had THOR been running at the time when data was taken, this comet
  would have been discovered by ZTF."*
- B612 press release, 31 May 2022 [L, read 2026-10-31, by sub-agent]: *"The Minor Planet
  Center has confirmed and added the first 104 of these newly discovered asteroids to its
  registry"*. It says nothing about who holds credit.
- The MPC records [L, read 2026-10-31, by sub-agent]:
  - MPEC 2024-N69 (2013 CR267) and MPEC 2024-M92 (2018 BE92) list *"W84 Cerro Tololo-DECam.
    Observer D. E. Survey. Measurers J. Moeyens, M. Juric, S. Nelson, A. Koumjian, …"*.
  - The asterisked observations carry program code `|`, which ProgramCodes.txt lists as
    "W84 | J. Moeyens".
  - The MPC object pages read *"Initial reported observation by Cerro Tololo-DECam … (Discoverer
    will be defined when the object is numbered …)"*.
- **The one numbered case found, (885804) = 2016 AO394 = 2019 QT55.**
  - The MPC object page says *"Discovered at Cerro Tololo-DECam on 2019-08-28 by Cerro
    Tololo-DECam."* ✔
  - The Asteroid Institute's 2016 Jan W84 observations, with program code `|`, are the
    *secondary* designation 2016 AO394.
  - Discovery went to the 2019 DECam tracklet, which carries code `!` (F. Valdes).
  - **[inference]** This is the 2010-U20 timetag rule at work. The 2016 photons are older, but
    they reached the MPC only through the Asteroid Institute's later submission. The 2019
    opposition's second night was *reported* first, so its observer holds credit.
  - Lesson for us: archival detections reported late lose to any other opposition reported
    earlier.

**Verdict for the B612 precedent: known.** The linker gets no discovery credit. Its team
appears as *measurers*, and credit is shown under the station's name.

### 2.2 ITF linkers: credited by name as linker, never as discoverer (so far)

- On MPECs the MPC credits third-party ITF linkers in a separate sentence. For example, MPEC
  2024-Y58 (2014 HZ478), https://www.minorplanetcenter.net/mpec/K24/K24Y58.html
  [L, read 2026-10-31] ✔: *"The following astrometry was found among the isolated tracklets
  and linked by A. Doppler."* Observer and measurer credit stays with the original W84 team
  (*"Observers L. Allen, D. Trilling, … Measurer F. Valdes"*).
- The same pattern holds for linkers P. VanWylen, D. Rankin, D. Bamberger, B. Gray,
  O. Rodriguez and B. Engebreth: MPECs 2023-R07, 2023-J71, 2025-A14, 2025-P67, 2026-S35 and
  others [L, read 2026-10-31, by sub-agent].
- Holman et al. 2018 (HelioLinC on the ITF, arXiv:1805.02638) reports *"orbits for ∼ 41,000 new
  minor planets"* and is silent on credit [L, read, by sub-agent]. **Their credit could not be
  established.**
- Rodríguez et al. 2024 (arXiv:2401.01202) call their 107 accepted linkages *"new
  designations, i.e. new discoveries"*. Yet their own MPEC (2025-A14) lists the DECam team as
  observers, and Rodríguez only as linker [L, read, by sub-agent].
- **Not yet observed:** a numbered object whose principal designation came from a third-party
  ITF linkage, with its final discoverer string. Every rule and record read points to the
  original station. That remains an inference.

**Verdict: partially known.** The MPEC practice is known. The final credit at numbering is
inferred, not observed.

### 2.3 Citizen science: volunteers appear as measurers, and credit goes to the survey

- **The Daily Minor Planet** (Zooniverse, Catalina's own images). The FAQ says *"Any volunteer
  who identified the asteroid … will be included in this submission as a measurer."* MPEC
  2023-T40 (2023 TW) lists the volunteers among the Measurers under G96 Mt. Lemmon Survey. The
  observation carries program code "G96 0 A. Zooniverse". The object is not yet numbered.
  [L, read, by sub-agent]
- **IASC** (students measuring Pan-STARRS images). Two numbered IASC objects matched:
  - In NumberedMPs, (847281) 2022 BA34 and (886948) 2022 GC13 are both credited to
    **"Pan-STARRS 2"**.
  - Older IASC "provisional discoveries" moved to earlier-opposition observers once numbered,
    as 2010-U20 predicts. Examples are (472235) → D. L. Rabinowitz and (482993) → Mt. Lemmon
    Survey.
  - IASC's own page promises that *"Numbered asteroids can be named by the student
    discoverers"*. The MPC records do not bear that out for these cases.
  - [L, read, by sub-agent]
- **Hubble Asteroid Hunter** (Kruk et al. 2022, arXiv:2202.00246): 1,031 trails unmatched to
  known objects, and the full set submitted to the MPC. **Credit could not be established.**
  One numbered object, (731418), is credited to "Hubble Space Telescope", but it was **not**
  tied to that project. [L, read, by sub-agent]
- **Kilonova Seekers** (GOTO): no asteroid-discovery credit found. Minor planets appear only as
  known objects used to validate classifications. [L, read, by sub-agent]

### 2.4 The exception: measurers credited by name, under pre-2010 practice

- (55755) Blythe, 1991 TB15: discoverer **"Lowe, A."**. The discovery observation is at station
  261 *Palomar Mountain-DSS*, with program code "261 4 A. Lowe". That is, a third party
  measuring archival survey plates was credited by name.
- (432949) 2012 HH2: credited to "Vorobjov, T.", who measured B. Holmes' Westfield images.
- R. Matson has 192 credits, mostly 2002 NEAT dates, which suggests NEAT archival work. Primary
  text confirming they are archival was not found.
- These cases predate, or sit at the edge of, the 2010-U20 regime. They are images *measured*,
  not detections *linked*. [L, read, by sub-agent]
- **[inference]** Personal credit for archival measurement has happened before. Nothing shows
  it is still the practice, and the post-2025 program-code policy is *"in development"*.

### Precedent summary

| Case | Who linked or measured | Whose data | Who holds discovery credit | Status |
|---|---|---|---|---|
| Asteroid Institute (NSC/DECam) | Moeyens + team | W84, "D. E. Survey" | Station ("Cerro Tololo-DECam"); team = measurers | known (B612 FAQ ✔, (885804) ✔) |
| ITF linkers (Doppler, Rodriguez, …) | individuals | W84, F51 tracklets | MPEC: "linked by X"; observers = original team; final = not observed | partially known |
| HelioLinC on ITF (Holman 2018) | Holman et al. | ITF | could not establish | open |
| IASC | students | Pan-STARRS F52 | "Pan-STARRS 2" (2 of 2 matched) | known for those 2 |
| Daily Minor Planet | Zooniverse volunteers | CSS G96 (own data) | volunteers = measurers; not numbered yet | partially known |
| Hubble Asteroid Hunter | volunteers + ML | HST 250 | could not establish | open |
| A. Lowe, DSS plates (pre-2010) | A. Lowe | Palomar DSS 261 | "Lowe, A." by name | known (old regime) |

---

## 3. Getting credit of our own: station codes, rented telescopes, numbering, naming

### Sources

| # | Source | URL | Status |
|---|---|---|---|
| 3a | MPC Hub, "Observatory Codes" (How do I get an observatory code?) | https://docs.minorplanetcenter.net/mpc-ops-docs/observatory-and-program-codes/observatory-codes/ | [L, read 2026-10-31]; same text in 1b |
| 3b | MPC observatory code list | https://www.minorplanetcenter.net/iau/lists/ObsCodes.html | [L, read 2026-10-31] sha256 `58454e19015f6224…` |
| 3c | WGSBN, *Rules and Guidelines for Naming Non-Cometary Small Solar-System Bodies*, Version 1.1 (2025 February 22); rules adopted 2021 December 20 | https://www.wgsbn-iau.org/documentation/NamesAndCitations.pdf | [L, read 2026-10-31] sha256 `3674c23d21353004…`; PDF CreationDate 2026-06-14 |
| 3d | WGSBN home page (members, Bulletin index, news) | https://www.wgsbn-iau.org/ | [L, read 2026-10-31]; latest news "October 19: WGSBN Bulletin 6, #17 Issued … 39 minor planets"; "26605 named minor planets" |
| 3e | WGSBN "Discoverer Checking Status" | https://www.wgsbn-iau.org/documentation/DiscovererCheckingStatus.html | [L, read 2026-10-31]; table "correct as of 2026-09-13" |
| 3f | MPC Hub, discoveries-and-credit (numbering section); how-asteroids-are-named | as 1c, 1d | [L, read 2026-10-31] |

### Station code (3a, verbatim, abridged only where marked …)

> "Observatory codes are intended for "permanent" (repeated usage) observing sites. … setting up
> your portable telescope in your backyard is permanent enough to obtain an observatory code"

> "You need to submit measurements of at least ten numbered Near-Earth Asteroids … You must not
> include measurements of comets, natural satellites or objects that have yet to be numbered.
> Every object included must be fainter than 16th magnitude. Every object must be observed on
> two distinct nights, preferably less than a week apart. … Three to five observations of each
> object from each night should be included. … At least one measurement of each object in each
> night must include a photometric measurement … Use observatory code XXX … Measurements must be
> submitted in either ADES PSV or ADES XML. The older MPC1992 format is obsolete and must not be
> used for new observatory codes."

> "The assignment of new codes is done manually in batches, usually once per week."

> "The observatory name must not contain the name of a living person."

### Rented / remote / someone else's telescope (3a, 3b, 1g, 1j)

> "Does my observatory code move with me? No … If you go and observe at a friend's observatory,
> you must use their observatory code (applying for one if necessary) rather than using your
> own."

> "Telescope hosting facilities (where many privately owned small telescopes are hosted mere
> meters apart) can therefore consider applying for a single observatory code that all users of
> the facility can use"

> "The Minor Planet Center assigns program codes to identify different observers using the same
> telescope."

Rental and hosting sites in ObsCodes.html (3b), with their counts of entries in
ProgramCodes.txt (1j):

| Code | Site | Program-code entries |
|---|---|---|
| H06 | iTelescope Observatory, Mayhill | 108 |
| Q62 | iTelescope Observatory, Siding Spring | 98 |
| I89 | iTelescope Observatory, Nerpio | 45 |
| G40 | Slooh.com Canary Islands Observatory | 35 |
| E62 | Slooh.com Australia, Coonabarabran | 17 |
| G80 | Sierra Remote Observatories, Auberry | 0 |
| Q63, V37, W85, … | LCO network | 11–14 |

The LCO codes also sit in the SARC archive table, so LCO archival data falls under SARC.

**[inference]** On a rented telescope we would report under the host's code, with a program
code identifying us. Since Aug 2025 every new observatory code gets a program code by
default, and the program code is how the MPC tells observers on one telescope apart. I found
no rule saying how discovery credit is *displayed* for a program-code holder at a shared site.

One renter precedent was found and checked. NumberedMPs.txt has 526 objects with site
"Mayhill", and most of their discoverers are individuals (Lowe, A. 390; Falla, N. 29;
Hutsebaut, R. 10; …). One of them is `(117715) Carlkirby 2005 GK1 2005 04 02 Mayhill 57426
Hutsebaut, R.`. Its asterisked observation, from the MPC get-obs API [L, read 2026-10-31], is
`B7715K05G01K*2C2005 04 02.30347 12 43 48.75 +03 27 44.6 17.8 Ron0860H06`. That is station H06
(iTelescope, Mayhill) with program code `2` = "H06 2 R. Hutsebaut". So a renter on an
iTelescope instrument was credited by name, and the object has since been named. It is a 2005
discovery, and probably comes under the pre-2010 grandfathered rules; that was not checked.
So it shows personal credit at a rental code is *possible*, not that it is current practice.

### Numbering (3f, verbatim)

> "For main-belt objects this can occur after the object has been observed at four oppositions
> (although this depends on the number and distribution [preferably two nights in each of two
> dark runs in at least three of the oppositions] of the observations as well as their
> quality); NEOs can receive a number after two or three well-observed oppositions. In addition,
> the uncertainty parameter, U, must be less than or equal to two for objects to be numbered.
> Note that newly-identified multiple-opposition objects are not eligible for numbering:
> numbering of such objects can only take place after the first multiple-opposition orbit has
> appeared in the MPCs and after further observations have been reported"

> "The selection of objects for numbering is an automatic process performed just before the
> preparation of each batch of MPCs."

1d calls the full path from discovery to name a *"process that can take many decades."* Note
the numbering backlog in NumberedMPs.txt: (895909) is designated 2026 DA16, but its discovery
date is 2017 03 22 (Pan-STARRS 1). An object can be designated years after the discovery
observation.

### Naming (3c, verbatim)

> "Discoverers of small bodies, whether named individuals or surveys, as recognized by the Minor
> Planet Center, have the privilege of proposing a name for ten years after an object is
> numbered."

> "Ten years after numbering, the WGSBN may assign a name to an unnamed object."

> "Names become official when they are published in the WGSBN Bulletin." "Names are limited to
> a maximum length of 16 characters." "Names must be in the modern Latin script." "Names
> proposed by discoverers cannot contain their own surname." "Citations are limited to a
> maximum length of 360 characters" "Blatant self-promotion of the discoverer is not permitted."

Acceptance is by vote of the 11 voting members at batch preparation. The thresholds run from
"6 for, 0 against" to "11 for". Proposals with a claimed rules violation are held over.

From 1d: *"Discoverers have to submit name proposals and citations via a web-form:
https://www.minorplanetcenter.net/submit_name. Registration is required to use this form and is
only available to discoverers of numbered minor planets: send a request to
contact@wgsbn-iau.org"*. And: *"Contrary to some recent media reports it is not possible to buy
a minor planet."*

From 3e: the WGSBN is still *checking* the discoverer of every numbered object under the "new"
(2010-U20) rules. *"The WGSBN requires accurate information on who is the discoverer of a
particular object in order for the name submission site to offer that object to the
discoverer for naming."* Objects carry a status of CORR, CORR'N or UNK. Corrections to
published discovery circumstances appear in the WGSBN Bulletin, so a published discoverer
can change.

Timescale: Bulletins in Volume 6 run #1–#17 to 2026 Oct 19. #16 was Sept 28 and #17 was
Oct 19, so they come out roughly every 3–4 weeks. I found no published figure for how long a
proposal takes from submission to Bulletin; the MPC page sends that question to WGSBN.

---

## 4. What a submission must contain

### Sources

| # | Source | URL | Status |
|---|---|---|---|
| 4a | MPC Hub, ADES Data Submission | https://docs.minorplanetcenter.net/mpc-ops-docs/observations/ades-format/ (legacy: https://minorplanetcenter.net/iau/info/ADES.html) | [L, read 2026-10-31] |
| 4b | ADES submission schema `submit.xsd` | https://github.com/IAU-ADES/ADES-Master/blob/master/xsd/submit.xsd | [L, read 2026-10-31] sha256 `2a5d049808e947cf…`; last commit to file 2026-03-17 (#95) |
| 4c | *A Concise Description of the Astrometry Data Exchange Standard*, Version 16-Mar-2026 | https://github.com/IAU-ADES/ADES-Master/blob/master/ADES_Description.pdf | [L, read 2026-10-31] sha256 `4b0f3fd983f1ccd4…` |
| 4d | MPC Hub, Reporting observations; Getting started | https://docs.minorplanetcenter.net/mpc-ops-docs/astrometry/reporting-observations/ ; `…/astrometry/getting-started/` | [L, read 2026-10-31] |
| 4e | MPC Hub, Valid ADES values (astCat list) | https://docs.minorplanetcenter.net/mpc-ops-docs/observations/valid-ades-values/ | [L, read 2026-10-31] |
| 4f | MPC Newsletters Jan 2025, Dec 2025, Jan 2026 (ADES reminders) | https://www.minorplanetcenter.net/media/newsletters/ | [L, read 2026-10-31] |
| 4g | MPC Hub, FAQs | https://docs.minorplanetcenter.net/mpc-ops-docs/faqs/ | [L, read 2026-10-31] |

### Format status

4d: *"The use of the ADES format is not mandatory at the moment, but the MPC strongly prefers
submission in this format"*. Jan 2025 newsletter: *"While this format remains accepted, we
strongly encourage users to submit observations in the ADES format"*. Jan 2026 newsletter:
*"The MPC does not plan to maintain support for the MPC 1992 80-column format indefinitely, and
ADES was approved more than ten years ago."* No end date was given in any newsletter from
Jan 2024 to Feb 2026. (Those are the newsletters I could find. I found none after Feb 2026 at
the `MPC_Newsletter_<Mon><YYYY>.pdf` URL pattern; see Could not establish.)

Channels (1b/4d): *"If you submit ADES observations, the cURL method and website submission forms
are also the only methods allowed; you cannot submit ADES by email."* MPC1992 goes by email to
obs@cfa.harvard.edu or by cURL. There are test endpoints `submit_xml_test` and
`submit_psv_test` (linked from 4a). Submissions are validated against `submit.xsd` (4a).

### Required content (4b, schema; 4c, definitions)

- `obsContext`: `observatory/mpcCode` (required), `submitter/name` (required), `observers`
  (optional), `measurers` (required), `telescope` with `design`, `aperture` and `detector`
  (required). `software`, `coinvestigators`, `collaborators`, `fundingSource` and `comment`
  are optional.
- `optical`, required: one of `permID` / `provID` / `artSat` / `trkSub`; `mode`; `stn`;
  `obsTime`; `ra`; `dec`; `astCat`.
- `optical`, optional: `rmsRA`, `rmsDec`, `rmsCorr`, `rmsTime`, `logSNR`, `seeing`, `exp`,
  `rmsFit`, `nStars`, `disc`, `notes`, `remarks`, and the photometry group. If photometry is
  given, `mag` and `band` are required within it.
- `obsTime` (4c): *"UTC date and time of the observation. For observations derived from
  optical telescope images this is typically the mid-exposure time … ISO 8601 extended format,
  i.e., yyyy-mm-ddThh:mm:ss.sssZ … no more than 6 digits are permitted after the decimal. The
  trailing Z indicates UTC and is required."*
- `rmsRA`/`rmsDec` (4c): *"the random component of the RA*COS(DEC) and DEC uncertainty (1σ) in
  arcsec as estimated by the observer … Presumed systematic errors, e.g., those arising from
  star catalog biases, should not be included"*.
- The discovery marker in ADES is `<disc>*</disc>`, and only on observer-assigned temporary
  designations (1c).
- Names: initials as on official documents, e.g. 'J. R. R. Tolkien' (MPC Observational Details
  page, which 4a says also applies to ADES). Keep personally identifiable information out of
  ADES documents (4a).
- From 4g: *"The most likely reason [for rejection] is large orbital fit residuals, including
  orbital fit residuals larger than your reported uncertainty."*

### Astrometry and timing (4d)

> "It is the recommendation of the Minor Planet Center that observers should migrate to using
> the Gaia catalogues (DR2, DR3 and future ones). Other acceptable catalogues include UCAC4 and
> UCAC5. The following sources MUST NOT be used for comparison-star coordinates: The World
> Coordinate System information in the FITS headers for images in the Digital Sky Survey …
> Any B1950.0 star catalogue"

> "No corrections should be made by the observer for parallax and no attempt should be made to
> correct the UTC times of observation to Terrestrial Time (TT)"

> "The MPC also encourages submitters, especially those searching through archival astrometry,
> to carefully examine any marginal detections. Astrometry should be reported only for
> detections with a sufficiently high signal-to-noise ratio to withstand external independent
> review of the images. We note that synthetic tracking software, such as Tycho Tracker, often
> requires significant experience to avoid submitting stacked noise"

> "Reporting magnitudes is optional, but highly desirable. Please try to report magnitudes if
> you are submitting archival astrometry."

`astCat` values (4e) include `Gaia3` (Gaia DR 3), `Gaia3E`, `Gaia2`, `Gaia1`, `Gaia_2016` and
`Gaia_Int`.

### Measurements re-derived from someone else's archival images

They are accepted, under the original station's code, with the 2025 controls described in
§1: SARC contact first, then a verified program code specific to that station. The Z note
for non-survey measurers of survey data is being deprecated in favour of program codes. In
the ADES `obsContext`, the image-takers would go in `observers`, we would be `measurers`, and
`submitter` would carry the program-code contact (Oct 2025 newsletter: *"we look at the CON
line for observations submitted in MPC-1992 80-column format or at the submitter line for
observations submitted in ADES"*). **[inference]** for how to fill `observers` for archival
DECam/ZTF data. The MPC did not say; ask the SARC contact.

---

## Verdicts on what the team might claim

| Claim | Verdict | Basis |
|---|---|---|
| "Linking archival / ITF detections ourselves earns us MPC discovery credit" | **known: no** | MPEC 2010-U20; B612 FAQ; (885804); ITF-linker MPECs (§1, §2) |
| "Our linker finds objects nobody has designated" | **cannot tell** | No data searched yet. Every candidate needs the MPC/SBDB/ITF checks. Third-party linkers (B612, Rodríguez et al., Holman et al.) already mine NSC and the ITF at scale |
| "We can be credited by name as linker/identifier" | **known: yes, as linker** | MPEC wording "linked by X"; the identification submission format asks for a name as it appears on MPECs |
| "We can submit measurements from others' archival images" | **known: yes, with conditions** | SARC contact first, a station-specific program code, under the original station's code (2025 policy) |
| "Rented-telescope observations can make us discoverers" | **partially known** | Host's code plus our program code (MPC docs). How credit is displayed was not established |

## Could not establish

1. **Whether an ITF linker can ever be the discoverer.** No MPC text says so in so many words.
   The inference that the station keeps credit comes from the timetag rule plus the absence
   of any credit language on the identification pages. To settle it: ask the MPC helpdesk, or
   find a numbered object whose principal designation came from an external ITF-to-ITF
   submission and read its discovery circumstances.
2. **How a third-party archival measurer's program code shows in discovery credit.** 794
   DECam objects read "Cerro Tololo-DECam", including (551307), whose asterisked observation
   carries Trilling's program code. Only one numbered object, (885804), contains an Asteroid
   Institute designation, and there it is the secondary one. So I have **no** case where a
   post-2010 third-party archival submission is the winning opposition of a numbered object. The
   MPC says the archival program-code policy is still *"in development"* (Program Codes page,
   read 2026-10-31). This could change, and may already have changed, in announcements I did
   not find.
3. **MPC newsletters after February 2026.** I found Jan 2024–Feb 2026 at the usual URL
   pattern and nothing after. Either publication changed form or URL, or it stopped. Any
   2026 policy change on credit, program codes or MPC1992 end-of-life would be missed here.
4. **A cut-off date for MPC1992 submissions.** None was found in any source read.
5. **How credit is displayed for a renter at a shared rental-site code under post-2010 rules.**
   The one checked precedent, (117715) at H06, is from 2005. Also unknown: whether the rental
   company's terms claim anything. I did not read
   any rental company's terms (iTelescope, Slooh, LCO, Telescope Live).
6. **How long naming takes**, from proposal to Bulletin. Not published; the MPC refers the
   question to WGSBN.
7. **How "observer" in the 2010-U20 rule maps to `observers` / `measurers` / `submitter` /
   program code in ADES**, for archival data. Not stated anywhere I read.
8. **The ITF's current size and access route.** Not looked at. This was a rules phase, and
   that is a data question.

---

## Corrections to `game-pipeline/knowledge/astronomy/02-asteroids.md` (not edited; another repo)

These are listed for whoever owns that file. Every line there is tagged [U].

| Line in 02-asteroids.md | What the sources say | Source |
|---|---|---|
| "Discovery credit generally goes to the observer or site whose observations establish the object, not to the party that computes the linkage." | **Correct in spirit, but imprecise.** The rule is the *earliest-reported* observation (by MPC receipt timetag) at *the opposition with the earliest-reported second-night observation*, and it is decided **only at numbering**. The designation-assignment asterisk carries no credit. | MPEC 2010-U20; MPC Hub how-asteroids-are-named |
| "Linking archival tracklets may therefore credit the original survey" | **Supported.** Archival data is filed under the original station's code (SARC table), and 794 numbered objects are credited "Cerro Tololo-DECam". Since 2025 third-party archival measurers also need SARC vetting and a program code under that station. | SARC page; Jul/Sep/Oct 2025 newsletters; NumberedMPs.txt |
| "Naming rights follow discovery credit, and only after the object is numbered, which usually takes a well-determined multi-opposition orbit." | **Correct; add specifics.** Numbering needs U ≤ 2: typically four oppositions for a main-belt object, two or three for an NEO. The privilege lasts **ten years** after numbering, after which WGSBN may name the object. Surveys count as discoverers. Names: ≤16 characters, Latin script, not your own surname; citation ≤360 characters. | MPC Hub; WGSBN Rules v1.1 (2025-02-22) |
| "Proposals go to the IAU's Working Group for Small Bodies Nomenclature" | **Correct; add the mechanism.** Proposals go via the MPC `submit_name` web form, after registering by email with contact@wgsbn-iau.org. A name is official on publication in the WGSBN Bulletin. | MPC Hub how-asteroids-are-named; WGSBN home |
| "The path to credit of our own is observations of our own, such as rented remote-telescope time, reported to the MPC under a station code" | **Correct, with a refinement.** On a rented telescope you report under the *host's* station code (*"you must use their observatory code"*), identified by a program code. Getting a code of our own needs a fixed site and ≥10 numbered NEAs on two nights each, in ADES. | MPC Hub observatory-codes; program-codes |
| "MPC observations come in the legacy 80-column format and in the newer ADES (XML or PSV)" | **Correct; add the status.** MPC1992 is still accepted but called "obsolete", is *"not … maintain[ed] … indefinitely"*, and is **banned for new observatory-code requests**. ADES is accepted only through the web forms or cURL, never by email. | MPC Hub; Jan 2026 newsletter |
| "The MPC is believed to keep a large file of isolated tracklets (the 'ITF') that nobody has linked" | **The ITF exists** and the MPC regularly checks it against new orbits. External ITF-to-ITF linkage submissions are invited, with published acceptance criteria. Its size was not checked. | MPC Hub discoveries-and-credit; identifications |
| THOR "reportedly found 100+ new asteroids in archival NOIRLab data". How credit was assigned is "a key thing to read" | **The count is supported**: B612's 31 May 2022 release says *"The Minor Planet Center has confirmed and added the first 104"*, and the 2024 release reports ~27,500 *candidates*. **Credit is answered**: it goes to the original station (W84 "Cerro Tololo-DECam"), and the Asteroid Institute team are listed as *measurers*. B612's FAQ says this outright. | §2.1 |

Suggested new lines for that file (for its owner to take or leave):
- Archival submissions now need SARC contact *before* submitting, plus a station-specific
  program code (MPC, 2025). The Z note is deprecated.
- The ITF-to-ITF linkage criteria are a hard floor for any linker: ≥3 nights, ≥3-day arc,
  RMS 0.25″, and so on.
- Under 2010-U20, the timetag that matters for credit is the date the MPC *received* an
  observation, not the date it was taken.
