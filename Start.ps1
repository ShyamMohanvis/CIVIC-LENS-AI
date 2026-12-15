param([ValidateSet('serve','provision','backup','test','browser')][string]$Mode='serve',[switch]$MobileNet)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$parent=Split-Path $PSScriptRoot
$env:TMP=$env:TEMP="$PSScriptRoot\data\tmp"
New-Item -ItemType Directory -Force $env:TEMP|Out-Null
$env:TORCH_HOME="$parent\civic-runtime\torch"
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf8'
$env:OPENBLAS_NUM_THREADS=$env:OMP_NUM_THREADS='1'
$env:npm_config_cache="$parent\npm-cache"
$env:CIVIC_MOBILE=if($MobileNet){'1'}else{'0'}
$py="$parent\CivicLensAI_913_ULTIMATE_FINAL\.venv-cuda\Scripts\python.exe"
if (!(Test-Path $py)){throw 'See LOCAL.md for the required Python environment.'}
if ($Mode -in 'serve','browser'){
 Push-Location client
 try {
  if (!(Test-Path node_modules/vite)){npm.cmd ci --ignore-scripts --no-audit --no-fund;if($LASTEXITCODE){throw 'npm ci failed'}}
  npm.cmd run build
  if($LASTEXITCODE){throw 'Frontend build failed'}
 }finally{Pop-Location}
}
switch($Mode){
 'test' {& $py server/check.py}
 'browser' {& $py server/browser_check.py}
 default {& $py server/local.py $Mode}
}
exit $LASTEXITCODE
