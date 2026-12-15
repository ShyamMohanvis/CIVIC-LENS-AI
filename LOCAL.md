# Civic Lens AI on this laptop

The supported runtime is local and single-machine. Do not expose it on a network or use it for live emergency traffic. Use synthetic examples until the privacy and operations gaps in qa/security.csv are closed.

## Start in PowerShell

From D:\civic lens ai\CivicLensAI run the following command.

    .\Start.ps1

Open http://127.0.0.1:9130 and register a citizen. Keep the same browser origin between sessions for offline work. Use Ctrl+C in the launching terminal to stop. The launcher builds the React client and serves the resulting files and API on one loopback port. The server directory's npm start delegates to the same launcher. No MongoDB, cloud credentials, external database, container, automatic weight download or demo password is needed.

To create staff, a trusted local operator should run this in a private interactive terminal once per verified staff member.

    .\Start.ps1 provision

Enter the verified email, a unique password of at least 12 characters, the role and the city. Use Lucknow for the default citizen jurisdiction. Enroll the private TOTP key in an authenticator using SHA1, six digits and 30-second intervals. Start with admin. An admin must verify each worker and authority applicant under Administration after operator provisioning. Critical approval requires another authority. Appeal restoration requires an admin who neither proposed nor approved the suspension. Local computer access is a trust boundary. The provision command can create an administrator and does not check external identity.

Use a new browser profile for each simultaneous identity. Review category before assignment. If capture GPS was denied, a reviewer must verify coordinates before a worker can provide evidence. Upload a distinct recent image within 50 metres. Confirm actual work independently. The application accepts device coordinates and file modification time as assertions. The optional map and directions links disclose the selected location to an external site when opened. Use only with permission. Rating opens after 24 hours. Disputes close after 14 days.

## Configuration and recovery

Node 26 and Python 3.12 were used locally. The launcher uses the existing sibling CivicLensAI_913_ULTIMATE_FINAL/.venv-cuda interpreter, the verified LeanKit913 folder and the civic-runtime library directory. All inference is on CPU. The default descriptor is HOG64. Use .\Start.ps1 -MobileNet for the optional SHA-verified MobileNetV3 Small descriptor. Keep a single descriptor configuration per deployment. Mixed descriptors require manual comparison. CIVIC_DATA, CIVIC_PORT and CIVIC_MODEL override local defaults. Missing classifier weights permit manual intake. The existing environments were reused.

Restore missing client dependencies from client/package-lock.json with npm ci --ignore-scripts. For the local crypto dependency use the same Python executable with -m pip install --target ..\civic-runtime cryptography==51.0.1 cffi==2.1.1 pycparser==3.12. Set TEMP, TMP, npm_config_cache and PIP_CACHE_DIR under the D drive first. qa/sbom.csv lists the npm lock entries and principal Python libraries. Keep the kit and signed-off research source at the documented paths. This checkout alone is not a standalone distribution.

Run .\Start.ps1 backup for a consistent SQLite snapshot in the local data directory. Protect the snapshot and matching vault.key separately. To restore, stop all writers, preserve the current data directory, place the snapshot as city.db and its original vault.key in a new private directory, set CIVIC_DATA to it and start the service. Verify login and counts. Never reuse stale WAL files. Schema setup is additive. No legacy MongoDB export was supplied or migrated. Do not point SQLite at an existing MongoDB data directory.

## Verification

- .\Start.ps1 test runs the disposable application tests.
- .\Start.ps1 browser uses Chrome and the existing V5 Playwright installation. It creates temporary identities, simulates GPS denial and offline recovery, then exercises all four portals. It advances only the fixture's resolution timestamp.
- Run server/restart_check.py from this directory with the same Python executable to exercise restoration and measure local readiness latency.
- Read qa/features.csv and qa/security.csv before deployment. Do not enable public traffic, connect official accounts or process personal records until independently reviewed.

## Known boundaries

This replaces the original startup path. The old Express controllers, React screens and model experiments are reference source, outside the active build. The archived client and server locks can be recovered from c7d5ec5. No remote was changed or pushed. The archived demo credentials were removed from the login screen. Treat any historical credentials as compromised and rotate before enabling providers.

The local app has no email verification, password recovery, verified district enrolment, independent six-category model, video pipeline, integrated street tiles, push/SMS delivery, live dispatch, valid predictive backtest, independent penetration assessment or production failover. Hindi covers navigation and primary reporting only. Local voice requires a supporting browser. No audio is uploaded. Offline storage on this device is opt-in and unencrypted. Signing out clears browser session tokens but retains pending offline reports by account. Reconnect before switching identities on a shared device. Sync needs a foreground browser. Escalation runs on authority dashboard reads. The inbox is local. No physical phone or actual civic deployment was tested.
