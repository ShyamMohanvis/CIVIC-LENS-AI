# Civic Lens AI final product cycle

16 December 2026 · Local application 9f65bc9 · Independent acceptance pending

The original application is running at http://localhost:5173 with a healthy backend on port 5000. Classification remains manual. Historical binary HOG inference is now confined to an explicit test configuration. The incident review service is disabled on the running server. No new training or model downloads occurred. No external emergency services were contacted. The original accounts, records, dashboards and research archive were retained. D: had 15.77 GB free at verification.

## Evidence and release decision

- Three targeted Openverse acquisition batches yielded 345 new Flickr image files. The first screen matched the creator, photo identifier and license string on 319 publisher pages. Another 26 remain on hold. A separate Wikimedia attempt encountered 403 and 429 responses and produced one excluded file. No withheld file entered either pool.
- Fresh candidate selection used visual inspection, SHA-256, perceptual hashes against earlier inventories and within-pool checks. Each selected photo has a different photographer account. For all 14 candidates a second publisher check matched the explicit structured license field to CC BY 2.0. licenses.json records source, attribution, license, timestamps and hashes. Raw files remain private. Do not redistribute derived crops without attribution, license links and change notices. These checks cannot establish ownership beyond public declarations or settle privacy permissions.
- balanced.csv contains seven provisional development images and seven unscored candidate test images with one per civic class plus unknown in each split. These visually distinct examples come from different sources, but independent event identity, fault status and labels remain unverified. The local blind review page strips identifying metadata from resized images. A visible opening during maintenance does not prove a hazardous incident. The filled road cavity warrants particular scrutiny. No human returns exist.
- Frozen MobileCLIP-S0 scored 6/7, macro F1 0.857 on the development examples, abstaining on the access opening. The larger frozen CLIP ViT-B/32 reference scored 7/7, macro F1 1.000. CPU checkpoint sizes were 216 and 354 MB. The timed calls included image decoding. See frozen.json for per-image outputs. Both used the existing prompts and rejection policy. These seven visually selected examples do not demonstrate independent 90% accuracy, 0.85 macro F1, per-class performance or background rejection. No tuning or scoring on the reserved pool.
- The private documentary archive had 64 images with substantiated event groups. The replay retained 28 distinct hash-verified photos in five groups with full numeric GPS, descriptions and parseable capture timestamps. Two groups supplied 79 positive development pairs. Three separate groups supplied 48 same-category audit pairs. Source files stayed unchanged. The original near-copy logic found zero positives. A secondary rule combines color similarity, edges, descriptive token overlap, distance and time for strong contextual matches. It nominated 18/27 same-event pairs and 0/21 different-event pairs. Nine misses give 66.7% recall. Raw 18/18 precision is weak evidence because every positive pair shared its exact caption and the closest negative was about 1,500 km away. The original aggregate audit was inspected before the revision. This is a diagnostic replay, not a blind test. There is no credible independent 95% precision or 90% recall claim. A review hint never merges records.

## Product and QA

1. An opaque retry key persists for 24 hours under a digest of the signed-in identity, submitted fields and file contents. Reload and owner isolation passed in Chromium. Successful submissions clear the key. No raw complaint text, GPS or photo is persisted by this ledger. Reselecting changed GPS or contents creates another request. Storage restrictions or insecure browser contexts can limit recovery. Guest server identity still depends on IP. Already completed retries skip the new complaint quota but remain subject to general traffic limits.
2. MongoDB server-time counters now share application quotas across workers. Keys are HMAC scoped to each policy. Expiry does not depend on TTL cleanup. In the two-worker limit test the 101st alternating request returned 429. Database errors do not grant extra quota. All workers must share the same trusted database and JWT secret. Correct client IP handling behind a production proxy still needs deployment-specific validation.
3. A short-lived MongoDB notification collection relays listed events between workers. Local delivery is immediate, remote polling runs every 750 ms and notices expire after 60 seconds. Staff identity is checked again on delivery. Reporter verification codes stay out of the relay. Tests confirmed remote staff delivery, guest denial, coarse public coordinates, cross-process reporter receipt and resolution, expiry, five-attempt lockout, one-time consumption and replay rejection. The relay is best effort. Outages, restarts or a crash between record save and notification can lose an event. This implementation does not certify delivery to real responders.
4. Emergency photo processing decodes and re-encodes files without original EXIF. Added cleanup for invalid uploads and removed login identifier logging. Invalid supplied access tokens on optional authenticated writes return an error. Existing bearer storage, temporary sensitive database fields, network policy, retention, transport security and external integrations still need an independent production review.
5. All four browser roles reached their dashboard at 375 × 667 without horizontal overflow. Both admin refresh paths, citizen registration, phone login, staff MFA, refresh rotation and replay rejection, access control, six manual categories, Other, interrupted upload retry, invalid photo rejection and GPS resolution checks passed. The mobile review page and guest admin redirect also passed at 360 pixels. Vite built a 429.91 kB entry chunk, 140.20 kB gzip. No physical device certification.
6. Crash injection immediately after a committed write, process restart, conflicting retry and six concurrent same-key submissions on two processes passed. Separate keys preserved separate reports. The final two-minute local load run used 502 fixtures, six concurrent requests per burst, real 77–488 kB development photos and manual upload validation. All 240 requests succeeded. P95 was 78.05 ms for 120 priority lists, 109 ms for 40 photo validations and 47 ms for 80 health checks. This averaged two requests per second with a small database. It cannot establish peak capacity, prolonged failover or production service levels. The startup logs still report redundant schema index declarations.

## Reproduction and rollback

Run from the original repository in PowerShell with MongoDB and the existing dependencies available. All evidence is under product_qa. The local checkout also holds the prior offline model checkpoints, acquisition receipts, photos and the original private documentary archive used by the scripts. They are intentionally excluded from Git. Do not rerun network acquisition to reproduce a frozen evaluation.

~~~powershell
$py = 'D:\civic lens ai\CivicLensAI_913_ULTIMATE_FINAL\.venv-cuda\Scripts\python.exe'
$env:TEMP=$env:TMP="$PWD/product_qa"
$env:PYTHONPATH="$PWD/classifier_v2/runtime;$PWD/classifier_v3/lib"
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:HF_HOME="$PWD/classifier_v3/hf"
$env:HF_HUB_OFFLINE='1'
$env:TORCH_HOME="$PWD/../torch-cache"
$env:npm_config_cache="$PWD/product_qa/npm-cache"
$env:INCIDENT_REVIEW_ENABLED='false'
$env:HOG_DIAGNOSTIC='false'
npm.cmd --prefix client run build
Push-Location product_qa
& $py select_pool.py
& $py events.py
node replay.cjs original
node replay.cjs revised
Pop-Location
& $py product_qa/frozen.py
& $py product_qa/review.py
& $py product_qa/mobile.py
& $py product_qa/check.py *> product_qa/final-suite.log
& $py product_qa/load.py
& $py product_qa/verify.py
~~~

The QA scripts require local Vite at port 5173, free test ports 5091–5094 and 5101–5102, and create uniquely named local QA databases. Start the local app only if stopped using node classifier_v4/offline.cjs and npm.cmd --prefix client run dev in separate terminals. Keep both experimental flags off. For rollback, drain submissions, preserve unrelated edits and revert only 9f65bc9 on a clean branch. Rebuild and restart privately. The pre-cycle checkpoint is checkpoint/pre-final-product at 243971b. Retain existing MongoDB records and TTL collections. Rolling back loses shared limits, retry persistence and socket relay protections.

## External dependencies

Two independent reviewers must label the blind pool separately. Use review.py with two actual exported JSON files to identify disagreement. A field coordinator must verify event IDs and supply a substantially larger source-disjoint set with realistic hard negatives, nearby distinct incidents and varied descriptions of the same incident. Real dispatch testing needs an authorized provider sandbox and operator confirmation. Production approval also needs representative phones and the intended multi-host deployment with routing, HTTPS, database failover and monitored load. No public deployment is authorized by these results.
