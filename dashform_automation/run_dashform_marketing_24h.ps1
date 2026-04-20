$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$logs = Join-Path $root 'logs'; New-Item -ItemType Directory -Force -Path $logs | Out-Null
$desk = Join-Path $env:USERPROFILE 'Desktop\Dashform_24h_Live'; New-Item -ItemType Directory -Force -Path $desk | Out-Null
$dashHtml = Join-Path $env:USERPROFILE 'Desktop\Dashform_CLI_24h_Live.html'

$openclawBin = ''
$cmd = Get-Command openclaw.cmd -ErrorAction SilentlyContinue
if (-not $cmd) { $cmd = Get-Command openclaw -ErrorAction SilentlyContinue }
if ($cmd -and $cmd.Source) {
  $openclawBin = $cmd.Source
} else {
  $localOpenclaw = Join-Path $root '.openclaw_runtime\node_modules\.bin\openclaw.cmd'
  if (Test-Path $localOpenclaw) {
    $openclawBin = $localOpenclaw
  } else {
    throw "openclaw runtime missing: $localOpenclaw and global openclaw not found"
  }
}
$py = (Get-Command python -ErrorAction Stop).Source

& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\openclaw_isolated_dashform_start.ps1') -Profile 'dashform_marketing' -Port 19021 -Token 'dashform_local_2026' -BrowserProfile 'dashform-marketing' | Out-Host

$env:OPENCLAW_BIN = $openclawBin
$env:OPENCLAW_CONFIG_PATH = Join-Path $env:USERPROFILE '.openclaw-dashform_marketing\openclaw.json'
$env:OPENCLAW_PROFILE = 'dashform_marketing'
$env:OPENCLAW_GATEWAY_URL = 'ws://127.0.0.1:19021'
$env:OPENCLAW_GATEWAY_TOKEN = 'dashform_local_2026'
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'

function StopPid($f){$p=Join-Path $logs $f; if(Test-Path $p){$id=(Get-Content $p|Select-Object -First 1); if($id -match '^[0-9]+$'){Stop-Process -Id ([int]$id) -Force -ErrorAction SilentlyContinue}}}
function StartTask($name,$arg,$pidFile,$out,$err){$pr=Start-Process -FilePath $py -ArgumentList $arg -WorkingDirectory $root -RedirectStandardOutput (Join-Path $logs $out) -RedirectStandardError (Join-Path $logs $err) -PassThru -WindowStyle Hidden; Set-Content (Join-Path $logs $pidFile) $pr.Id -Encoding ASCII; [PSCustomObject]@{name=$name;pid=$pr.Id}}
function StopByScript($scriptName){
  Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      $_.Name -eq 'python.exe' -and
      $_.CommandLine -like "*$scriptName*" -and
      $_.CommandLine -like "*LeadPulse*"
    } |
    ForEach-Object {
      Stop-Process -Id ([int]$_.ProcessId) -Force -ErrorAction SilentlyContinue
    }
}

'dm24h_line_a.pid','dm24h_line_b.pid','dm24h_radar.pid','dm24h_queue.pid','dm24h_assets.pid','dm24h_backfill.pid' | ForEach-Object { StopPid $_ }
'openclaw_halfday_scheduler.py','openclaw_lead_acquisition_v2.py','gtm_execution_queue.py','dashform_cli_marketing_loop.py','reddit_emergency_backfill.py' | ForEach-Object { StopByScript $_ }

$res=@()
$res += StartTask 'line_a' '-u tools/openclaw_halfday_scheduler.py --loop --interval-hours 0.5 --platforms reddit --keywords "subreddit:AgencyOwners bad leads,subreddit:AgencyOwners lead quality,subreddit:Entrepreneur client intake,subreddit:smallbusiness lead qualification,subreddit:marketingagency client intake,subreddit:SaaS typeform alternative,subreddit:SaaS lead qualification" --max-posts-per-keyword 8 --max-comments-per-post 30 --profile-checks-per-post 0 --browser-profile dashform-marketing --out-dir data/openclaw_iso/line_a --access-db data/openclaw_iso/access_control_line_a.db --video-cooldown-minutes 90 --user-cooldown-minutes 45 --platform-timeout-sec 480 --global-timeout-sec 900 --acquire-timeout-sec 1200 --heartbeat-path data/openclaw_iso/line_a_scheduler_heartbeat.json' 'dm24h_line_a.pid' 'dm24h_line_a_out.log' 'dm24h_line_a_err.log'
Start-Sleep -Seconds 35
$res += StartTask 'line_b' '-u tools/openclaw_halfday_scheduler.py --loop --interval-hours 0.5 --platforms reddit --keywords "subreddit:AutoGPT agent form automation,subreddit:LangChain playwright failing,subreddit:ClaudeAI structured data,subreddit:ChatGPTCoding agent form automation,subreddit:AI_Agents cli forms,subreddit:webdev form api,subreddit:SaaS typeform alternative" --max-posts-per-keyword 8 --max-comments-per-post 30 --profile-checks-per-post 0 --browser-profile dashform-marketing --out-dir data/openclaw_iso/line_b --access-db data/openclaw_iso/access_control_line_b.db --video-cooldown-minutes 90 --user-cooldown-minutes 45 --platform-timeout-sec 480 --global-timeout-sec 900 --acquire-timeout-sec 1200 --heartbeat-path data/openclaw_iso/line_b_scheduler_heartbeat.json' 'dm24h_line_b.pid' 'dm24h_line_b_out.log' 'dm24h_line_b_err.log'
Start-Sleep -Seconds 35
$res += StartTask 'radar' '-u tools/openclaw_halfday_scheduler.py --loop --interval-hours 1.0 --platforms reddit --keywords "subreddit:AgencyOwners bad leads,subreddit:SaaS typeform alternative,subreddit:AutoGPT agent form automation,subreddit:LangChain playwright failing,subreddit:ClaudeAI structured data,subreddit:ChatGPTCoding karpathy agent build,subreddit:AI_Agents cli forms,subreddit:webdev form api" --max-posts-per-keyword 6 --max-comments-per-post 20 --profile-checks-per-post 0 --browser-profile dashform-marketing --out-dir data/openclaw_iso/radar_reddit --access-db data/openclaw_iso/access_control_radar_reddit.db --video-cooldown-minutes 60 --user-cooldown-minutes 45 --platform-timeout-sec 420 --global-timeout-sec 900 --acquire-timeout-sec 1200 --heartbeat-path data/openclaw_iso/radar_reddit_scheduler_heartbeat.json' 'dm24h_radar.pid' 'dm24h_radar_out.log' 'dm24h_radar_err.log'
$res += StartTask 'queue' ("-u tools/gtm_execution_queue.py --loop --interval-sec 60 --line-a-json data/openclaw_iso/line_a/openclaw_leads_latest.json --line-b-json data/openclaw_iso/line_b/openclaw_leads_latest.json --radar-json data/openclaw_iso/radar_reddit/openclaw_leads_latest.json --desktop-dir `"$desk`" --meeting-html `"$dashHtml`" --checkout-url https://getaiform.com/?plan=pro19") 'dm24h_queue.pid' 'dm24h_queue_out.log' 'dm24h_queue_err.log'
$res += StartTask 'backfill' '-u tools/reddit_emergency_backfill.py --loop --interval-sec 600 --per-sub-limit 100 --line-a-limit 1200 --line-b-limit 1200 --radar-limit 1600 --max-age-hours 336 --timeout-sec 20 --heartbeat-path data/openclaw_iso/reddit_emergency_backfill_heartbeat.json' 'dm24h_backfill.pid' 'dm24h_backfill_out.log' 'dm24h_backfill_err.log'
$res += StartTask 'assets' ("-u tools/dashform_cli_marketing_loop.py --loop --interval-sec 1800 --desktop-dir `"$desk`" --assets-dir `"$desk\\dashform_marketing_assets`" --browser-profile dashform-marketing --heartbeat-path data/openclaw_iso/dashform_assets_loop_heartbeat.json") 'dm24h_assets.pid' 'dm24h_assets_out.log' 'dm24h_assets_err.log'

$res | Format-Table -AutoSize
Write-Output "Dashform 24h started. Desktop: $desk"
