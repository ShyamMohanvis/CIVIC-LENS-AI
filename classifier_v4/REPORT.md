# Civic Lens AI V4 execution record

## Decision

Retain manual category selection and the experimental binary HOG advisory. The supervised model is an offline experiment. No human deployment approval or independently adjudicated release test exists. The required release test is 100 distinct incidents per civic class plus 200 background examples. Current verified release count is zero. Do not infer performance on the submitted IEEE test sets from these numbers.

## Supervised comparison

The second development run used 72 visually screened photographs. The frozen encoders generated separate features for originals and one training-only view with color jitter and horizontal flipping. Neither model predictions nor augmentations supplied labels. Only training rows contributed augmented features to fitting. Each model was loaded separately. CUDA 12.6 with PyTorch 2.7.1 recognized the RTX 3050 Laptop GPU. Mixed precision with a finite-output check was used for feature extraction. CPU fitting on cached vectors used balanced weights. MobileNet consumed 16.68 MB peak allocated GPU tensors and took 4.01 s for 85 original and 85 augmented embeddings. CLIP used 560.72 MB and 7.33 s. These figures exclude model initialization and CUDA driver allocations. The feature files include the 13 quarantined rows for reproducibility. split.csv controls eligibility.

The bounded grid compared regularized multinomial logistic regression at C=1 and 10, a 32-unit dropout MLP, and a binary background gate with a six-way classifier at both regularization settings. Training used 38 originals, threshold selection used 17, and model comparison used 17. Thresholds were selected for low calibration false acceptance then macro F1 and accuracy. These scores are not calibrated probabilities. There was no infrastructure calibration example. The per-category rejection experiment used background score maxima and produced no validation improvement. Neither fine tuning nor distillation had adequate supporting evidence. No further tuning was performed. Apple MobileCLIP and CLIP INT8 were excluded. No foundation model was downloaded.

| Validation measure | MobileNet logistic C=10 | CLIP hierarchical C=10 |
|---|---:|---:|
| Accuracy including abstentions as errors | 14/17 | 14/17 |
| Seven-class macro F1 | .6964 | .6762 |
| Lowest civic F1 | 0 | 0 |
| Garbage recall | 4/4 | 4/4 |
| Background incorrectly routed | 0/8 | 1/8 |
| Civic predictions | 7/17 | 10/17 |
| Abstentions | 2/17 | 0/17 |
| Accuracy among civic predictions | 7/7 | 7/10 |

The selected MobileNet model missed the fallen streetlight and collapsed wall. It abstained on one background. An explicit background decision counts as correct only for a true background. The adapter routes both unknown and abstention to manual review. Exact nominal 95% binomial intervals are 56.6–96.2% for accuracy and 0–36.9% for background false acceptance. These intervals do not correct for model selection, label uncertainty or residual scene correlation. The accuracy, macro F1 and minimum per-category F1 requirements fail. Four positive garbage examples and eight backgrounds cannot certify recall or false acceptance. See comparison.csv, metrics.json, errors.csv and both matrix CSVs. Each per_class array stores support, precision, recall and F1 in that order.

The earlier run in initial/ used 84 photos and scored 17/21 with 2/11 background false accepts. Inspection identified a drum labelled as an illegal dumping incident, not a clean bin. Twelve further rows beyond the original embedding exclusion were quarantined, including uncertain scenes and repeated-event risks. This changed the split, so the runs are not directly comparable. The covered lid n53 remained in validation. No independent test was consumed.

## Runtime

mobile-experiment.onnx is FP32, 3,735,587 bytes. The 34 calibration and validation inputs showed a maximum absolute score difference of 7.75e-7 and zero decision changes against the CPU PyTorch model. The 0.40 rejection threshold is experimental. See onnx.json for the hash and settings. The CPU-only process on the i5-12450H took 0.410 s from the timing marker to first result and 11.56/14.16 ms warm p50/p95 on 16 other inputs. Process peak was 90.94 MB and ending RSS was 77.63 MB, 59.60 MB above baseline. The timer excludes interpreter launch, psutil import and HTTP. Disk reads are excluded from warm measurements. Low runtime cost and parity did not compensate for model errors. No INT8 candidate was promoted or needed.

## Provenance, review and limitations

The 212 existing Openverse photos and 215 additional downloads total 427. The new images occupied 56,181,549 bytes. Photo landing pages were checked for reported license URL, creator and photo ID, with receipts in rights.csv and fresh-rights.csv. The first acquisition monitor exited after writing all 215 receipts due to a missing import. The source was corrected and integrity.py verified the complete ID set. These checks corroborate attribution metadata, not ownership or release permission. Of the original 427, 17 failed the credit/rights screen and two selected candidates failed hash screening. Remaining unselected images are pending. Review each original before granting rights clearance. The local development annotations are visual engineering judgments, not independent human certification.

The authoritative manifest is approval.csv. Image credits and source URLs are included. n identifiers refer to V3 data and x identifiers to new originals. split.csv includes excluded rows explicitly. No image from an IEEE holdout was selected. Prior V3 examples are for development only. Historical hash filtering checked SHA-256 and 64-bit dHash radius five. Cross-split checking used normalized CLIP and MobileNet cosine above .91, with one manhole image excluded. Grouping conservatively uses the source account with visual screening for repeated incidents. This separates credited accounts, not entire hosting platforms. Incident and site independence across accounts remains unverified. The existing 176 sheets were all indexed and checked for readable files, not manually adjudicated in full. review.html combines them with the 427 new and existing candidates. It records local edits and exports JSON. Export does not authorize release. Verify location, date, incident, creator rights and original image before approval. Near matches and historical splits remain locked pending review.

See counts.csv and hard-negatives.csv. The 800-photo development target is short by 728. Prioritize fallen and physically broken lamps, active municipal leaks, open manholes, damaged structures and hard negatives including shadows, patches, ordinary cracks, clean bins and intact unlit lamps. Standing water is not sufficient evidence of a leak. A lamp being off is not sufficient evidence of damage. Obtain an independent release cohort outside this queue. Collect and verify missing development coverage before further fitting.

## Reproduction and rollback

Use the existing .venv-cuda Python under CivicLensAI_913_ULTIMATE_FINAL. From classifier_v4, include ../classifier_v2/runtime and ../classifier_v3/lib on PYTHONPATH. Direct temporary and cache variables to D: and disable bytecode writes. Reuse the existing data. integrity.py verifies source IDs and hashes. Run features.py mobile and features.py clip separately if cached NPZ files are missing. train_heads.py fits the grid. export_dev.py accepts only the recorded MobileNet winner. inference.py runs the experimental CPU benchmark. Do not load untrusted joblib files. No production deployment is authorized.

The checkpoint branch is checkpoint/pre-v4-913 at c3a1f4189235996eb4447ef7dfce87461b843d9f. Commit 1da610c only adds optional description storage. Commit d523f59 changes only the HOG worker adapter and original complaint page. The application has no dependency on the experimental ONNX model. From the repository root use node classifier_v4/offline.cjs to run the original backend without Gemini or Groq credentials in that process. Use npm run dev -- --strictPort in client. Standard server startup may read configured cloud keys. The offline launcher does not edit the environment file. To roll back the advisory changes after checking the tree, revert d523f59 and restart the backend and frontend. Keep the persistence commit unless specifically rolling back that repair. Do not reset the database or restore the whole tree.
