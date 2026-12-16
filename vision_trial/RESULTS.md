# Automatic classification trial · 16 December 2026

Open http://localhost:5174/register for the isolated test. Choose a JPEG, PNG or WebP up to 5 MB. On the Details step confirm the suggestion or correct it. The normal platform at http://localhost:5173 stays manual. The trial is loopback-only and uses a separate MongoDB database and a fresh session secret on startup. It does not accept original account credentials or dispatch emergency services. Use a separate test account if needed. No production promotion.

## Evidence

No training or downloads. Both checkpoints and cached text vectors are checksum verified. The RTX 3050 runs a warm CLIP ViT-B/32 primary and MobileCLIP-S0 second opinion. Unknown wins trigger manual selection. A low-margin CLIP result requires MobileCLIP to endorse the same leading class. Conflicting accepted classes abstain. Malformed photos return 422. Unavailable inference, low image quality and timeouts lead to manual review. A bounded two-minute in-memory digest cache avoids repeated inference on identical uploads. The server requires a confirmed category on trial submission. No score is presented as a calibrated probability.

| Reused 31-photo development validation | Correct | Macro F1 | False accepts |
|---|---:|---:|---:|
| Archived V6 MobileNetV3 reference, no refitting | 26 | 0.7033 | 0/19 |
| CLIP, threshold search | 23 | 0.638 | 0/19 |
| MobileCLIP, threshold search | 22 | 0.686 | 0/19 |
| Combined, with additional lamp and background prompts | 27 | 0.849206 | 0/19 |

The 27 correct decisions include 10 civic suggestions and 17 background recognitions. All four abstentions count as errors. Both damaged streetlights were missed. Seven other historical challenge photos yielded 5/7, with one civic suggestion. Calibration involved 106 development and 25 calibration examples. Thresholds are cosine and margin cutoffs, not probabilities. Additional prompts were informed by observed failures. These are exploratory results. No independent acceptance claim is possible. The reserved seven-photo pool remains unscored. The 90% accuracy and 0.85 macro F1 gates stand.

All 38 HTTP replays matched the offline trial decisions. The measured median was 166 ms and p95 230 ms on the local system with caching enabled. Six deliberately selected working examples plus a background exercised the mobile UI at 375 pixels. A streetlight-to-infrastructure override returned 201 with both labels retained. These examples demonstrate wiring only. A cold-start race and transient horizontal overflow were found and corrected before the final pass.

The review-only duplicate matcher gained contextual lighting synonyms and recurrence exclusions. Controlled cases improved from 75% precision and 60% recall to 80% and 80%. The archived documentary replay still found 18/27 positives and zero false matches among 21 easy negatives. The closest negative was about 1,500 km away and every positive shared its caption. Do not infer independent 95% precision or 90% recall. Distinct requests remain separate. Review scoring is off in both live processes.

Scoped complaint mutations, server-derived audit identity, encrypted new SOS codes at rest and staff code reissue were added. Isolated four-role regression includes OTP expiry, cross-worker delivery, replay rejection, scoped listing and GPS resolution. Real emergency dispatch remains unavailable. Independent reviewers, fresh event-level truth including nearby distinct incidents and difficult backgrounds, and an authorized emergency-provider sandbox are needed. No real alerts were sent. Physical phones and multi-host production conditions remain unverified.

## Reproduce

From the original D-drive checkout run vision_trial/start.ps1 for the trial. It waits for model readiness and reuses the existing Vite installation. The original server and client use node classifier_v4/offline.cjs and npm.cmd --prefix client run dev when their ports are free. All model files remain on D:. The standard deployment must omit VITE_CIVIC_TRIAL and CIVIC_VISION_TRIAL.

Use the existing CUDA Python and the same D-drive environment variables listed in product_qa/RESULTS.md, pointing TEMP and TMP to vision_trial. In vision_trial, run vision.py clip and vision.py mobile, calibrate.py, lamp.py, experiments.py and compare.py to reproduce the frozen probes and scores. Do not replace the running manifest during a request. With the trial ready, api.py, browser.py and live.py exercise real inference. Run node pairs.cjs and node documentary.cjs revised for incident checks. From the repository root run vision_trial/regression.py with output redirected to vision_trial/suite.log. It creates isolated test databases. verify.py consolidates the HTTP and regression logs. The original image sources, GPU checkpoints and sensitive artifacts stay outside Git.

Rollback checkpoint checkpoint/pre-clip-trial is c2a6711. Stop the trial listeners on ports 5174 and 5074. Preserve unrelated edits and revert application commit fa84f3b if source rollback is needed. Drain existing SOS sessions first because the earlier version cannot read newly encrypted codes. Do not delete either database.

One intermediate repeat timed out waiting for the admin dashboard. The cause was unconfirmed. The test now waits for the MFA form and avoids generating a code in the last six seconds of its window. Authentication policy is unchanged. The final API, four-dashboard and upload suites all exited zero. The earlier failure logs remain locally in admin-timeout.log and timing-failure.log.

## Streetlight repair after dc576f8

The matching 551 by 362 desktop JPEG reproduced HTTP 200 uncertain on the original trial. The scores in streetlight-results.json come from local replay, not historical browser telemetry. The worker now checks full-frame and edge views for loose or detached fixtures and compares storm damage against fallen trees and other poles. A traffic signal veto applies to streetlight candidates. This is a category suggestion, not a diagnosis of the damage subtype. Keep manual confirmation enabled.

At 375 px Chrome displayed Streetlight Issue for the user JPEG and two newly acquired storm images. Both storm images and two false-positive traffic signals informed the final changes. Seven intact-looking lamps, six other objects, one ambiguous image and five additional fresh scenes went to manual selection. These are visual checks, not independent labels. The extended archive includes a utility pole mistaken for street lighting (33), inconsistent post views (29 and 30), and an abstention on a missing fixture (7). All 38 historical HTTP decisions matched, including the two missed validation streetlights. Initial warm-up returned manual fallback and a burst triggered HTTP 429. The replay waited for the limiter before continuing.

From vision_trial use fixture.py before compare.py when rebuilding prompt vectors. Retain the frozen files for normal use. For local test reproduction use pool.py, extra.py, fixture_test.py, fixture_browser.py and lamp_replay.py with the existing local original.jpg, last.csv, last-rights.csv and photo stores. The source and attribution records are included in streetlight-results.json. Roll back the trial files to dc576f8 and restart the trial to restore the earlier worker and prompt manifest.
