# Civic Lens AI V6 reliability update

16 December 2026 · Local application commit 01fa06f · Production release held

The existing UI returned HTTP 200 at http://localhost:5173 and MongoDB connected at backend startup. http://localhost:5000/health reported healthy. The original manual complaint flow remains available. Neither the experimental classifiers nor multimodal review scoring is enabled in the running backend. No production rollout, external dispatch or existing account reset occurred. The application adds a partial unique index and optional fields. Existing complaint records and the IEEE research artifacts were retained.

## Incident identity and reliable writes

A separate key always creates a separate report. Even exact evidence can represent different incidents. Automated clustering and owner-based suppression are disabled. The request digest is scoped to principal, method, base route and key. The unique partial index covers new digests. MongoDB commits the response metadata, fingerprint and complaint together with majority and journal acknowledgment. Retrying returns the same ID, initial receipt metadata and current record fields. A changed payload receives 409. Legacy live V6 receipts are honored during transition. Keys remain bound while the complaint exists. Guest identity still depends on IP, and the browser retains its retry key only in memory. The guarantee covers the complaint write, not exactly-once delivery of notifications. Request limits still apply.

The isolated crash test terminated a dedicated process after the acknowledged save and before response. Recovery on a second worker and after restart found the original ID. Six simultaneous identical submissions on two processes produced one new row and five replays. Two concurrent submissions using distinct keys were preserved. Separate citizens remained unlinked. The test checked exactly two stored rows across the crash and same-key race fixtures. See load.json and verification.json.

The candidate review service uses a 256-bit image difference hash, normalized multilingual issue terms and synonyms, negation and number checks, Haversine distance and elapsed time. Same category, open state, 60 m, seven days and at most 20 nearby candidates constrain lookup. The top three scores are staff-only review hints. A score is not a probability. It never authorizes merging. The human review queue is jurisdiction scoped. The feature flag INCIDENT_REVIEW_ENABLED remains false in the running application. QA alone used true.

Controlled benchmark on 35 images with ten repeated scenarios per image gave TP 105, FP 35, FN 70 and TN 140. Review precision was 75% against 95% and recall was 60% against 90%. The identical-caption recurrence case caused false positives. Unrecognized paraphrases and a different-photo proxy caused misses. These are synthetic incident labels with correlated repetitions. They do not establish performance on independently verified incidents. The service also passed a Mongo candidate lookup and a category exclusion check. See pairs.json.

## Classification and missing evidence

The 169 local V6 photos have no independent release approval. No independent reviewers or new adjudicated incident pairs were available. The local review.html contains 35 shuffled photos drawn from existing data, five per provisional category including background. It hides source labels, filenames and predictions and strips EXIF from review copies. This is a balanced review packet only. Its examples overlap development data. It cannot become an unseen test by relabeling. The class-balanced SVM fits used the original 106 training examples. Original calibration, validation and challenge splits were preserved. File hashes and group separation were checked. No new weights were downloaded.

|Frozen features and classifier|Validation accuracy|Macro F1|Background accepted|Prior challenge correct|
|---|---:|---:|---:|---:|
|MobileNetV3 centroid|51.61%|0.5261|13/19|4/7|
|MobileNetV3 linear SVM|83.87%|0.7435|2/19|3/7|
|MobileCLIP-S0 centroid|67.74%|0.5978|9/19|3/7|
|MobileCLIP-S0 linear SVM|77.42%|0.5938|5/19|3/7|

The calibration ranking favored MobileCLIP-S0 SVM, but every candidate failed the 5% background gate on calibration. Its validation F1 was 0.50 for streetlights, 0.667 for infrastructure, 0.50 for leaks and 0.667 for manholes with supports of 2, 2, 1 and 1. The seven-photo challenge has no streetlight or manhole examples. No model clears 90% accuracy and 0.85 macro F1. The retained binary HOG advisory still produces false positives. No experimental predictions are integrated.

Required evidence includes new event-disjoint photos with two independent ratings and adjudication of uncertain or conflicting labels, representative hard negatives and real same/different-incident pairs with event-level ground truth. Preserve a locked, independently assessed test before any release. See benchmark.json for confusion matrices. The initial accelerated MobileCLIP pass encountered a PyTorch inference tensor error. CPU extraction completed.

## Product verification

- All four browser logins reached the citizen, operator, municipal admin and state admin dashboards at 375 × 667 with 375-pixel document widths. Both admin refresh controls were exercised. Registration, phone login, staff MFA, bad code rejection, refresh replay rejection and role checks passed. A 360-pixel touch simulation verified the blind review page and guest redirect from /admin. Physical phones and every dashboard action remain unverified.
- Click selections covered all six categories and Other. A timing failure in an intermediate browser test read the retry count before network completion. The final test waits for the failed request and subsequent HTTP response, requires both keys to match, checks 201 and confirms the success screen. Corrupt uploads returned 422. Wrong GPS resolution returned 422 and matching evidence returned 200. The final concurrent HOG burst had five successes in 566–806 ms. Warm calls ranged from 12 to 320 ms.
- Main JavaScript fell from 813.66 to 429.95 kB minified and 250.26 to 140.22 kB gzip with lazy routes. The home and other route chunks are additional downloads. Vite production build passed. This measures entry bundle size, not total network traffic.
- Two local processes served 240 successful reads in 80 seconds, comprising 160 public complaint listings on two records and 80 health checks. Median 16 ms, p95 31 ms, maximum 156 ms. This is modest sustained read traffic. Heavy writes, realistic database size, long soaks, distributed rate limiting and multi-host failover remain unverified.
- SOS codes expire after five minutes, lock after five failed attempts, rotate on reissue and are atomically consumed. Tests forced expiry on a QA row and verified rejection, reissue, lockout, competing use, replay rejection, unauthorized status denial and reporter isolation. A signed receipt on another worker obtained the code and resolution using three-second database polling. Public locations are rounded to two decimal places. Detailed socket subscriptions require staff credentials. Public tracking has a separate reduced event stream. Legacy codes without expiry must be reissued. Current codes remain stored in the protected database until replacement or successful verification. Full socket fanout across processes, revocation during long connections, a complete security audit and real emergency provider acknowledgments remain open. No live authorities were contacted. Treat Civic Lens as a reporting interface only.

## Reproduction and rollback

Use the existing checkout and local dependencies on D:. Free space was 14.56 GB against the 10 GB reserve. The commands below assume the repository root, existing local MongoDB, D-drive assets and the original Vite dev server. Leave 5091–5093 and 5101–5102 free for isolated QA. Run the scripts sequentially. QA creates unique local databases and synthetic accounts. Raw images, logs, generated HTML, screenshots and caches remain outside Git.

~~~powershell
$py = 'D:\civic lens ai\CivicLensAI_913_ULTIMATE_FINAL\.venv-cuda\Scripts\python.exe'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPATH="$PWD/classifier_v2/runtime;$PWD/classifier_v3/lib"
$env:TEMP=$env:TMP="$PWD/reliability"
$env:HF_HUB_OFFLINE='1'
$env:HF_HOME="$PWD/classifier_v3/hf"
$env:npm_config_cache="$PWD/reliability/npm-cache"
npm.cmd --prefix client run build
& $py reliability/benchmark.py
& $py reliability/label.py
node reliability/pairs.cjs
& $py reliability/mobile.py
& $py reliability/recovery.py
& $py reliability/check.py
~~~

To reconcile actual independent returns use label.py with two separate exported JSON files. Reviewer identity and event independence require external verification. No ratings were invented. The local page contains third-party development images. Keep it private pending rights review.

For local startup use node classifier_v4/offline.cjs and npm.cmd --prefix client run dev in separate terminals after checking that the ports are free. Keep INCIDENT_REVIEW_ENABLED false. Do not promote the model or review service. The remaining duplicate isActive index warning predates this update.

Pre-change checkpoint checkpoint/pre-reliability-913 is ff040f78d040490edf1cd8719db105aaf9ed21eb. Drain requests and preserve unrelated work before reverting application commit 01fa06f on a clean branch. Rebuild and restart privately. Retain the index and all records. Rollback removes new OTP protections, restores prior duplicate suppression and loses replay recognition for keys first written by the new version. Reconcile outstanding submissions before any rollback.
