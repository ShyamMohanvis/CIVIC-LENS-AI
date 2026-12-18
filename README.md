# Civic Lens AI

Report a civic problem, confirm its category and location, then track the repair. This Windows demo uses a local MongoDB database. Emergency dispatch is simulated.

## Start locally

Install [Git](https://git-scm.com/downloads/win), [Node.js 22.12+](https://nodejs.org/en/download) with npm and [MongoDB Community](https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-windows/) as a running Windows service. Use PowerShell on D: with at least 11 GB free. No API keys or .env file are needed for the demo.

~~~powershell
Set-Location D:\
git clone --depth 1 https://github.com/ShyamMohanvis/CIVIC-LENS-AI.git
Set-Location CIVIC-LENS-AI
.\civic.ps1 run
~~~

Open [Civic Lens](http://localhost:5174/demo.html). Register with demo details, upload a photo from [demo-photos](vision_trial/hack/demo-photos), choose the category, allow GPS and submit. Track CL-AF4DB0B0 for an example. The six sample records are inserted once in civic_clip_trial. The API runs at http://127.0.0.1:5074/health. Sessions expire on server restart.

The default mode uses manual category selection. For staff accounts run the following in a private terminal, keeping the password and authenticator key private. Other roles include MUNICIPAL_ADMIN and STATE_ADMIN.

~~~powershell
node vision_trial/hackEnroll.cjs MUNICIPAL_OPERATOR
~~~

## AI and training

Install [64-bit Python 3.12 with the Windows launcher](https://www.python.org/downloads/release/python-31210/) and a current [NVIDIA driver](https://www.nvidia.com/en-us/drivers/) for CUDA 12.6. Allow at least 19 GB free before a fresh installation. Large downloads resume on rerun and are checked against pinned SHA-256 digests. The first invocation creates a local Python environment and fetches the required resources. To reuse a compatible environment set CIVIC_PYTHON to its absolute python.exe path.

| Command | Result |
| --- | --- |
| `.\civic.ps1 research` | Local six-category suggestions with citizen confirmation. Downloads verified CLIP and MobileCLIP resources. |
| `.\civic.ps1 train` | Downloads and verifies the [training archive](datasets/README.md) and both backbones. Trains MobileNetV3 and EfficientNet-B0 heads on CUDA. No app or database required. |

Choose research mode instead of run at startup only for permitted noncommercial scientific research under the [Apple terms](classifier_v3/Apple.license). Product development is excluded. See also the [OpenAI license](classifier_v3/OpenAI.license). Run `.\civic.ps1 stop` before switching modes. This stops the two servers launched by this checkout and leaves MongoDB running. If PowerShell script execution is restricted, use a process-scoped invocation such as `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\civic.ps1 run` for the locally cloned script.

Training writes checkpoints, split assignments and benchmark.json to a new timestamped folder under .local/runs. It leaves the bundled advisor untouched. The five supervised labels are pothole, garbage, open manhole, infrastructure damage and background. Streetlight damage and water leaks use provisional references. The development split is image-based and does not establish independent accuracy. Always check the suggestion.

## Verify a local checkout

After starting a mode, run the matching browser test from the repository root. These checks use installed Google Chrome and a simulated mobile viewport with simulated GPS. The browser uploads the bundled demo images to the real local API, checks rejection of a corrupted upload and exercises manual correction. No report is submitted to the demo database.

~~~powershell
npm.cmd --prefix tests ci --no-audit --no-fund --cache .local/npm
node tests/smoke.cjs run
.\civic.ps1 stop
.\civic.ps1 research
node tests/smoke.cjs research
~~~

Run `node tests/workflow.cjs` after installing the server dependencies to check citizen authentication, complaint submission and retries, tracking, duplicate hints, staff MFA and assignment races. It starts a separate loopback API on 5097 using a randomly named test database, then drops only that database. Keep this port free. A demo pass is a regression check on known examples, not a measurement of generalization.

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
