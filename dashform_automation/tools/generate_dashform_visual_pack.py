#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from textwrap import dedent
from urllib.parse import urljoin


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = Path.home() / "Desktop" / "BD_Live_Results" / "dashform_marketing_assets"


BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');
:root {
  --bg0: #04060f;
  --bg1: #0a1124;
  --bg2: #081a2f;
  --line: rgba(116, 246, 255, 0.18);
  --text: #e8f1ff;
  --muted: #97a7c0;
  --glass: rgba(7, 16, 34, 0.72);
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: 'Space Grotesk', 'Segoe UI', sans-serif;
  background:
    radial-gradient(1200px 700px at 80% 5%, rgba(0, 229, 255, 0.18), transparent 45%),
    radial-gradient(900px 600px at 12% 88%, rgba(0, 133, 255, 0.22), transparent 52%),
    linear-gradient(145deg, var(--bg0), var(--bg1) 48%, var(--bg2));
  color: var(--text);
}
.canvas {
  width: 1080px;
  height: 1350px;
  margin: 0 auto;
  position: relative;
  overflow: hidden;
  padding: 64px 72px;
}
.canvas::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(to right, var(--line) 1px, transparent 1px),
    linear-gradient(to bottom, var(--line) 1px, transparent 1px);
  background-size: 52px 52px;
  mask-image: radial-gradient(circle at center, black 32%, transparent 100%);
  pointer-events: none;
}
.badge {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  border: 1px solid rgba(128, 236, 255, 0.35);
  border-radius: 999px;
  padding: 10px 18px;
  font-size: 18px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #a8f4ff;
  background: rgba(8, 23, 44, 0.6);
  box-shadow: 0 0 22px rgba(30, 189, 255, 0.25);
}
h1 {
  margin: 30px 0 20px;
  font-size: 68px;
  line-height: 1.05;
  letter-spacing: -0.02em;
}
.subtitle {
  margin: 0;
  max-width: 900px;
  color: var(--muted);
  font-size: 28px;
  line-height: 1.35;
}
.row {
  margin-top: 42px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
}
.card {
  background: linear-gradient(160deg, rgba(10, 26, 49, 0.86), rgba(6, 16, 30, 0.78));
  border: 1px solid rgba(116, 246, 255, 0.18);
  border-radius: 22px;
  padding: 24px;
  box-shadow: inset 0 0 28px rgba(69, 177, 255, 0.08), 0 12px 30px rgba(0, 0, 0, 0.36);
}
.card h3 {
  margin: 0 0 12px;
  font-size: 24px;
}
.card p {
  margin: 0;
  font-size: 20px;
  color: #b8c7de;
  line-height: 1.35;
}
.big {
  margin-top: 24px;
  background: var(--glass);
  border: 1px solid rgba(127, 236, 255, 0.3);
  border-radius: 24px;
  padding: 30px;
}
.big ul {
  list-style: none;
  padding: 0;
  margin: 0;
}
.big li {
  font-size: 28px;
  line-height: 1.4;
  margin: 12px 0;
}
.big li::before {
  content: "▸ ";
  color: #70f0ff;
}
.footer {
  position: absolute;
  left: 72px;
  right: 72px;
  bottom: 56px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-family: 'JetBrains Mono', monospace;
  color: #90a6c3;
  font-size: 18px;
}
.kpi {
  color: #8bffdf;
  font-weight: 700;
}
"""


def creative_html(title: str, badge: str, subtitle: str, bullets: list[str], cards: list[tuple[str, str]], footer: str) -> str:
    cards_html = "\n".join(
        f"<div class='card'><h3>{h}</h3><p>{p}</p></div>" for h, p in cards
    )
    bullets_html = "\n".join(f"<li>{x}</li>" for x in bullets)
    return f"""<!doctype html>
<html>
<head>
<meta charset='utf-8' />
<meta name='viewport' content='width=device-width, initial-scale=1' />
<title>{title}</title>
<style>{BASE_CSS}</style>
</head>
<body>
  <main class='canvas'>
    <div class='badge'>{badge}</div>
    <h1>{title}</h1>
    <p class='subtitle'>{subtitle}</p>
    <section class='row'>{cards_html}</section>
    <section class='big'><ul>{bullets_html}</ul></section>
    <div class='footer'>
      <span>Dashform CLI • Build for Agents</span>
      <span class='kpi'>{footer}</span>
    </div>
  </main>
</body>
</html>
"""


def deep_demo_html() -> str:
    css = BASE_CSS + """
    .demo {
      width: 1440px;
      margin: 0 auto;
      padding: 50px 80px 80px;
      position: relative;
    }
    .hero h1 { font-size: 86px; max-width: 980px; }
    .hero p { font-size: 28px; max-width: 980px; color: #b8c7de; }
    .grid4 {
      margin-top: 30px;
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 16px;
    }
    .k {
      background: rgba(8, 21, 42, 0.72);
      border: 1px solid rgba(127, 236, 255, 0.24);
      border-radius: 16px;
      padding: 18px;
    }
    .k .v { font-size: 40px; font-weight: 800; color: #8bffdf; }
    .k .n { font-size: 16px; color: #9eb0cb; text-transform: uppercase; letter-spacing: 0.08em; }
    .flow {
      margin-top: 34px;
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 18px;
    }
    .f {
      padding: 22px;
      border-radius: 16px;
      background: linear-gradient(150deg, rgba(7,17,32,0.8), rgba(10,26,49,0.85));
      border: 1px solid rgba(126, 245, 255, 0.22);
      min-height: 270px;
    }
    .f h3 { margin: 0 0 12px; font-size: 28px; }
    .f p { margin: 0; color: #b7c7df; font-size: 20px; line-height: 1.4; }
    .timeline {
      margin-top: 30px;
      background: rgba(9, 18, 36, 0.75);
      border: 1px solid rgba(127,236,255,0.25);
      border-radius: 18px;
      padding: 22px;
    }
    .timeline li {
      font-size: 24px;
      color: #d7e3f8;
      line-height: 1.4;
      margin: 8px 0;
      list-style: none;
    }
    .timeline li::before { content: "◎ "; color: #72f3ff; }
    """
    return f"""<!doctype html>
<html>
<head>
<meta charset='utf-8' />
<meta name='viewport' content='width=device-width, initial-scale=1' />
<title>Dashform Deep Demo</title>
<style>{css}</style>
</head>
<body>
  <div class='demo'>
    <section class='hero'>
      <div class='badge'>Deep GTM Demo</div>
      <h1>From intent signal to conversion in one autonomous loop</h1>
      <p>OpenClaw discovers pain signals, Dashform CLI provides the stable form layer, and your 24h agent keeps iterating messaging based on response quality.</p>
    </section>
    <section class='grid4'>
      <div class='k'><div class='v'>24h</div><div class='n'>Agent Runtime</div></div>
      <div class='k'><div class='v'>4</div><div class='n'>Platforms</div></div>
      <div class='k'><div class='v'>2x</div><div class='n'>GTM Tracks</div></div>
      <div class='k'><div class='v'>CLI</div><div class='n'>Agent-native Layer</div></div>
    </section>
    <section class='flow'>
      <article class='f'><h3>1) Detect Demand</h3><p>Reddit/X/LinkedIn/TikTok scanning surfaces high-intent pain language around low-quality leads and brittle form automation.</p></article>
      <article class='f'><h3>2) Generate Queue</h3><p>Execution queue auto-builds 3-step outreach: trauma alliance, paradigm shift, and CLI insertion with UTM-tagged CTA links.</p></article>
      <article class='f'><h3>3) Publish + Learn</h3><p>Autoposter publishes controlled content velocity. KPI files update every cycle. Messaging improves by segment and platform.</p></article>
    </section>
    <section class='timeline'>
      <ul>
        <li>Minute 0-5: collect fresh signal clusters</li>
        <li>Minute 5-10: update social post queue and long-tail replies</li>
        <li>Minute 10-30: execute conservative posting actions</li>
        <li>Minute 30+: export KPI snapshot for operator review</li>
      </ul>
    </section>
    <div class='footer'>
      <span>Demo Stack: OpenClaw + Dashform CLI + GTM Queue</span>
      <span class='kpi'>Silicon Valley AI Startup Mode</span>
    </div>
  </div>
</body>
</html>
"""


def write_creatives(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)

    creatives = [
        (
            "creative_01_agent_native.html",
            creative_html(
                "Build for Agents. Not for Clicks.",
                "Dashform CLI Launch",
                "CLIs are now the native surface for AI operators. No DOM fragility, no visual parsing bottlenecks.",
                [
                    "Text-in / text-out pipelines for deterministic automation",
                    "--json output for machine-parsed orchestration",
                    "One command from prompt to deployable form",
                ],
                [
                    ("Agent Problem", "Most forms are GUI-first. Agents hit an interaction wall."),
                    ("Dashform Shift", "Forms become terminal-native infrastructure."),
                    ("Ops Impact", "Faster iteration, lower break rate, cleaner handoff."),
                    ("Signal", "It is 2026: Build for Agents."),
                ],
                "Latency down, throughput up",
            ),
        ),
        (
            "creative_02_gtm_loop.html",
            creative_html(
                "24h Marketing Loop for Dashform CLI",
                "OpenClaw Powered",
                "Find pain, publish insight, route interest, and optimize copy in continuous cycles.",
                [
                    "Dual track: agency owners + AI developers",
                    "Live queue updates every 2 minutes",
                    "Long-tail Reddit reply opportunities auto-ranked",
                ],
                [
                    ("Track A", "Low-fit lead pain for agency founders"),
                    ("Track B", "Brittle DOM pain for builders"),
                    ("Radar", "Fresh subreddit intent signals"),
                    ("Output", "Actionable queue with CTA-ready copy"),
                ],
                "Always-on GTM execution",
            ),
        ),
        (
            "creative_03_cli_commands.html",
            creative_html(
                "Command Layer for Human Data Collection",
                "CLI > API Wrangling",
                "When agents need structured human input, Dashform CLI is the shortest path from intent to execution.",
                [
                    "dashform forms create",
                    "dashform forms list --json",
                    "dashform submissions export",
                ],
                [
                    ("Auth", "One login, secure local config"),
                    ("CRUD", "Create/update/delete forms from terminal"),
                    ("Export", "CSV/JSON output for downstream automation"),
                    ("Safety", "Confirmation guards on destructive ops"),
                ],
                "Agent-native command surface",
            ),
        ),
        (
            "creative_04_outcome.html",
            creative_html(
                "From Raw Traffic to Qualified Pipeline",
                "Revenue Ops",
                "Stop optimizing for volume. Start optimizing for fit and conversion confidence.",
                [
                    "Pre-booking qualification for sales protection",
                    "Segmented outreach by pain language",
                    "Content + reply queues generated from live signals",
                ],
                [
                    ("Before", "Noisy leads, wasted discovery calls"),
                    ("After", "Scored intake and clean pipeline routing"),
                    ("Effort", "Lean automation with OpenClaw + CLI"),
                    ("Velocity", "Ship campaigns in minutes"),
                ],
                "Quality pipeline > vanity metrics",
            ),
        ),
    ]

    files = []
    for name, html in creatives:
        p = out_dir / name
        p.write_text(html, encoding="utf-8")
        files.append(p)

    deep = out_dir / "deep_demo_dashform.html"
    deep.write_text(deep_demo_html(), encoding="utf-8")
    files.append(deep)

    captions = out_dir / "post_captions_en.md"
    captions.write_text(
        dedent(
            """
            # Dashform CLI Social Captions

            1. Build for Agents, not for brittle click paths. Dashform CLI turns form ops into deterministic terminal flows. #AIAgents #CLI #SaaS
            2. We run a 24h GTM loop: detect pain signals, generate queue, publish insight, optimize by response quality. #GrowthEngineering #StartupOps
            3. If your agent can deploy infra but cannot collect structured human input, your pipeline is still incomplete. #DevTools #Automation
            4. Quality pipeline beats vanity traffic. Filter low-fit early and protect sales hours. #B2B #LeadGen #RevenueOps
            """
        ).lstrip(),
        encoding="utf-8",
    )

    return files + [captions]


def run_cmd(cmd: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore", env=env)


def parse_media_path(output: str) -> Path | None:
    m = re.search(r"MEDIA:([^\r\n]+)", output)
    if not m:
        return None
    raw = m.group(1).strip()
    raw = raw.replace("~", str(Path.home()))
    return Path(raw).expanduser()


def render_pngs_with_openclaw(out_dir: Path, html_files: list[Path], profile: str = "openclaw") -> list[Path]:
    openclaw_bin = PROJECT_ROOT / ".openclaw_runtime" / "node_modules" / ".bin" / "openclaw.cmd"
    if not openclaw_bin.exists():
        raise FileNotFoundError(f"openclaw runtime missing: {openclaw_bin}")

    cfg = Path.home() / ".openclaw" / "openclaw.json"
    env = os.environ.copy()
    env["OPENCLAW_CONFIG_PATH"] = str(cfg)

    port = 8765
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port)],
        cwd=str(out_dir),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        time.sleep(1.8)
        run_cmd([str(openclaw_bin), "browser", "--browser-profile", profile, "--json", "start"], env=env)

        rendered = []
        for html in html_files:
            url = f"http://127.0.0.1:{port}/{html.name}"
            opened = run_cmd(
                [str(openclaw_bin), "browser", "--browser-profile", profile, "--json", "open", url],
                env=env,
            )
            try:
                payload = json.loads(opened.stdout or "{}")
            except Exception:
                payload = {}
            target_id = str(payload.get("targetId", "")).strip()
            if not target_id:
                continue

            run_cmd(
                [
                    str(openclaw_bin),
                    "browser",
                    "--browser-profile",
                    profile,
                    "wait",
                    "--target-id",
                    target_id,
                    "--load",
                    "domcontentloaded",
                    "--timeout-ms",
                    "45000",
                ],
                env=env,
            )
            run_cmd(
                [
                    str(openclaw_bin),
                    "browser",
                    "--browser-profile",
                    profile,
                    "wait",
                    "--target-id",
                    target_id,
                    "--time",
                    "1200",
                    "--timeout-ms",
                    "15000",
                ],
                env=env,
            )

            shot = run_cmd(
                [
                    str(openclaw_bin),
                    "browser",
                    "--browser-profile",
                    profile,
                    "--timeout",
                    "60000",
                    "screenshot",
                    target_id,
                    "--full-page",
                ],
                env=env,
            )
            media = parse_media_path((shot.stdout or "") + "\n" + (shot.stderr or ""))
            if media and media.exists():
                out_png = out_dir / (html.stem + ".png")
                shutil.copyfile(media, out_png)
                rendered.append(out_png)

            run_cmd([str(openclaw_bin), "browser", "--browser-profile", profile, "close", target_id], env=env)

        return rendered
    finally:
        server.terminate()
        try:
            server.wait(timeout=4)
        except Exception:
            server.kill()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate Dashform visual marketing pack")
    p.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    p.add_argument("--no-render", action="store_true", help="Only write HTML and caption files")
    p.add_argument("--browser-profile", default="openclaw")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    files = write_creatives(out_dir)
    html_files = [p for p in files if p.suffix.lower() == ".html"]

    rendered = []
    if not args.no_render:
        try:
            rendered = render_pngs_with_openclaw(out_dir, html_files, profile=args.browser_profile)
        except Exception as exc:
            print(json.dumps({"error": str(exc), "phase": "render"}, ensure_ascii=False))

    manifest = {
        "out_dir": str(out_dir),
        "html_files": [str(x) for x in html_files],
        "rendered_png": [str(x) for x in rendered],
        "extra_files": [str(x) for x in files if x.suffix.lower() != ".html"],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
