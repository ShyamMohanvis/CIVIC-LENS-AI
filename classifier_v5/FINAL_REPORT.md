# Civic Lens AI V5 final report

16 December 2026 · Original CivicLensAI checkout on D:

**Decision — hold classifier release.** Keep mandatory manual category selection and the existing advisory HOG path. The local duplicate verifier is running on the original local backend. No external deployment, model download, schema migration or IEEE evidence change was made.

## Classifier evidence

All results below use the same 31 development validation photos. Abstentions count as errors. Macro F1 averages the six civic categories plus unknown. Background false acceptance counts a civic prediction on an unknown image.

|Candidate|Accuracy|Macro F1|Lowest civic F1|Background accepted|
|---|---:|---:|---:|---:|
|Required|≥85%|≥0.80|≥0.75|≤5%|
|V4 replay|27/31 (87.10%)|0.7782|0|0/19|
|V5 global 0.70|23/31 (74.19%)|0.5319|0|0/19|
|V5 category thresholds|26/31 (83.87%)|0.7104|0|0/19|

V4 performed better. Neither version qualifies. Zero observed false acceptances has a nominal two-sided exact 95% interval of 0–17.65%. It cannot establish a 5% ceiling. Development examples were inspected and may be correlated. No independent release test or approval exists.

|Label|Train|Calibration|Validation|V5 category F1|
|---|---:|---:|---:|---:|
|Pothole|6|1|1|1.000|
|Garbage|8|3|5|1.000|
|Broken streetlight|9|1|2|0|
|Water leak|4|1|1|1.000|
|Open manhole|3|1|1|1.000|
|Damaged infrastructure|8|1|2|0|
|Unknown|53|17|19|0.973|

Eight civic suggestions were correct, 18 backgrounds were recognized and five predictions abstained. Both streetlights (n34, v5-3), both infrastructure cases (n72, v5-45) and background x95 abstained. Single-example scores have little predictive value.

## Data and retraining

33 Openverse searches yielded 370 candidate photos. Publisher checks recorded creator, image identity and license evidence in fresh-rights.csv and target-rights.csv. CC BY or CC0 metadata requires final rights review and applicable attribution before redistribution. Keep photos local. Visual screening selected 75 provisional additions in table order (2, 3, 7, 1, 1, 8, 53). Hard negatives included covered drains, bins, working lamps, wet pavement and patched roads. Another 270 remain unresolved, 16 on rights hold and nine on duplicate review. See queue.csv and the new*.jpg contact sheets.

Decoded files were screened using SHA-256, perceptual dHash distance ≤5 and feature cosine similarity above 0.91. Creator grouping retained historical splits. These checks cannot guarantee separate real-world events. The 72 retained and 75 added photos total 147 of 800 development examples, leaving 653 missing. The split is 91/25/31. No photo is certified as independent release evidence. Prioritize independently annotated streetlight faults, structural damage, open manholes, active leaks and visually similar intact assets. Verify rights and group by event and source before locking a fresh unseen test. Require all gates and explicit release approval before any integration.

Reused the checksum-checked V4 MobileNetV3 Small backbone, 576 features and training-only augmentation. Refit the weighted logistic head with C values 3, 10 and 30. C=10 used a global threshold of 0.70. The alternative calibration rule retained 0.40 except for streetlights at 0.70535423, based on calibration background errors. Treat this refinement as exploratory. See prior.json, current.json and category-calibration.json for matrices and intervals.

The 3,735,587-byte FP32 mobile-experiment.onnx has SHA-256 eb4ba0ef7dc9d4af5fcb258bc9eb5eb86d2c9574284553abbc136b1ce017fe69. Export parity over 56 calibration and validation inputs gave maximum absolute difference 0.000001878 and zero global decision changes. CPU replay took 0.427 s cold and 14.39/18.65 ms warm median/p95 over 30 images, excluding HTTP. Missing weights and invalid bytes returned manual review. From classifier_v5 use the existing D-drive CUDA Python and classifier_v2/runtime plus classifier_v3/lib on PYTHONPATH to run calibrate.py, inference.py and errors.py in order with the retained local split and weights. Keep approved false.

## Local duplicate verification

Commit 15f244e changes only server/controllers/complaintController.js and server/services/duplicateDetectionService.js. The original first stage retains the hash, category, 100 m, seven-day, ten-candidate limits and strict score above 0.80. Stage two compares identical stored image data, matching nonempty normalized descriptions and valid positions within 15 m locally. The radius is a conservative engineering choice. Same-owner repeats return the existing ticket. Another citizen receives a separate linked record. Same-image checks and saves serialize within one Node process.

The 14 local rules passed, including Hindi, punctuation, negation and missing data. Isolated MongoDB API tests verified same-key replay, new-key repeat (200), differing descriptions (201), missing historical text, simultaneous submissions (201 and 200 with one ID), separate linked citizen records and persisted state after restart. These are controlled functional checks. Different photos, paraphrases, GPS drift, capped candidate lists and multiple server processes can miss repeats. Reused evidence can conflate incidents. No field accuracy or equivalence to the cloud implementation is established.

## Application regression

- Browser login reached citizen, operator, admin and state dashboards. Phone login and refresh succeeded, reused refresh and wrong MFA returned 401, unauthorized approval returned 403.
- Browser upload covered all six manual choices, background, dark, blurred and mixed inputs. The initial viewport hid the last option. A larger viewport and keyboard selection completed the retest. Small-screen usability remains unverified. An interrupted submission retried with the same key and created an open-manhole report. Existing HOG suggestions included false positives. Manual confirmation remains essential.
- Corrupt input returned 422. Five concurrent classification calls produced four responses with inference and one unavailable fallback. Ten warm HOG HTTP calls took 12–38 ms. Wrong-location resolution returned 422 and matching evidence returned 200. Test records retained low severity where expected.
- Vite production build, 22 V2 tests, V3 consistency checks, seven HOG adapter tests and V4 integrity checks passed. Local logs include rules, api, database, qa, upload, retest, build, v2, v3, adapter and integrity. The server package has no substantive default test suite. This run does not certify external identity providers, live emergency delivery, every device or production load.

## Operation and rollback

The original UI at http://localhost:5173 returned 200. The restarted backend at http://localhost:5000/health reported healthy and connected to MongoDB. Keep the existing local MongoDB, server environment, dependencies and model paths. With ports free, run these commands in separate PowerShell terminals from the repository root.

~~~powershell
node classifier_v4/offline.cjs
~~~

~~~powershell
npm --prefix client run dev
~~~

Keep duplicate detection enabled. Confirm health and run node classifier_v5/local-test.cjs. Never point the QA harness at the application database. No V5 model installation is authorized.

The original cloud implementation and pre-V5 app are preserved at checkpoint/pre-v5-913 (f4767825d7bf62d76816dcb8818462cbc8094c92). To roll back, first preserve any local edits, stop the application backend, run git revert 15f244e on a clean branch and restart with the offline launcher. This restores the earlier cloud dependency, which may leave verification unavailable offline. No database rollback is needed. Keep the original research files and V4 weights intact.

Removed 978 temporary cache files, redundant previews and a superseded training fragment totaling 6,386,516 bytes. D: retained 14.64 GB free against the 10 GB reserve. Photos, manifests, QA screenshots, logs and experimental weights remain local on D: outside Git.
