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

Install [64-bit Python 3.12 with the Windows launcher](https://www.python.org/downloads/release/python-31210/) and a current [NVIDIA driver](https://www.nvidia.com/en-us/drivers/) for CUDA 12.6. Allow 20 GB free before a fresh installation. The first invocation creates a local Python environment and fetches the required resources. To reuse a compatible environment set CIVIC_PYTHON to its absolute python.exe path.

| Command | Result |
| --- | --- |
| `.\civic.ps1 research` | Local six-category suggestions with citizen confirmation. Downloads verified CLIP and MobileCLIP resources. |
| `.\civic.ps1 train` | Downloads and verifies the [training archive](datasets/README.md) and both backbones. Trains MobileNetV3 and EfficientNet-B0 heads on CUDA. No app or database required. |

Choose research mode instead of run at startup only for permitted noncommercial scientific research under the [Apple terms](classifier_v3/Apple.license). Product development is excluded. See also the [OpenAI license](classifier_v3/OpenAI.license). Stop the demo servers before switching modes. If PowerShell script execution is restricted, use a process-scoped invocation such as `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\civic.ps1 run` for the locally cloned script.

Training writes checkpoints, split assignments and benchmark.json to a new timestamped folder under .local/runs. It leaves the bundled advisor untouched. The five supervised labels are pothole, garbage, open manhole, infrastructure damage and background. Streetlight damage and water leaks use provisional references. The development split is image-based and does not establish independent accuracy. Always check the suggestion.

## Repository guide

- [client](client) contains the React UI and [server](server) contains the API, authentication and complaint workflows.
- [vision_trial](vision_trial) contains the local demo launcher, inference code, example images and training entry point.
- [resources.py](resources.py) pins upstream resources and checks SHA-256 before use.
- [Original hackathon snapshot](https://github.com/ShyamMohanvis/CIVIC-LENS-AI/tree/hackathon-mvp-2436) preserves the older experiments, QA scripts and historical results.
