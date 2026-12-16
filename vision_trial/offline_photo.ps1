param([Parameter(Mandatory=$true)][string]$Photo)
$ErrorActionPreference='Stop'
$inputPhoto=(Resolve-Path -LiteralPath $Photo).Path
Push-Location $PSScriptRoot
try {
 if((Get-PSDrive D).Free -lt 10GB){throw 'D: reserve'}
 $env:PYTHONPATH="$PWD/../classifier_v2/runtime;$PWD/../classifier_v3/lib;$PWD/../../Orig913/lib"
 $env:TEMP=$env:TMP=$PWD.Path
 $env:PYTHONDONTWRITEBYTECODE='1'
 $env:HF_HOME="$PWD/../classifier_v3/hf"
 $env:HF_HUB_OFFLINE='1'
 $env:HF_HUB_DISABLE_TELEMETRY='1'
 $env:YOLO_CONFIG_DIR="$PWD/detectors/config"
 $env:YOLO_AUTOINSTALL='false'
 $env:CUDA_CACHE_PATH="$PWD/cuda"
 $env:TORCH_HOME="$PWD/../../torch-cache"
 & "../../CivicLensAI_913_ULTIMATE_FINAL/.venv-cuda/Scripts/python.exe" offline_photo.py $inputPhoto
 if($LASTEXITCODE -ne 0){throw 'Manual fallback. Offline inference failed.'}
} finally {Pop-Location}
