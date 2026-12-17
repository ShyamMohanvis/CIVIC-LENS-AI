# Civic Lens AI hackathon demo

From D:\civic lens ai run the command below with local MongoDB running.

    & ".\CivicLensAI\vision_trial\hackathon.ps1"

Open http://localhost:5174/demo.html. This local preview uses port 5074 and only the civic_clip_trial database. Six synthetic sample incidents are inserted once. No emergency dispatch. For a local demo administrator, append -EnrollAdmin once in a private interactive terminal. Store the printed credentials privately, enroll the TOTP key in your authenticator and sign in with employee ID, password and MFA. This optional provisioning command creates a separate test account. Existing accounts are unaffected.

1. Use a photo from hack/demo-photos, whose credits.csv identifies each source. These are development examples. The backend sees the uploaded pixels and does not use the filename for prediction.
2. Allow browser location access, confirm or correct the category and submit. Read the CL identifier and check Track. Two similar nearby reports with matching descriptions can trigger a review warning. Neither report is automatically merged.
3. Open Sign in to inspect the dashboard. Use only test records.

The live path retains existing CLIP and MobileCLIP suggestions with manual confirmation. The checksum-locked EfficientNet runs only as a diagnostic. Four new CUDA checkpoints are in hack/training. The new mobile, efficient, full CLIP and tiled CLIP models respectively scored 62.5%, 70.8%, 75% and 75% after rejection on the 24 development photos. Their civic macro F1 scores were .389, .444, .578 and .678. Background errors were 1, 0, 1 and 3 out of 12. The existing visible path scored 20/24, .694 and 0/12 after web upload resizing. These pipelines have different preprocessing. No new checkpoint was promoted.

The development manifest has 1,075 entries including 46 model selection, calibration and early stopping rows. The 1,029 training pool entries include 480 potholes, 463 garbage, 6 streetlights, 4 leaks, 5 open manholes, 13 infrastructure and 58 backgrounds. Balanced epochs sample 24 per category with replacement for sparse classes. These are training pools, not a claim that every row was drawn. RDD2022 and QR4Change contributed 912 publisher-labelled candidates. Additional downloads produced 156 files and 138 metadata matches. Eighteen visually screened controls entered training. The 3,000 verified image goal is unmet. Shared sources, sparse labels, weak regional coverage and unresolved upstream rights preclude production. The 40 independent review candidates remain unscored. Six additional browser images have distinct hashes and may share events or views with development. The broken step required manual selection.

See hack_results.json for both success and failure evidence. The 60-case regression ran after warning and ID repairs. A final copy-only update to the upload limit and demo banner was followed by six browser uploads and four mobile layout checks. Two synthetic tickets from the repeat-submission test remained separate. Dashboard tests used temporary test identities in the isolated database. Device GPS was simulated by Playwright. No external emergency service was contacted.

Rollback reference 9a7928a. Preserve local checkpoints and data. Restore only the relevant code changes if rollback is needed. Restart the preview and trial worker after reverting. The manual QA comparison server and frontend on ports 5000 and 5173 are only required to repeat the offline-fallback cases in final_suite.py.
