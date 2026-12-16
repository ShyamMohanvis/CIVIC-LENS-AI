# Civic Lens AI · frozen local trial · 17 December 2026

Open http://localhost:5174/register for the local trial. The ordinary app at http://localhost:5173 remains manual. Existing accounts use the ordinary app. The trial has separate records and no emergency dispatch. No new model, paid API or training was used.

## Results

The original 51 development inputs passed the API and Chrome assertions. The 7 previously scored acceptance photos now count as development. All 7 passed including the two former misses. The road warning sign and intact double lamp passed separate rejection tests, for 60/60 cases overall. Case 23 uses the model-disabled instance. Case 24 wrote two corrected test tickets to the trial database. The suite respected the API rate limit and retried after the wait.

The 207-entry offline replay compared against audit3.json changed three outputs. The road sign and intact double lamp went to manual review and a damaged lamp was recovered. Zero previously correct labelled decisions regressed. The 169 labelled archive entries scored 153/169 with zero false accepts on 105 backgrounds. The other 38 are overlapping or unverified lamp probes, not extra accuracy samples. The 169 rows include development data.

## Frozen cross-dataset screen

80 images through the live trial API, with a frozen manifest and no further tuning. A null suggestion counts as an error on a positive image and a correct rejection on a background. Class scores are one-vs-rest, counting background false suggestions in precision. The six-category macro F1 is 0.4510. Including background gives 0.4550. Accuracy was 40/80. False acceptance was 3/20, two pipe scenes and one drainage scene. All release gates remain closed.

| Provisional class | Correct | F1 |
|---|---:|---:|
| Pothole | 0/10 | 0.000 |
| Garbage | 10/10 | 1.000 |
| Streetlight | 4/10 | 0.571 |
| Water leakage | 6/10 | 0.706 |
| Open manhole | 3/10 | 0.429 |
| Infrastructure | 0/10 | 0.000 |
| Background | 17/20 | 0.479 |

RDD2022 D40 indicates presence, not a verified primary complaint. All ten selected vehicle scenes went to manual review. The largest annotated pothole box in each image occupied a median 0.704% of frame area. Road infrastructure labels include cracks and broken road edges. Three were suggested as potholes and seven went to manual review. These are material differences from close-up complaint photos and the application's combined road damage label. Screen labels come from publisher annotations, mapped archive categories and AI-assisted documentary screening, not independent adjudication. QR4Change and IRDID identifiers can represent individual files rather than confirmed events. WIKI_0112 also appeared in earlier duplicate research. Neither this screen nor the blind candidate pool is certified event-disjoint. No photo-specific predictions, label inputs or ground-truth crops are used at inference.

## Next acceptance gate

blind-review17.html contains 40 unscored local candidates without model outputs. Each reviewer must work independently. The coordinator must check source permissions, establish event identity against prior data, adjudicate disagreements, add missing or underrepresented categories and verify the test split before scoring. Keep pending17.json private from reviewers. The small candidate set alone cannot establish production performance.

## Reproduction and rollback

In vision_trial with the existing D-drive environment and running services, use final_suite.py with a new run name, audit24.py with a new output stem, and verify17.py for the saved results. run_screen17.py is one-shot and refuses to overwrite existing predictions. Use footprint17.py to replay the annotation size check. Prompt text and frozen vectors are in contexts.py, detail_probes.py and their corresponding NPY files. The worker verifies the vectors against trial.json. The new checks run before the final unknown return and compare full images and overlapping regions. Thresholds in both base model configurations are unchanged.

Use start.ps1 for the AI trial after a shutdown with MongoDB available. For rollback revert only the repair commit, restart the trial backend and preserve both databases. The previous source checkpoint is fda7fc5.
