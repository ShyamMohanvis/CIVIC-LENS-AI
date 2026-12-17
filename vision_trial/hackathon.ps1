param([switch]$EnrollAdmin)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    & .\start.ps1
    node.exe hackSeed.cjs
    if($LASTEXITCODE){throw 'Demo seed failed'}
    Copy-Item -LiteralPath demo.html -Destination build/demo.html -Force
    if((Invoke-WebRequest http://localhost:5174/demo.html -UseBasicParsing).Content -notmatch 'Hackathon'){throw 'Demo page unavailable'}
    if($EnrollAdmin){
        node.exe hackEnroll.cjs
        if($LASTEXITCODE){throw 'Run enrollment in a private interactive PowerShell terminal'}
    }
    Write-Output 'Open http://localhost:5174/demo.html'
} finally {Pop-Location}
