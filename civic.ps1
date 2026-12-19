param([ValidateSet('run','manual','research','train','stop')][string]$Mode='run')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if ($Mode -eq 'stop') {
    foreach ($name in 'preview','api') {
        $file=Join-Path $PSScriptRoot ".local/$name.json"
        if (!(Test-Path $file)) { continue }
        $saved=Get-Content $file -Raw | ConvertFrom-Json
        $process=Get-Process -Id $saved.id -ErrorAction SilentlyContinue
        if ($process -and $process.ProcessName -eq 'node' -and $process.StartTime.ToFileTimeUtc().ToString() -eq $saved.started) {
            Stop-Process -InputObject $process
            $process.WaitForExit(5000) | Out-Null
        }
        Remove-Item -LiteralPath $file
    }
    return
}
if ($PWD.Drive.Name -ne 'D' -or (Get-PSDrive D).Free -lt 11000000000) {throw 'Use D: with 11 GB free.'}
$localDir=Join-Path $PSScriptRoot '.local'
New-Item -ItemType Directory -Force $localDir | Out-Null
$env:TEMP=$env:TMP=$localDir
$env:NODE_COMPILE_CACHE="$localDir/node-cache"
$env:npm_config_cache="$localDir/npm"
$env:CUDA_CACHE_PATH="$localDir/cuda"
$env:TORCH_HOME="$localDir/torch"
$env:HF_HOME="$localDir/hf"
function Invoke-CheckedCommand($Program, [string[]]$Options) {
    & $Program @Options
    if ($LASTEXITCODE) {throw "$Program failed with code $LASTEXITCODE"}
}
try {
if ($Mode -ne 'manual') {
    $python=$env:CIVIC_PYTHON
    if (!$python) {
        $python="$localDir/venv/Scripts/python.exe"
        if (!(Test-Path $python)) {
            if ((Get-PSDrive D).Free -lt 19000000000) {throw 'Allow 19 GB free for new CUDA setup or set CIVIC_PYTHON to an existing environment.'}
            Invoke-CheckedCommand py.exe @('-3.12','-m','venv',"$localDir/venv")
        }
    }
    if (!(Test-Path $python)) {throw "Python missing at $python"}
    if ($python -eq "$localDir/venv/Scripts/python.exe") {
        $stamp="$localDir/deps-v2"
        $signature=((Get-FileHash requirements.txt,setup_cuda.py).Hash -join '-')
        if (!(Test-Path $stamp) -or (Get-Content $stamp -Raw).Trim() -ne $signature -or !(Test-Path "$localDir/venv/Lib/site-packages/torch/__init__.py")) {
            Invoke-CheckedCommand $python @('setup_cuda.py')
            Set-Content $stamp $signature
        }
    }
    Invoke-CheckedCommand $python @('resources.py',$Mode)
    if ($Mode -eq 'train') {
        Invoke-CheckedCommand $python @('vision_trial/mvp_train.py')
        return
    }
}
} catch {
    if ($Mode -ne 'run') {throw}
    Write-Warning "Automatic suggestions unavailable. Continuing with manual selection. $($_.Exception.Message)"
    $Mode='manual'
}
foreach ($folder in 'server','client') {
    $lock=(Get-FileHash "$folder/package-lock.json").Hash
    $stamp="$folder/node_modules/.civic-lock"
    if (!(Test-Path $stamp) -or (Get-Content $stamp -Raw).Trim() -ne $lock) {
        Invoke-CheckedCommand npm.cmd @('--prefix',$folder,'ci','--no-audit','--no-fund')
        Set-Content $stamp $lock
    }
}
$env:CIVIC_LOCAL_MODE=$Mode
& ./vision_trial/start.ps1
Write-Output 'Open http://localhost:5174/register'
