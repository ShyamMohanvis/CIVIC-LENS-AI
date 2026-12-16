$ErrorActionPreference='Stop'
$backend=(Get-NetTCPConnection -State Listen -LocalPort 5074).OwningProcess
$processes=Get-CimInstance Win32_Process -Filter "Name='python.exe'"|Where-Object CommandLine -match 'worker.py'
$wrapper=$processes|Where-Object ParentProcessId -eq $backend
$leaf=$processes|Where-Object ParentProcessId -eq $wrapper.ProcessId
if(!$wrapper -or !$leaf -or $wrapper.CommandLine -notlike '*CivicLensAI_913_ULTIMATE_FINAL*'){throw 'Unexpected worker'}
Stop-Process -Id $leaf.ProcessId
Start-Sleep 1
for($i=0;$i -lt 110;$i++){
 $status=(Invoke-RestMethod http://127.0.0.1:5074/health).visionTrial
 if($status -eq 'ready'){return}
 Start-Sleep 1
}
throw 'Trial failed to restart'
