param(
  [string]$Profile = "dashform_marketing",
  [int]$Port = 19021,
  [string]$Token = "dashform_local_2026",
  [string]$BrowserProfile = "dashform-marketing"
)

$ErrorActionPreference = "SilentlyContinue"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$openclaw = Join-Path $projectRoot ".openclaw_runtime\node_modules\.bin\openclaw.cmd"
$cmd = Get-Command openclaw.cmd -ErrorAction SilentlyContinue
if (-not $cmd) { $cmd = Get-Command openclaw -ErrorAction SilentlyContinue }
if (!(Test-Path $openclaw) -and $cmd -and $cmd.Source) {
  $openclaw = $cmd.Source
}
$url = "ws://127.0.0.1:$Port"

$listen = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
if ($listen) {
  "LISTEN: port $Port"
  $listen | Select-Object LocalAddress, LocalPort, OwningProcess, State | Format-Table -AutoSize
} else {
  "LISTEN: none on $Port"
}

"PROCESSES:"
Get-CimInstance Win32_Process |
  Where-Object {
    ($_.Name -in @("node.exe", "cmd.exe", "powershell.exe")) -and
    ($_.CommandLine -match [Regex]::Escape($Profile) -or $_.CommandLine -match ("--port\s+{0}" -f $Port))
  } |
  Select-Object ProcessId, Name, CommandLine |
  Format-Table -Wrap -AutoSize

if (Test-Path $openclaw) {
  "BROWSER_PROFILES:"
  & $openclaw --profile $Profile browser --url $url --token $Token profiles --json
  "BROWSER_STATUS:"
  & $openclaw --profile $Profile browser --url $url --token $Token --browser-profile $BrowserProfile --json status
}
