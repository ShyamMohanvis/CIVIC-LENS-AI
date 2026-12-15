# Civic Lens AI V6 reliability release candidate

16 December 2026 · Local operation only · Production release held

The original application runs at http://localhost:5173. After restart the frontend returned 200 and http://localhost:5000/health reported healthy with MongoDB connected. No remote deployment, real emergency dispatch, user account resets or data migration. Tests used isolated MongoDB databases and generated staff credentials. Application work is in commit 088c345. No IEEE artifact was modified.

## Measured gates

|Measurement|Goal|Result|
|---|---:|---:|
|Development validation accuracy|90%|26/31 = 83.87%|
|Seven-class macro F1|0.85|0.7033|
|Lowest civic F1|0.75|0|
|Background accepted as civic|≤5%|0/19 validation, 1/5 fresh|
|Fresh challenge accuracy|90%|4/7 = 57.14%|
|Duplicate precision on controlled scenarios|95%|3/4 = 75%|

**Keep manual confirmation.** Existing binary HOG suggestions remain advisory and produced false positives on non-pothole uploads. No V6 model was enabled. The prior V5 category rule reached 0.7104 macro F1 on these same 31 examples. V6 failed both streetlight cases and assigned both infrastructure cases to streetlight. One background abstention counted as an error. The alternative V6 class-specific rule worsened macro F1 to 0.6557 with one false acceptance. It was rejected. The 0.45 global decision rule is frozen for diagnostics only.

## Dataset and independent replay

16 targeted Openverse searches produced 113 candidate images. Photos, source URLs, attribution and license metadata, publisher checks, contact sheets and queue.csv are local in classifier_v6. Visual review and source checks admitted 22 provisional additions. The remaining 91 comprise 67 unresolved, 18 rights holds, three duplicate holds and three prior-group exclusions. No release rights certification. File SHA-256, dHash, normalized feature similarity and creator grouping screened overlap. These checks cannot guarantee independence of incidents or sites.

The total is 169 with 106 training, 25 calibration, 31 reused validation and seven new creator-disjoint challenge images. Training counts in label order were 6, 8, 12, 5, 3, 8 and 64 unknown. Balanced logistic regression and training augmentation mitigate imbalance but leave severe shortages. The fresh set contains one damaged stairway, one leak and five backgrounds. Both faults were missed and a background was labeled streetlight. No all-category macro F1 can be inferred from it. The new labels have no independent human adjudication. More independently labeled positives, particularly streetlights, structural damage, leaks and open manholes, and a locked all-category test remain necessary. No test data was used to fit the head.

Reused the frozen, hash-checked MobileNetV3 Small backbone with 576 features. No additional model downloads. The class-weighted head used C=30 selected on calibration. FP32 ONNX size 3,735,587 bytes, maximum export delta 0.000003934 and zero changed global decisions across calibration and validation. CPU diagnostic replay took 0.678 s cold, warm median 16.68 ms and p95 24.55 ms across 30 images excluding HTTP. replay.py independently checks file digests and split groups, recomputes decisions and confusion matrices from ONNX and compares with the diagnostic path. See replay.json, onnx.json, counts.csv, category-calibration.json and cpu.json.

## Reliability verification

- Duplicate candidate lookup now applies image hash, category, seven-day active window and 15 m distance before limiting to 32. It selects lightweight metadata first. The controller still checks exact normalized image data and normalized matching text. MongoDB atomic reservations serialize same-image work across processes. Completed retry receipts expire after 24 hours. Different payload with reused key returned 409. Cross-process replay returned the same ID. Concurrent new keys yielded 201 and 200 for one record, another citizen retained a separate linked record. The 120-second operation lease limits crash recovery and cannot ensure exactly-once behavior across prolonged stalls or a crash between save and receipt.
- All 14 prior rule checks passed. pairs.cjs queried MongoDB with 12 real photo byte sequences and synthetic incident labels, locations and descriptions. Eleven scenarios gave 3 TP, 1 FP, 3 FN and 4 TN, 50% recall. Reused evidence for a separate nearby event was indistinguishable. Changed photos, paraphrases and GPS drift caused misses. This exercises candidate selection and text verification, separate from the HTTP tests. Field precision remains unknown. Require independently adjudicated incident pairs before claiming 95%.
- At 375 × 667 CSS pixels, operator, admin, state and citizen browser logins reached their respective dashboards, all measuring 375 pixels wide after fixes to the two 474-pixel admin headers. Both admin refresh controls were exercised. Registration, phone login, staff MFA, invalid OTP 401, refresh rotation with replay 401, unauthorized approval 403, jurisdiction enforcement and public complaint field filtering passed. Real phones, external login providers and every dashboard action remain unverified.
- Browser checks used click selection for every civic category and Other. The retry retained the same key and completed with 201. Invalid photo returned 422. Operator resolution failed for wrong GPS (422) and succeeded for matching evidence (200). The initial shared QA runner reached 429. The final suites used separate local listeners with limits intact, including two backends sharing the same QA database. A cold MongoDB startup timed out at three seconds. The server now waits for the database and guard index, allowing 15 seconds for selection. Final API, dashboard and upload suites all exited zero.
- Two classifier workers now share a bounded eight-job queue, with a five-second wait cap before manual fallback. A burst previously produced three unavailable results. The final five concurrent requests all returned inference in 29–72 ms. Ten warm HTTP requests took 15–27 ms. These are local samples, not production capacity measurements.
- Emergency status and verification require authenticated approved staff. Synthetic Socket.IO tests verified receipt-bound code delivery, no disclosure to the other connected client, no public OTP, missing-code rejection, one successful concurrent resolution and replay rejection. Server-generated codes are cleared after use. No real responder was contacted. The UI no longer substitutes Delhi coordinates, claims confirmed dispatch or displays a fictitious responder. Simulated service listings require explicit nonproduction SOS_DEMO opt-in. External delivery remains unconfigured. Prioritize end-to-end provider verification, access review for location-bearing public feeds, OTP expiry and rate controls, and a shared socket adapter before multi-instance rollout.
- Vite production build passed. The main bundle remains 813.66 kB minified, 250.26 kB gzip. V2 passed 22 tests, V3 fallback and manifest verification passed, HOG passed seven tests. A duplicate isActive schema index warning remains. No full external security audit, sustained load test or live dispatch certification. See qa-results.json and local logs. Prior failed runs are described above.

## Local operation and rollback

Use the original checkout on D: with MongoDB running. Keep the existing server environment and JWT secret. The backend needs permission to create the submission_guards TTL index. Review retention of cached success bodies under the deployment privacy policy. The existing local launcher uses offline cloud settings. From the repository root, when ports are free, run in separate terminals

~~~powershell
node classifier_v4/offline.cjs
npm.cmd --prefix client run dev
~~~

For a staging build run npm.cmd --prefix client run build. Serve client/dist with SPA fallback and HTTPS. By default production uses the page origin. Proxy /api, /health and /socket.io including WebSocket upgrades to the backend, or set VITE_API_URL to the HTTPS API origin before building. Set CORS_ORIGIN to the exact frontend origin and NODE_ENV to production. Verify MongoDB, the D-drive CIVIC_PYTHON and CIVIC_MODEL configuration and health before admitting traffic. Use one application instance until real-time fanout and limits are shared. Hold public deployment pending the gates above.

For local replay use the existing D-drive CUDA interpreter with classifier_v2/runtime and classifier_v3/lib on PYTHONPATH, UTF-8 enabled and TEMP and TMP under classifier_v6. Run classifier_v6/check.py from the repo root with local ports 5091–5093 free and Vite on 5173. Run replay.py from classifier_v6. Raw images, models, screenshots, QA logs and credentials are excluded from Git. D: retained 14.59 GB free, above the 10 GB reserve.

Rollback checkpoint checkpoint/pre-v6-913 points to 85f1dff45f61fa065f8ee0859d904b06c3f60ca2. Preserve unrelated edits, drain submissions and stop the app. Revert only the application commit with git revert 088c345, rebuild and restart. No database deletion or restoration is needed. The V5 code loses V6 security fixes and shared retry handling. Keep any rollback private.
