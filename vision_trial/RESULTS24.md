# Civic Lens AI trial results

Local Chrome at 375 × 740, direct API requests and real browser multipart uploads. A pass requires both the expected response and the browser controls. A manual fallback on a positive example counts as a miss.

| ID | Case | API | Browser |
|---:|---|---:|---:|
|1|Road pothole|2/2|2/2|
|2|Water-filled pothole|2/2|2/2|
|3|Patched road|2/2|2/2|
|4|Garbage accumulation|2/2|2/2|
|5|Empty dustbin|2/2|2/2|
|6|Overflowing dustbin|2/2|2/2|
|7|Hanging light fixture|2/2|2/2|
|8|Broken light pole|2/2|2/2|
|9|Intact light|2/2|2/2|
|10|Utility pole|2/2|2/2|
|11|Broken leaking pipe|3/3|3/3|
|12|Active water leakage|2/2|2/2|
|13|Rainwater puddle|2/2|2/2|
|14|Uncovered manhole|2/2|2/2|
|15|Closed manhole|2/2|2/2|
|16|Damaged steps|2/2|2/2|
|17|Collapsed wall|2/2|2/2|
|18|Intact structure|2/2|2/2|
|19|Unrelated|2/2|2/2|
|20|Corruption|2/2|2/2|
|21|Extreme blur|2/2|2/2|
|22|Multiple issues|4/4|4/4|
|23|Unavailable|2/2|2/2|
|24|Correction|2/2|2/2|

## First-use acceptance screen

| Expected | Observed | API | Browser |
|---|---|---:|---:|
|electricity|manual|0/1|0/1|
|garbage|garbage|1/1|1/1|
|infrastructure|infrastructure|1/1|1/1|
|open_manhole|open_manhole|1/1|1/1|
|water|water|1/1|1/1|
|pothole|manual|0/1|0/1|
|unknown|manual|1/1|1/1|

## Development history

| Run | API | Browser | Failed inputs |
|---|---:|---:|---|
|round1|44/50|44/50|g70, d7, c5, d46, n4, n75|
|round2|48/51|48/51|c5, d46, g127|
|round3|51/51|51/51|None|
|final24|51/51|51/51|None|
|acceptance24|5/7|5/7|n3, l100|

## Interpretation and limits

The first run caught a hanging lens, fallen light pole, leaking hydrant, exposed manhole and collapsed building that went to manual review. An electric utility pole was labelled as a streetlight. CLIP and MobileCLIP now compare visible damage with intact fixtures, poles with overhead wires, opened versus sealed lids, collapsed versus intact masonry and active water flow versus dry or wet surfaces. A small region can confirm the leading civic class when both encoders support it. Exposure, contrast and extreme blur are checked before classification. The global floors and margins were retained. No training, image lookup rules or paid APIs were used.

Round two added an extra pipe rupture image after source review identified d46 as a leaking hydrant. The original image remains scored. That run overcalled a storm scene and introduced false positives on archive negatives. The final changes separated utility wiring from lamp hardware, required active outflow and restricted category refinements. The 207-image offline comparison found no regression among previously correct labels. Three misses became correct and one archived utility pole moved to manual. Two existing false positives remain in the larger development archive, a road sign and an intact double lamp. The mandatory suite does not establish general accuracy.

Case 3 uses repaired cracks and patched concrete. Case 5 includes a bin described as empty by the photographer. The images do not establish its contents with certainty. Case 11 includes an outdoor hose or pipe leak, a burst main and the extra hydrant stress case. For cases 16 and 17 visible damage is testable but public ownership is unverified. Cases 20 and 21 use truncated and severely blurred derivatives of real photos. Case 22 has two ambiguous street scenes and two explicit paired-photo composites. The originals do not independently establish two simultaneous complaints. Case 24 treats the visible suggestions as unwanted, replaces them with a different category and verifies the original and replacement in the HTTP 201 receipt. It tests correction mechanics with isolated QA records, not the truth of the replacement.

Case 23 in each suite checks the model-disabled instance. An additional real worker stop on port 5074 exposed stale cache entries. recovery24.py primes both entries, stops only the local trial Python child, checks unavailable responses and manual selection for both photos, waits for health recovery and repeats the requests. The original application and its database are separate.

Acceptance used seven previously unscored inputs with provisional labels after freezing the model. The original reserved m53 was excluded without scoring because it differed from e159 by only two perceptual hash bits. The replacement g63 and l73 share creators with previous photos. This is not a source-disjoint, independently adjudicated sample. No acceptance case was used for repair. No production promotion.

## Reproduction

Use the D-drive environment in RESULTS.md and run start.ps1. From vision_trial use the existing CUDA Python to run suite24.py extended24 NEW_RUN_NAME. It requires both applications, uses the local manifests and creates two isolated trial tickets. Respect the daily ticket limit. For a separate planned trial interruption run recovery24.py. Run audit24.py NEW_AUDIT_NAME for offline comparisons. The acceptance command was suite24.py accept24 acceptance24. Once consumed, the same photos cannot serve as a fresh acceptance set. Run verify24.py to consolidate the saved evidence. Paths in the manifests are relative to vision_trial. The photos remain locally on D. Revert the scenario repair commit to return to 6c015f4 and restart the local trial. No database rollback is required.

### Acceptance misses

The broken globe on n3 was scored 0.34148 for streetlight and 0.34254 for unknown by CLIP. Unknown won before the lamp verifier. The filled road defect l100 is adjacent to a utility cover. Both encoders ranked open manhole first with insufficient separation (0.00502 and 0.00555). Neither produced a suggestion. Retain both misses and obtain independently labelled new events for any future acceptance run.

Frozen trial manifest SHA-256 97c4b35bc12223c1a1a67f811d44124395e2f6646ce1da7744e085518ae537dd
