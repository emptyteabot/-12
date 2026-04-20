$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$logs = Join-Path $root 'logs'
$desk = Join-Path $env:USERPROFILE 'Desktop\Dashform_24h_Live'
$dashHtml = Join-Path $env:USERPROFILE 'Desktop\Dashform_CLI_24h_Live.html'

$pidFiles = @('dm24h_line_a.pid','dm24h_line_b.pid','dm24h_radar.pid','dm24h_queue.pid','dm24h_assets.pid','dm24h_backfill.pid')
$rows = @()
foreach ($f in $pidFiles) {
  $p = Join-Path $logs $f
  if (!(Test-Path $p)) {
    $rows += [PSCustomObject]@{ process = $f; pid = ''; alive = $false }
    continue
  }
  $idVal = (Get-Content $p -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
  $alive = $false
  if ($idVal -match '^[0-9]+$') { $alive = [bool](Get-Process -Id ([int]$idVal) -ErrorAction SilentlyContinue) }
  $rows += [PSCustomObject]@{ process = $f; pid = $idVal; alive = $alive }
}

Write-Output '=== Dashform 24h Processes ==='
$rows | Format-Table -AutoSize
Write-Output ''
Write-Output '=== Isolated Gateway ==='
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\openclaw_isolated_dashform_status.ps1')

Write-Output ''
Write-Output '=== Key Artifacts ==='
$targets = @(
  (Join-Path $root 'data\openclaw_iso\line_a\openclaw_leads_latest.json'),
  (Join-Path $root 'data\openclaw_iso\line_b\openclaw_leads_latest.json'),
  (Join-Path $root 'data\openclaw_iso\radar_reddit\openclaw_leads_latest.json'),
  (Join-Path $root 'data\openclaw_iso\line_a_scheduler_heartbeat.json'),
  (Join-Path $root 'data\openclaw_iso\line_b_scheduler_heartbeat.json'),
  (Join-Path $root 'data\openclaw_iso\radar_reddit_scheduler_heartbeat.json'),
  (Join-Path $root 'data\openclaw_iso\reddit_emergency_backfill_heartbeat.json'),
  (Join-Path $root 'data\openclaw_iso\dashform_assets_loop_heartbeat.json'),
  (Join-Path $desk 'gtm_execution_queue_latest.csv'),
  (Join-Path $desk 'gtm_execution_queue_latest.json'),
  (Join-Path $desk 'gtm_execution_brief.md'),
  (Join-Path $desk 'gtm_reddit_long_tail_queue.md'),
  (Join-Path $desk 'live_leads_latest.json'),
  (Join-Path $desk 'live_kpi.json'),
  $dashHtml,
  (Join-Path $desk 'dashform_cli_marketing_snapshot.md')
)
foreach ($t in $targets) {
  if (Test-Path $t) {
    $item = Get-Item $t
    Write-Output ("OK  | {0} | {1} | {2} bytes" -f $item.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'), $item.FullName, $item.Length)
  } else {
    Write-Output ("MISS| {0}" -f $t)
  }
}
