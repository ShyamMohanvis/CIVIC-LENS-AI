# Detector and hybrid trial

**Release held.** Run the existing isolated app at http://localhost:5174/register. Neither production nor that app has been switched to a detector. The experimental hybrid is executable locally in PowerShell from vision_trial with `./offline_photo.ps1 -Photo ./original.jpg`. It requires an existing D-drive photo and emits a manual-confirmation JSON record. Stop using the offline command to return to the unchanged app. Source checkpoint 7e832ed. No application records were reset. Live regression created two isolated correction tickets.

## Actual benchmark

Windows, RTX 3050 Laptop, 4096 MiB total. The same 98 images per run consist of the 80 prior diagnostics and 18 streetlight, access and structural controls. Two warmups, batch one, wall clock from decoded PIL image through postprocessing with CUDA synchronization. Memory is peak allocated PyTorch CUDA memory and maximum sampled process RSS, not total system use. Processes shared the machine with the existing app. Timings are local observations, not deployment budgets.

| Detector | Median / p95 ms | CUDA / RSS MiB | D40 TP / proposals | AP50 |
|---|---:|---:|---:|---:|
| Local YOLOv8n road | 18 / 144 | 67 / 1376 | 1 / 77 | .0050 |
| YOLO11n COCO | 39 / 150 | 70 / 1395 | unsupported | N/A |
| YOLOv8s COCO | 27 / 146 | 111 / 1468 | unsupported | N/A |
| YOLOv8s-World v2 | 28 / 144 | 126 / 2498 | 0 / 0 | .0000 |
| Pothole ONNX CPU | 62 / 98 | 0 / 806 | 2 / 539 | .0016 |
| Same, tiled | 189 / 267 | 0 / 807 | 4 / 1004 | .0037 |
| OWL-ViT B/32 | 89 / 235 | 1319 / 1400 | 2 / 199 | .0307 |
| Same, tiled | 266 / 524 | 1319 / 1429 | 5 / 311 | .0083 |

Detection evaluation used 50 separately sampled Czech RDD2022 frames, 25 with 37 publisher D40 boxes and 25 without D40 annotations. No D40 does not imply a safe road. Matched one-to-one at IoU 0.50. Proposals above or equal to 0.01 were retained for diagnosis only. AP uses 101-point interpolation on these retained detections. At 0.25, tiled OWL-ViT had zero true positives from one prediction, and single-pass ONNX had one from 52. See detector_results.json. ONNX used its only local hardware execution option, CPU, with the segmentation box head. No masks were scored. General COCO checkpoints provide comparison costs only. YOLO-World queries use the existing CLIP B/32 text checkpoint. There are no comparable independent boxes for all six civic categories.

## Pipeline and failures

Tiled OWL-ViT had the most development D40 localizations (2 of 11, versus 1 full-frame). It was selected only for offline investigation before scoring the 50 frames. Two overlapping lower tiles complement the full view. Frozen CLIP and MobileCLIP retain the original output, vetoes and quality fallback. Only unresolved photos can use extra evidence. The candidate crops require agreement on tight and wider regions and contextual separation from alternatives. Neither a lamp alone nor a closed lid, utility pole, sign or road crack proves a specific fault. Uncertain and conflicting cases remain manual. No CLIP prompts, global thresholds or production endpoints were changed.

The first hybrid treated an empty bin as waste. Requiring agreement on both views removed this regression. The 60 live checks passed on the unchanged app. The final offline candidate matched all 56 visual decisions, including the two archive controls. The four corrupted-file and outage checks were tested on the app. All 207 offline replays matched the previous worker. The hybrid verified regions on 54 archive inputs and changed zero decisions. No measured improvement was established.

All 50 fresh road frames went to manual selection. In a separate diagnostic using the publisher's exact boxes, the verifier confirmed only 1 of 37. This diagnostic is excluded from scoring. Better localization alone cannot qualify the current crop verifier.

The 80 development cases remained 40/80, macro F1 .451, minimum F1 0, background false acceptance 3/20. F1 in order of potholes, garbage, streetlights, water, manholes and infrastructure was 0, 1, .571, .706, .429, 0. RDD D40 denotes pothole presence. Other cracks are not equivalent to failed civic structures. The historical 80-case mappings remain fixed for comparability. Waterlogged roads test false leakage suggestions only. Generic damaged manhole labels do not establish an uncovered shaft.

Additional publisher checks from unused QR4Change and IRDID split rows gave 10/10 garbage, 8/10 potholes, 5/10 open manholes, and 1 leakage suggestion on 10 waterlogged roads. No model changes were made from these results. Selection excluded known development hashes and near matches and reserved pending17. The Czech selection also spaced sequence numbers. Prior research may have seen archive data, including training data of third-party checkpoints. File-level separation cannot establish distinct incidents. These are partial external-label diagnostics, not independently adjudicated release evidence. The 40 pending blind candidates are still unscored. Event verification, local use rights, two independent labels, and wider representative coverage of small defects, similar negatives and regional boxes remain needed.

## Sources and replay

[Ultralytics license](https://www.ultralytics.com/license) and local package metadata identify AGPL-3.0. No commercial license was purchased. [YOLO-World build](https://docs.ultralytics.com/models/yolo-world/) used the Ultralytics release. The [ONNX uploader](https://huggingface.co/subhodeepmoitra/pothole-detection-yolov8) declares MIT. That metadata does not settle upstream YOLO or data rights. [Google OWL-ViT](https://huggingface.co/google/owlvit-base-patch32) declares Apache-2.0. No detector is cleared here for external redistribution. Data sources include [RDD2022](https://crddc2022.sekilab.global/data/), [IRDID](https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset) and [QR4Change](https://doi.org/10.17632/zndzygc3p3.2). Archived image files and weights stay outside Git.

Use the D-drive Python environment from offline_photo.ps1. With vision_trial as the current directory, run verify_detectors.py for saved evidence, detector_bench.py road nano small world pothole owl for inference, tiled.py pothole owl for tiling, evaluate_detectors.py road nano small world pothole pothole_tile owl owl_tile for the sealed road manifest, and run_hybrid.py development screen archive road for the offline replay. publisher_check.py and oracle_diagnostic.py reproduce the supplemental diagnostics. Inference runs overwrite local measurement files, so retain the committed results. Do not regenerate the frozen manifests. acquire_det.py only restores missing pinned research weights. The existing application and browser suite use their original start.ps1 and final_suite.py commands.
