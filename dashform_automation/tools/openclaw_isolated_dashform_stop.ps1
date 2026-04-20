param(
  [string]$Profile = "dashform_marketing",
  [int]$Port = 19021
)

$ErrorActionPreference = "SilentlyContinue"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$assets = Join-Path ([Environment]::GetFolderPath("Desktop")) "BD_Live_Results\dashform_marketing_assets"
$pidFile = Join-Path $assets ("openclaw_{0}_gateway.pid" -f $Profile)

if (Test-Path $pidFile) {
  $pidValue = Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($pidValue -and ($pidValue -as [int])) {
    Stop-Process -Id ([int]$pidValue) -Force -ErrorAction SilentlyContinue
  }
  Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
}

Get-CimInstance Win32_Process |
  Where-Object {
    ($_.Name -in @("node.exe", "cmd.exe")) -and
    ($_.ProcessId -ne $PID) -and
    ($_.CommandLine -match [Regex]::Escape($Profile) -or $_.CommandLine -match ("--port\s+{0}" -f $Port))
  } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

$listen = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
if ($listen) {
  foreach ($x in $listen) { Stop-Process -Id $x.OwningProcess -Force -ErrorAction SilentlyContinue }
}

Write-Output "ISOLATED_OPENCLAW_STOPPED profile=$Profile port=$Port"
