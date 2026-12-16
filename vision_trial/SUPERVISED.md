# Supervised trial checkpoint

The isolated app at http://localhost:5174/register still uses the existing, confirmation-required trial suggestions. The API at http://127.0.0.1:5074/api/complaints/classify also returns a separate shadow diagnostic. It cannot set the form or the saved category. The ordinary app at http://localhost:5173/register retains manual classification. No release approval or production promotion occurred.

## Evidence from development

All eight runs used the same 10 early-stopping, 12 calibration and 24 model-selection photos. The selection set has two examples of each issue and 12 backgrounds. Results count an abstention on an issue as a miss. Accuracy includes background. Macro F1 averages the six civic categories. The JSON also has seven-class macro F1, raw predictions, post-rejection scores, confusion matrices and all epoch losses.

| Round and model | Raw accuracy | After rejection | Civic macro F1 | Background false accepts | Warm inference p50 / p95 ms |
|---|---:|---:|---:|---:|---:|
| Initial MobileNetV3 Small | 70.8% | 62.5% | .378 | 2/12 | 8.4 / 13.8 |
| Initial EfficientNet-B0 | 75.0% | 75.0% | .500 | 0/12 | 10.5 / 14.8 |
| Initial supervised CLIP full image | 70.8% | 79.2% | .711 | 2/12 | 10.3 / 11.9 |
| Initial supervised CLIP with tiles | 79.2% | 79.2% | .711 | 2/12 | 29.7 / 33.8 |
| Expanded MobileNetV3 Small | 70.8% | 62.5% | .461 | 3/12 | 9.8 / 12.2 |
| Expanded EfficientNet-B0 | 75.0% | 66.7% | .389 | 0/12 | 9.9 / 13.3 |
| Expanded supervised CLIP full image | 66.7% | 75.0% | .600 | 2/12 | 9.7 / 11.3 |
| Expanded supervised CLIP with tiles | 75.0% | 75.0% | .678 | 3/12 | 30.4 / 32.9 |

The development rule ranks candidates meeting the background target first, then by civic macro F1, raw civic F1 and latency. The initial EfficientNet checkpoint won under this rule. Both initial CLIP variants scored higher overall but failed the background limit. Extra road and bin controls did not produce a stronger candidate. Stop tuning here. These scores came from reused development selection cases, with no independent acceptance claims.

The RTX 3050 ran CUDA FP16 autocast and gradient scaling. Both CNNs used measured batch 32 after testing 8, 16 and 32. The last two feature stages and classifier trained with separate learning rates, frozen batch statistics, modest affine and lighting variations, and early stopping with five epochs of patience. CLIP used frozen image embeddings and supervised linear heads with batches of 42. The tiled version combined the full frame and four overlapping regions. One verified D40 annotation supplied zoom crops during training only. This is insufficient to establish small-object performance. Peak allocated CUDA memory was 85 MiB for MobileNet, 237 MiB for EfficientNet and up to 577 MiB during CLIP embedding extraction. These are PyTorch process measurements. Warm latency covers preprocessing a decoded, bounded photo plus inference, with GPU synchronization. The selected model used temperature 1.084 and a .65 probability floor. Calibration loss moved from 1.118 to 1.115 on only 12 photos. Confidence is provisional.

## Data limitations

I screened 533 candidates plus 72 additional controls from existing local sources. The files supervised_data.json and supervised_expanded.json preserve the provisional visual decisions, provenance, group keys, SHA-256 and split. All labels still require independent human confirmation. Source rights must be checked before release, particularly the images in IRDID with repository-only license metadata. No image files are in the change set.

| Category | Initial train | Expanded train | Initial EfficientNet selection F1 | Shadow replay correct | Shadow replay F1 |
|---|---:|---:|---:|---:|---:|
| Pothole | 12 | 12 | 1.00 | 3/8 | .545 |
| Garbage | 19 | 19 | 1.00 | 10/16 | .741 |
| Streetlight issue | 6 | 6 | 0 | 0/15 | 0 |
| Active water leakage | 4 | 4 | 0 | 0/8 | 0 |
| Open manhole | 4 | 5 | 0 | 1/5 | .333 |
| Damaged infrastructure | 13 | 13 | 1.00 | 2/12 | .267 |
| Background | 24 | 40 | .800 | 102/105 | .800 |

The initial dataset has 128 photos. The expanded dataset has 145. Class exposure was balanced at 24 draws per class per epoch, including resampling. Original expanded run metadata mistakenly reported the largest class count of 40 as the exposure count. The sampler and its tests confirm 24, corrected in supervised_results.json. The original raw log remains intact. Unique events are still scarce. No duplication was used to inflate evidence counts.

Exclusions cover previous evaluation assets, test partitions, exact hashes, near duplicates and high visual similarity to historical images. The minimum measured dHash distance in the development audit was 12. Known documentary incidents, creator groups for Flickr, approximate road sequences and image stems were kept separate across partitions. Shared photographers, adjacent views and gaps in publisher incident IDs can still confound performance. Nine of ten streetlight photos were from one Wikimedia photographer. Prioritize new, independently documented hanging and detached fixtures, burst pipes, uncovered chambers, collapsed walls and steps, small wet and dry road cavities, repaired roads, signs, intact lamps, sealed lids and puddles. Obtain rights and event IDs before splitting. Keep every view of one event in one partition.

## Regression and operation

The existing suite passed all 60 API and 60 browser checks across the 24 scenario types plus historical cases. The shadow ran on 54 API photos. Two corrupt uploads, two severely blurred photos and two manual-fallback controls did not reach it. Both manual correction submissions returned 201 in the isolated test database. Trial API p50 / p95 was 268 / 657 ms across those 54 calls, including app validation, existing classification and possible caching. This is not a production load test.

All 207 replay entries, representing 204 unique file hashes, retained the prior visible category and reason. On the 169 historical labelled entries, the shadow scored 118/169, civic macro F1 .314 and 3/105 background false accepts. The existing visible trial scored 153/169, .849 and 0/105. The other 38 replay entries lacked independent category truth and did not contribute to those scores. Neither set is a fresh test. The 80-image earlier screen was reserved for development only.

Use PowerShell from this directory. Run .\start.ps1 to start the trial with the local MongoDB service running. Run .\supervised.ps1 test to verify weights, split integrity, class sampling, selection parity, review checks and regression evidence. Run .\supervised.ps1 replay for the 207-row replay. The suite action requires both local apps and writes two isolated test complaints. Training actions baseline and expanded refuse to overwrite the existing run directories. Original weights, all eight fitted checkpoints and raw logs remain in the local supervised folder or their original D drive caches. The winning file is supervised/initial/efficient.pt. The lock verifies its checksum and limits execution to diagnostics.

For rollback, rename supervised_lock.json to supervised_lock.disabled and run .\reload24.ps1 with no in-flight trial requests. Restore that filename and reload to re-enable diagnostics. The prior Git checkpoint is c97eb7a. No account, production database or original classification settings need to change.

## Independent acceptance procedure

1. Give two independent reviewers only blind-review17.html, opened locally from D drive. They must work separately without viewing pending17.json, the coordinator sheet, model outputs or each other's answers. Use distinct reviewer codes. Export the complete reviews to supervised/review/A.json and supervised/review/B.json using Save As on D drive.
2. Classify only a visible primary issue. Require a road cavity for pothole, substantial waste or overflow for garbage, visible fixture or lighting pole damage for electricity, active escape of water for leakage, a visibly uncovered access opening for open manhole and clear damage to a public structure for infrastructure. Choose background for intact or unrelated scenes. Use uncertain for ties, ambiguous objects or invisible faults.
3. A third coordinator fills supervised/review/coordinator.csv. Keep codes intact. Assign a canonical event_id using provenance, date, location and incident records. Supply event_evidence, rights_evidence and disjoint_evidence linking checks against the development, archive and historical pools. Enter coordinator and disposition as include or exclude. Exclude unclear rights, duplicate incidents, unresolved facts and unsuitable images with a reason. Resolve disagreements or uncertainty with an adjudication in the review vocabulary and a reason, or exclude. A file hash cannot establish an event. Verify reviewer independence outside the tool.
4. Run .\supervised.ps1 freeze. The guard rejects missing exports, missing coverage, matching reviewer identities, duplicate events, hash overlaps and unresolved disputes. The frozen file binds labels, evidence inputs and candidate lock. The 40 unscored candidates have only two publisher-proposed open manholes and ten proposed backgrounds. Obtain additional independent events if coverage or precision is inadequate. This is a pilot pool.
5. Run .\supervised.ps1 score only after the independent review is complete and the cohort is accepted. It writes a single acceptance.json with predictions and gate results. The targets are at least 90% accuracy, .85 civic macro F1, .80 F1 for every civic category and at most 5% background false acceptance. No command promotes a model. A failed scored pool must stay out of subsequent acceptance. Independent evidence and explicit release approval are outstanding.
