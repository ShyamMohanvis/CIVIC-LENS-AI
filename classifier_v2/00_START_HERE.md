# Civic Lens AI v2 — Full-first, balanced fallback
Upgrade only classification in the original repo. Preserve UI, login, MongoDB, dashboards, duplicate detection, severity and frozen IEEE artifacts. All assets/work/cache on D:. Do not clone another application.

## Physical contents and constraints
The previous ZIP is retained with actual pretrained MobileNetV3 and three research checkpoints, 8,912 historical candidate rows, two private diagnostic images, recovery/fetch tools, training/ONNX/inference code. NEW: 20-source acquisition register, COCO/classification-folder importer, manifest merger, conservative perceptual screening and mandatory full/balanced quota gate. **No full public datasets are bundled; no trained seven-output civic model is bundled.** The original image archives could not be retrieved in this environment. Counts in the source register are publisher-reported overall counts, not audited positive counts. Download only missing data, with original rights/provenance confirmed. Roboflow exports may require a free account and actual availability varies; do not buy anything or use APIs for inference.

## Target profiles
| Profile | Per label | Train | Validation | Test | Total seven labels |
|---|---:|---:|---:|---:|---:|
| full | 1500 | 1050 | 225 | 225 | 10500 |
| balanced | 750 | 525 | 113 | 112 | 5250 |
Both require 6 reportable categories and an internal unknown class. Auto tries full first then balanced, otherwise stops. One image per incident family per class per split. Split groups globally by incident/site/near-duplicate family; record actual groups before approval. Keep original test images out of training/calibration. Use independently collected street-level evaluation data; do not count augmented versions as originals. Real groups and rights must be human verified; code cannot prove them.

## 1. Recover local assets
In PowerShell, inside extracted kit, use existing compatible Python env and replace sample root with actual existing directory:
```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PIP_CACHE_DIR = "D:\Model\PipCache"
$env:TORCH_HOME = "D:\Model\PyTorch"
$env:HF_HOME = "D:\Model\HuggingFace"
$env:TEMP = "D:\Model\Temp"
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Force $env:TEMP | Out-Null
python -m unittest -v test_kit.py test_balance.py
python kit.py recover --roots "D:\civic lens ai" --output recovered.csv
```
Check D: free space before each acquisition and retain 10 GB reserve. No automatic whole-disk crawling or deletion. See `manifests/SOURCES.md` for archived source details and `manifests/expanded_sources.csv` for priority expansion. Recover source originals (not exported augmented counts) and only missing categories. The optional `fetch_documentary.py --help` supports bounded, hash-checked Wikimedia recovery; official bulk exports are manual because accounts/permissions/version/format vary.

## 2. Import new data without duplicating image files
Prefer original COCO detection/segmentation exports or classification folders. Import each original partition separately. The following example is for a local COCO export, using its real source root/annotation JSON. Adjust all placeholders, source/version and license after publisher review. Mapping keys must match exact original category names; example map only contains some known labels.
```powershell
python import_candidates.py --mode coco --root "D:\civic lens ai\data_cache\Sais\train" --annotations "D:\civic lens ai\data_cache\Sais\train\_annotations.coco.json" --map manifests\example_label_map.json --source "Sais-v1" --license "CC BY 4.0 (verify upstream rights)" --url "https://universe.roboflow.com/sais-workspace-yugnb/civic-issues-ldcmn" --split train --output sais_train.csv
```
For folder exports use `--mode folder` and root containing label subfolders. Do not use a train root that includes val/test. Importer does not automatically approve anything, creates blank group fields, leaves multi-target images unresolved, and omits unmapped labels. Annotate actual primary category, group (stable cross-source incident/site identifier), rights, split and approval. Historical group values may be country- or dataset-level placeholders; refine them only with verified incident/site provenance, never invent groups to pass quotas. Keep original publisher test split as test, or reserve as external diagnostic; do not alter it to fill training quotas. For sources with no official split, assign whole incident/site groups to train/val/test before approval, with external sites in test. Explicitly verify non-issue/unknown photos; no blanket mapping of missing annotations to background. Merge CSVs (add further inputs as needed):
```powershell
python merge_review.py --inputs recovered.csv sais_train.csv --output reviewed.csv
```
Inspect actual pixels, rights, labels, hashes, source diversity and incident groups. Leave `approved=no` for ambiguity, duplicates, augmentation, paper field photos and license uncertainty. Exact duplicate rows must be resolved before gate; the dHash screen then quarantines similar/conflicting rows and rejects repeated incident families. Record any false-positive screening exclusions; do not just lower threshold to fill counts. Never automatically relabel open drains, wet roads, switched-off lamps or ordinary bins as positive civic classes.

## 3. Run full-first balancing
```powershell
python balance.py --manifest reviewed.csv --out runs\dataset_v2 --profile auto
```
Inspect `balance_receipt.json`: per-class/split actual counts, shortages at BOTH target profiles, perceptual conflicts and selected sources. If exit code 2, **do not train**; acquire missing genuine originals, verify, and rerun into a new directory. If approved input is empty or invalid, correct review manifest first. On success `balanced_manifest.csv` is exact quota, hash-bound to receipt. Manual review of image families/source holdout remains required; approximate hashes cannot detect all near duplicates. No output image copies.

## 4. Train supported MobileNet model
```powershell
python train.py --manifest runs\dataset_v2\balanced_manifest.csv --dataset-receipt runs\dataset_v2\balance_receipt.json --out runs\mobile_dev --dev-only --epochs 20 --batch 8 --threads 4 --device cpu
```
Optional YOLO validation benchmark requires the same dataset receipt and compatible licensed local checkpoint; see `benchmark_yolo.py --help`. Only MobileNet has full supported export pipeline. After validation-only model selection, freeze configuration and run final training/export once:
```powershell
python train.py --manifest runs\dataset_v2\balanced_manifest.csv --dataset-receipt runs\dataset_v2\balance_receipt.json --out runs\mobile_final --epochs 20 --batch 8 --threads 4 --device cpu
```
Do not tune using final test metrics. If test gates fail, reserve a new independent test cohort for next release. See INTEGRATION.md; approval must be human-authorized after independent field tests and end-to-end local measurements. Never overwrite IEEE evidence or ship an untrained model.
