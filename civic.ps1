param([ValidateSet('run','research','train')][string]$Mode='run')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if ($PWD.Drive.Name -ne 'D' -or (Get-PSDrive D).Free -lt 11000000000) {throw 'Use D: with 11 GB free.'}
$localDir=Join-Path $PSScriptRoot '.local'
New-Item -ItemType Directory -Force $localDir | Out-Null
$env:TEMP=$env:TMP=$localDir
$env:npm_config_cache="$localDir/npm"
$env:CUDA_CACHE_PATH="$localDir/cuda"
$env:TORCH_HOME="$localDir/torch"
$env:HF_HOME="$localDir/hf"
function Invoke-CheckedCommand($Program, [string[]]$Options) {
    & $Program @Options
    if ($LASTEXITCODE) {throw "$Program failed with code $LASTEXITCODE"}
}
if ($Mode -ne 'run') {
    if (!$env:CIVIC_PYTHON) {
        $env:CIVIC_PYTHON="$localDir/venv/Scripts/python.exe"
        if (!(Test-Path $env:CIVIC_PYTHON)) {
            if ((Get-PSDrive D).Free -lt 20000000000) {throw 'Allow 20 GB free for new CUDA setup or set CIVIC_PYTHON to an existing environment.'}
            Invoke-CheckedCommand py.exe @('-3.12','-m','venv',"$localDir/venv")
        }
    }
    $python=$env:CIVIC_PYTHON
    if (!(Test-Path $python)) {throw "Python missing at $python"}
    if ($python -eq "$localDir/venv/Scripts/python.exe" -and !(Test-Path "$localDir/deps-v1")) {
        Invoke-CheckedCommand $python @('-m','pip','install','--no-cache-dir','--index-url','https://download.pytorch.org/whl/cu126','torch==2.7.1','torchvision==0.22.1')
        Invoke-CheckedCommand $python @('-m','pip','install','--no-cache-dir','-r','requirements.txt')
        New-Item -ItemType File "$localDir/deps-v1" | Out-Null
    }
    Invoke-CheckedCommand $python @('resources.py',$Mode)
    if ($Mode -eq 'train') {
        Invoke-CheckedCommand $python @('vision_trial/mvp_train.py')
        return
    }
}
foreach ($folder in 'server','client') {
    if (!(Test-Path "$folder/node_modules")) {
        Invoke-CheckedCommand npm.cmd @('--prefix',$folder,'ci','--no-audit','--no-fund')
    }
}
$env:CIVIC_LOCAL_MODE=$Mode
& ./vision_trial/hackathon.ps1
