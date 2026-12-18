# Civic Lens AI local demo

From D:\civic lens ai with the local MongoDB service running, launch the isolated preview.

    & ".\CivicLensAI\vision_trial\hackathon.ps1"

Open http://localhost:5174/demo.html and use the register link. The API runs on 127.0.0.1 port 5074. The six seeded complaints are labelled [Hackathon sample]. No real emergency dispatch. Use demo data only.

1. Upload a development photo from hack/demo-photos. Check the suggestion. Select the correct category manually if needed. Allow GPS, verify the location, enter a description and submit once.
2. Track the resulting CL ID. For an existing sample use CL-AF4DB0B0. A similar nearby submission can suggest an incident. Operators decide what to do. Distinct submissions remain separate.
3. Use test credentials for staff. Only if needed, create a local role from an interactive private terminal in vision_trial with node hackEnroll.cjs MUNICIPAL_OPERATOR. MUNICIPAL_ADMIN and STATE_ADMIN are also supported. Keep the printed password and TOTP setup key private. Sign in with the employee ID, password and authenticator code. Citizens can register in the application.
4. Claim a ticket as the operator. Take a new repair photo on site after claiming. Verification uses GPS and timestamp. The test browser uses simulated coordinates. The workflow records resolved status with mandatory inspector review. No photo size score can certify a repair. Do not present this as completed human inspection.
5. Staff and citizen dashboards use the existing role redirects. Demonstrate SOS only as a local simulation.

## Evidence and limits

See mvp5/results.json, mvp5/live60.json, mvp5/replay.json, mvp5/browser.json, mvp5/operator_safe.log and the verified logs. The five-class development split is image-based, not incident-disjoint. No new independent acceptance pool was used. Use confirmation on every ticket. The few-shot references are provisional. The selected MobileNet is advisory only, with CLIP and MobileCLIP contextual checks. No production deployment.

The existing CUDA environment is at D:\civic lens ai\CivicLensAI_913_ULTIMATE_FINAL\.venv-cuda. Run scripts from vision_trial. mvp_train.py uses the frozen input manifest on D and writes the five-class checkpoints. mvp_advisor.py builds reference centroids. Do not retrain for the demo.

## Rollback

The original files are in mvp5. Stop only the local preview and trial backend before restoring files. Restore worker.py, demo.html and hackEnroll.cjs to vision_trial, OperatorDashboard.jsx and TrackComplaint.jsx to client/src/pages, complaintRoutes.js to server/routes and complaintController.js to server/controllers. The original resolutionVerificationService.js is archived but restoring it reintroduces the unsafe size-based approval. Keep the safety correction. Re-run hackathon.ps1 to rebuild the preview. This rollback does not alter any database or test records.
## Repeating the checks

Use the existing D-drive CUDA environment and set PYTHONUTF8=1. For the 60-case suite use the isolated comparison server hackManual.cjs on 5000 and the original Vite development client on 5173 with VITE_API_URL=http://localhost:5000 and VITE_CIVIC_TRIAL=false. Only case 23 uses the comparison server. Keep these test servers separate from the presentation. From vision_trial run final_suite.py with a new output stem, then mvp_replay.py and mvp_browser.py. Run sequentially to respect API limits. The browser tests exercise Chrome with simulated mobile viewports.

For role QA run mvp5/claimqa.py and mvp5/operator_test.py from CivicLensAI with NODE_ENV=test, a fresh ephemeral JWT_SECRET and the QA client on 5173. These scripts use temporary QA databases. The operator test exercises the built client on 5174 against a separate server on 5095. Existing credentials and real incidents are never required. The pre-existing product QA runner writes its own logs in product_qa.

mvp5/benchmark.json contains five-class image-split results for the two supervised models. mvp5/replay.json treats abstention as background and scores only the original 169 labelled rows. Unlabelled rows count toward replay coverage only. Additional browser tests count correct suggestions against internal development hints, with unverified references excluded from accuracy. Files in mvp5 include earlier failed diagnostic runs as well as the final artifacts. Use live60.json, safeqa.log, operator_safe.log, live_browser.log and results.json for the final pass.
