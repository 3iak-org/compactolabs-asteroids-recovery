# Input-detection rule (frozen 2026-10-31, before any full-field pull)

Approved by lead-recovery (ticket tmvwrez9soi0l, ruling 3). It is implemented in
`search/pipeline/select_dets.py` and parameterised in `pipeline.json` (`selection`).

A `nsc_dr2.meas` row from the chosen field's exposures enters the pipeline if and only if:

1. its NSC object (`meas.objectid = object.id`, LEFT JOIN) has **`ndet <= 5`**. Five is the most exposures of
   one pointing in any one night of F1, F4 or F5. And
2. that object has **`deltamjd < 0.5`** day, so all its detections fall within one night. And
3. `ra`, `dec` and `mjd` are finite.

Nothing else is filtered at input: no cuts on flags, class_star, magnitude or ccd edge. A row whose objectid has
no match in `nsc_dr2.object` would fail rule 1 and is counted separately. None occurred in the gate exposures.

Reported with the run:
- rows in and rows kept, per exposure;
- the ndet histogram of the kept rows;
- how many detections in linkages come from objects with ndet > 1 (ruling 3).

Why these thresholds: a mover at ≳1″ per exposure becomes ndet = 1 objects (G1). A slow mover (under about
0.4″ between exposures, e.g. a distant TNO) may be clustered by DBSCAN into one object spanning a single
night. A static source in a field with 15–25 exposures over 3–5 nights has deltamjd ≫ 0.5 d.

Known loss mode, not corrected: a mover absorbed into a static object's cluster. That object is multi-night,
so the mover's detection fails rule 2.
