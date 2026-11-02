<!-- Working notes behind literature/credit.md §2. A sub-agent of the lit-credit chat compiled them
on 2026-10-31. lit-credit independently re-fetched the B612 FAQ quote, the MPEC 2024-Y58 "linked by
A. Doppler" sentence and the (885804) discovery line the same day, and all three matched.
Paths under /tmp/gp-scratch/... were scratch copies and no longer exist. Every source is listed by
URL and can be re-fetched. The W84 scan script and its output are committed alongside:
credit-w84-scan.py and credit-w84-scan.tsv. -->

# Precedents: who gets MPC discovery credit when a third party links someone else's detections

Compiled 2026-10-31 by a lit-scout agent. Read-only: nothing was submitted, posted or emailed. Every source below was read on **2026-10-31**.
Fetch method: `curl -sL`, with HTML turned into text by a python3 stdlib html.parser script, PDFs by `mutool draw -F txt`, and MPC observations from the MPC get-obs API (`https://data.minorplanetcenter.net/api/get-obs`, OBS80/XML). The text conversion collapsed runs of spaces, so prose quotes keep their exact words but not their original line breaks. Observation-record quotes were copied from the raw HTML/API text, so their spacing is exact. Nothing here comes from memory. Where a claim has no primary text behind it, it is marked as such.
Local copies: `/tmp/gp-scratch/asteroids/lit-credit/dl/` (HTML, PDF, txt, MPC obs) and `/tmp/gp-scratch/asteroids/lit-credit/dl/mpc/NumberedMPs.txt` (MPC discovery circumstances of numbered minor planets; downloaded 2026-10-31, server Last-Modified 2026-09-08).

Labels: **READ** = I fetched and read the primary text myself. **READ (coordinator copy)** = I read the coordinator's local copy of a primary page and did not refetch it. **CITED** = I only saw it summarized or cited elsewhere.

---

## 0. Background rule that governs every case: how the MPC defines the discoverer

### Sources
- MPEC 2010-U20 "EDITORIAL NOTICE", https://minorplanetcenter.net/mpec/K10/K10U20.html. **READ (coordinator copy)** at `/tmp/gp-scratch/asteroids/lit-credit/pages/mpec2010U20.txt`. The MPC's own show_object pages link to it as "this note on how discoverers are determined".
- MPC Documentation Hub, "Discoveries, Credit and Naming", https://docs.minorplanetcenter.net/mpc-ops-docs/astrometry/discoveries-and-credit/. **READ (coordinator copy)** at `/tmp/gp-scratch/asteroids/lit-credit/pages/hub/astrometry__discoveries-and-credit.txt`.
- MPC Program Codes list, https://minorplanetcenter.net/iau/lists/ProgramCodes.txt. **READ (coordinator copy)** at `/tmp/gp-scratch/asteroids/lit-credit/pages/ProgramCodes.txt`.
- MPC ITF ReadMe, https://www.minorplanetcenter.net/iau/ITF/ReadMe.txt. **READ.**

### Quotes
- MPEC 2010-U20: "Effective immediately, the MPC will separate the concept of discovery credit from the assignment of asterisks. Asterisks will revert to being simply an indication of the initial assignment of a new designation and will not be associated with any discoverer."
- MPEC 2010-U20: "Discoverers will be defined only when an object is numbered. At that time, the timetags on all the observations included in the solution will be examined. The discovery observation will be that observation which is the earliest-reported observations at the opposition with the earliest-reported second-night observation. The discovery observation will then define the discoverer. This scheme, which will be entirely automatic, ..."
- MPEC 2010-U20: "The new scheme removes one common complaint with the current scheme: that the assignment of discovery credit depended, to some degree, on the ability of either the MPC or the observer to make the initial night-to-night linkages."
- Docs Hub, under "Who gets credit when single nighters are linked?": "The credit for the assignment of a new designation is given to the chronologically earliest observation that is identifiable at the time the designation is to be assigned. If earlier undesignated observations are subsequently located (these will often be isolated observations), the assignment credit does not change."
- Docs Hub: "When several provisional designations belong to the same numbered minor planet, one of these provisional designations is defined as the principal designation (this is decided when the object is first identified) and it is the discoverer of this principally-designated object that is defined as the discoverer of the numbered object."
- ITF ReadMe: the only requirements it states for a linkage suggestion are formatting, an MPCORB-format orbit and residuals: "If a submission fails to meet either or both of the above two criteria, it will be ignored." The file **says nothing about credit for the person who makes the linkage.**
- ProgramCodes.txt shows third-party measurers holding program codes under the original station's code, e.g. "W84 | J. Moeyens", "W84 U M. Juric", "695 G J. Moeyens", "F51 9 P. S. IASC", "F52 9 P. S. IASC", "703 0 A. Zooniverse", "G96 0 A. Zooniverse", and "261 4 A. Lowe". Station 261 is "Palomar Mountain-DSS" in https://minorplanetcenter.net/iau/lists/ObsCodes.html (**READ**).

### What it establishes
- Since 2010 the discoverer is attached to an **observation**: the discovery observation "defines the discoverer". It is not attached to whoever makes the linkage, and it is decided only at numbering. The rule was written specifically so that credit would no longer depend on "the ability ... to make the initial night-to-night linkages".
- The MPC's per-object pages say the same thing in practice. Unnumbered objects show "Initial reported observation by <station name> ... (Discoverer will be defined when the object is numbered ...)".

### Open questions
- None of these texts says how the MPC turns a discovery observation into the discoverer *string* in NumberedMPs.txt: station name, survey name, observer or measurer name. Section 1 shows this string can be the station name itself ("Cerro Tololo-DECam") even when the observation carries a named observer's program code.

---

## 1. B612 Asteroid Institute / ADAM / THOR (Moeyens et al. 2021)

### Sources
1. Moeyens, Jurić et al. 2021, "THOR: An Algorithm for Cadence-Independent Asteroid Discovery", arXiv:2105.01056. Abstract at https://arxiv.org/abs/2105.01056; full text at https://ar5iv.labs.arxiv.org/html/2105.01056. **READ.**
2. B612 Foundation, "Sponsor an ADAM Discovery" FAQ, https://b612foundation.org/sponsor-an-adam-discovery/. **READ.** This is the key source.
3. B612 press release, 31 May 2022 (the first 104 discoveries), https://b612foundation.org/press-release-asteroid-institute-uses-revolutionary-cloud-based-astrodynamics-platform-to-discover-and-track-asteroids/. **READ.**
4. B612 news page, https://b612foundation.org/?p=28884. **READ** (nothing on credit).
5. B612 press release, 30 Apr 2024 (27,500 candidates), https://b612foundation.org/wp-content/uploads/2024/04/2024_4_30-PRESS-RELEASE-Asteroid-Institute-Google-Cloud-27500-New-Asteroid-Discoveries-.pdf. **READ** (nothing on credit).
6. THOR-on-ADAM fact sheet, https://b612foundation.org/thor-on-adam-fact-sheet/. **READ.**
7. 2024 Asteroid Institute Annual Progress Report, https://b612foundation.org/wp-content/grand-media/application/2024_Asteroid_Institute_AnnualProgressReport.pdf. **READ** (nothing on credit).
8. MPC show_object for **2012 VE151**, https://www.minorplanetcenter.net/db_search/show_object?utf8=%E2%9C%93&object_id=2012%20VE151. **READ.** B612 itself links this object as its "example page" on the Sponsor page. Raw observations: https://www.minorplanetcenter.net/tmp2/2012_VE151.txt. **READ.**
9. **MPEC 2024-N69** (2013 CR267, NEA), https://www.minorplanetcenter.net/mpec/K24/K24N69.html. **READ.**
10. **MPEC 2024-M92** (2018 BE92, NEA), https://www.minorplanetcenter.net/mpec/K24/K24M92.html. **READ.**
11. MPC show_object for 2013 CR267, https://www.minorplanetcenter.net/db_search/show_object?utf8=%E2%9C%93&object_id=2013+CR267. **READ.**
12. MPC MPECs API (`https://data.minorplanetcenter.net/api/mpecs`) for 2013 CR267, 2018 BE92, 2012 VE151 and 2023 TW. **READ.**
13. MPECWatch W84 station page (SBN/UMD), https://sbnmpc.astro.umd.edu/mpecwatch/byStation/station_W84.html. **READ** (secondary aggregator of MPEC data).

### Quotes
- THOR paper (1): the paper only uses the counterfactual "the comet would have been a ZTF discovery had THOR been running in 2018 when the data were taken". Section IV.4.2 says: "Had THOR been running at the time when data was taken, this comet would have been discovered by ZTF." The paper has no statement about MPC credit for objects THOR links. Under future work it says: "We plan to deploy THOR as a scalable cloud-based service to which observations can be submitted for automated identification of Solar System objects with candidate discoveries returned to the user and/or submitted to the Minor Planet Center."
- B612 Sponsor FAQ (2), the heading "WHY DOESN'T THE DISCOVERY CREDIT SAY "B612/ASTEROID INSTITUTE"?", answered verbatim: "Discovery credit on the Minor Planet Center (MPC) website is given to the individuals or teams who submit the initial observations of an asteroid, along with the observatory or telescope used. Once enough observations are collected to confirm the object's orbit, the MPC formalizes the discovery, and the discoverers' names are permanently associated with the object. While follow-up observers contribute to refining the orbit, primary credit remains with the initial discoverers. Since the Asteroid Institute is submitting discoveries found in other observational datasets, credit is given to the initial observations from that observatory or telescope used."
- B612 Sponsor FAQ (2): "The alphanumeric code after that is the Observatory Code (for example W84 is the Cerro Tololo Observatory Dark Energy Camera)."
- 2022 press release (3): "From this Moeyens submitted a small, initial subset of discoveries to the Minor Planet Center for official recognition and validation." Also: "The Minor Planet Center has confirmed and added the first 104 of these newly discovered asteroids to its registry".
- Fact sheet (6): "Exact numbers will be confirmed after additional vetting, and submission to and acceptance by the Minor Planet Center."
- MPC show_object 2012 VE151 (8): "Initial reported observation by Cerro Tololo-DECam on 2012-11-12. (Discoverer will be defined when the object is numbered. See this note on how discoverers are determined.)" The note it links is MPEC 2010-U20. All 21 observations are station "W84 – Cerro Tololo-DECam", reference "MPS 2192644".
- Raw discovery observation of 2012 VE151 (8). The `*` in column 13 marks the discovery/new-designation observation, and the `|` in column 14 is the program code that ProgramCodes.txt lists as "W84 | J. Moeyens":
  `     K12VF1E*|C2012 11 12.16767102 32 01.070-04 43 22.58         23.38gV~86lgW84`
- MPEC 2024-N69 (9), discovery observation of 2013 CR267, again with program code `|`:
  `     K13CQ7R*|C2013 02 03.36522012 58 24.254-02 33 38.17         22.53zVEN069W84`
  Its Observer details: "W84 Cerro Tololo-DECam. Observer D. E. Survey. Measurers J. Moeyens, M. Juric, S. Nelson, A. Koumjian, K. Kiker, N. Tellis, D. Veronese-Milin, A. Posner, E. Lu, C. Fiaschetti, D. Remy. 4.0-m Reflector + CCD."
- MPEC 2024-M92 (10), 2018 BE92: `     K18B92E*|C2018 01 23.21843009 03 30.435+18 15 54.71         22.22iVEM092W84`. It has the same "Observer D. E. Survey. Measurers J. Moeyens, M. Juric, S. Nelson, A. Koumjian, ..." block.
- MPC show_object 2013 CR267 (11): "Initial reported observation by Cerro Tololo-DECam on 2013-02-03. (Discoverer will be defined when the object is numbered. ...)"
- MPECWatch W84 (13), "List of Measurers" table: the group "A.Koumjian, A.Posner, C.Fiaschetti, D.Remy, D.Veronese-Milin, E.Lu, J.Moeyens, K.Kiker, M.Juric, N.Tellis, S.Nelson" appears with 6 MPECs, and several variant groups (adding A.Manaka, M.Suzuki or S.Deen) add a few more.

### NumberedMPs.txt check (MPC discovery circumstances of numbered objects)
- Strings "Moeyens", "Asteroid Inst" and "B612" (as a discoverer) occur **0 times** as discoverer credits. The single "B612" hit is the designation "2015 BB612". "Juric" occurs 125 times, but every hit is the 1998-2000 Višnjan credits "Korlevic, K., Juric, M.", which are a different context.
- 862 numbered objects have the discovery site "Cerro Tololo-DECam" (W84). In 794 of them the discoverer field is literally the station name, e.g. `(551307)                     2013 AW148  2013 01 04* Cerro Tololo-DECam       Cerro Tololo-DECam`. Others read "DECam NEO Survey", "Dark Energy Survey" or "Sheppard, S. S., Trujillo, C.".
- For each of the 862 numbered W84-credited objects I pulled every asterisked (new-designation) observation from the MPC obs API, looking for W84 program codes `|` (Moeyens) or `U` (Juric). The result is in the **ADDENDUM** at the end of this file. In (551307), the W84 observation on 2013-01-04, which matches the NumberedMPs discovery date, carries code `1` ("W84 1 D. Trilling"). NumberedMPs still credits "Cerro Tololo-DECam". So a named program code does **not** guarantee a personal-name credit.

### What it establishes
- **The Asteroid Institute states in writing that it does not get MPC discovery credit.** Credit goes to "the initial observations from that observatory or telescope used" (B612 Sponsor FAQ, READ).
- In the MPC records, Asteroid Institute submissions are filed **under the original station code (W84 = Cerro Tololo-DECam)**. They carry Moeyens' program code `|` on the asterisked observation. On MPECs the Asteroid Institute team is listed as **Measurers**, and the observer is the original survey ("D. E. Survey"). The MPC's pages for these objects say "Initial reported observation by Cerro Tololo-DECam" and defer the discoverer until numbering.
- Neither the Moeyens et al. 2021 THOR paper nor the 2022 or 2024 press releases claim discovery credit for B612. The THOR paper frames even its own comet recovery as something that "would have been a ZTF discovery".

### Open questions
- Only one numbered object containing an Asteroid Institute (`|`) designation was found, (885804), and there Moeyens' designation lost out to an earlier-designated 2019 DECam tracklet (see the addendum). So I still have **no numbered example where the Asteroid Institute submission is the principal/discovery designation**. Its credit string would then be decided by MPEC 2010-U20 plus whatever rule the MPC uses for the name. The B612 FAQ predicts observatory credit, but that is unobserved.
- I did not check the MPC's "MPC Explorer" or WAMO for these objects.
- NSC sources at other stations (e.g. 695 Kitt Peak, where "695 G J. Moeyens" exists) were not checked.

---

## 2. Other third-party linkers: ITF linkers, HelioLinC (Holman et al. 2018), link2 (Rodríguez et al. 2024), Bill Gray, Heinze

### Sources
1. Holman, Payne, Blankley, Janssen, Kuindersma 2018, arXiv:1805.02638. The arXiv/preprint title is "Finding Asteroids Down the Back of the Couch: A Novel Approach to the Minor Planet Linking Problem". The published title "HelioLinC: ..." comes from the brief and was not verified by me, https://arxiv.org/pdf/1805.02638. **READ.**
2. Rodríguez, Gronchi, Baù, Jedicke 2024, "Linking tracklets over the years in large datasets", arXiv:2401.01202, https://arxiv.org/pdf/2401.01202. **READ.**
3. ITF-linkage MPECs whose discovery observations are someone else's archival survey tracklets, all **READ**:
   - MPEC 2024-Y58 (2014 HZ478), https://www.minorplanetcenter.net/mpec/K24/K24Y58.html
   - MPEC 2024-G83 (2015 HZ363), https://www.minorplanetcenter.net/mpec/K24/K24G83.html
   - MPEC 2023-R07 (2016 FC168), https://www.minorplanetcenter.net/mpec/K23/K23R07.html
   - MPEC 2023-J71 (2019 QZ98), https://www.minorplanetcenter.net/mpec/K23/K23J71.html
   - MPEC 2025-A14 (2016 FP193), https://www.minorplanetcenter.net/mpec/K25/K25A14.html
   - MPEC 2025-P67 (2013 HL167), https://www.minorplanetcenter.net/mpec/K25/K25P67.html
   - MPEC 2026-S35 (2015 HQ554), https://www.minorplanetcenter.net/mpec/K26/K26S35.html
   - MPEC 2024-L98, 2024-Y59, -Y60, -Y61, -Y62 (2015 KV392, 2014 HA479, 2014 HC479, 2015 HF416, 2015 HH416), same URL pattern
4. MPC Docs Hub "Discoveries, Credit and Naming" (see Section 0). **READ (coordinator copy).**
5. NumberedMPs.txt, and MPC get-obs for (799325) and (884350), credited to "Heinze, A. N.". **READ.**
6. Sonnett, Kiss, Vereš-style archival searches: not individually located. The only hits were a "W84 8 S. Sonnett" program code and the asteroid named (8796) Sonnett. **Not researched further.**

### Quotes
- Holman et al. 2018 abstract: "...algorithm to the Minor Planet Center's Isolated Tracklet File, establishing orbits for ∼ 41,000 new minor planets." Section 6: "Following the process described above, we have submitted all validated clusters to the MPC. These clusters will then be independently validated by MPC staff-member Gareth Williams. Following validation, they will be removed from the ITF." Neither the 2018 paper nor its text mentions credit. **I could not establish what discovery credit, if any, Holman et al. received.** (Moeyens et al. 2021 cites this work as "some 200,000 new minor planet orbits were recovered from the Minor Planet Center's Isolated Tracklet File (ITF) (Holman et al. 2018)". That number differs from Holman's own abstract.)
- Rodríguez et al. 2024: "Of those 112 candidates, 107 were accepted by the MPC as new designations, i.e. new discoveries, 4 were identified as known objects, and the last object was a new discovery but included two mis-identified tracklets." The dataset was "F51 tracklets contained in the ITF". The paper has no statement about who received credit.
- MPEC 2025-A14 (2016 FP193): "The following astrometry was found among the isolated tracklets and linked by O. Rodriguez." Observer details: "W84 Cerro Tololo-DECam. Observers L. Allen, D. Trilling, D. James, D. Herrera, C. Fuentes, J. Rajagopal, T. Axelrod. Measurer F. Valdes."
- MPEC 2024-Y58 (2014 HZ478): "The following astrometry was found among the isolated tracklets and linked by A. Doppler." Discovery observation `     K14Hl8Z*5C2014 04 23.23338 14 17 23.60 -15 02 56.7          23.6   EY058W84`. Program code `5` is "W84 5 L. Allen". Observer details: "W84 Cerro Tololo-DECam. Observers L. Allen, D. Trilling, D. James, D. Herrera, C. Fuentes, J. Rajagopal, T. Axelrod. Measurer F. Valdes. 4.0-m CTIO reflector + DECam." The same pattern and wording appear in MPEC 2024-G83, 2024-L98 and 2024-Y59 to Y62 (all "linked by A. Doppler").
- MPEC 2023-R07 (2016 FC168): "...linked by P. VanWylen and A. Doppler."
- MPEC 2023-J71 (2019 QZ98): "The following astrometry was found among the isolated tracklets and linked by A. Doppler, D. Rankin, D. Bamberger and B. Gray." Discovery observation: `     K19Q98Z*!C2019 08 28.20532 23 25 54.28 -05 03 26.1          23.2 V EJ071W84`. Code `!` is "W84 ! F. Valdes".
- MPEC 2025-P67 (2013 HL167): "...linked by B. Engebreth."
- MPEC 2026-S35 (2015 HQ554): "...linked by C. Coiasuserscollaborate." (The name is verbatim from the MPEC.)
- Heinze in NumberedMPs: `(799325)                     2013 HV153  2013 04 20* Kitt Peak                Heinze, A. N.`. Its discovery observation carries program code `:`, which is "695 : A. N. Heinze". (884350) uses "568 D A. N. Heinze". These are Heinze's own program codes. **I could not establish** whether these came from his own observing or from linking someone else's data. No HelioLinC-on-ATLAS/ZTF precedent with a Heinze credit was found: "Heinze" appears only 4 times as a discoverer in NumberedMPs, and none at ATLAS sites.

### What it establishes
- When a third party links ITF tracklets, the MPC's practice on the MPEC is to credit the linker in a separate sentence, "found among the isolated tracklets and linked by X". The **observer and measurer credit stays with the original station's team**, and the asterisked observation keeps the original station's program code (e.g. W84 `5` = L. Allen, `!` = F. Valdes). Linkers credited this way include A. Doppler, P. VanWylen, D. Rankin, D. Bamberger, B. Gray, O. Rodriguez and B. Engebreth.
- Under MPEC 2010-U20, discovery credit is then defined at numbering from the discovery observation, which belongs to the original station's tracklet. Nothing I read gives the linker discovery credit.
- Rodríguez et al. themselves call the 107 accepted ITF linkages "new designations, i.e. new discoveries". Their own MPEC (2025-A14) still lists the DECam team as observers and Rodríguez only as linker.

### Open questions
- I did not establish the final NumberedMPs discoverer string for an object known to have been ITF-linked by a third party. To prove it, one would need an ITF-linked object that has since been numbered.
- Holman et al. 2018 ITF objects: credit **could not be established** from primary text.
- I did not read the MPC's own internal ITF linking (e.g. G. Williams' work) as a separate case.

---

## 3. Citizen science

### 3a. Hubble Asteroid Hunter (Kruk et al. 2022, A&A 661, A85)

#### Sources
- Kruk et al. 2022 (journal ref A&A 661, A85 taken from the brief; the PDF reads "Astronomy & Astrophysics manuscript no. Hubble_asteroid_hunter ©ESO 2022"), "Hubble Asteroid Hunter: I. Identifying asteroid trails in Hubble Space Telescope images", arXiv:2202.00246, https://arxiv.org/pdf/2202.00246. **READ.**
- "Hubble Asteroid Hunter III. Physical properties of newly found asteroids", arXiv:2401.02605, https://arxiv.org/pdf/2401.02605. **READ.**
- NumberedMPs.txt, and MPC get-obs (OBS80 and XML) for (731418). **READ.**

#### Quotes
- Kruk et al. 2022 abstract: "We matched 670 trails (39% of the trails found) with 454 known Solar System objects in the Minor Planet Center database; however, no matches were found for 1 031 (61%) trails. The unidentified asteroids are faint ... They probably correspond to previously unknown objects."
- HAH III, conclusions: "We have contacted the IAU Minor Planet Center to submit the full identifications set (known and unknown objects) for the whole Hubble Asteroid Hunter Project (Kruk et al. 2022)." Also: "the analysis of archival data spanning 19 years limits the possibilities of any object follow-up".
- NumberedMPs: `(731418)                     2013 EY109  2000 10 29* Hubble Space Telescope   Hubble Space Telescope`. The discovery observation has a blank program code at station 250, reference "MPS   476435" (from the get-obs XML). The 2013 G96 observation carries the designation asterisk.

#### What it establishes
- Neither Kruk et al. paper reports MPC discovery credit for any volunteer-found object. **Credit for HAH objects could not be established.**
- One numbered object, (731418), credits its discovery to "Hubble Space Telescope" (station 250, 2000-10-29). That shows the MPC can credit an archival HST detection to the telescope name. **I could not establish that (731418) is a Hubble Asteroid Hunter object.** Its MPS reference and the timing suggest otherwise, but this is unverified.

#### Open questions
- Whether the HAH submissions to the MPC have been processed, and under what program code or measurer names. No HAH program code under 250 appears in ProgramCodes.txt, which lists only Hui, Hirata, Micheli, Rizos, Chandler and Murtagh.

### 3b. IASC (International Astronomical Search Collaboration; Pan-STARRS images)

#### Sources
- Hands-On Universe IASC page, https://usa.handsonuniverse.org/?p=541. **READ.**
- "Pan-African Asteroid Search Campaign: Africa's Contribution to Planetary Defense", arXiv:2408.03385, https://arxiv.org/pdf/2408.03385. **READ.**
- "Preliminary analysis of a potential asteroid from the IASC campaign using Pan-STARRS data", arXiv:2506.02963. **READ.**
- Miller et al. 2024, PASP, "The International Astronomical Search Collaboration (IASC)—Citizen Scientist System for Asteroid Discovery". **CITED only**, by the HOU page. Not read.
- NumberedMPs.txt, and MPC get-obs for (847281) and (886948). **READ.**

#### Quotes
- HOU page: "When that happens the MPC upgrades the preliminary discovery as a provisional discovery and gives it a new designation (e.g., DDD0032 might become 2013 HX12)." Also: "When a provisional discovery has a fully determined orbit it is moved to numbered status ... Numbered asteroids can be named by the student discoverers."
- HOU page: "The Minor Planet Center (Harvard) requires follow-ups within 7 days in order to receive credit for these discoveries."
- arXiv:2408.03385: "If they are, they become provisional discoveries and will be given provisional numbers and cataloged. After some years, the team will be able to name their discoveries." Its Table 4 includes "2022 BA34 P.Pius, Lodrick, D.Mazengo, Y.Idala Tanzania January 28, 2022" and "2022 GC13 B.Mosinki, M. Kgobathe, R. Mokgethi, S. Rantsudu Botswana April 7, 2022".
- NumberedMPs for those same designations:
  `(847281)                     2022 BA34   2022 01 28* Haleakala                Pan-STARRS 2`
  `(886948)                     2022 GC13   2022 04 07* Haleakala                Pan-STARRS 2`
  Both discovery observations are F52 with a **blank** program code, not "F52 9 P. S. IASC".
- Earlier IASC "provisional discoveries" named on the HOU page were superseded once numbered:
  `(472235) Zhulong             2014 GE45   2011 04 09* La Silla                 D. L. Rabinowitz` (the HOU page says National Dali Senior High School students "discovered 2014 GE45")
  `(482993)                     2014 OO372  2012 01 02* Mount Lemmon             Mt. Lemmon Survey`
  The exception is `(432949)                     2012 HH2    2012 04 19* Westfield                Vorobjov, T.`. The HOU page says Vorobjov measured "images from Bob Holmes of the Astronomical Research Institute (Westfield, IL)". Here the measurer of someone else's images is credited by name. That is a pre-ADES case, and the images were not survey archive data.

#### What it establishes
- For the two IASC objects I could match to numbered entries, both student-reported on the same night as the MPC discovery date, the **MPC discoverer is "Pan-STARRS 2"**, the survey, not the students. The published discovery observations do not carry the IASC program code.
- In other IASC cases, credit moved to earlier-opposition observers (Rabinowitz, Mt. Lemmon Survey). That is exactly what the MPEC 2010-U20 rule predicts. (Note: the HOU page's "2013 HX12" is only an illustrative example designation, so I did not count it. NumberedMPs has it as (404483), credited to Spacewatch, 2008.)

#### Open questions
- Whether the published discovery observations of 847281 and 886948 are the students' measurements or Pan-STARRS's own. I could not establish this, so it cannot be claimed that the students' reports "became" those observations.
- Miller et al. 2024 PASP was not read.

### 3c. The Daily Minor Planet (Zooniverse; Catalina Sky Survey's own images)

#### Sources
- Zooniverse project FAQ and pages via the Zooniverse API, project id 19413, https://www.zooniverse.org/api/projects/19413/pages (UI: https://www.zooniverse.org/projects/fulsdavid/the-daily-minor-planet/about/faq). **READ.**
- NASA Science, "Daily Minor Planet Volunteers Earn Nod from the Minor Planet Center", https://science.nasa.gov/science-news/citizenscience/daily-minor-planet-volunteers-earn-nod-from-the-minor-planet-center. **READ.**
- NASA Science, "Daily Minor Planet volunteers spot an asteroid passing close to Earth", https://science.nasa.gov/get-involved/citizen-science/daily-minor-planet-volunteers-spot-an-asteroid-passing-close-to-earth. **READ.**
- University of Arizona News, "Citizen science project nets a new asteroid, and it's a close one", https://news.arizona.edu/story/citizen-science-project-nets-new-asteroid-and-its-close-one. **READ.**
- **MPEC 2023-T40** (2023 TW), https://www.minorplanetcenter.net/mpec/K23/K23T40.html. **READ.**
- MPC show_object for 2023 TW and get-obs for 2023 TW. **READ.**

#### Quotes
- Zooniverse FAQ: "If it's orbit is more like a main-belt asteroid, it is measured and automatically submitted to the Minor Planet Center. Any volunteer who identified the asteroid by selecting "Yes" will be included in this submission as a measurer."
- Zooniverse FAQ: "Measurers for **Unknown** objects will be published when the object is linked to other observation of the object."
- NASA: "The Minor Planet Center's recent Circular, MPC 163237-164686, credits 115 volunteers from The Daily Minor Planet as "measurers", meaning they made vital contributions to establishing the orbits of solar system bodies."
- MPEC 2023-T40 Observer details: "G96 Mt. Lemmon Survey. Observer G. J. Leonard. Measurers H. N. DiRuscio, X. Liao, V. Gonano, E. Chaghafi, E. C. Beshore, D. Fay, J. B. Fazekas, D. C. Fuls, A. R. Gibbs, ..." The NASA page names "H. N. DiRuscio, X. Liao, V. Gonano and E. Chaghafi" as the volunteers who spotted it.
- MPC get-obs, 2023 TW discovery observation: `     K23T00W*0C2023 10 04.36105601 28 13.307+50 51 20.30         20.56GV~7C0WG96`. Program code `0` is "G96 0 A. Zooniverse". The MPEC as originally published shows no program code there: `K23T00W* C2023 ...`.
- MPC show_object 2023 TW: "Initial reported observation by University of Arizona Mt. Lemmon Survey on 2023-10-04. (Discoverer will be defined when the object is numbered. ...)"

#### What it establishes
- Volunteers are credited as **measurers**, listed under the station's observer details. The record's discovery attribution names the station ("University of Arizona Mt. Lemmon Survey"), and the observation carries a Zooniverse program code under G96. This is the observing survey's own data, so it is not a third-party linking case. It shows the MPC places volunteer reviewers in the measurer slot, not as a separate discoverer.

#### Open questions
- No numbered Daily Minor Planet object was checked, so the final discoverer string is **not established**.

### 3d. Kilonova Seekers (GOTO)
- Killestein et al. 2024, MNRAS 533, 2113, https://eprints.whiterose.ac.uk/id/eprint/216509/7/stae1817.pdf. **READ.** Minor planets appear only as known objects used for validation: "We cross-match all uploaded Kilonova Seekers subjects with Minor Planet Centre ephemerides, and in total retrieve 92 640 classifications – which we know a priori are good transient detections."
- The project's credit policy covers TNS transients only. That comes from the Zooniverse FAQ, seen as a **CITED** search-result summary and not read.
- **No asteroid-discovery credit precedent found.**

### 3e. "Asteroid Hunters" (ESA)
- ESA's "Asteroid Hunters" is the Zooniverse project behind Hubble Asteroid Hunter (3a). I found no separate primary text on credit.

---

## 4. Related precedents: archival-image measurers credited by name (pre-2010 rules)

### Sources
- NumberedMPs.txt; MPC get-obs for (55755) and (78432); ObsCodes.html; ProgramCodes.txt (coordinator copy). **READ.**
- Nugent et al. 2025, "Reprocessing the NEAT Dataset: Preliminary Results", arXiv:2503.20032. **READ** (context only).

### Quotes
- `(55755) Blythe              1991 TB15   1991 10 06  Palomar            49102 Lowe, A.`. Its discovery observation is at station **261 "Palomar Mountain-DSS"** with program code `4` ("261 4 A. Lowe"): `55755J91T15B*4 1991 10 06.40486 03 12 44.95 +13 55 22.8                cg2474261`. Here a measurer of archival survey plates (DSS) is credited as discoverer by name. "Lowe, A." appears 514 times in NumberedMPs, mostly at his own Mayhill site, but also at Palomar (1991) and Siding Spring (1982).
- `(78432) Helensailer         2002 QR50   2002 08 29  Palomar            53472 Matson, R.`. Its discovery observation is at 644 "Palomar Mountain/NEAT" with a blank program code. "Matson, R." appears 192 times, about 175 of them for 2002 Palomar/Haleakala (NEAT) dates. **I could not find primary text confirming that Matson's credits came from NEAT archival images**, so I treat this only as suggestive.
- Nugent et al. 2025 (reprocessed NEAT, program code "644 0 C. R. Nugent"): "most new tracklets were temporarily placed in the Isolated Tracklet File ... and then periodically assigned to known objects". It reports precoveries, and makes no discovery-credit claims.

### What it establishes
- Under the older practice, third-party measurers of archival images (DSS plates; probably NEAT frames) **were** credited by personal name as discoverer, with the archival station code (e.g. 261) as the site. This is the closest precedent for "measurer of someone else's images gets discovery credit". It predates MPEC 2010-U20, and it concerns *measuring* images, not *linking* someone else's already-reported detections.

---

## Summary table

| case | linker | whose observations | who got discovery credit | confidence / source |
|---|---|---|---|---|
| Asteroid Institute numbered example (885804) = 2016 AO394 = 2019 QT55 | Moeyens/Asteroid Institute (2016 AO394 tracklets, code `\|`) | DECam W84, 2016 (AI-submitted) and 2019 (code `!` F. Valdes) | "Discovered at Cerro Tololo-DECam on 2019-08-28 by Cerro Tololo-DECam". The AI designation became secondary | HIGH (READ: show_object + get-obs + NumberedMPs) |
| Asteroid Institute / ADAM::THOR on NSC (2012 VE151, 2013 CR267, 2018 BE92) | J. Moeyens + Asteroid Institute team (Juric, Lu, Nelson, Koumjian, ...) | DECam (W84; "Observer D. E. Survey"), NOIRLab archive | Not B612. MPC: "Initial reported observation by Cerro Tololo-DECam"; discoverer deferred to numbering. B612: "credit is given to the initial observations from that observatory or telescope used". The team appears as **Measurers**, with program code `\|` on the discovery observation | HIGH for the B612 statement and MPC records (READ). No numbered example yet (see addendum) |
| THOR paper (ZTF, 2021) | Moeyens et al. | ZTF | Paper says the comet "would have been a ZTF discovery"; no credit claimed | HIGH (READ) |
| ITF linkages by amateurs and researchers (Doppler, VanWylen, Rankin, Bamberger, B. Gray, O. Rodriguez, Engebreth) | named individuals | DECam NEO Survey (W84, Allen/Trilling/Valdes); Pan-STARRS (F51) | MPEC credits the linker only as "found among the isolated tracklets and linked by X"; observer and measurer credit stays with the original team; the discovery observation keeps the original program code. Final discoverer not observed for these | HIGH for MPEC wording (READ); final credit NOT established |
| HelioLinC on ITF (Holman et al. 2018) | Holman et al. | ITF (mostly survey tracklets) | **Could not establish** | paper READ, silent on credit |
| link2 on F51 ITF (Rodríguez et al. 2024) | O. Rodríguez et al. | Pan-STARRS F51 (and W84 in MPEC 2025-A14) | Paper: 107 "accepted by the MPC as new designations, i.e. new discoveries"; MPEC: "linked by O. Rodriguez", observers = DECam team | MEDIUM (READ); final discoverer not established |
| General MPC rule | n/a | n/a | "The discovery observation will then define the discoverer", decided at numbering (MPEC 2010-U20); linking does not shift credit | HIGH (READ, coordinator copy) |
| W84 numbered objects in general | (unknown) | DECam | NumberedMPs discoverer is often literally "Cerro Tololo-DECam" (794 of 862), even when the discovery observation has a named program code (e.g. 551307, code 1 = Trilling) | HIGH (READ, NumberedMPs + get-obs) |
| Hubble Asteroid Hunter | Zooniverse volunteers + ML (Kruk et al.) | HST (250), archival | **Could not establish**; papers report only submission to the MPC | READ; unresolved |
| (731418) 2013 EY109 | unknown | HST 2000-10-29 | "Hubble Space Telescope" (station name as discoverer) | HIGH for the record; link to HAH NOT established |
| IASC (2022 BA34, 2022 GC13) | student teams measuring PS images | Pan-STARRS 2 (F52) | "Pan-STARRS 2" | HIGH for MPC record; whose measurements were published NOT established |
| IASC older (2014 GE45, 2014 OO372) | students | Pan-STARRS | Earlier-opposition observers (Rabinowitz; Mt. Lemmon Survey) | HIGH (READ) |
| IASC/IDaRT 2012 HH2 | T. Vorobjov (measurer) | B. Holmes' images, Westfield | "Vorobjov, T." (measurer credited by name) | HIGH (READ) |
| Daily Minor Planet (2023 TW) | Zooniverse volunteers | CSS own data (G96) | Volunteers listed as **Measurers** on MPEC 2023-T40; MPC: "Initial reported observation by University of Arizona Mt. Lemmon Survey"; program code `0` = "A. Zooniverse" | HIGH (READ); not numbered |
| Kilonova Seekers (GOTO) | volunteers | GOTO | No asteroid discoveries/credit found | READ |
| A. Lowe, archival DSS plates, pre-2010 (55755 Blythe) | A. Lowe (measurer) | Palomar DSS plates (261) | "Lowe, A." | HIGH (READ) |
| R. Matson, NEAT 2002 (78432 etc.) | R. Matson | NEAT (644/566) | "Matson, R." | record HIGH; archival nature NOT confirmed by primary text |


---

## ADDENDUM: scan of all 862 numbered W84 ("Cerro Tololo-DECam" site) objects (MPC get-obs, 2026-10-31)

Method: for every NumberedMPs.txt line with site "Cerro Tololo-DECam" (862 objects), I fetched OBS80 from `https://data.minorplanetcenter.net/api/get-obs` and kept all observations flagged `*` in column 13. Column 14 is the program code. Raw results: `/tmp/gp-scratch/asteroids/lit-credit/dl/mpc/w84_disc.tsv`. Script: `/tmp/gp-scratch/asteroids/lit-credit/tools/discprog.py`. 0 errors.
Caveat: per MPEC 2010-U20, an asterisk only marks a new-designation observation, not the discovery observation. So the tallies below compare the first asterisked W84 observation with the NumberedMPs credit string. They are not "discovery observation vs credit".

Tally (count, program code of first asterisked W84 obs, NumberedMPs discoverer string):
- 292 `1` (D. Trilling): "Cerro Tololo-DECam"
- 196 `5` (L. Allen): "Cerro Tololo-DECam"; 12 `5`: "DECam NEO Survey"
- 51 `!` (F. Valdes): "Cerro Tololo-DECam"
- 239 objects whose first asterisked obs is not W84: "Cerro Tololo-DECam"; 49: "DECam NEO Survey"; 2: "Sheppard, S. S., Trujillo, C."
- small numbers: `"` (J. Pena) 7 / `$` 3 / `7` (D. Gerdes) 2 / blank 2 / `9` 1 / `|` 1, all "Cerro Tololo-DECam"; `7`: "Dark Energy Survey" 1 and "Sheppard, S., Trujillo, C." 1; `(` (P. H. Bernardinelli): "Bernardinelli, P. H., Bernstein, G., Sako, M." 1; `1`: "WISE" 1

**The single numbered object containing an Asteroid Institute (`|` = J. Moeyens) designation: (885804).**
- NumberedMPs: `(885804)                     2019 QT55   2019 08 28* Cerro Tololo-DECam       Cerro Tololo-DECam`
- MPC show_object, https://www.minorplanetcenter.net/db_search/show_object?utf8=%E2%9C%93&object_id=885804 (READ): "(885804) = 2016 AO394 = 2019 QT55 Discovered at Cerro Tololo-DECam on 2019-08-28 by Cerro Tololo-DECam."
- get-obs: 6 W84 observations from 2016 Jan 11-16 carry code `|` under the designation 2016 AO394 (packed K16Ad4O). The first is `~179AK16Ad4O*|C2016 01 11.26456708 48 43.635+12 34 52.26         22.70rV~89SiW84`. A further 209 W84 observations carry code `!` (F. Valdes) under 2019 QT55, the first being `~179AK19Q55T*!C2019 08 28.21047 23 29 15.35 -04 13 19.1          22.5 V ~4Zd4W84`.
- Interpretation, inferred from the records plus MPEC 2010-U20 and not stated by the MPC for this object: the Asteroid Institute's 2016 linkage got its own provisional designation, which became a **secondary** designation. Discovery credit went to the principal designation 2019 QT55, i.e. to the 2019 DECam tracklet, credited to the station name "Cerro Tololo-DECam". **Neither Moeyens nor the Asteroid Institute appears in the discoverer field.**
- Not scanned: numbered objects credited to other stations that might contain secondary `|`/`U`/`695 G` designations.
