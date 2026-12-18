param([ValidateSet('Refresh','Acquire','Validate','Review')][string]$Mode='Refresh')
$ErrorActionPreference='Stop'
if((Get-PSDrive D).Free -lt 11100000000 -or $PSScriptRoot -ne 'D:\Model\CivicLensDataset'){throw 'Dataset path or disk reserve'}
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$env:PYTHONIOENCODING='utf-8'
$env:TEMP=$env:TMP=$env:CUDA_CACHE_PATH=$env:TORCH_HOME=$env:HF_HOME=$PSScriptRoot
$env:HF_HUB_OFFLINE='1'
$repo='D:\civic lens ai\CivicLensAI'
$env:PYTHONPATH="$repo\classifier_v2\runtime;$repo\classifier_v3\lib;$repo\vision_trial"
$py='D:\civic lens ai\CivicLensAI_913_ULTIMATE_FINAL\.venv-cuda\Scripts\python.exe'
function Invoke-DatasetStage([string]$File) {
    if((Get-PSDrive D).Free -lt 11100000000){throw 'Disk reserve'}
    & $py -u $File
    if($LASTEXITCODE -ne 0){ throw "Failed $File" }
}
Push-Location $PSScriptRoot
try {
 if($Mode -eq 'Acquire'){
    foreach($step in 'focus.py','broken.py','covers.py','get_structures.py','taco_fetch.py'){Invoke-DatasetStage $step}
 }
 if($Mode -in 'Acquire','Refresh'){
    foreach($step in 'prepare.py','embed.py','screen.py'){Invoke-DatasetStage $step}
 }
 if($Mode -ne 'Validate'){Invoke-DatasetStage 'export.py'}
 Invoke-DatasetStage 'supplement.py'
 if($Mode -ne 'Validate'){Invoke-DatasetStage 'rank.py';Invoke-DatasetStage 'assist_export.py'}
 Invoke-DatasetStage 'checks.py'
 Get-Content category_distribution.json
} finally {Pop-Location}

