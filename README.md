# Civic Lens AI

Report a civic problem, confirm its category and location, then track the repair. The Windows application uses a local MongoDB database. Emergency dispatch is simulated.

## Start locally

Install [Git](https://git-scm.com/downloads/win), [Node.js 22.12+](https://nodejs.org/en/download) with npm and [MongoDB Community](https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-windows/) as a running Windows service. Use PowerShell on D: with 19 GB free for initial AI setup or 11 GB for manual mode. Install Python 3.12 and the Windows Python launcher for automatic suggestions. No API keys or .env file are needed for local use.

~~~powershell
Set-Location D:\
git clone --depth 1 https://github.com/ShyamMohanvis/CIVIC-LENS-AI.git
Set-Location CIVIC-LENS-AI
.\civic.ps1 run
~~~

Open [Civic Lens](http://localhost:5174/register), upload a photo and confirm or change the suggested category. Allow GPS, check the location and submit. Startup uses the existing local database without inserting sample records. The API runs at http://127.0.0.1:5074/health. Sessions expire on server restart.

Running `.\civic.ps1` or `.\civic.ps1 run` starts local AI by default. The first run downloads OpenAI CLIP ViT-B/32 and installs the inference dependencies. The advisor combines scene and crop comparisons with the bundled MobileNetV3 checkpoint and CLIP reference features. It uses six complaint categories. Uncertain inputs require manual selection. Setup failures show a warning and start in manual mode. Check `visionMode` and `visionTrial` at the health URL to confirm `run` and `ready`.

For staff accounts run the following in a private terminal, keeping the password and authenticator key private. Other roles include MUNICIPAL_ADMIN and STATE_ADMIN.

~~~powershell
node vision_trial/hackEnroll.cjs MUNICIPAL_OPERATOR
~~~

## AI and training

Install [64-bit Python 3.12 with the Windows launcher](https://www.python.org/downloads/release/python-31210/) and a current [NVIDIA driver](https://www.nvidia.com/en-us/drivers/) for CUDA 12.6. Allow at least 19 GB free before a fresh installation. Large downloads resume on rerun and are checked against pinned SHA-256 digests. The first invocation creates a local Python environment and fetches the required resources. To reuse a compatible environment set CIVIC_PYTHON to its absolute python.exe path.

| Command | Result |
| --- | --- |
| `.\civic.ps1 run` | Default local suggestions with confirmation, correction and fallback. |
| `.\civic.ps1 manual` | No AI installation or model required. |
| `.\civic.ps1 research` | Optional research comparison with both encoders. Downloads verified CLIP and MobileCLIP resources. |
| `.\civic.ps1 train` | Downloads and verifies the [training archive](datasets/README.md) and both backbones. Trains MobileNetV3 and EfficientNet-B0 heads on CUDA. No app or database required. |

Choose research mode instead of run at startup only for permitted noncommercial scientific research under the [Apple terms](classifier_v3/Apple.license). Product development is excluded. See also the [OpenAI license](classifier_v3/OpenAI.license). Run `.\civic.ps1 stop` before switching modes. This stops the two servers launched by this checkout and leaves MongoDB running. If PowerShell script execution is restricted, use a process-scoped invocation such as `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\civic.ps1 run` for the locally cloned script.

Training writes checkpoints, split assignments and benchmark.json to a new timestamped folder under .local/runs. It leaves the bundled advisor untouched. The five supervised labels are pothole, garbage, open manhole, infrastructure damage and background. Streetlight damage and water leaks use provisional references. The development split is image-based and does not establish independent accuracy. Always check the suggestion.

## Verify a local checkout

After starting a mode, run the matching browser test from the repository root. These checks use installed Google Chrome and a simulated mobile viewport with simulated GPS. The browser uploads the bundled regression images to the real local API, checks rejection of a corrupted upload and exercises manual correction. No report is submitted to the local database.

~~~powershell
npm.cmd --prefix tests ci --no-audit --no-fund --cache .local/npm
node tests/smoke.cjs run
node tests/local-ui.cjs
.\civic.ps1 stop
.\civic.ps1 manual
node tests/smoke.cjs manual
.\civic.ps1 stop
.\civic.ps1 run
~~~

Run `node tests/workflow.cjs` after installing the server dependencies to check citizen authentication, complaint submission and retries, tracking, duplicate hints, staff MFA and assignment races. It starts a separate loopback API on 5097 using a randomly named test database, then drops only that database. Keep this port free. These checks exercise known examples.

If a download is interrupted, run the same launcher command again. Keep .local on D: and out of Git. The first setup requires network access. If a checksum fails, move the mismatched file aside before retrying.

## Dashboard and emergency tests

Run `npm.cmd --prefix tests run dashboards` after installing the test dependencies above. Keep ports 5097 and 5189 free. The test builds a separate local UI, signs into four Chrome sessions and uses a disposable MongoDB database. The workflow uses simulated GPS, sample photos, temporary MFA accounts and a local SOS receipt. No emergency call or external dispatch is made.

In the operator dashboard, claim a report and submit a new on-site repair photo. Municipal and state administrators can refresh their dashboards to compare the original and repair images, return the job or approve it. Approval records a human decision. The automated test only exercises that decision path. The location screen works without map tiles. Set VITE_MAPTILER_KEY before building only if you want the external map provider to receive coordinates.

In the citizen SOS panel keep the receipt open. In the admin emergency dashboard, Start Action issues a temporary code to the reporter. Acknowledge can issue a replacement. The operator enters the code to close the report. Real telephone links on the SOS page are separate from the simulation.

## Repository guide

- [client](client) contains the React UI and [server](server) contains the API, authentication and complaint workflows.
- [vision_trial](vision_trial) contains the local demo launcher, inference code, example images and training entry point.
- [resources.py](resources.py) pins upstream resources and checks SHA-256 before use.
- [Original hackathon snapshot](https://github.com/ShyamMohanvis/CIVIC-LENS-AI/tree/hackathon-mvp-2436) preserves the older experiments, QA scripts and historical results.
## Real-photo classification check

Use default mode and the Chrome setup above. The screen is separate from the six demo examples and from the training script. It sends identically named uploads through the browser, checks that the displayed text agrees with the actual API response, and writes per-photo results to `.local/unseen/observed.json`. A wrong suggestion or a missed positive makes the command exit nonzero.

~~~powershell
.\.local\venv\Scripts\python.exe tests\fetch_screen.py
node tests/photo-screen.cjs
.\.local\venv\Scripts\python.exe tests\fetch_screen.py --fresh
node tests/photo-screen.cjs --fresh
~~~

[Photo manifest](tests/photo-screen.json) lists author credits, source pages, license terms and exact hashes. The downloader uses Pillow 11.3.0 to normalize orientation, fit within 960 pixels and re-encode JPEGs at quality 92. Source hosts may change files or throttle requests. The images stay local. Preserve attribution, indicate modifications and follow each source license, including share-alike terms where applicable.

The labels reflect visual review and publisher descriptions. They concern visible conditions only. For example, an open shaft at a construction site does not establish a reportable incident. A manual response counts as a miss for a positive and a correct rejection for a negative. The distance field is the minimum 64-bit difference-hash Hamming distance against the local comparison pool and preceding samples. The pool included the training exports, demo images and historical regression inputs. This check cannot prove that events are distinct or that pretrained encoders never saw a photo.

The original research evaluation used 20 development cases. The separate 17-photo screen was scored after freezing them. It is a small, internally labelled holdout, now a regression set. It should not be reused to certify future models. In the first run development improved from 15/20 to 17/20 and the holdout stayed at 13/17. Three holdout complaints received no suggestion and one hanging waste bin was mistaken for a damaged streetlight. Keep citizen confirmation enabled.

### Historical default-mode evaluation at c0d8475

The [35-photo screen](tests/fresh-screen.json) was selected from new Wikimedia Commons downloads before inference. Labels are based on visual review and source captions. Photos were filtered against local source lists and difference hashes. The set includes small defects, distant objects and ambiguous views. For example, the leaking hydrant caption identifies the cause, while the road surface is the main visible clue. Event independence and external annotation are unverified.

| Expected class | Correct in run mode | Correct in research mode |
| --- | ---: | ---: |
| Pothole | 2/5 | 3/5 |
| Garbage | 4/4 | 3/4 |
| Streetlight issue | 0/3 | 1/3 |
| Water leakage | 2/3 | 1/3 |
| Open manhole | 5/5 | 5/5 |
| Damaged infrastructure | 2/4 | 2/4 |
| Background | 10/11 | 10/11 |
| Total | 25/35 | 25/35 |

[Per-photo results](tests/fresh-results.csv) show nine abstentions on complaint photos and one false suggestion per mode. Default mode missed all three damaged streetlights. A bin was misclassified as an open manhole. Both modes fell below the 90% accuracy goal. Use these examples as regression data going forward. The `--fresh` option identifies this fixed set and writes `.local/unseen/fresh-results.json`. It does not fetch a different sample each run.


### Local classifier at cfdb589

The default upload path checks the full image and overlapping regions. A five-class logistic regression on frozen CLIP features supplies a background check for ambiguous manholes and potholes. The streetlight and infrastructure decisions use regional evidence. Users must confirm or correct every suggestion. Uncertain results require manual selection.

The bundled scene weights are checked on load. After preparing the local training data, run `.local/venv/Scripts/python.exe vision_trial/train_scene.py` to train a separate candidate at `.local/scene-head.npz`. Training uses 1,825 examples from the fixed training split. The command leaves the active model unchanged.

With the default server running, use these commands to replay the [50-photo screen](tests/screen4.json).

~~~powershell
.local/venv/Scripts/python.exe tests/fetch_screen.py --screen4
node tests/photo-screen.cjs --screen4
~~~

The script checks the API response and displayed suggestion. It exits nonzero on classification misses. See [per-photo comparisons](tests/screen4-results.csv). Labels were assigned from source captions and visual inspection before inference. Two near-duplicates were excluded by difference hash. Independent annotation and event separation are unverified. This set is now regression data.

| Screen | c0d8475 | Updated |
| --- | ---: | ---: |
| New 50 photos | 40/50 | 41/50 |
| Previous 35 photos used for development | 25/35 | 31/35 |
| Earlier 37 regression photos | 33/37 | 33/37 |
| Historical replay with labels | 152/169 | 152/169 |

All 207 historical predictions were unchanged, including 38 with no ground truth. On the 50 new photos, accuracy was 82% and macro F1 was 0.703 across six categories plus background. Six complaints received no suggestion and two received an incorrect category. One of 18 backgrounds was falsely accepted. The classifier missed the accuracy target and still needs broader testing, particularly for damaged streetlights, water leaks and damaged infrastructure.


### Damage verification update

Local mode now uses an additional class-balanced logistic regression on frozen CLIP image features. It checks whether the scene and local regions support the same issue. The four outputs cover damaged lighting, water leaks, damaged structures and a negative class. Its scores are relative evidence. The six-category suggestion still requires confirmation, and an uncertain image still goes to manual selection.

The [review manifest](tests/screen5.json) includes public source links, attribution, license details, checksums and split assignments. I reviewed images against source captions. The 37 training photos include six damaged lights, four leaks, ten damaged structures and seventeen negatives. Mirrored and padded views are augmentations of those same photos. Some leak labels depend on the photographer's description of the water source. No independent annotator confirmed these labels.

The 38 test images were held out during training and tuning. Difference-hash screening excluded two near matches. Event independence cannot be guaranteed. On this small screen, accuracy rose from 31/38 to 32/38 (84.2%) and seven-class macro F1 from 0.703 to 0.720. The gain came from one damaged structure. Two leaks, two manholes and one streetlight received no suggestion. Another damaged light was classified as infrastructure. All eleven backgrounds were rejected. The 90% goal remains unmet.

From the repository root with local mode running, reproduce the [photo comparisons](tests/screen5-results.csv) using the following commands. The downloader checks hashes of normalized JPEGs. Follow the original license for each photo if reusing it. Source files can become unavailable or change.

~~~powershell
.local/venv/Scripts/python.exe tests/fetch_screen.py --screen5
.local/venv/Scripts/python.exe tests/test_damage.py
node tests/photo-screen.cjs --screen5
~~~

The browser command uploads only the test split and exits nonzero on a miss. To retrain a candidate, run `.local/venv/Scripts/python.exe vision_trial/train_damage.py`. It reads only training photos and writes `.local/damage.npz` separately from the checksum-pinned model. Use a new independently reviewed set for future accuracy claims.


### Checking uncertain reports

When local mode would otherwise abstain, it now checks a second supervised classifier against region and scene evidence for a broken light, water leak or uncovered shaft. It cannot replace an existing suggestion. The score is not a calibrated probability. Citizens still confirm or change the result.

The [additional photo manifest](tests/screen6.json) lists 30 new training photos and 40 held-out evaluation photos, with source attribution and checksums. The new training rows include six lighting faults, six leaks, three exposed manholes and fifteen negatives. The verification model also uses 27 relevant training photos from the previous review and 49 open manholes from the original training split. No evaluation rows are used for fitting.

Photo review used visual inspection and external captions. Several leak reports show surface water with the cause identified by the photographer. An independent reviewer has not confirmed the labels or event separation. Treat these results as an internal comparison. Do not tune on these photos and then claim they remain unseen.

After starting local mode, run the following from the repository root.

~~~powershell
.local/venv/Scripts/python.exe tests/fetch_screen.py --screen6
.local/venv/Scripts/python.exe tests/test_damage.py
.local/venv/Scripts/python.exe tests/review_training.py
node tests/photo-screen.cjs --screen6
~~~

For independent review, open `.local/unseen/review.html` locally. A second reviewer should inspect all 30 training photos without reading the manifest or predictions. Select uncertain for unclear cases. Export the CSV and match rows by SHA-256. Keep discrepancies out of future training until resolved. Exporting a review does not modify the classifier.

To reproduce the candidate, also run the following with the training assets present. The output is written separately to `.local/incident.npz`. The application only uses checksum-checked weights in `vision_trial/mvp5`.

~~~powershell
.local/venv/Scripts/python.exe resources.py train
.local/venv/Scripts/python.exe tests/fetch_screen.py --screen5
.local/venv/Scripts/python.exe vision_trial/train_incident.py
~~~


The [per-photo results](tests/screen6-results.csv) compare the classifier at 548170b with the update. The new screen improved from 25/40 to 26/40 (65%), with seven-class macro F1 rising from 0.578 to 0.619. A water leak was the only changed decision. Streetlights scored 0/3, water leaks 2/4, and open manholes 3/3. One of eight backgrounds received a false suggestion. These results fall short of the 90% target. No production promotion is justified.

The older 38-photo set used for development improved from 32 to 35 correct. The 207-image replay improved from 152 to 153 correct on 169 labelled photos. The remaining 38 have no reference label.


### Street scene classifier

The 40-photo screen exposed three recurring problems. Distant potholes received high background scores, flooded roads resembled both leaks and standing water, and a roadside rubbish pile resembled a fallen fixture. Local mode now uses a class-balanced logistic regression on the existing CLIP features of the scene and overlapping crops. It checks uncertain road, lighting and water cases. For a lighting suggestion with conflicting evidence, a switch to garbage requires both strong MobileNet waste evidence and litter context.

The [review manifest](tests/screen7.json) lists 54 additional training photos and a separate 45-photo test. Training added 17 potholes, 10 lighting faults, six leaks and 21 negatives. Including the two preceding manifests, the new model uses 108 training photos and their augmented views. A source caption and visual inspection informed each label. In some scenes the source, rather than the visible water alone, identifies the cause. These labels and event independence have not been independently verified.

After local setup, use the following commands to reproduce the checks. The fetcher verifies normalized image hashes. The browser test uses only test rows and returns a failure status for any incorrect predictions.

~~~powershell
.local/venv/Scripts/python.exe tests/fetch_screen.py --screen7
.local/venv/Scripts/python.exe tests/test_damage.py
node tests/photo-screen.cjs --screen7
~~~

For an independent review of the new training split, run `.local/venv/Scripts/python.exe tests/review_training.py --screen7` and open `.local/unseen/review7.html`. Reviewers should mark ambiguous images uncertain and reconcile disagreements before retraining. No external review is included in the current results.

To rebuild the model, fetch the screen5 and screen6 manifests as well, then run `.local/venv/Scripts/python.exe vision_trial/train_street.py --legacy`. This writes a candidate to `.local/street.npz` without overwriting the bundled weights. The classifier continues to require user confirmation.


On the [45 held-out images](tests/screen7-results.csv), the previous commit scored 31/45 and the updated classifier scored 32/45 (71.1%, seven-class macro F1 0.702). The only improvement was one pothole. Potholes scored 7/10, streetlights 1/5, water leaks 1/3, garbage 5/7, infrastructure 6/8 and open manholes 2/2. All ten backgrounds were rejected. Twelve complaints received no suggestion and one received a wrong suggestion. Manual review counts as a miss on a complaint. Neither the small sample nor the results justify a 90% claim.

The previous 40-photo development screen improved from 26/40 to 31/40. The 207-entry historical replay improved from 153 to 154 correct on the 169 labelled entries. Future improvements need independent labels for distant lamp damage, road cavities and visible water sources, including similar intact and rain-soaked scenes. Keep this screen as regression data.

## Streetlight and leak recheck

In local confirmation mode, an abstention gets one additional check for visible lighting damage or escaping water. The two classifiers share training data. They must agree across scene and regional views and have supporting visual cues. The citizen still confirms or changes the category.

The [new manifest](tests/screen8.json) contains 22 provisional training images (two streetlights, four leaks and 16 backgrounds) and 43 separate screening images. Source captions and visual inspection informed the labels. Independent human review remains pending. A checksum or perceptual distance check cannot prove that two photographs show different events.

With the app running in default mode, use these commands from the repository root.

~~~powershell
.local/venv/Scripts/python.exe tests/fetch_screen.py --screen8
.local/venv/Scripts/python.exe tests/test_damage.py
node tests/photo-screen.cjs --screen8
.local/venv/Scripts/python.exe tests/review_training.py --screen8
~~~

The browser screen checks the displayed prediction and exits with a failure on any miss. Have an independent reviewer open `.local/unseen/review8.html` without the manifest, label the training images and export the CSV. Run `.local/venv/Scripts/python.exe tests/review_training.py --screen8 --compare .local/independent-review.csv` to flag disagreements for adjudication. This never applies labels automatically.

To rebuild, fetch screen5 through screen8, then run `.local/venv/Scripts/python.exe vision_trial/train_street.py --screen8`. The resulting `.local/street8.npz` uses 24 lighting, 20 leak, 17 pothole and 69 background photos. The application checks the bundled weights separately and will not load a local rebuild automatically.

The [screening results](tests/screen8-results.csv) show 35/43 correct (81.4%, seven-class macro F1 0.720), unchanged from 788ab0d. Counts were 7/9 potholes, 9/10 garbage, 0/2 damaged streetlights, 1/3 leaks, 2/2 open manholes, 6/6 infrastructure and 10/11 backgrounds. Seven positives went to manual review and one background triggered a streetlight suggestion. This small screen did not meet the accuracy or background targets.

The two damaged lights received new mean scene scores of 0.49 and 0.59 for lighting damage, below the consensus requirement. An intact lamp scored 0.89. For the missed leaks the strongest general scene classes were pothole and infrastructure. One photo shows flooding attributed to a pipe by its caption, which does not establish a visible active leak. Collect independently labelled examples with visible damage, intact lookalikes and clear water sources before relying on these predictions. Do not reuse this screen as fresh acceptance evidence.

The 207-entry historical replay went from 154 to 156 correct among 169 labelled cases, recovering two lighting faults. The remaining 38 entries lack reference labels. The earlier 45-photo screen gained one leak. Local dashboard tests use isolated records, simulated speech and GPS, and local emergency codes. They do not verify physical devices or provider delivery.

## Fixture damage and escaping water

The local advisor rechecks an uncertain scene using a class-balanced model trained on CLIP embeddings. It compares the full frame and padded view with local regions. Lighting suggestions need visual evidence of damage and separation from utility hardware. Weak damage evidence with an intact housing can veto a lighting suggestion. For road-like scenes, the new water check needs agreement in at least six of seven views and evidence against standing water. Existing suggestions and citizen correction remain available.

The [source list](tests/screen9.json) includes per-photo attributions, licences and checksums. The 24 additional training photos comprise four lamp issues, six water leaks and 14 negatives. The combined training counts are 28 lighting, 26 water, 17 potholes and 83 backgrounds. These labels are provisional. Source captions and visual screening do not establish independent human verification. Some photos show only distant damage or the effects of a reported leak. No power-pole dataset was relabelled wholesale as streetlights.

From the repository root, run the following with the default app active.

~~~powershell
.local/venv/Scripts/python.exe tests/fetch_screen.py --screen9
.local/venv/Scripts/python.exe tests/test_damage.py
node tests/photo-screen.cjs --screen9
.local/venv/Scripts/python.exe tests/review_training.py --screen9 --pack
~~~

The browser command returns a nonzero exit code for any misclassification. For independent review, give the reviewer the generated `.local/unseen/review9.zip`. Extract it and open `index.html` before reading the attribution list, which may contain clues in photo titles. Have them export the completed CSV to `.local/independent-review.csv`. Compare decisions with `.local/venv/Scripts/python.exe tests/review_training.py --screen9 --compare .local/independent-review.csv`. Resolve disputed or uncertain labels before retraining. Agreement alone does not authenticate a reviewer.

To reproduce training, fetch screen5 through screen9, then run `.local/venv/Scripts/python.exe vision_trial/train_street.py`. It writes `.local/street9.npz` without replacing bundled weights. The application checks the bundled model digest, dimensions and label order. The separate 22-photo screen was excluded from training. Use a new independently labelled set for any future acceptance decision.

### Results and remaining errors

On the [22 new screening photos](tests/screen9-results.csv), both f1c8da2 and the updated model scored 17/22 (77.3%, seven-class macro F1 0.658). Scores were 5/5 potholes, 3/4 garbage, 0/2 lighting, 0/2 leaks, 1/1 open manholes, 2/2 infrastructure and 6/6 backgrounds. The sample is small, unbalanced and lacks independent adjudication. It does not establish 90% accuracy.

Four complaints went to manual review. The initial classifier suggested lighting on a night-time road with a leak sign. This decision precedes the new abstention check. The other water scene resembled road damage. The lighting cases show distant poles or a pole obscured by a tree. In some cases a caption supplies more information than the pixels. Keep these misses in the results and obtain independent labels for visible damage and escaping water before any further release decision.

On screen8, now development data, the score increased from 35/43 to 38/43. One lighting case, one leak and one intact-lamp rejection improved. Lighting scored 1/2 and leaks 2/3. The 207 historical predictions were unchanged (156 correct of 169 labelled, 38 unlabelled). The local app continues to require confirmation.

## Offline lighting candidate

The live confirmation model remains unchanged. The [training manifest](tests/lighting10.json) selects 17 of 51 publisher-labelled training images with the broken streetlight class. The [Kaggle mirror](https://www.kaggle.com/datasets/skeditz/streetlight) lists an unknown licence. Its embedded README attributes [Damages detection v3](https://universe.roboflow.com/john-saint-suarnaba/damages-detection-ixvjc-zolih) under CC BY 4.0. Images were resized and JPEG encoded. The manifest excludes known prior examples and records perceptual distances. Visual screening and publisher labels still require independent review. No new water images qualified.

After fetching the previous screens and downloading the mirror ZIP, run these commands from the repository root.

~~~powershell
.local/venv/Scripts/python.exe vision_trial/train_lighting.py --archive D:/path/to/streetlight.zip
.local/venv/Scripts/python.exe tests/replay_lighting.py
~~~

The candidate stays in `.local/street10.npz`. The [310-photo development replay](tests/lighting10-results.csv) improved from 263 to 264 correct. The earlier 207 predictions were unchanged. The [separate diagnostic](tests/lighting10-diagnostic.csv) screened 153 [civic issue reporting images](https://www.kaggle.com/datasets/harirajharsh/civic-issue-reporting) and retained 122 after perceptual filtering. The candidate agreed with 26/91 bad and 23/31 good folder labels. Repeated scenes, stylized imagery, unclear origins and unverified labels prevent treating these as independent real-photo acceptance results. No production promotion.

## Additional hydrant and lighting screen

The [photo manifest](tests/screen11.json) includes source pages, author credits, licences and checksums. Six training images add three lighting faults, one hydrant rupture and two backgrounds. The [Monrovia source](https://commons.wikimedia.org/wiki/File:Monrovia_Geyser_1_-_Flickr_-_RBerteig.jpg) describes an impact that knocked off a hydrant. The separate [held-out hydrant](https://www.flickr.com/photos/41184028@N04/5869931578) shows a different scene. Captions and visual review informed provisional labels. Independent adjudication remains outstanding. We excluded similar images by perceptual hash and avoided known shared events, but cannot establish event independence from hashes alone.

After preparing screens 5 through 9 and the lighting10 training files as described above, run the following from the root. The new commands write only local candidates and test outputs.

~~~powershell
.local/venv/Scripts/python.exe tests/fetch_screen.py --screen11
.local/venv/Scripts/python.exe tests/review_training.py --screen11 --pack
.local/venv/Scripts/python.exe vision_trial/train_lighting.py --screen11
.local/venv/Scripts/python.exe tests/replay_lighting.py --screen11
node tests/photo-screen.cjs --screen11
~~~

The offline comparison uses the bundled model as the baseline. It temporarily substitutes the new verifier in the evaluation process only. The browser test uses the running app and exits with failure on a miss. The review ZIP includes training photos only.

The [23-image screen](tests/screen11-results.csv) scored 16/23 for the bundled model and 17/23 (73.9%) for the candidate. Lighting scored 1/1 and leakage 0/1. These single cases cannot establish category performance. Other candidate results were 4/5 potholes, 6/6 garbage, 0/3 damaged infrastructure, 1/1 open manholes and 5/6 backgrounds. The manhole was open for maintenance, so this tests the visible opening only. The candidate incorrectly flagged an intact lamp. It remains offline.

The candidate matched the prior experimental model on the 310 development images (264 correct), with one gain against the bundled model. All 207 historical predictions matched the bundled model, with 156 correct among 169 labelled cases. Do not reuse the new screen as independent release evidence.
