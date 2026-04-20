$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$logs = Join-Path $root 'logs'

function StopPid($f){
  $p = Join-Path $logs $f
  if (!(Test-Path $p)) { return }
  $id = (Get-Content $p -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
  if ($id -match '^[0-9]+$') {
    Stop-Process -Id ([int]$id) -Force -ErrorAction SilentlyContinue
    Write-Output "stopped $f => $id"
  }
}

function StopByScript($scriptName){
  Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      $_.Name -eq 'python.exe' -and
      $_.CommandLine -like "*$scriptName*" -and
      $_.CommandLine -like "*LeadPulse*"
    } |
    ForEach-Object {
      Stop-Process -Id ([int]$_.ProcessId) -Force -ErrorAction SilentlyContinue
      Write-Output "stopped script $scriptName => $($_.ProcessId)"
    }
}

'dm24h_line_a.pid','dm24h_line_b.pid','dm24h_radar.pid','dm24h_queue.pid','dm24h_assets.pid','dm24h_backfill.pid' | ForEach-Object { StopPid $_ }
'openclaw_halfday_scheduler.py','openclaw_lead_acquisition_v2.py','gtm_execution_queue.py','dashform_cli_marketing_loop.py','reddit_emergency_backfill.py' | ForEach-Object { StopByScript $_ }

$isoStop = Join-Path $root 'tools\openclaw_isolated_dashform_stop.ps1'
if (Test-Path $isoStop) {
  & powershell -NoProfile -ExecutionPolicy Bypass -File $isoStop | Out-Host
}

Write-Output 'Dashform isolated 24h stack stopped.'
