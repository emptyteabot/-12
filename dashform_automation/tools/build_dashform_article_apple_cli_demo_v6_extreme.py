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
TRANSITION = 0.45

EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
LIVE = Path.home() / "Desktop" / "Dashform_24h_Live"
PRO = Path.home() / "Desktop" / "Dashform_Pro_Pack"
OUT_PACK = LIVE / "apple_v6_extreme_pack"
TMP = OUT_PACK / "_tmp"
CLIPS = TMP / "clips"


SCENES = [
    {
        "id": "s01_intro",
        "tag": "DASHFORM CLI • ARTICLE REVIEW",
        "title": "The First Form Builder\nMade for AI Agents",
        "subtitle": "Strictly following the announcement and docs flow. Real CLI path, not mock GUI automation.",
        "lines": [
            "$ dashform --help",
            "Commands: auth, forms, submissions",
            "Global flags: --json, --help",
            "$ dashform forms --help",
            "Subcommands: create, list, get, update, delete",
            "$ dashform submissions --help",
            "Subcommands: list, export",
        ],
        "insight": "Scope discovery mirrors how agents start: inspect command surface, then execute deterministically.",
        "voice": "We begin exactly like an agent would, by discovering the command surface before any workflow execution.",
        "caption": "Start with command discovery, exactly as an agent would.",
        "duration": 3.6,
    },
    {
        "id": "s02_auth",
        "tag": "STEP 1 • AUTHENTICATE",
        "title": "Secure Login\nfor Long Agent Runs",
        "subtitle": "XDG-style local credentials and stable session state for automation loops.",
        "lines": [
            "$ dashform auth login --api-key <api-key>",
            "✅ API key stored securely",
            "$ dashform auth whoami",
            "workspace: growth-lab",
            "plan: pro",
            "$ dashform auth logout",
            "✅ session cleared",
        ],
        "insight": "No browser interaction required. Session state is explicit and script-friendly.",
        "voice": "Authentication is command first and stable, which is essential for long running autonomous tasks.",
        "caption": "Step 1: secure auth with deterministic session state.",
        "duration": 3.6,
    },
    {
        "id": "s03_create_dynamic",
        "tag": "STEP 2 • CREATE",
        "title": "Create Dynamic\nLead Qualification Form",
        "subtitle": "Directly aligned with the article’s hero command and output structure.",
        "lines": [
            "$ dashform forms create --name 'Lead Qualifier' --type dynamic --tone professional",
            "",
            "✅ Form created successfully",
            "id           abc123",
            "name         Lead Qualifier",
            "type         dynamic",
            "public_id    ewODeO6dSC",
            "created_at   2026-03-01T10:00:00Z",
        ],
        "insight": "Prompt-to-form happens in terminal, not via brittle drag-and-drop workflows.",
        "voice": "The dynamic form creation flow matches the article exactly, including the form created payload format.",
        "caption": "Step 2: create dynamic lead qualifier from terminal.",
        "duration": 4.0,
    },
    {
        "id": "s04_list_get_json",
        "tag": "STEP 3 • LIST + GET",
        "title": "Inspect State with\nMachine-Readable JSON",
        "subtitle": "Agent pipelines read JSON outputs directly and route next actions safely.",
        "lines": [
            "$ dashform forms list --json",
            "[{\"id\":\"abc123\",\"type\":\"dynamic\"}, {\"id\":\"onb778\",\"type\":\"structured\"}]",
            "$ dashform forms get abc123 --json",
            "{",
            "  \"id\": \"abc123\",",
            "  \"public_id\": \"ewODeO6dSC\",",
            "  \"type\": \"dynamic\"",
            "}",
        ],
        "insight": "This is the CLI-native advantage: no DOM parsing, no hidden state, no visual fragility.",
        "voice": "Listing and getting forms in JSON gives agents deterministic state for orchestration and QA.",
        "caption": "Step 3: list and inspect forms through JSON.",
        "duration": 4.0,
    },
    {
        "id": "s05_update_delete_guard",
        "tag": "STEP 4 • ITERATE + SAFETY",
        "title": "Update Fast,\nDelete with Guardrails",
        "subtitle": "Iterate copy and logic quickly, while destructive actions require explicit intent.",
        "lines": [
            "$ dashform forms update abc123 --tone conversational",
            "✅ updated",
            "$ dashform forms update abc123 --description 'ROI-focused flow'",
            "✅ updated",
            "$ dashform forms delete abc123 --yes",
            "✅ deleted",
        ],
        "insight": "Safety guard aligns with autonomous operation: no accidental deletes without explicit --yes.",
        "voice": "Iteration is fast, and destructive operations are guarded by explicit flags for safer autonomous execution.",
        "caption": "Step 4: fast iteration plus explicit safety guard.",
        "duration": 3.8,
    },
    {
        "id": "s06_submissions_export",
        "tag": "STEP 5 • SUBMISSIONS",
        "title": "Submission Data\nto CRM + Analytics",
        "subtitle": "Read responses and export CSV or JSON for downstream systems.",
        "lines": [
            "$ dashform submissions list abc123 --json",
            "✅ 124 responses",
            "$ dashform submissions export abc123 --format csv --output leads.csv",
            "✅ exported leads.csv",
            "$ dashform submissions export abc123 --format json --output leads.json",
            "✅ exported leads.json",
        ],
        "insight": "Pipeline handoff is operationally clean; no manual copy/paste steps.",
        "voice": "Submission export is where toolchains usually break. Here the handoff is structured and practical.",
        "caption": "Step 5: export submissions in CRM-ready formats.",
        "duration": 3.8,
    },
    {
        "id": "s07_workflow_sales",
        "tag": "WORKFLOW • SALES AUTOMATION",
        "title": "Autonomous\nLead Qualification Loop",
        "subtitle": "Create, monitor, analyze, and refine with no human in the builder UI.",
        "lines": [
            "$ dashform forms create --name 'Solar Lead Qualifier' --type dynamic",
            "$ dashform forms get ewODeO6dSC --json | analyze-responses",
            "$ dashform forms update ewODeO6dSC --tone conversational",
            "✅ qualification loop active",
        ],
        "insight": "This mirrors the article’s sales workflow section one-to-one.",
        "voice": "This section reproduces the autonomous sales workflow directly from the article examples.",
        "caption": "Workflow: autonomous sales qualification in CLI.",
        "duration": 3.8,
    },
    {
        "id": "s08_workflow_onboarding",
        "tag": "WORKFLOW • CLIENT OPS",
        "title": "Automated\nClient Onboarding",
        "subtitle": "New contract triggers custom intake and project setup workflows.",
        "lines": [
            "$ dashform forms create --name 'Onboarding: Acme Corp' --type structured",
            "✅ created onb-123",
            "$ dashform forms get onb-123 --json | setup-project",
            "✅ onboarding payload synced",
        ],
        "insight": "Structured intake becomes a composable node in operations automation.",
        "voice": "Client onboarding becomes event driven. New signatures trigger tailored intake and setup automatically.",
        "caption": "Workflow: contract trigger to onboarding automation.",
        "duration": 3.6,
    },
    {
        "id": "s09_workflow_multi_agent",
        "tag": "WORKFLOW • MULTI-AGENT",
        "title": "Multi-Agent\nOrchestration",
        "subtitle": "Agent A creates, Agent B monitors, Agent C syncs CRM.",
        "lines": [
            "# Agent A",
            "$ dashform forms create --name 'Campaign Q1' --json",
            "# Agent B",
            "$ dashform forms get cmp-789 --json | quality-check",
            "# Agent C",
            "$ dashform forms get cmp-789 --json | crm-sync",
            "✅ orchestrator complete",
        ],
        "insight": "Role-based agents share clean contracts through JSON output.",
        "voice": "In multi agent systems, each role operates on the same predictable command contract.",
        "caption": "Workflow: role-based multi-agent orchestration.",
        "duration": 3.8,
    },
    {
        "id": "s10_compare_table",
        "tag": "POSITIONING",
        "title": "Traditional Builders\nWere Not Built for This",
        "subtitle": "CLI-native operations replace brittle browser automation paths.",
        "lines": [
            "Traditional: browser automation / DOM scraping",
            "Dashform CLI: native commands / structured flags",
            "",
            "Traditional: HTML parsing needed",
            "Dashform CLI: --json output",
            "",
            "Traditional: human-centric safety assumptions",
            "Dashform CLI: explicit --yes guard",
        ],
        "insight": "Core thesis: agent-native interface design lowers execution failure rate.",
        "voice": "The key strategic difference is interface design. Dashform CLI is built for autonomous command execution.",
        "caption": "CLI-native beats brittle GUI automation for agents.",
        "duration": 4.0,
    },
    {
        "id": "s11_reference",
        "tag": "COMMAND REFERENCE",
        "title": "Complete Command Surface\nin One Terminal",
        "subtitle": "auth, forms, submissions with consistent flags and predictable output.",
        "lines": [
            "$ dashform auth login | whoami | logout",
            "$ dashform forms create | list | get | update | delete --yes",
            "$ dashform submissions list | export --format csv|json",
            "$ dashform * --json",
            "✅ machine-readable by design",
        ],
        "insight": "Compact command surface is easier to reason about for both humans and agents.",
        "voice": "The command model is compact and coherent, which reduces operational ambiguity in production automation.",
        "caption": "Reference: compact, predictable command model.",
        "duration": 3.6,
    },
    {
        "id": "s12_cta",
        "tag": "FINAL VERDICT",
        "title": "Dashform CLI Is\nAgent-Native Infrastructure",
        "subtitle": "Best for teams deploying autonomous intake and qualification loops.",
        "lines": [
            "$ git clone https://github.com/makloai/dashform-cli",
            "$ cd dashform-cli",
            "$ pnpm install && pnpm build",
            "$ dashform auth login --api-key <your-key>",
            "$ dashform forms create --name 'Lead Qualifier' --type dynamic",
            "✅ launch-ready",
        ],
        "insight": "Verdict aligned with article positioning: CLI-first forms for the agentic era.",
        "voice": "Final verdict. Dashform CLI is strong infrastructure for teams operating disciplined agent-native growth systems.",
        "caption": "Verdict: strong fit for agent-native GTM teams.",
        "duration": 4.0,
    },
]


def run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(cmd)}\n{p.stderr[-3500:]}")


def ffmpeg_exe() -> Path:
    import imageio_ffmpeg  # type: ignore

    p = Path(imageio_ffmpeg.get_ffmpeg_exe())
    if not p.exists():
        raise FileNotFoundError(p)
    return p


def uri(path: Path) -> str:
    return "file:///" + quote(str(path).replace("\\", "/"), safe="/:.")


def ensure_dirs() -> None:
    OUT_PACK.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    CLIPS.mkdir(parents=True, exist_ok=True)


def html_scene(scene: dict, w: int, h: int, idx: int, total: int, reveal: int) -> str:
    title = html.escape(scene["title"]).replace("\n", "<br/>")
    subtitle = html.escape(scene["subtitle"])
    tag = html.escape(scene["tag"])
    note = html.escape(scene["insight"])
    progress = int((idx + 1) / total * 100)

    lines = scene["lines"]
    rendered = []
    for i, ln in enumerate(lines):
        safe = html.escape(ln) if ln.strip() else "&nbsp;"
        cls = "line on" if i < reveal else "line off"
        rendered.append(f"<div class='{cls}'>{safe}</div>")
    while len(rendered) < 15:
        ghost_cls = "line off"
        rendered.append(f"<div class='{ghost_cls}'>↳ waiting for next command...</div>")
    term_html = "\n".join(rendered)

    if h == POST_H:
        title_size = 106
        sub_size = 36
        line_size = 34
        term_h = 1280
        note_size = 30
        pad_top = 62
    else:
        title_size = 122
        sub_size = 40
        line_size = 38
        term_h = 1820
        note_size = 34
        pad_top = 84

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
:root {{
  --text:#0f172a;
  --muted:#475569;
  --card:#ffffff;
  --line:#dbe4ef;
  --bg:#edf2f9;
  --accent:#111827;
  --blue:#2f80ed;
}}
* {{ box-sizing:border-box; }}
body {{
  margin:0;
  width:{w}px;
  height:{h}px;
  overflow:hidden;
  color:var(--text);
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Helvetica,Arial,sans-serif;
  background:
    radial-gradient(1100px 620px at 85% 8%, rgba(47,128,237,.16), transparent 55%),
    radial-gradient(900px 760px at 6% 92%, rgba(17,24,39,.10), transparent 60%),
    linear-gradient(160deg,#f8fafd,#ecf2f9 58%,#e8f0f8);
}}
.wrap {{
  position:absolute;
  inset:0;
  padding:{pad_top}px 86px 64px;
  display:grid;
  grid-template-rows:auto auto auto auto auto auto;
  gap:14px;
}}
.meta {{
  display:flex;
  justify-content:space-between;
  align-items:center;
}}
.tag {{
  border:1px solid #d7e0ea;
  border-radius:999px;
  padding:10px 18px;
  font-size:22px;
  letter-spacing:.09em;
  font-weight:700;
  background:#fff;
}}
.chapter {{
  font-size:22px;
  color:#64748b;
  font-family:"SF Mono",Consolas,Menlo,monospace;
}}
.bar {{
  height:8px;
  background:#dfe8f3;
  border-radius:999px;
  overflow:hidden;
}}
.bar > span {{
  display:block;
  width:{progress}%;
  height:100%;
  background:linear-gradient(90deg,#111,#2f80ed);
}}
h1 {{
  margin:0;
  font-size:{title_size}px;
  line-height:1.03;
  letter-spacing:-.02em;
}}
.subtitle {{
  margin:0;
  font-size:{sub_size}px;
  line-height:1.28;
  color:var(--muted);
}}
.terminal {{
  height:{term_h}px;
  border-radius:26px;
  overflow:hidden;
  border:1px solid #dbe4ef;
  background:#fff;
  box-shadow:0 20px 44px rgba(15,23,42,.12);
  display:grid;
  grid-template-rows:60px 1fr;
}}
.head {{
  border-bottom:1px solid #e2e8f0;
  background:linear-gradient(180deg,#ffffff,#f7fafe);
  display:flex;
  align-items:center;
  padding:0 18px;
  gap:10px;
}}
.dot {{
  width:13px; height:13px; border-radius:50%;
}}
.d1 {{ background:#ff5f57; }}
.d2 {{ background:#febc2e; }}
.d3 {{ background:#28c840; }}
.label {{
  margin-left:8px;
  font-size:20px;
  color:#64748b;
  font-family:"SF Mono",Consolas,Menlo,monospace;
}}
.termbody {{
  padding:20px 24px 24px;
  font-family:"SF Mono","JetBrains Mono",Consolas,Menlo,monospace;
  font-size:{line_size}px;
  line-height:1.45;
  overflow:hidden;
}}
.line {{
  margin:0 0 4px;
  white-space:pre-wrap;
}}
.line.on {{
  color:#111827;
}}
.line.off {{
  color:#94a3b8;
}}
.note {{
  border-radius:18px;
  border:1px solid #dbe4ef;
  background:#fff;
  padding:16px 18px;
  font-size:{note_size}px;
  line-height:1.3;
  color:#1f2937;
  box-shadow:0 10px 26px rgba(15,23,42,.08);
}}
.footer {{
  display:flex;
  justify-content:space-between;
  align-items:center;
  font-size:22px;
  color:#64748b;
  font-family:"SF Mono",Consolas,Menlo,monospace;
}}
.accent {{ color:#0f172a; font-weight:700; }}
</style>
</head>
<body>
  <main class="wrap">
    <div class="meta">
      <div class="tag">{tag}</div>
      <div class="chapter">Scene {idx+1}/{total}</div>
    </div>
    <div class="bar"><span></span></div>
    <h1>{title}</h1>
    <p class="subtitle">{subtitle}</p>
    <section class="terminal">
      <div class="head">
        <div class="dot d1"></div><div class="dot d2"></div><div class="dot d3"></div>
        <div class="label">agent-terminal • dashform-cli</div>
      </div>
      <div class="termbody">{term_html}</div>
    </section>
    <section class="note">Agent insight: {note}</section>
    <div class="footer">
      <span>Dashform CLI • Apple Cinematic v6</span>
      <span class="accent">Build for Agents</span>
    </div>
  </main>
</body>
</html>"""


def render_png(scene: dict, idx: int, total: int, reveal: int, w: int, h: int, out: Path) -> None:
    html_path = TMP / f"{scene['id']}_{w}x{h}_r{reveal:02d}.html"
    html_path.write_text(html_scene(scene, w, h, idx, total, reveal), encoding="utf-8")
    run(
        [
            str(EDGE_EXE),
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={w},{h}",
            "--force-device-scale-factor=1",
            "--virtual-time-budget=10000",
            f"--screenshot={out}",
            uri(html_path),
        ]
    )
    for _ in range(24):
        if out.exists() and out.stat().st_size > 0:
            return
        time.sleep(0.15)
    raise FileNotFoundError(out)


def build_scene_frames() -> tuple[list[list[Path]], list[Path]]:
    total = len(SCENES)
    scene_frames: list[list[Path]] = []
    post_images: list[Path] = []
    for idx, scene in enumerate(SCENES):
        lines = scene["lines"]
        reveals = list(range(1, len(lines) + 1))
        frames: list[Path] = []
        for r in reveals:
            out = OUT_PACK / f"{scene['id']}_r{r:02d}_2160x3840.png"
            render_png(scene, idx, total, r, W, H, out)
            frames.append(out)
        scene_frames.append(frames)

        post = OUT_PACK / f"{scene['id']}_post_2160x2700.png"
        render_png(scene, idx, total, len(lines), POST_W, POST_H, post)
        post_images.append(post)
    return scene_frames, post_images


def create_scene_clip(ffmpeg: Path, scene_id: str, frames: list[Path], target_dur: float, out_clip: Path, scene_idx: int) -> None:
    frame_dir = TMP / "frame_seq" / scene_id
    frame_dir.mkdir(parents=True, exist_ok=True)

    # Build frame sequence with repeated frames to simulate typing.
    seq = []
    for i, frame in enumerate(frames):
        reps = 7 if i < len(frames) - 1 else 48
        seq.extend([frame] * reps)

    # Adjust to target duration.
    target_frames = max(int(target_dur * FPS), len(seq))
    while len(seq) < target_frames:
        seq.append(frames[-1])
    seq = seq[:target_frames]

    for i, src in enumerate(seq):
        dst = frame_dir / f"f_{i:05d}.png"
        shutil.copy2(src, dst)

    dx = 8 + (scene_idx % 3) * 3
    dy = 6 + (scene_idx % 4) * 2
    phase = round(scene_idx * 0.41, 3)
    vf = (
        "scale=2260:4017:flags=lanczos,"
        f"crop={W}:{H}:x='(in_w-out_w)/2+{dx}*sin(0.22*t+{phase})':"
        f"y='(in_h-out_h)/2+{dy}*cos(0.18*t+{phase})',"
        "unsharp=5:5:0.48:5:5:0,format=yuv420p"
    )
    run(
        [
            str(ffmpeg),
            "-y",
            "-framerate",
            str(FPS),
            "-i",
            str(frame_dir / "f_%05d.png"),
            "-vf",
            vf,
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
            str(out_clip),
        ]
    )


def combine_clips(ffmpeg: Path, clips: list[Path], durations: list[float], out: Path) -> float:
    transitions = ["fade", "smoothleft", "smoothup", "dissolve", "fadeblack", "circlecrop"]
    cmd = [str(ffmpeg), "-y"]
    for c in clips:
        cmd.extend(["-i", str(c)])

    graph = []
    last = "0:v"
    total = durations[0]
    for i in range(1, len(clips)):
        trans = transitions[(i - 1) % len(transitions)]
        off = round(total - TRANSITION, 3)
        tag = f"v{i}"
        graph.append(f"[{last}][{i}:v]xfade=transition={trans}:duration={TRANSITION}:offset={off}[{tag}]")
        last = tag
        total = total + durations[i] - TRANSITION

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
    r = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{r:03d}"


def write_srt(path: Path) -> None:
    lines: list[str] = []
    cursor = 0.0
    for idx, s in enumerate(SCENES, start=1):
        dur = float(s["duration"])
        start = cursor
        end = max(start + 1.0, start + dur - 0.15)
        lines.extend([str(idx), f"{sec_to_srt(start)} --> {sec_to_srt(end)}", s["caption"], ""])
        cursor += dur - TRANSITION
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_dur(ffmpeg: Path, media: Path) -> float:
    p = subprocess.run([str(ffmpeg), "-i", str(media)], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    txt = (p.stderr or "") + "\n" + (p.stdout or "")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    if not m:
        raise RuntimeError(f"Duration parse failed: {media}")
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


def tts(raw_mp3: Path) -> None:
    text = " ".join(s["voice"] for s in SCENES)
    voices = ["en-US-ChristopherNeural", "en-US-JennyNeural"]
    for v in voices:
        p = subprocess.run(
            [
                "python",
                "-m",
                "edge_tts",
                "--voice",
                v,
                "--rate",
                "+2%",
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
        if p.returncode == 0 and raw_mp3.exists():
            return
    raise RuntimeError("TTS failed")


def tune_audio(ffmpeg: Path, src: Path, out_wav: Path, target_sec: float) -> float:
    src_sec = parse_dur(ffmpeg, src)
    factor = src_sec / target_sec
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src),
            "-filter:a",
            f"{atempo_chain(factor)},loudnorm=I=-16:LRA=11:TP=-1.5",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ]
    )
    return parse_dur(ffmpeg, out_wav)


def mux(ffmpeg: Path, visual: Path, audio: Path, out: Path) -> None:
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


def srt_escape(p: Path) -> str:
    return str(p).replace("\\", "/").replace(":", "\\:")


def burn_subs(ffmpeg: Path, src: Path, srt: Path, out: Path) -> None:
    style = (
        "FontName=Segoe UI,FontSize=8,Alignment=2,MarginV=112,Outline=1,Shadow=0,"
        "PrimaryColour=&H00111111&,OutlineColour=&H40FFFFFF&,BackColour=&H00FFFFFF&"
    )
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src),
            "-vf",
            f"subtitles='{srt_escape(srt)}':force_style='{style}'",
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
            "scale=1080:1920:flags=lanczos,unsharp=5:5:0.45:5:5:0",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "12",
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


def media_info(ffmpeg: Path, p: Path) -> dict:
    x = subprocess.run([str(ffmpeg), "-i", str(p)], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    txt = (x.stderr or "") + "\n" + (x.stdout or "")
    d = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    v = re.search(r"Video:.*?,\s*(\d+)x(\d+).*?,\s*(\d+(?:\.\d+)?)\s*fps", txt)
    a = re.search(r"Audio:.*?,\s*(\d+)\s*Hz,\s*([^,]+)", txt)
    o = {"path": str(p), "size_mb": round(p.stat().st_size / (1024 * 1024), 2)}
    if d:
        o["duration_sec"] = round(int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)), 2)
    if v:
        o["width"] = int(v.group(1))
        o["height"] = int(v.group(2))
        o["fps"] = float(v.group(3))
    if a:
        o["audio_hz"] = int(a.group(1))
        o["audio_layout"] = a.group(2)
    return o


def main() -> int:
    if not EDGE_EXE.exists():
        raise FileNotFoundError(EDGE_EXE)
    ffmpeg = ffmpeg_exe()

    if OUT_PACK.exists():
        shutil.rmtree(OUT_PACK)
    ensure_dirs()

    scene_frames, post_images = build_scene_frames()
    durations = [float(s["duration"]) for s in SCENES]

    clip_paths = []
    for i, (scene, frames, dur) in enumerate(zip(SCENES, scene_frames, durations)):
        clip = CLIPS / f"{scene['id']}.mp4"
        create_scene_clip(ffmpeg, scene["id"], frames, dur, clip, i)
        clip_paths.append(clip)

    visual = TMP / "dashform_apple_v6_visual_4k.mp4"
    timeline = combine_clips(ffmpeg, clip_paths, durations, visual)

    srt = LIVE / "dashform_article_apple_v6_captions_en.srt"
    write_srt(srt)

    raw_mp3 = TMP / "dashform_article_apple_v6_raw.mp3"
    tts(raw_mp3)
    narration = LIVE / "dashform_article_apple_v6_narration.wav"
    narration_sec = tune_audio(ffmpeg, raw_mp3, narration, timeline)

    master_clean_4k = LIVE / "dashform_article_apple_v6_master_4k_clean.mp4"
    master_cap_4k = LIVE / "dashform_article_apple_v6_master_4k_captioned.mp4"
    pub_clean_1080 = LIVE / "dashform_article_apple_v6_1080x1920_publish_clean.mp4"
    pub_cap_1080 = LIVE / "dashform_article_apple_v6_1080x1920_publish_captioned.mp4"

    av_tmp = TMP / "dashform_article_apple_v6_av_tmp.mp4"
    mux(ffmpeg, visual, narration, av_tmp)
    shutil.copy2(av_tmp, master_clean_4k)
    burn_subs(ffmpeg, master_clean_4k, srt, master_cap_4k)
    make_1080(ffmpeg, master_clean_4k, pub_clean_1080)
    make_1080(ffmpeg, master_cap_4k, pub_cap_1080)

    # Desktop final.
    final = Path.home() / "Desktop" / "Dashform_Apple_CLI_Demo_EXTREME_V6"
    if final.exists():
        shutil.rmtree(final)
    final.mkdir(parents=True, exist_ok=True)
    for p in [master_clean_4k, master_cap_4k, pub_clean_1080, pub_cap_1080, narration, srt]:
        shutil.copy2(p, final / p.name)
    shutil.copytree(OUT_PACK, final / "apple_v6_extreme_pack")

    # Sync to pro.
    for p in [master_clean_4k, master_cap_4k, pub_clean_1080, pub_cap_1080, narration, srt]:
        shutil.copy2(p, PRO / p.name)
    pro_pack = PRO / "apple_v6_extreme_pack"
    if pro_pack.exists():
        shutil.rmtree(pro_pack)
    shutil.copytree(OUT_PACK, pro_pack)

    manifest = {
        "timeline_sec": round(timeline, 3),
        "narration_sec": round(narration_sec, 3),
        "scene_count": len(SCENES),
        "post_images_count": len(post_images),
        "outputs": {
            "master_4k_clean": str(master_clean_4k),
            "master_4k_captioned": str(master_cap_4k),
            "publish_1080_clean": str(pub_clean_1080),
            "publish_1080_captioned": str(pub_cap_1080),
            "narration": str(narration),
            "captions": str(srt),
            "pack": str(OUT_PACK),
            "desktop_final": str(final),
        },
        "qa": {
            "master_4k_clean": media_info(ffmpeg, master_clean_4k),
            "master_4k_captioned": media_info(ffmpeg, master_cap_4k),
            "publish_1080_clean": media_info(ffmpeg, pub_clean_1080),
            "publish_1080_captioned": media_info(ffmpeg, pub_cap_1080),
        },
    }
    manifest_path = LIVE / "dashform_article_apple_v6_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy2(manifest_path, final / manifest_path.name)
    shutil.copy2(manifest_path, PRO / manifest_path.name)

    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
