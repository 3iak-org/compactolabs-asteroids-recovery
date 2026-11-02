# Adversary, residue strand: are the 76 residue linkages single real objects, or chimeras, artifacts or chance?

Target: PR #7 at e6aa0e9, finding §4, §4a, §7 and §8.4, claims (4) and (5). Run 2026-11-02 by `adv-recovery`. All code is
mine (`orbit2b.py` and the scripts listed under each attack). Nothing is imported from `search/`, `verify/` or
`results/`; their files are read as data only. Ladder: my counts are [H] (one implementation); [S] where a
false-alarm probability and its trials factor are given.

## Result

- **Broken: §8.4's argument from fit quality.** It says "a linkage with a wrong tracklet would not fit like this".
  That is false for the failure mode the team flags as uncovered: two real nights of an object plus one wrong
  tracklet that lies on an orbit compatible with those two nights. I built 506 such chimeras from known objects and
  **all 506 fit cleanly** (my rms, median 0.034-0.058″ by offset bin), with wrong tracklets up to 72″ from the true
  position (attack 3). A clean single-fitter fit cannot tell these apart, and nor can OpenOrb (§8.4 itself).
- **Weakened: claim (4), "71 of 76 match ITF tracklets, so they are real moving objects".**
  - The per-detection ITF match is real; chance is negligible.
  - But only **41** of the 76 have ≥90% of their detections in the ITF. In about 30, one night's tracklet, mostly
    night 4 or 5, has no MPC counterpart at all.
  - The cause is that W84 barely reported F1's nights 4-5 to the MPC. The ITF holds 1-10 W84 lines per F1 exposure
    on those nights, against 119-219 on nights 1-3 (attack 2). The finding's suggestion (§7c), that the missing
    tracklet "was identified after the snapshot", is not needed and is less likely.
  - So for those ~30 linkages the tracklet that makes the third night rests on the NSC data alone.
- **Weakened (classification): L00337 is not an artifact.**
  - My fit gives rms 0.050″ on all 7 detections. The team's own find_orb fit is rms 0.073″ on 7 of 7, flagged only
    for having no covariance (`Sigmas avail=0`), so it was not a convergence failure.
  - 5 of its 7 detections are in 3 ITF tracklets, one per night.
  - The "artifact / incoherent" label rests only on the cubic-polynomial rms (0.58″). Residue should be 77 and
    artifacts 0. This does not change purity.
- **Survived: claim (5), "at most about 2 of the 76 are expected by chance".**
  - The shuffled null cannot model chimeras, but two independent measurements here bound them.
  - (a) Uniqueness: in 462 leave-one-night-out tests, **0** real tracklets other than the linkage's own fit the
    two-night orbit family within 1″. The positive control is 458 of 462 (99.1%). Extrapolated, that is 3×10⁻⁴
    chimera partners per arc-night, or **≈0.05 expected over the residue's 168 tests** [H] (attack 4).
  - (b) The out-of-sample test (attack 1) confirms 15 of 66 testable residue orbits with detections they were not
    linked from (F1 off-arc nights plus neighbouring pointings; 0.25 false confirmations expected).
    Synthetic chimeras offset by more than 5″ pass it only 4% of the time.
- **Survived: the detections are real and not chance.**
  - ITF chance-match rate ≤ 3.1×10⁻⁵ per detection: 0.03 expected chance matches over the 989 residue detections
    [S]. Equivalently, P(≥1 chance match) ≈ 0.03, with a trials factor of 989 detections already applied.
  - My own fitter puts all 76 on bound, main-belt-like orbits (median a 2.91 au, e 0.16, i 5.2°).
  - No two linkages are the same object: no out-of-sample hit lands in another residue linkage, and no other
    linkage's tracklet fits any residue family.

## 0. The fitter (`orbit2b.py`, `validate.py`, `fit_all.py` → `fits.csv`)

- **Method.** A different method from both of the team's fitters (find_orb least squares, OpenOrb MCMC):
  - Attributable parameters (α, δ, α̇, δ̇, ρ, ρ̇) at the median epoch.
  - Heliocentric two-body motion with a universal-variable Kepler solver, and iterated light time.
  - Earth and Sun from astropy's built-in ERFA epv00; W84 from MPC parallax constants.
  - A (ρ, ρ̇) grid start, then Levenberg-Marquardt.
  - Orbit family from covariance samples plus a ρ profile.
- **Validation against JPL Horizons** (the team's `ephemerides.csv`, Horizons W84):
  - L00001 (132389): in-arc residuals ≤ 0.026″; extrapolation by 2 nights 0.11″.
  - L00050 (707977): in-arc ≤ 0.08″; extrapolation by 2 nights 0.50″.
  - Both are inside the predicted 1σ envelope (0.75-1.6″).
- **All 385 linkages converge** (`fits.csv`):

| class | rms median (max) | max residual median |
|---|---|---|
| pure_known (302) | 0.040″ (0.122) | 0.114″ |
| residue (76) | 0.058″ (0.130) | 0.143″ |
| mislinks L00383/4/5 | 0.41 / 0.36 / 0.59″ | 0.90 / 0.85 / 1.52″ |
| L00337 ("artifact") | 0.050″ | 0.105″ |

The known mislinks are visibly bad fits. Attack 3 shows why a clean fit still does not exclude a chimera.

## 1. Out-of-sample prediction (`predict_all.py`, `hitlib.py`, `hit_test2.py`, `hit_summary.py` → `predictions.csv`, `hits_f1_v2*.csv`)

**Method.**
- Each linkage's orbit family is predicted to every DECam VR exposure within 7° and MJD 56768-56783 that is not
  one of its own exposures, and kept where it falls within 1.15° of the exposure centre. That gives 4,522
  predictions for 374 linkages in 120 exposures. Envelope median 0.3-1.0″ by night.
- Of these, 2,937 fall in the 23 F1 exposures. The full NSC pull of those is on disk; its sha256 matches the
  manifest (`../labels/meas_sha256.txt`).
- **Hit:** a detection not in the linkage, with Mahalanobis d² ≤ 16 under envelope + (0.3″)², and
  |mag − linkage median| ≤ 1.
- **Chance:** the same acceptance at 8 centres displaced by 20″.
- **Night confirmation:** ≥2 exposures hit on a night outside the linkage's arc.
- The 97 non-F1 exposures (neighbouring pointings, 1,585 predictions) were queried from Data Lab TAP once it came back
  (`tap_boxes.py`, 2026-11-02 07:42-08:13 UTC, 97 queries, 0 failures; `tap_log.csv`, `tap_queries/`, `tap_outage.md`)
  and matched by `hit_test_nb.py`. There, in-arc nights also count, because these are other exposures of the same night.

**Positive control.** 445 of 462 pure-known hits carry the JPL label of the right object (`labels.csv`), 0 carry a
wrong one and 17 are unlabelled. The predictions also find the known halves of two mislinks: L00070 (693986)
predicts into L00384's detections, and L00133 ((2015 PY133)) into L00385's.

**Result, off-arc F1 nights, by linkage magnitude** (hits / nights tested; expected chance hits in brackets):

| mag | pure_known, ≥1 exposure | residue, ≥1 exposure | pure_known, ≥2 exposures | residue, ≥2 exposures |
|---|---|---|---|---|
| 22.0-22.5 | 22/43 (1.25) | 9/19 (0.75) | 13/43 (0.38) | 4/19 (0.25) |
| 22.5-23.0 | 15/42 (2.62) | 18/63 (4.75) | 5/42 (0.75) | 7/63 (1.50) |
| > 23.0 | 1/12 (0.62) | 6/19 (2.75) | 0/12 | 3/19 (1.0) |

- **Rates [H].** Corrected for chance and matched in magnitude, the residue's hit rate is 0.7-0.9 of the
  known-object rate. That is consistent with mostly single objects; with ~100 tested nights it cannot bound the
  chimera fraction tightly.
- **Per linkage.**
  - 61 of the 76 residue linkages have a testable off-arc F1 night.
  - **13** have a night with ≥2 exposures hit, against an expected 2.4 by chance. Two of the 13 (L00314, L00356)
    have high individual chance values (1.0, 0.75); the other 11 have ≤ 0.13 between them.
  - So **about 11 residue orbits are confirmed by detections the linker never used** [H].
  - 7 of the 13 are linkages with a night missing from the ITF (L00150, L00166, L00175, L00235, L00314, L00330,
    L00356). For those, the orbit through the unconfirmed night predicts a real detection elsewhere.
  - The control is 91 of 220 pure-known (chance 2.4).
- Most off-arc hits are on nights 4-5 (47 of 69 detections). 46 of the 69 were in the pipeline's input set but were
  not linked.

**Neighbouring pointings (`hits_nb*.csv`).**
- Residue: 11 nights tested, 6 with ≥1 exposure hit (chance 0.6) and 5 with ≥2 (chance 0.1).
- Pure-known control: 98 nights, 78 with ≥1 hit and 76 with ≥2.

**Combined over F1 and neighbours (`confirm_all.csv`).** A linkage counts as *confirmed* if it has a night with ≥2
exposures hit and P(chance) < 0.2.
- **15 of the 66 testable residue linkages** are confirmed, with an expected 0.25 false confirmations [H]: L00101
  L00145 L00150 L00166 L00175 L00188 L00235 L00264 L00266 L00317 L00329 L00330 L00334 L00342 L00374.
- 7 of the 15 have a night that is not in the ITF. L00342 is one of the two 'partly ITF' linkages and is confirmed on
  2 neighbour nights.
- Pure-known control: 140 of 259.

## 2. ITF, independently (`itf_match.py`, `mpc_w84_by_exposure.py` → `itf_match_*.csv`, `mpc_w84_per_f1_exposure.csv`)

**Inputs.**
- The team's MPC flat files (read-only downloads, 2026-11-01). itf.gz has sha256 7f942b7b…d74.
- I re-filtered it myself (station W84, 2014-04-21..28): 163,470 lines, **byte-identical** to the team's extract
  (sha256 86ea8403…).
- My own obs80 parser; match at |Δt| ≤ 3 s and ≤ 1.5″.

**Results [H].**
- Residue: 73 of 76 have ITF detections, and 3 have no MPC match at all (L00157, L00280, L00347). This is the same as
  the team's 71 + 2 + 3.
- **Only 41 of the 76 have ≥90% of their detections in the ITF.** That is exactly the 343 − 302 = 41 of the team's
  "for information" purity.
- 3-night residue linkages by number of ITF nights: 41 have 3, 23 have 2, 3 have 1, 1 has 0.
- The non-ITF nights are night 4 (19) and night 5 (8), plus 11 on nights 1-3.

**Why night 4-5 tracklets are not in the ITF.** W84 lines inside the F1 footprint at each F1 exposure:

| UT night | ITF | UnnObs | NumObs |
|---|---|---|---|
| 04-23 / 04-24 / 04-25 | 119-132 / 204-219 / 176-190 | 104-110 | 6-8 |
| 04-26 | 4-10 | 30-59 | 8 |
| 04-27 | 1-3 | 37-42 | 10-11 |

- On nights 4-5 the survey reported few, mostly brighter, objects. The missing ITF night is therefore expected for
  real objects and is not evidence of a chimera. It is also not evidence of anything else.
- **Chance-match rate [S].** The worst per-exposure ITF density in the footprint gives P ≤ 3.1×10⁻⁵ per detection,
  so 0.03 chance matches are expected over the 989 residue detections (trials = 989).
- The pure-known controls have 0 ITF matches, as expected: identified tracklets leave the ITF.

## 3. Synthetic chimeras: power of fit quality and of the out-of-sample test (`chimera_inject.py` → `chimera_inject.csv`)

**Method.**
- Base: 96 pure-known 3-night linkages whose true orbit has an off-arc F1 hit.
- For each night k: fit the other two nights, take the ρ profile, and pick the acceptable orbit (Δχ² ≤ 9 at 0.1″)
  farthest in ρ from the best fit, and one halfway.
- Replace night k by positions on that orbit at the same times, plus 0.03″ noise. This is an orbit-compatible
  "chance tracklet".
- Refit the 3-night chimera and run attack 1 on the real data.
- In total: 506 chimeras, 3,679 exposure-tests.

**Result [H].**
- **506/506 chimeras fit cleanly** (rms ≤ 0.13″; median 0.034-0.058″), with the wrong tracklet a median 2.4″ and up
  to 72″ from the real one.
- Out-of-sample confirmation (≥2 exposures hit on a night where the true orbit has a 2-exposure hit):

| offset of the wrong tracklet | tests | still "confirmed" |
|---|---|---|
| ≤ 2″ | 256 | 55% |
| 2-5″ | 131 | 15% |
| 5-15″ | 103 | 4% |
| > 15″ | 20 | 0% |

So fit quality has no power against this failure mode, and the out-of-sample test has good power beyond a few
arcsec. A wrong tracklet within 2″ of the true track has a chance probability of about 1.2×10⁻⁵ per arcsec² × 12.6
arcsec² ≈ 1.5×10⁻⁴ (density from attack 4's pool).

## 4. Uniqueness: does any other real tracklet fit as well? (`tracklet_pool.py`, `alt_tracklets.py` → `alt_tracklets.csv`, `tracklet_pool_by_night.csv`)

**Pool.**
- comp's 27,070 make_tracklets tracklets (`tracklets.csv` sha256 915ef384…, `dets.csv` 8050cb14…, as RUN.md),
  labelled with the team's `input_labels.csv`.
- 2,374 lie in the residue's rate/PA window (15-50″/h, PA 255-310°). Of those, 67% are known objects (88% at mag <
  21.5; 31% at 22.5-23.5). Outside the window only 0.2% are known, so the rest of the pool is non-mover pairs.

**Test.**
- For every non-pure linkage, plus 100 random pure-known ones (`default_rng(20261102)`), and each night k: fit the
  other nights, sample the family, and count the pool tracklets on night k within 15′ that some family orbit passes
  within 1″ of at both endpoints.
- 590 night-tests. 473 are usable; the other 117 two-night sub-fits failed and are not counted.

**Result [H].**
- **Own tracklet recovered:** residue 166/168, pure-known 292/294. The two residue misses are L00338 and L00347,
  at 1.07″ and 1.16″, just over the threshold. L00347 is one of the three ITF-unmatched linkages, and `known/` later identified it as (2025 OG675) [K].
  - For the mislinks the family never contains the actual third night (0/2 usable; own separation 3-209″).
    That is the chimera signature, and none of the 76 shows it.
- **Alternative tracklets:** **0** in all 462 residue and pure-known tests.
  - The nearest alternative is at 15.6″ (5th percentile) and 69″ (median) for residue.
  - The fraction of tests with an alternative within r goes as r^1.77 (0.65% at 5″, 1.3% at 10″, 14% at 30″).
    Extrapolated to 1″, that is 2.9×10⁻⁴ per arc-night.
- **Expected chimera partners:** 0.05 over the 168 residue tests. For the whole run (≲300 two-night unknown arcs ×
  ~3 candidate nights) it is ≈ 0.3 [H].
- The estimate covers only chance tracklets that make_tracklets formed. A chimera from single unpaired detections
  cannot form, because heliolinc links tracklets.

## Not done / limits

- **One implementation.** All counts are from my one fitter. The out-of-sample hits are [H] even where chance is
  small, because a hit is a single NSC detection without image inspection.
- **Extrapolation.** The uniqueness extrapolation to 1″ is a power law fitted from 5-60″; the direct count is 0/462
  (95% upper limit 6.5×10⁻³ per test, i.e. ≤ 1.1 over the 168 residue tests).
- **Known objects.** Whether any residue linkage is a known object is the `known/` strand.

## Inputs (sha256, first 16 hex)

| file | sha256 |
|---|---|
| `observations.psv` | 0409e1dd25913742 |
| `linkage_classification.csv` | 08b1f8b4440b8bc0 |
| `labels.csv` | a496cc5199ebc4ff |
| `input_labels.csv` | 6c35595c88924e4d |
| `ephemerides.csv` | 85a2262462753b5c |
| `mpc_match_detections.csv` | df94cf60e1f74a4d |
| `tracklets.csv` | 915ef384d8d375a6 |
| `dets.csv` | 8050cb149ec3a3c6 |
| `itf_W84_…obs80` | 86ea84038952a63e |
| `UnnObs_W84_…` | 1a475801d693ba53 |
| `NumObs_W84_…` | a9e06f1d6caf1c46 |
| `exposures_c4d_ecliptic.csv` | c11ae8b3dbb8ba79 |
| 23 F1 `meas_*.csv` | as `../labels/meas_sha256.txt` |
