param(
  [string]$Profile = "dashform_marketing",
  [int]$Port = 19021,
  [string]$Token = "dashform_local_2026",
  [string]$BrowserProfile = "dashform-marketing",
  [bool]$VerifyXhsSession = $false,
  [string]$XhsCookieFile = "xhs_cookies.json",
  [bool]$VerifyCnSession = $false,
  [string]$CnPlatforms = "weibo,douban,zhihu",
  [string]$CnCookieFile = "cn_cookies.json"
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$openclaw = Join-Path $projectRoot ".openclaw_runtime\node_modules\.bin\openclaw.cmd"
if (-not (Test-Path $openclaw)) {
  $cmd = Get-Command openclaw.cmd -ErrorAction SilentlyContinue
  if (-not $cmd) { $cmd = Get-Command openclaw -ErrorAction SilentlyContinue }
  if ($cmd -and $cmd.Source) {
    $openclaw = $cmd.Source
  } else {
    throw "openclaw runtime missing: $openclaw and global openclaw not found"
  }
}
$configPath = Join-Path $HOME (".openclaw-{0}\openclaw.json" -f $Profile)
if (-not (Test-Path $configPath)) {
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $configPath) | Out-Null
  "{}" | Set-Content -Path $configPath -Encoding UTF8
}
try {
  $rawCfg = Get-Content -Path $configPath -Raw -ErrorAction SilentlyContinue
  $cfgObj = if ([string]::IsNullOrWhiteSpace($rawCfg)) { @{} } else { $rawCfg | ConvertFrom-Json -ErrorAction Stop }
  if ($null -eq $cfgObj) { $cfgObj = @{} }
  if ($cfgObj.browser -isnot [System.Collections.IDictionary]) { $cfgObj | Add-Member -NotePropertyName browser -NotePropertyValue @{} -Force }
  $cfgObj.browser.headless = $true
  $cfgObj | ConvertTo-Json -Depth 12 | Set-Content -Path $configPath -Encoding UTF8
} catch {
  throw "failed to enforce browser.headless=true in $configPath : $($_.Exception.Message)"
}
Write-Output "ISOLATED_OPENCLAW_MODE headless=true enforced_config=$configPath"

# Safety policy: XHS session verification is disabled by default to avoid triggering XHS flows.
if ($VerifyXhsSession) {
  Write-Warning "ISOLATED_OPENCLAW_XHS_VERIFY requested=true but forced skip by policy (xhs_disabled_by_policy)."
}
$VerifyXhsSession = $false
Write-Output "ISOLATED_OPENCLAW_XHS_VERIFY skipped=true reason=xhs_disabled_by_policy"

$openclawProfileDir = Join-Path -Path $HOME -ChildPath ".openclaw\browser\$BrowserProfile\user-data"
$legacyProfileDir = Join-Path $projectRoot (Join-Path ".openclaw_runtime\playwright_profiles" $BrowserProfile)
$runtimeProfileDir = if (Test-Path -LiteralPath $openclawProfileDir) { $openclawProfileDir } elseif (Test-Path -LiteralPath $legacyProfileDir) { $legacyProfileDir } else { $openclawProfileDir }
$runtimeProfileMissing = -not (Test-Path -LiteralPath $runtimeProfileDir)
if ($runtimeProfileMissing) {
  Write-Warning "browser profile '$BrowserProfile' missing; creating empty profile dir at $runtimeProfileDir. If login/session data is missing, run after gateway is ready: openclaw --profile $Profile browser --url ws://127.0.0.1:$Port --token $Token create-profile --name $BrowserProfile"
  New-Item -ItemType Directory -Force -Path $runtimeProfileDir | Out-Null
}

$assets = Join-Path ([Environment]::GetFolderPath("Desktop")) "BD_Live_Results\dashform_marketing_assets"
New-Item -ItemType Directory -Force -Path $assets | Out-Null
$runScript = Join-Path $assets ("run_openclaw_{0}_gateway.ps1" -f $Profile)
$pidFile = Join-Path $assets ("openclaw_{0}_gateway.pid" -f $Profile)

# Stop stale isolated processes for this profile/port only.
Get-CimInstance Win32_Process |
  Where-Object {
    ($_.Name -in @("node.exe", "cmd.exe")) -and
    ($_.ProcessId -ne $PID) -and
    ($_.CommandLine -match [Regex]::Escape($Profile) -or $_.CommandLine -match ("--port\s+{0}" -f $Port))
  } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

Start-Sleep -Seconds 2

if ($VerifyCnSession) {
  $cnRuntimeProfile = $runtimeProfileDir
  New-Item -ItemType Directory -Force -Path $cnRuntimeProfile | Out-Null
  $env:CN_COOKIE_FILE = $CnCookieFile
  Write-Output "ISOLATED_OPENCLAW_CN_VERIFY mode=headless-repair profile=$BrowserProfile platforms=$CnPlatforms"
  $cnArgs = @(
    "-u",
    "multi_platform_comment_collector.py",
    "--repair-login-session",
    "--platforms", $CnPlatforms,
    "--profile-dir", $cnRuntimeProfile,
    "--headless",
    "--login-result-file", "data/dispatch/cn_login_session_result.json"
  )
  $cnOutput = & python @cnArgs 2>&1
  $cnExit = $LASTEXITCODE
  foreach ($line in $cnOutput) {
    Write-Output $line
  }
  if ($cnExit -ne 0) {
    Write-Warning "headless cn session verify/repair exit=$cnExit; continue starting isolated openclaw gateway."
  }
} else {
  Write-Output "ISOLATED_OPENCLAW_CN_VERIFY skipped=true reason=VerifyCnSession:false"
}

$runner = @"
`$ErrorActionPreference='Stop'
Set-Location '$projectRoot'
`$env:OPENCLAW_CONFIG_PATH = '$configPath'
& '$openclaw' --profile $Profile --no-color --log-level error gateway run --allow-unconfigured --port $Port --bind loopback --auth token --token $Token --ws-log compact
"@
$runner | Set-Content -Path $runScript -Encoding UTF8

$proc = Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $runScript) -WindowStyle Hidden -PassThru
$proc.Id | Set-Content -Path $pidFile -Encoding ASCII

$maxWait = 30
$ready = $false
for ($i = 0; $i -lt $maxWait; $i++) {
  $listen = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
  if ($listen) { $ready = $true; break }
  Start-Sleep -Seconds 1
}

if (-not $ready) {
  throw "isolated gateway failed to listen on port $Port within ${maxWait}s"
}

$url = "ws://127.0.0.1:$Port"
try {
  $createProfileOutput = & $openclaw --profile $Profile browser --url $url --token $Token create-profile --name $BrowserProfile 2>&1
  $createProfileExit = $LASTEXITCODE
  if ($createProfileExit -ne 0) {
    Write-Warning "create-profile failed (exit=$createProfileExit). If the profile does not exist, run: openclaw --profile $Profile browser --url $url --token $Token create-profile --name $BrowserProfile"
    foreach ($line in $createProfileOutput) { Write-Output $line }
  }
} catch {
  # already exists is fine
}

try {
  & $openclaw --profile $Profile browser --url $url --token $Token --browser-profile $BrowserProfile stop 2>$null | Out-Null
} catch {
}

& $openclaw --profile $Profile browser --url $url --token $Token --browser-profile $BrowserProfile start --json
$statusJson = & $openclaw --profile $Profile browser --url $url --token $Token --browser-profile $BrowserProfile --json status
$statusObj = $null
try {
  $statusObj = $statusJson | ConvertFrom-Json -ErrorAction Stop
} catch {
}
$headlessVal = $null
if ($statusObj -and $statusObj.PSObject.Properties.Name -contains "headless") {
  $headlessVal = $statusObj.headless
}
Write-Output "ISOLATED_OPENCLAW_READY profile=$Profile port=$Port browser=$BrowserProfile pid=$($proc.Id)"
Write-Output "ISOLATED_OPENCLAW_BROWSER headless=$headlessVal config=$configPath"

