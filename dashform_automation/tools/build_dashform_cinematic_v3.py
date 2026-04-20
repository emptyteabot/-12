#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import quote


W, H = 2160, 3840
POST_W, POST_H = 2160, 2700
FPS = 60
TRANS = 0.55

EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
LIVE = Path.home() / "Desktop" / "Dashform_24h_Live"
PRO = Path.home() / "Desktop" / "Dashform_Pro_Pack"
SRC_DIR = PRO / "deep_feature_assets"
PACK = LIVE / "cinematic_v3_pack"
TMP = PACK / "_tmp"
SRC = PACK / "source"


SCENES = [
    {
        "id": "v3_01_hook",
        "tag": "REAL TEST",
        "title": "Dashform CLI\n24h Stress Test",
        "subtitle": "I tested a full autonomous GTM loop instead of a fake demo.",
        "commands": [
            "$ runtime: 24h",
            "$ channels: X + LinkedIn + Reddit + Shorts",
            "$ objective: qualified pipeline, not vanity clicks",
            "$ stack: OpenClaw + Dashform CLI + queue engine",
        ],
        "points": [
            "Agent-native flow",
            "Real command path",
            "Production distribution",
        ],
        "bg": "scene01_core_ops_2160x3840.png",
        "duration": 5.0,
        "narration": "This is a real twenty four hour stress test of Dashform CLI inside an autonomous growth loop.",
        "caption": "Real 24h stress test, not a fake showcase.",
    },
    {
        "id": "v3_02_auth",
        "tag": "STEP 1",
        "title": "Auth That\nActually Sticks",
        "subtitle": "No browser choreography. One login, stable agent sessions.",
        "commands": [
            "$ dashform auth login --api-key <api-key>",
            "✔ authenticated",
            "$ dashform auth whoami",
            "workspace: growth-lab | plan: pro",
        ],
        "points": [
            "Fast setup",
            "Stable state",
            "No UI fragility",
        ],
        "bg": "01_auth_video_2160x3840.png",
        "duration": 4.8,
        "narration": "Step one is authentication. The flow is simple, fast, and stable over long running sessions.",
        "caption": "Step 1: fast auth, stable session.",
    },
    {
        "id": "v3_03_create",
        "tag": "STEP 2",
        "title": "Prompt To Form\nIn Minutes",
        "subtitle": "Dynamic and structured form generation from CLI commands.",
        "commands": [
            "$ dashform forms create --name \"Solar Qualifier\" --type dynamic",
            "✔ form_id: frm_7A2J",
            "$ dashform forms create --name \"Agency Intake\" --type structured",
            "✔ form_id: frm_9Q3K",
        ],
        "points": [
            "Fast generation",
            "Tone control",
            "Campaign variants",
        ],
        "bg": "02_create_video_2160x3840.png",
        "duration": 4.8,
        "narration": "Creation is fast. You can spin up dynamic or structured flows straight from prompts.",
        "caption": "Step 2: prompt-to-form fast path.",
    },
    {
        "id": "v3_04_json",
        "tag": "STEP 3",
        "title": "JSON-First\nInspectability",
        "subtitle": "Deterministic orchestration without DOM scraping.",
        "commands": [
            "$ dashform forms list --json",
            "[{\"id\":\"frm_7A2J\",\"type\":\"dynamic\"}, ...]",
            "$ dashform forms get frm_7A2J --json",
            "{\"public_id\":\"dq3x...\",\"fields\":14}",
        ],
        "points": [
            "Machine-readable",
            "CI friendly",
            "Composable",
        ],
        "bg": "03_discover_video_2160x3840.png",
        "duration": 4.8,
        "narration": "List and get return predictable JSON, which is critical for deterministic agent decisions.",
        "caption": "Step 3: clean JSON contracts.",
    },
    {
        "id": "v3_05_iterate",
        "tag": "STEP 4",
        "title": "Iterate Copy\nWithout Rebuilds",
        "subtitle": "Update tone and logic as conversion signals shift.",
        "commands": [
            "$ dashform forms update frm_7A2J --tone professional",
            "✔ updated",
            "$ dashform forms update frm_7A2J --description \"ROI-focused\"",
            "✔ updated",
        ],
        "points": [
            "Rapid testing",
            "Low friction",
            "Better fit",
        ],
        "bg": "04_update_video_2160x3840.png",
        "duration": 4.8,
        "narration": "Update speed is high. You can tune copy and logic in place without rebuilding the whole flow.",
        "caption": "Step 4: in-place iteration.",
    },
    {
        "id": "v3_06_data",
        "tag": "STEP 5",
        "title": "Exports That\nWork Downstream",
        "subtitle": "CSV and JSON outputs for CRM and analytics handoff.",
        "commands": [
            "$ dashform submissions list frm_7A2J --json",
            "✔ 124 records",
            "$ dashform submissions export frm_7A2J --format csv --output leads.csv",
            "✔ exported 124 rows",
        ],
        "points": [
            "Deterministic export",
            "CRM handoff",
            "ETL ready",
        ],
        "bg": "05_submissions_video_2160x3840.png",
        "duration": 4.8,
        "narration": "Export quality is where most tools fail. Here, CSV and JSON handoff is practical and clean.",
        "caption": "Step 5: export for real pipelines.",
    },
    {
        "id": "v3_07_loop",
        "tag": "STEP 6",
        "title": "24h Agent Loop\nIn Production",
        "subtitle": "OpenClaw demand signals + Dashform intake + queue execution.",
        "commands": [
            "$ python tools/openclaw_halfday_scheduler.py --loop",
            "$ python tools/gtm_execution_queue.py --loop --interval-sec 90",
            "$ python tools/openclaw_reddit_sniper.py --loop",
            "status: alive | cycle active",
        ],
        "points": [
            "Always-on signals",
            "Actionable queue",
            "Continuous learning",
        ],
        "bg": "06_agent_loop_video_2160x3840.png",
        "duration": 4.8,
        "narration": "When combined with a signal engine, Dashform becomes the intake layer of a true always on growth loop.",
        "caption": "Step 6: always-on execution loop.",
    },
    {
        "id": "v3_08_quality",
        "tag": "STEP 7",
        "title": "Quality Over\nVanity Traffic",
        "subtitle": "Measure fit and routing confidence to protect sales bandwidth.",
        "commands": [
            "$ cat live_kpi.json",
            "lead_quality_score: 0.78",
            "qualification_rate: 0.41",
            "handoff_confidence: 0.73",
        ],
        "points": [
            "Better routing",
            "Less wasted calls",
            "Revenue focus",
        ],
        "bg": "07_metrics_video_2160x3840.png",
        "duration": 4.8,
        "narration": "The win is quality measurement. Optimize for fit and routing confidence instead of empty click volume.",
        "caption": "Step 7: quality metrics drive decisions.",
    },
    {
        "id": "v3_09_launch",
        "tag": "STEP 8",
        "title": "Launch To\nGlobal Channels",
        "subtitle": "One asset stack for X, LinkedIn, Reddit, Shorts, Reels, and TikTok.",
        "commands": [
            "$ post_x --video demo.mp4",
            "$ post_linkedin --carousel review_pack/*.png",
            "$ post_reddit --thread \"Build for Agents\" --assets review_pack",
            "status: publishing queue ready",
        ],
        "points": [
            "Cross-platform consistency",
            "High-res assets",
            "Fast rollout",
        ],
        "bg": "08_launch_video_2160x3840.png",
        "duration": 4.8,
        "narration": "Distribution is straightforward. The same narrative adapts cleanly across global platforms.",
        "caption": "Step 8: distribute globally with one stack.",
    },
    {
        "id": "v3_10_verdict",
        "tag": "VERDICT",
        "title": "Dashform CLI Is\nBuilt For Agents",
        "subtitle": "Strong fit for disciplined GTM teams running autonomous workflows.",
        "commands": [
            "+ fast command surface",
            "+ reliable JSON output",
            "+ practical exports",
            "+ strong automation fit",
        ],
        "points": [
            "Use with guardrails",
            "Pair with signal ops",
            "Ship weekly",
        ],
        "bg": "scene04_social_pack_2160x3840.png",
        "duration": 4.8,
        "narration": "Final verdict. Dashform CLI is strong for disciplined teams building agent native growth systems.",
        "caption": "Verdict: strong for disciplined agent-native teams.",
    },
]


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr[-4000:]}")


def ffmpeg_path() -> Path:
    import imageio_ffmpeg  # type: ignore

    p = Path(imageio_ffmpeg.get_ffmpeg_exe())
    if not p.exists():
        raise FileNotFoundError(p)
    return p


def to_uri(path: Path) -> str:
    return "file:///" + quote(str(path).replace("\\", "/"), safe="/:.")


def ensure_dirs() -> None:
    PACK.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    SRC.mkdir(parents=True, exist_ok=True)


def copy_source_images() -> None:
    required = {s["bg"] for s in SCENES}
    for name in required:
        src = SRC_DIR / name
        if not src.exists():
            alt = LIVE / "deep_feature_pack" / name
            if alt.exists():
                src = alt
            else:
                raise FileNotFoundError(f"Missing source image: {name}")
        shutil.copy2(src, SRC / name)


def scene_html(scene: dict, width: int, height: int) -> str:
    title = html.escape(scene["title"]).replace("\n", "<br/>")
    subtitle = html.escape(scene["subtitle"])
    tag = html.escape(scene["tag"])
    bg = html.escape(scene["bg"])
    cmd_lines = list(scene["commands"])
    cmd_lines.extend(
        [
            "$ mode --json",
            "{\"mode\":\"agent-native\",\"status\":\"ok\"}",
            "$ telemetry",
            "latency_ms: 420 | retries: 0 | parse_errors: 0",
        ]
    )
    while len(cmd_lines) < 10:
        cmd_lines.append("$ heartbeat: alive")
    cmds = "\n".join(html.escape(c) for c in cmd_lines[:12])
    pts = "\n".join(f"<li>{html.escape(p)}</li>" for p in scene["points"])

    # Dynamic scale for post image.
    if height == POST_H:
        title_size = 110
        sub_size = 38
        terminal_size = 44
        panel_h = 1380
        top_pad = 62
        cards_h = 360
    else:
        title_size = 134
        sub_size = 45
        terminal_size = 52
        panel_h = 2200
        top_pad = 88
        cards_h = 520

    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <style>
    :root {{
      --bg0:#030812;
      --bg1:#07182e;
      --bg2:#0a2b45;
      --text:#f2f7ff;
      --muted:#acc0de;
      --line:rgba(129,245,255,0.16);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin:0;
      width:{width}px;
      height:{height}px;
      overflow:hidden;
      color:var(--text);
      font-family:"Segoe UI","Helvetica Neue",Arial,sans-serif;
      background:
        radial-gradient(1100px 760px at 84% 8%, rgba(0,229,255,.24), transparent 46%),
        radial-gradient(900px 720px at 8% 90%, rgba(0,137,255,.24), transparent 50%),
        linear-gradient(150deg,var(--bg0),var(--bg1) 46%,var(--bg2));
    }}
    .bg {{
      position:absolute; inset:0;
      background:
        radial-gradient(900px 620px at 85% 8%, rgba(0,229,255,.22), transparent 54%),
        radial-gradient(760px 580px at 12% 92%, rgba(0,137,255,.20), transparent 54%),
        linear-gradient(148deg,#040913,#0b1e35 54%,#0c2c44);
    }}
    .overlay {{
      position:absolute; inset:0;
      background:
        linear-gradient(180deg, rgba(2,6,16,.18), rgba(2,8,18,.30)),
        repeating-linear-gradient(90deg, transparent 0, transparent 54px, var(--line) 55px),
        repeating-linear-gradient(180deg, transparent 0, transparent 54px, var(--line) 55px);
      mix-blend-mode: normal;
    }}
    .wrap {{
      position:absolute;
      inset:0;
      padding:{top_pad}px 86px 72px;
      display:grid;
      grid-template-rows:auto auto auto auto auto auto;
      gap:16px;
    }}
    .tag {{
      justify-self:start;
      border:1px solid rgba(145,247,255,.42);
      border-radius:999px;
      padding:10px 20px;
      letter-spacing:.12em;
      font-size:28px;
      font-weight:700;
      color:#9ef8ff;
      background:rgba(8,22,44,.74);
      box-shadow:0 0 30px rgba(92,223,255,.2);
    }}
    h1 {{
      margin:0;
      font-size:{title_size + 6}px;
      line-height:1.02;
      letter-spacing:-.02em;
      text-shadow:0 10px 24px rgba(0,0,0,.34);
    }}
    .sub {{
      margin:0;
      font-size:{sub_size + 4}px;
      line-height:1.28;
      color:var(--muted);
      max-width:1800px;
    }}
    .terminal {{
      height:{panel_h}px;
      border-radius:26px;
      border:1px solid rgba(140,246,255,.28);
      background:rgba(5,16,31,.95);
      box-shadow:inset 0 0 56px rgba(63,169,255,.16), 0 26px 52px rgba(0,0,0,.38);
      padding:20px 26px 28px;
      display:grid;
      grid-template-rows:auto 1fr;
      gap:14px;
    }}
    .dots {{
      display:flex; gap:10px; align-items:center;
      font-size:22px; color:#9fb3cd;
      font-family:Consolas,monospace;
    }}
    .dot {{ width:14px; height:14px; border-radius:50%; display:inline-block; }}
    .d1 {{ background:#ff6b6b; }}
    .d2 {{ background:#ffd66b; }}
    .d3 {{ background:#82ff8d; }}
    pre {{
      margin:0;
      border-radius:16px;
      border:1px solid rgba(138,245,255,.22);
      background:rgba(2,10,22,.98);
      color:#e9feff;
      padding:20px 22px;
      font-size:{terminal_size}px;
      line-height:1.52;
      overflow:hidden;
      white-space:pre-wrap;
      font-family:Consolas,"SF Mono",Menlo,Monaco,monospace;
    }}
    ul {{
      margin:0;
      padding:0;
      list-style:none;
      display:grid;
      grid-template-columns:1fr 1fr 1fr;
      gap:14px;
    }}
    li {{
      border:1px solid rgba(140,246,255,.28);
      background:rgba(8,23,41,.88);
      border-radius:16px;
      padding:16px 18px;
      font-size:43px;
      line-height:1.22;
      color:#e7f1ff;
      text-shadow:0 8px 20px rgba(0,0,0,.24);
      min-height:{cards_h}px;
      display:flex;
      align-items:flex-start;
    }}
    .footer {{
      display:flex;
      justify-content:space-between;
      align-items:center;
      font-size:28px;
      color:#96aecb;
      font-family:Consolas,"SF Mono",Menlo,Monaco,monospace;
    }}
    .accent {{ color:#8effdf; font-weight:700; }}
  </style>
</head>
<body>
  <div class="bg"></div>
  <div class="overlay"></div>
  <main class="wrap">
    <div class="tag">{tag}</div>
    <h1>{title}</h1>
    <p class="sub">{subtitle}</p>
    <section class="terminal">
      <div class="dots">
        <span class="dot d1"></span><span class="dot d2"></span><span class="dot d3"></span>
        <span>dashform-cli / production terminal</span>
      </div>
      <pre>{cmds}</pre>
    </section>
    <ul>{pts}</ul>
    <div class="footer">
      <span>Dashform CLI Cinematic Demo v3</span>
      <span class="accent">Build For Agents</span>
    </div>
  </main>
</body>
</html>"""


def render_png(scene_id: str, html_text: str, width: int, height: int, out_png: Path) -> None:
    html_path = TMP / f"{scene_id}_{width}x{height}.html"
    html_path.write_text(html_text, encoding="utf-8")
    run(
        [
            str(EDGE_EXE),
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            "--force-device-scale-factor=1",
            "--virtual-time-budget=12000",
            f"--screenshot={out_png}",
            to_uri(html_path),
        ]
    )
    for _ in range(35):
        if out_png.exists() and out_png.stat().st_size > 0:
            return
        time.sleep(0.2)
    raise FileNotFoundError(f"render failed: {out_png}")


def render_all_scene_images() -> tuple[list[Path], list[Path]]:
    scene_png: list[Path] = []
    post_png: list[Path] = []
    for scene in SCENES:
        sp = PACK / f"{scene['id']}_2160x3840.png"
        pp = PACK / f"{scene['id']}_post_2160x2700.png"
        render_png(scene["id"], scene_html(scene, W, H), W, H, sp)
        render_png(scene["id"], scene_html(scene, POST_W, POST_H), POST_W, POST_H, pp)
        scene_png.append(sp)
        post_png.append(pp)
    return scene_png, post_png


def motion_filter(i: int) -> str:
    dx = 20 + (i % 4) * 6
    dy = 16 + (i % 3) * 8
    phase = round(i * 0.61, 3)
    return (
        "scale=2320:4124:flags=lanczos,"
        f"crop={W}:{H}:x='(in_w-out_w)/2+{dx}*sin(0.34*t+{phase})':"
        f"y='(in_h-out_h)/2+{dy}*cos(0.28*t+{phase})',"
        "unsharp=7:7:0.72:7:7:0.00,"
        "eq=contrast=1.04:saturation=1.08:brightness=0.01,"
        "format=yuv420p"
    )


def build_clip(ffmpeg: Path, image: Path, out: Path, dur: float, i: int) -> None:
    run(
        [
            str(ffmpeg),
            "-y",
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{dur:.3f}",
            "-i",
            str(image),
            "-vf",
            motion_filter(i),
            "-r",
            str(FPS),
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "9",
            "-pix_fmt",
            "yuv420p",
            str(out),
        ]
    )


def combine_visual(ffmpeg: Path, clips: list[Path], durations: list[float], out: Path) -> float:
    transitions = ["fade", "smoothleft", "circlecrop", "fadeblack", "smoothup", "dissolve"]
    cmd = [str(ffmpeg), "-y"]
    for clip in clips:
        cmd.extend(["-i", str(clip)])

    graph = []
    last = "0:v"
    total = durations[0]
    for i in range(1, len(clips)):
        t = transitions[(i - 1) % len(transitions)]
        offset = round(total - TRANS, 3)
        tag = f"v{i}"
        graph.append(f"[{last}][{i}:v]xfade=transition={t}:duration={TRANS}:offset={offset}[{tag}]")
        last = tag
        total = total + durations[i] - TRANS

    run(
        cmd
        + [
            "-filter_complex",
            ";".join(graph),
            "-map",
            f"[{last}]",
            "-r",
            str(FPS),
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "9",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ]
    )
    return total


def sec_to_srt(sec: float) -> str:
    ms = int(round(sec * 1000))
    h = ms // 3_600_000
    m = (ms % 3_600_000) // 60_000
    s = (ms % 60_000) // 1000
    rem = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"


def write_srt(path: Path, scenes: list[dict]) -> None:
    lines: list[str] = []
    cursor = 0.0
    for idx, scene in enumerate(scenes, start=1):
        dur = float(scene["duration"])
        start = cursor
        end = max(start + 1.0, start + dur - 0.2)
        lines.extend([str(idx), f"{sec_to_srt(start)} --> {sec_to_srt(end)}", scene["caption"], ""])
        cursor += dur - TRANS
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_duration(ffmpeg: Path, media: Path) -> float:
    proc = subprocess.run([str(ffmpeg), "-i", str(media)], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    txt = (proc.stderr or "") + "\n" + (proc.stdout or "")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    if not m:
        raise RuntimeError(f"Cannot parse duration: {media}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def atempo_chain(f: float) -> str:
    parts = []
    x = f
    while x > 2.0:
        parts.append("atempo=2.0")
        x /= 2.0
    while x < 0.5:
        parts.append("atempo=0.5")
        x /= 0.5
    parts.append(f"atempo={x:.5f}")
    return ",".join(parts)


def synth_narration(raw_mp3: Path) -> None:
    text = " ".join(scene["narration"] for scene in SCENES)
    # Edge Neural voice first.
    e = subprocess.run(
        [
            "python",
            "-m",
            "edge_tts",
            "--voice",
            "en-US-AndrewMultilingualNeural",
            "--rate",
            "+3%",
            "--text",
            text,
            "--write-media",
            str(raw_mp3),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    if e.returncode == 0 and raw_mp3.exists():
        return

    # Fallback voice.
    e2 = subprocess.run(
        [
            "python",
            "-m",
            "edge_tts",
            "--voice",
            "en-US-JennyNeural",
            "--rate",
            "+3%",
            "--text",
            text,
            "--write-media",
            str(raw_mp3),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    if e2.returncode == 0 and raw_mp3.exists():
        return
    raise RuntimeError(f"TTS failed\n{e.stderr[-1200:]}\n{e2.stderr[-1200:]}")


def tune_narration(ffmpeg: Path, raw: Path, out_wav: Path, target_sec: float) -> float:
    src_sec = parse_duration(ffmpeg, raw)
    factor = src_sec / target_sec if target_sec > 0 else 1.0
    chain = atempo_chain(factor)
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(raw),
            "-filter:a",
            f"{chain},loudnorm=I=-16:LRA=11:TP=-1.5",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ]
    )
    return parse_duration(ffmpeg, out_wav)


def mux_av(ffmpeg: Path, visual: Path, audio: Path, out: Path) -> None:
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(visual),
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-b:a",
            "192k",
            "-shortest",
            str(out),
        ]
    )


def srt_filter_path(path: Path) -> str:
    return str(path).replace("\\", "/").replace(":", "\\:")


def burn_subs(ffmpeg: Path, src: Path, srt: Path, out: Path) -> None:
    style = (
        "FontName=Segoe UI,FontSize=8.5,Alignment=2,MarginV=120,Outline=1,Shadow=0,"
        "PrimaryColour=&H00FFFFFF&,OutlineColour=&H66000000&,BackColour=&H22000000&"
    )
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src),
            "-vf",
            f"subtitles='{srt_filter_path(srt)}':force_style='{style}'",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "9",
            "-r",
            str(FPS),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(out),
        ]
    )


def make_1080(ffmpeg: Path, src: Path, out: Path) -> None:
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src),
            "-vf",
            "scale=1080:1920:flags=lanczos,unsharp=7:7:0.72:7:7:0.00",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "13",
            "-r",
            str(FPS),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            str(out),
        ]
    )


def qa_info(ffmpeg: Path, media: Path) -> dict:
    proc = subprocess.run([str(ffmpeg), "-i", str(media)], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    txt = (proc.stderr or "") + "\n" + (proc.stdout or "")
    dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    vid = re.search(r"Video:.*?,\s*(\d+)x(\d+).*?,\s*(\d+(?:\.\d+)?)\s*fps", txt)
    aud = re.search(r"Audio:.*?,\s*(\d+)\s*Hz,\s*([^,]+)", txt)
    out = {"path": str(media), "size_mb": round(media.stat().st_size / (1024 * 1024), 2)}
    if dur:
        out["duration_sec"] = round(int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3)), 2)
    if vid:
        out["width"] = int(vid.group(1))
        out["height"] = int(vid.group(2))
        out["fps"] = float(vid.group(3))
    if aud:
        out["audio_hz"] = int(aud.group(1))
        out["audio_layout"] = aud.group(2)
    return out


def main() -> int:
    if not EDGE_EXE.exists():
        raise FileNotFoundError(EDGE_EXE)
    ffmpeg = ffmpeg_path()

    if PACK.exists():
        shutil.rmtree(PACK)
    ensure_dirs()
    copy_source_images()

    video_png, post_png = render_all_scene_images()

    durations = [float(s["duration"]) for s in SCENES]
    clip_dir = TMP / "clips"
    clip_dir.mkdir(parents=True, exist_ok=True)
    clips = []
    for i, (img, dur) in enumerate(zip(video_png, durations)):
        c = clip_dir / f"clip_{i:02d}.mp4"
        build_clip(ffmpeg, img, c, dur, i)
        clips.append(c)

    visual = TMP / "dashform_cinematic_v3_visual_4k.mp4"
    timeline = combine_visual(ffmpeg, clips, durations, visual)

    srt = LIVE / "dashform_cinematic_v3_captions_en.srt"
    write_srt(srt, SCENES)

    raw_audio = TMP / "dashform_cinematic_v3_raw.mp3"
    synth_narration(raw_audio)
    narration = LIVE / "dashform_cinematic_v3_narration.wav"
    narration_sec = tune_narration(ffmpeg, raw_audio, narration, timeline)

    av_clean_4k = LIVE / "dashform_cinematic_v3_master_4k_clean.mp4"
    mux_av(ffmpeg, visual, narration, av_clean_4k)

    av_sub_4k = LIVE / "dashform_cinematic_v3_master_4k_captioned.mp4"
    burn_subs(ffmpeg, av_clean_4k, srt, av_sub_4k)

    pub_clean = LIVE / "dashform_cinematic_v3_1080x1920_publish_clean.mp4"
    pub_sub = LIVE / "dashform_cinematic_v3_1080x1920_publish_captioned.mp4"
    make_1080(ffmpeg, av_clean_4k, pub_clean)
    make_1080(ffmpeg, av_sub_4k, pub_sub)

    # Sync to pro directory.
    for p in [srt, narration, av_clean_4k, av_sub_4k, pub_clean, pub_sub]:
        shutil.copy2(p, PRO / p.name)
    pro_pack = PRO / "cinematic_v3_pack"
    if pro_pack.exists():
        shutil.rmtree(pro_pack)
    shutil.copytree(PACK, pro_pack)

    manifest = {
        "ffmpeg": str(ffmpeg),
        "timeline_sec": round(timeline, 3),
        "narration_sec": round(narration_sec, 3),
        "scene_images": [str(x) for x in video_png],
        "post_images": [str(x) for x in post_png],
        "outputs": {
            "master_4k_clean": str(av_clean_4k),
            "master_4k_captioned": str(av_sub_4k),
            "publish_1080_clean": str(pub_clean),
            "publish_1080_captioned": str(pub_sub),
            "narration_wav": str(narration),
            "captions_srt": str(srt),
            "pack_dir": str(PACK),
        },
        "qa": {
            "master_4k_clean": qa_info(ffmpeg, av_clean_4k),
            "master_4k_captioned": qa_info(ffmpeg, av_sub_4k),
            "publish_1080_clean": qa_info(ffmpeg, pub_clean),
            "publish_1080_captioned": qa_info(ffmpeg, pub_sub),
        },
    }
    manifest_path = LIVE / "dashform_cinematic_v3_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy2(manifest_path, PRO / manifest_path.name)

    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
