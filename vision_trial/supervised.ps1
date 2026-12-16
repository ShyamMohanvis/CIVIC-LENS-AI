param([ValidateSet('test','review','freeze','score','replay','suite','baseline','expanded')][string]$Action='test')
$ErrorActionPreference='Stop'
if([IO.Path]::GetPathRoot($PSScriptRoot) -ne 'D:\' -or (Get-PSDrive D).Free -lt (10GB+256MB)){throw 'D drive reserve'}
$py=Join-Path $PSScriptRoot '../../CivicLensAI_913_ULTIMATE_FINAL/.venv-cuda/Scripts/python.exe'
$env:HF_HUB_OFFLINE='1'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
$env:TEMP=$env:TMP=$PSScriptRoot
$env:TORCH_HOME=Join-Path $PSScriptRoot '../../torch-cache'
$env:HF_HOME=Join-Path $PSScriptRoot '../classifier_v3/hf'
$env:CUDA_CACHE_PATH=Join-Path $PSScriptRoot 'cuda'
$env:PYTHONPATH="$PSScriptRoot/../classifier_v2/runtime;$PSScriptRoot/../classifier_v3/lib"
Push-Location $PSScriptRoot
try {
    switch($Action){
        'test'     { & $py test_supervised.py }
        'review'   { & $py supervised_review.py prepare }
        'freeze'   { & $py supervised_review.py freeze }
        'score'    { & $py supervised_review.py score }
        'replay'   { & $py replay_supervised.py }
        'suite'    { & $py final_suite.py ("supervised_check_"+(Get-Date -Format yyyyMMdd_HHmmss)) }
        'baseline' { & $py train_supervised.py }
        'expanded' { & $py train_supervised.py --expanded }
    }
    if($LASTEXITCODE -ne 0){throw "Step failed or blocked ($Action)"}
} finally { Pop-Location }
