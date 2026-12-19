$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
if ([IO.Path]::GetPathRoot($repo) -ne 'D:\' -or (Get-PSDrive D).Free -lt 11000000000) { throw 'Trial requires D: and at least 11 GB free before startup.' }
$env:TEMP=$env:TMP=$PSScriptRoot
$env:npm_config_cache=Join-Path $PSScriptRoot 'npm-cache'
$env:VITE_CIVIC_TRIAL='true'
$env:VITE_API_URL='http://127.0.0.1:5074'
function Save-DemoProcess($name,$process) {
    $dir=Join-Path $repo '.local'
    New-Item -ItemType Directory -Force $dir | Out-Null
    @{id=$process.Id;started=$process.StartTime.ToFileTimeUtc().ToString()} | ConvertTo-Json | Set-Content "$dir/$name.json"
}
function Read-TrialStatus {
    try { (Invoke-RestMethod -Uri 'http://127.0.0.1:5074/health' -TimeoutSec 2).visionTrial } catch { 'offline' }
}
$expected=if ($env:CIVIC_LOCAL_MODE -eq 'manual') {'disabled'} else {'ready'}
$backend=Read-TrialStatus
if ($backend -ne 'offline' -and (Invoke-RestMethod http://127.0.0.1:5074/health).visionMode -ne $env:CIVIC_LOCAL_MODE) {
    throw 'Another mode is active. Run .\civic.ps1 stop before switching modes.'
}
if ($backend -ne 'offline' -and $backend -ne $expected -and $backend -ne 'warming') {throw 'A different mode is running. Stop the previous demo first.'}
if ($backend -eq 'offline') {
    if (Get-NetTCPConnection -LocalPort 5074 -State Listen -ErrorAction SilentlyContinue) {throw 'Port 5074 is occupied.'}
    $worker=Start-Process node.exe -ArgumentList 'vision_trial/launch.cjs' -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$PSScriptRoot/start.log" -RedirectStandardError "$PSScriptRoot/start.err"
    Save-DemoProcess api $worker
}
for($i=0;$i -lt 100;$i++){
    if($worker -and $worker.HasExited){ throw 'Trial failed to start. Check start.err and MongoDB.' }
    $state=Read-TrialStatus
    if($state -eq $expected -or ($state -eq 'unavailable' -and $env:CIVIC_LOCAL_MODE -eq 'run')){break}
    Start-Sleep -Seconds 1
}
if((Read-TrialStatus) -ne $expected){
    if ($env:CIVIC_LOCAL_MODE -ne 'run' -or (Read-TrialStatus) -eq 'offline') {throw 'Trial worker unavailable. Check logs.'}
    Write-Warning 'AI unavailable. Manual category selection is available.'
}
if (!(Get-NetTCPConnection -LocalPort 5174 -State Listen -ErrorAction SilentlyContinue)){
    Push-Location $repo
    try {
        npm.cmd --prefix client run build -- --outDir ../vision_trial/build --emptyOutDir
        if($LASTEXITCODE){throw 'Trial build failed'}
        $preview=Start-Process node.exe -PassThru -ArgumentList 'node_modules/vite/bin/vite.js','preview','--outDir','../vision_trial/build','--host','localhost','--port','5174','--strictPort' -WorkingDirectory "$repo/client" -WindowStyle Hidden -RedirectStandardOutput "$PSScriptRoot/preview.log" -RedirectStandardError "$PSScriptRoot/preview.err"
        Save-DemoProcess preview $preview
    } finally {Pop-Location}
}
for($i=0;$i -lt 20;$i++){
    try {
        $response=Invoke-WebRequest 'http://localhost:5174/register' -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200 -and $response.Content -match '/assets/index-'){
            Write-Output 'Ready http://localhost:5174/register'
            return
        }
    } catch {}
    Start-Sleep -Milliseconds 500
}
throw 'Trial frontend unavailable or unexpected service on port 5174.'
