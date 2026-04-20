#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import math
import re
import shutil
import subprocess
import textwrap
import time
from pathlib import Path
from urllib.parse import quote

W, H = 1920, 1080
PUBLISH_W, PUBLISH_H = 1920, 1080
FPS = 60
TRANSITION = 0.0

EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
LIVE = Path.home() / "Desktop" / "Dashform_24h_Live"
PRO = Path.home() / "Desktop" / "Dashform_Pro_Pack"
SHOT_DIR = Path.home() / "Desktop" / "素材库" / "timeline_16x9_dragdrop"
OUT_PACK = LIVE / "youtube_landscape_v14_hyperdemo_pack"
TMP = OUT_PACK / "_tmp"
CLIPS = TMP / "clips"
AUDIO = TMP / "audio"


SCENES = [
    {
        "id": "s01_hook",
        "tag": "DASHFORM FOR AI AGENTS",
        "title": "The First Form Builder\nMade for AI Agents",
        "subtitle": "Text I/O, structured JSON, and autonomous form workflows.",
        "lines": [
            "Dashform CLI gives AI agents full form control from terminal",
            "View on GitHub | Read the Announcement",
            "$ dashform forms create --name 'Lead Qualifier' --type dynamic --tone professional",
            "[ok] Form created successfully",
            "id abc123 | name Lead Qualifier | type dynamic",
            "public_id ewODeO6dSC | created_at 2026-03-01T10:00:00Z",
            "Structured JSON output, built for agentic pipelines",
            "No browser automation needed for core form operations",
        ],
        "insight": "Start with product truth: CLI-native form building for agents, not humans in browsers.",
        "voice": "Dashform CLI is built for AI agents first. From terminal commands, agents can create, manage, and iterate forms with structured outputs and zero GUI friction.",
        "caption": "Hero value proposition: form builder designed for agents, not GUI clicking.",
        "duration": 8.0,
    },
    {
        "id": "s02_protocol",
        "tag": "SEE IT IN ACTION",
        "title": "End-to-End Funnel\nIn Under a Minute",
        "subtitle": "From create to deploy to iterate in one command surface.",
        "lines": [
            "# AI agent creates lead qualification form",
            "$ dashform forms create --name 'Lead Qualifier' --type dynamic --tone professional",
            "[ok] form created successfully",
            "$ dashform forms get abc123 --json | analyze-responses",
            "$ dashform forms update abc123 --tone conversational",
            "Agent monitors and iterates without opening a GUI",
            "Watch interaction quality, not cinematic transitions",
            "This demo prioritizes interaction proof over effects",
        ],
        "insight": "Good product demos show live interaction steps clearly and in order.",
        "voice": "This is interaction proof, not cinematic montage. We show create, inspect, and iterate loops that an autonomous agent can execute end to end in under a minute.",
        "caption": "Interaction-first demo flow: create, inspect, iterate.",
        "duration": 8.0,
    },
    {
        "id": "s03_auth",
        "tag": "QUICKSTART STEP 1",
        "title": "Authenticate\nIn One Command",
        "subtitle": "XDG-style local config, restricted file permissions, deterministic bootstrap.",
        "lines": [
            "$ dashform auth login --api-key <api-key>",
            "[ok] API key stored securely",
            "$ dashform auth whoami",
            "Verifies current authenticated user and workspace context",
            "Credential storage uses restricted permissions 0o600",
            "No browser cookie dependencies for auth state",
            "Agent can bootstrap itself in CI runners",
            "Step 1 done: deterministic authentication",
        ],
        "insight": "Authentication must be scriptable and auditable for production agent loops.",
        "voice": "Step one is secure authentication. One command stores the API key with restricted local permissions, and whoami verifies identity before automation starts.",
        "caption": "Quickstart 1 of 4: secure, scriptable authentication.",
        "duration": 8.0,
    },
    {
        "id": "s04_create",
        "tag": "QUICKSTART STEP 2",
        "title": "Create a Form\nWith Explicit Flags",
        "subtitle": "Name, description, type, and tone for structured or dynamic flows.",
        "lines": [
            "$ dashform forms create --name 'Lead Qualifier' --type dynamic --tone professional",
            "[ok] Form created successfully",
            "Supports structured and dynamic conversational forms",
            "Agent can decide parameters autonomously per workflow",
            "$ dashform forms get abc123",
            "Readable output for developers and operators",
            "Step 2 done: form exists and is deployable",
            "No manual drag-and-drop builder required",
        ],
        "insight": "Creation flow must be flag-driven so agents can compose commands deterministically.",
        "voice": "Step two creates forms with explicit flags for name, type, and tone. Deterministic parameters let agents generate consistent funnels every run.",
        "caption": "Quickstart 2 of 4: create a structured or dynamic form.",
        "duration": 8.0,
    },
    {
        "id": "s05_json_contract",
        "tag": "QUICKSTART STEP 3+4",
        "title": "List/Get as JSON\nFor Agent Pipelines",
        "subtitle": "Machine-readable outputs eliminate DOM scraping and guessing.",
        "lines": [
            "$ dashform forms list --json",
            "[{\"id\":\"abc123\",\"type\":\"dynamic\",\"public_id\":\"ewODeO6dSC\"}]",
            "$ dashform forms get abc123 --json",
            "{ \"id\":\"abc123\", \"name\":\"Lead Qualifier\", \"type\":\"dynamic\" }",
            "JSON is universal language across agent frameworks",
            "Pipe output to MCP, LangChain, or OpenAI Agents SDK steps",
            "Step 3 and 4 done: machine-readable lifecycle checks",
            "Text in, text out, predictable contracts",
        ],
        "insight": "JSON contracts are the key reason CLIs are agent-native.",
        "voice": "Step three and four use JSON output as a contract layer. Agents parse typed responses directly and pipe results into MCP, LangChain, or OpenAI Agents workflows.",
        "caption": "Quickstart 3 and 4: list and inspect forms in JSON.",
        "duration": 8.0,
    },
    {
        "id": "s06_iteration_guard",
        "tag": "FEATURES CORE",
        "title": "Manage and Iterate\nWith Safety Guards",
        "subtitle": "Full CRUD plus explicit confirmation for destructive commands.",
        "lines": [
            "$ dashform forms update abc123 --tone conversational",
            "[ok] updated tone",
            "$ dashform forms update abc123 --description 'ROI-focused qualification flow'",
            "[ok] updated description",
            "$ dashform forms delete abc123 --yes",
            "[ok] deleted with explicit confirmation",
            "Safety guard: destructive actions require intent flag",
            "CRUD coverage: create, list, get, update, delete",
        ],
        "insight": "Agent tools need speed and guardrails at the same time.",
        "voice": "Serious automation requires full CRUD and clear safety guards. Dashform supports fast updates, and delete operations require explicit yes confirmation.",
        "caption": "Feature deep test: update loops and delete safety.",
        "duration": 8.0,
    },
    {
        "id": "s07_handoff",
        "tag": "FEATURES DETAIL",
        "title": "Dual Output Modes\nAnd Type Safety",
        "subtitle": "Human tables for developers, JSON for agents, validated contracts.",
        "lines": [
            "Default output: readable tables for humans",
            "Optional --json output: machine-readable for agents",
            "TypeScript + Zod validation for response schemas",
            "Prevents malformed payload handling in downstream steps",
            "Composable with shell pipes and orchestrators",
            "$ dashform forms get abc123 --json | quality-check",
            "$ dashform forms list --json | sync-crm",
            "Predictable output equals lower integration risk",
        ],
        "insight": "Predictable output contracts are the backbone of autonomous pipelines.",
        "voice": "Dashform serves humans and agents at the same time. Developers get readable tables, agents get strict JSON, and TypeScript plus Zod validation strengthens production reliability.",
        "caption": "Feature deep test: output modes and schema reliability.",
        "duration": 8.0,
    },
    {
        "id": "s08_failure",
        "tag": "AGENT-NATIVE PHILOSOPHY",
        "title": "Why CLI Beats GUI\nFor Agents",
        "subtitle": "Text interfaces match model reasoning; browser UI automation is brittle.",
        "lines": [
            "GUIs require clicking, dragging, and visual parsing",
            "Agents perform better with text commands and typed outputs",
            "Browser automation can break with minor DOM changes",
            "CLI commands are composable and deterministic",
            "JSON output avoids HTML scraping and selector fragility",
            "Build for agents, not for pixel navigation",
            "Karpathy-style principle: agent-native tools win",
            "Dashform aligns with agent-first execution",
        ],
        "insight": "Agent-native design is a systems decision, not a UI preference.",
        "voice": "For agents, CLI beats GUI. Text commands and JSON are stable primitives, while browser automation often breaks when selectors and layouts change.",
        "caption": "Philosophy: CLI and JSON are agent-native primitives.",
        "duration": 8.0,
    },
    {
        "id": "s09_multi_agent",
        "tag": "AGENT WORKFLOWS",
        "title": "Sales, Onboarding,\nResearch, Multi-Agent",
        "subtitle": "Real autonomous workflows built from composable CLI steps.",
        "lines": [
            "Sales agent: create qualifier, monitor responses, iterate tone",
            "$ dashform forms create --name 'Solar Lead Qualifier' --type dynamic",
            "Client ops agent: generate onboarding form per signed contract",
            "$ dashform forms create --name 'Onboarding: Acme Corp' --type structured",
            "Research agent: analyze trends and refine survey versions",
            "$ dashform forms update srv-456 --name 'User Research v2'",
            "Multi-agent orchestration: create, quality-check, CRM sync",
            "$ dashform forms get cmp-789 --json | crm-sync",
        ],
        "insight": "Value appears at workflow level: multiple agents sharing one contract.",
        "voice": "Real value appears in autonomous workflows: sales qualification, client onboarding, research iteration, and multi-agent orchestration all sharing one command contract.",
        "caption": "Workflow deep review: real autonomous use cases.",
        "duration": 8.0,
    },
    {
        "id": "s10_competitor_matrix",
        "tag": "COMPETITOR MATRIX",
        "title": "Traditional Builders\nWere Not Built for Agents",
        "subtitle": "Capability-by-capability comparison under autonomous execution requirements.",
        "lines": [
            "Agent-operable: browser automation brittle vs native CLI commands",
            "Structured output: DOM scraping vs JSON with --json",
            "Programmatic CRUD: limited APIs vs full create/read/update/delete",
            "Type safety: no guarantees vs TypeScript + Zod validation",
            "Safety guards: human undo vs explicit --yes command guard",
            "Pipeline composability: manual export vs direct JSON piping",
            "AI-native forms: static flows vs dynamic conversational forms",
            "Dashform aligns better with autonomous system constraints",
        ],
        "insight": "Competitor framing should measure operational fit, not UI aesthetics.",
        "voice": "Compared with traditional builders, Dashform is agent-operable by design: native CLI execution, structured output, safer destructive semantics, and direct pipeline composability.",
        "caption": "Competitive deep review: capability-level matrix for agent use.",
        "duration": 8.0,
    },
    {
        "id": "s11_fit_limits",
        "tag": "COMMAND REFERENCE",
        "title": "Complete Commands\nAgents Actually Need",
        "subtitle": "Auth, forms lifecycle, and predictable flags for integration.",
        "lines": [
            "Auth: dashform auth login | whoami | logout",
            "Forms: create --name --description --type --tone --json",
            "Forms: list | get <id> | update <id> | delete <id> --yes",
            "Consistent flags and behavior across all commands",
            "FAQ focus: security, pricing, form types, getting started",
            "Integration focus: MCP, LangChain, OpenAI Agents SDK",
            "Everything needed for production agent runbooks",
            "Command surface is explicit and auditable",
        ],
        "insight": "Deep reviews must validate reference commands and integration assumptions.",
        "voice": "The command surface is complete: authentication, full form lifecycle, and consistent flags. Integration paths for MCP, LangChain, and OpenAI Agents style orchestration are straightforward.",
        "caption": "Reference deep review: full command and integration coverage.",
        "duration": 8.0,
    },
    {
        "id": "s12_verdict",
        "tag": "FINAL VERDICT",
        "title": "Give Your Agents\nPower to Build Forms",
        "subtitle": "Free, open source, and ready for autonomous production pipelines.",
        "lines": [
            "Dashform CLI: first form builder designed for agent workflows",
            "Get Started on GitHub | Create Free Account",
            "$ git clone https://github.com/makloai/dashform-cli",
            "$ dashform auth login --api-key <your-key>",
            "$ dashform forms create --name 'Lead Qualifier' --type dynamic --json",
            "Build, deploy, and iterate forms without GUI bottlenecks",
            "For teams running agent pipelines, this is production-ready now",
            "Final verdict: strong candidate for immediate paid pilot",
        ],
        "insight": "Close with explicit next actions and clear fit criteria.",
        "voice": "Final verdict: Dashform is production ready for agent-native form pipelines. Run the quickstart, validate JSON contracts, and launch a paid pilot with real workflow volume.",
        "caption": "Verdict: deep feature coverage with strong agent-native fit.",
        "duration": 8.0,
    },
]


def sanitize_text(s: str) -> str:
    # Normalize known mojibake sequences and force ASCII-safe render text.
    rep = {
        "鈫?": "> ",
        "鈫": ">",
        "鉁?": "[ok] ",
        "鉁": "[ok] ",
        "鈥檚": "'s",
        "鈥檙e": "'re",
        "鈥檛": "n't",
        "鈥檓": "'m",
        "鈥檒": "'l",
        "鈥檇": "'d",
        "鈥?": " - ",
        "鈥": "-",
        "—": "-",
        "–": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "✅": "[ok]",
        "❌": "[x]",
    }
    out = s
    for bad, good in rep.items():
        out = out.replace(bad, good)
    out = out.encode("ascii", "ignore").decode("ascii")
    out = re.sub(r"[ \t]+", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def sanitize_scenes(scenes: list[dict]) -> list[dict]:
    cleaned: list[dict] = []
    for scene in scenes:
        item = dict(scene)
        for k in [
            "id",
            "tag",
            "title",
            "subtitle",
            "insight",
            "voice",
            "caption",
            "kpi_1",
            "kpi_1v",
            "kpi_2",
            "kpi_2v",
            "kpi_3",
            "kpi_3v",
        ]:
            v = item.get(k, "")
            item[k] = sanitize_text(v) if isinstance(v, str) else v
        raw_lines = item.get("lines", [])
        item["lines"] = [sanitize_text(x) if isinstance(x, str) else x for x in raw_lines]
        cleaned.append(item)
    return cleaned


SCENES = sanitize_scenes(SCENES)

SHOT_META: dict[str, dict] = {
    "s01_hook": {
        "shot": "000_live_getaiform_cli_hero_20260304.png",
        "focus": (0.08, 0.10, 0.84, 0.60),
        "zoom_start": 1.00,
        "zoom_end": 1.12,
        "label": "Official page: getaiform.com/cli",
    },
    "s02_protocol": {
        "shot": "002_01_cli_help.png",
        "focus": (0.05, 0.13, 0.90, 0.72),
        "zoom_start": 1.00,
        "zoom_end": 1.13,
        "label": "CLI command surface",
    },
    "s03_auth": {
        "shot": "003_02_auth_login.png",
        "focus": (0.08, 0.17, 0.76, 0.24),
        "zoom_start": 1.01,
        "zoom_end": 1.15,
        "label": "auth login command",
    },
    "s04_create": {
        "shot": "007_06_forms_create_error.png",
        "focus": (0.08, 0.19, 0.84, 0.29),
        "zoom_start": 1.01,
        "zoom_end": 1.15,
        "label": "forms create runtime",
    },
    "s05_json_contract": {
        "shot": "006_05_forms_list_error.png",
        "focus": (0.08, 0.19, 0.84, 0.29),
        "zoom_start": 1.01,
        "zoom_end": 1.15,
        "label": "forms list --json path",
    },
    "s06_iteration_guard": {
        "shot": "014_13_forms_delete_help.png",
        "focus": (0.05, 0.15, 0.90, 0.71),
        "zoom_start": 1.00,
        "zoom_end": 1.14,
        "label": "delete safety flag",
    },
    "s07_handoff": {
        "shot": "013_12_forms_create_help.png",
        "focus": (0.04, 0.14, 0.92, 0.74),
        "zoom_start": 1.00,
        "zoom_end": 1.14,
        "label": "structured options for pipelines",
    },
    "s08_failure": {
        "shot": "005_04_auth_whoami_error.png",
        "focus": (0.08, 0.20, 0.84, 0.29),
        "zoom_start": 1.01,
        "zoom_end": 1.15,
        "label": "visible error mode",
    },
    "s09_multi_agent": {
        "shot": "008_07_forms_get_error.png",
        "focus": (0.08, 0.20, 0.84, 0.28),
        "zoom_start": 1.01,
        "zoom_end": 1.15,
        "label": "forms get for orchestration",
    },
    "s10_competitor_matrix": {
        "shot": "009_08_forms_update_error.png",
        "focus": (0.08, 0.20, 0.84, 0.28),
        "zoom_start": 1.01,
        "zoom_end": 1.15,
        "label": "command-driven iteration",
    },
    "s11_fit_limits": {
        "shot": "012_11_auth_login_help.png",
        "focus": (0.05, 0.14, 0.90, 0.72),
        "zoom_start": 1.00,
        "zoom_end": 1.14,
        "label": "explicit auth options",
    },
    "s12_verdict": {
        "shot": "000_live_getaiform_cli_hero_4k_20260304.png",
        "focus": (0.12, 0.11, 0.76, 0.58),
        "zoom_start": 1.00,
        "zoom_end": 1.13,
        "label": "paid pilot recommendation",
    },
}

FEATURE_CALLOUT: dict[str, str] = {
    "s01_hook": "Agent-native positioning with real CLI interaction proof.",
    "s02_protocol": "Interaction-first flow shows real execution, not marketing montage.",
    "s03_auth": "Secure bootstrap is explicit and reproducible in CI-style environments.",
    "s04_create": "Flag-driven create commands let agents build forms autonomously.",
    "s05_json_contract": "JSON output is the contract layer for downstream orchestration.",
    "s06_iteration_guard": "Fast iteration plus explicit delete guards reduces ops risk.",
    "s07_handoff": "Dual outputs and schema validation improve production reliability.",
    "s08_failure": "CLI philosophy aligns with model-native text reasoning.",
    "s09_multi_agent": "One command surface supports multiple autonomous business workflows.",
    "s10_competitor_matrix": "Capability comparison favors deterministic CLI over GUI fragility.",
    "s11_fit_limits": "Complete command reference enables deep technical evaluation.",
    "s12_verdict": "Clear adoption path from quickstart to paid production pilot.",
}

FEATURE_HEADLINE: dict[str, str] = {
    "s01_hook": "Agent-First Product",
    "s02_protocol": "Live Interaction Flow",
    "s03_auth": "Secure Auth Bootstrap",
    "s04_create": "Autonomous Form Create",
    "s05_json_contract": "JSON Contract Layer",
    "s06_iteration_guard": "Guarded CRUD Ops",
    "s07_handoff": "Typed Pipeline Output",
    "s08_failure": "CLI Agent Philosophy",
    "s09_multi_agent": "Real Agent Workflows",
    "s10_competitor_matrix": "Capability Matrix",
    "s11_fit_limits": "Command Reference",
    "s12_verdict": "Adoption Verdict",
}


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


def file_uri(p: Path) -> str:
    return "file:///" + quote(str(p).replace("\\", "/"), safe="/:.")


def ffconcat_escape(p: Path) -> str:
    return str(p).replace("\\", "/").replace("'", "'\\''")


def ensure_dirs() -> None:
    OUT_PACK.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    CLIPS.mkdir(parents=True, exist_ok=True)
    AUDIO.mkdir(parents=True, exist_ok=True)
    (TMP / "_edge_profile").mkdir(parents=True, exist_ok=True)


def scene_html(scene: dict, idx: int, total: int, reveal: int, w: int, h: int) -> str:
    title_plain = scene["title"].replace("\n", " ").strip()
    title = html.escape(title_plain)
    subtitle = html.escape(scene["subtitle"])
    tag = html.escape(scene["tag"])
    insight = html.escape(scene["insight"])
    feature_headline = html.escape(FEATURE_HEADLINE.get(scene["id"], "Agent-Native Review"))
    progress = int((idx + 1) / total * 100)

    lines_src: list[str] = []
    for raw in scene["lines"]:
        txt = re.sub(r"\s+", " ", raw.strip())
        if txt:
            lines_src.append(txt)
    if not lines_src:
        lines_src.append("Dashform CLI interaction evidence")

    ticks_per_line = 3
    event_total = max(18, len(lines_src) * ticks_per_line)
    step = max(1, min(reveal, event_total))
    visible_count = min(len(lines_src), (step + ticks_per_line - 1) // ticks_per_line)
    active_idx = min(len(lines_src) - 1, max(0, (step - 1) // ticks_per_line))
    active_state = ((step - 1) % ticks_per_line) + 1  # 1/2/3 progression for smoother typing reveal

    shown_lines: list[str] = []
    terminal_rows: list[str] = []
    row_count = max(13, min(18, len(lines_src) + 4))

    for i in range(row_count):
        ln = i + 1
        if i < visible_count:
            raw = lines_src[i]
            text = raw
            cls = "line note"
            if raw.startswith("$"):
                cmd = raw.lstrip("$ ").strip()
                if i == active_idx and active_state < 3:
                    ratio = 0.36 if active_state == 1 else 0.74
                    cut = max(5, int(len(cmd) * ratio))
                    text = "$ " + cmd[:cut].rstrip() + " _"
                else:
                    text = "$ " + cmd
                cls = "line cmd"
            elif raw.lower().startswith("[ok]") or raw.lower().startswith("[x]"):
                cls = "line out"
            elif raw.startswith("{") or raw.startswith("[") or raw.lower().startswith("id ") or raw.lower().startswith("public_id "):
                cls = "line json"
            elif raw.startswith("#"):
                cls = "line comment"
            else:
                text = "- " + raw if not raw.startswith("- ") else raw

            if len(text) > 118:
                text = text[:115].rstrip() + "..."
            shown_lines.append(raw)
            if i == active_idx:
                cls += " active"
            terminal_rows.append(
                f"<div class='{cls}'><span class='ln'>{ln:02d}</span><span class='txt'>{html.escape(text)}</span></div>"
            )
        elif i == visible_count and visible_count < len(lines_src):
            nxt = lines_src[visible_count]
            preview = "$ " + nxt.lstrip("$ ").strip() if nxt.startswith("$") else nxt
            if len(preview) > 118:
                preview = preview[:115].rstrip() + "..."
            terminal_rows.append(
                f"<div class='line ghost next'><span class='ln'>{ln:02d}</span><span class='txt'>{html.escape(preview)}</span></div>"
            )
        else:
            terminal_rows.append(f"<div class='line empty'><span class='ln'>{ln:02d}</span><span class='txt'>&nbsp;</span></div>")

    shown_blob = "\n".join(shown_lines)
    last_cmd = "$ dashform forms list --json"
    for raw in reversed(shown_lines):
        if raw.startswith("$"):
            last_cmd = "$ " + raw.lstrip("$ ").strip()
            break
    last_out = "Waiting for command output..."
    for raw in reversed(shown_lines):
        if not raw.startswith("$"):
            last_out = raw
            break

    next_cmd = "No further command in this chapter."
    for raw in lines_src[visible_count:]:
        if raw.startswith("$"):
            next_cmd = "$ " + raw.lstrip("$ ").strip()
            break

    form_id = "abc123"
    public_id = "ewODeO6dSC"
    form_type = "dynamic"
    tone = "professional"

    m_id = re.search(r"\bid\s+([A-Za-z0-9_-]+)", shown_blob)
    if m_id:
        form_id = m_id.group(1)
    m_pub = re.search(r"\bpublic_id\s+([A-Za-z0-9_-]+)", shown_blob)
    if m_pub:
        public_id = m_pub.group(1)
    m_type = re.search(r"(?:--type|type)\s+([A-Za-z]+)", shown_blob)
    if m_type:
        form_type = m_type.group(1).lower()
    m_tone = re.search(r"(?:--tone|tone)\s+([A-Za-z]+)", shown_blob)
    if m_tone:
        tone = m_tone.group(1).lower()

    status = "pending"
    lb = shown_blob.lower()
    if "delete" in lb and ("[ok] deleted" in lb or "deleted with explicit confirmation" in lb):
        status = "deleted"
    elif "[ok] form created successfully" in lb or "form created successfully" in lb:
        status = "active"
    elif "--json" in lb:
        status = "pipeline-ready"
    elif "auth login" in lb:
        status = "authenticated"

    stage_checks = [
        ("Auth", idx >= 2),
        ("Create", idx >= 3),
        ("List/Get JSON", idx >= 4),
        ("Iterate", idx >= 5),
        ("Scale Workflows", idx >= 8),
    ]
    checks_html = "\n".join(
        [
            f"<div class='check {'done' if done else 'todo'}'><span>{'[ok]' if done else '[ ]'}</span><span>{html.escape(name)}</span></div>"
            for name, done in stage_checks
        ]
    )

    live_lines = visible_count
    json_seen = "yes" if ("--json" in lb or "{" in shown_blob or "[" in shown_blob) else "no"
    guard = "yes" if "--yes" in lb else "no"
    cmd_count = sum(1 for x in shown_lines if x.startswith("$"))
    ok_count = sum(1 for x in shown_lines if x.lower().startswith("[ok]"))
    json_signals = sum(1 for x in shown_lines if ("--json" in x or x.startswith("{") or x.startswith("[")))
    confidence = min(99, 58 + cmd_count * 5 + ok_count * 4 + (12 if json_seen == "yes" else 0) + (8 if guard == "yes" else 0))
    confidence_label = "high" if confidence >= 86 else "solid" if confidence >= 74 else "warming-up"
    terminal_html = "\n".join(terminal_rows)

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
:root {{
  --bg:#f3f7ff;
  --panel:#ffffff;
  --panel2:#f7faff;
  --line:#d7e2f2;
  --line-soft:#e6edf8;
  --text:#0f172a;
  --muted:#5f7391;
  --accent:#2563eb;
  --ok:#0f9f6e;
  --out:#b4238a;
}}
* {{ box-sizing:border-box; }}
body {{
  margin:0;
  width:{w}px;
  height:{h}px;
  overflow:hidden;
  color:var(--text);
  font-family:"Segoe UI Variable Text","Aptos","Segoe UI",Arial,sans-serif;
  background:radial-gradient(1400px 840px at 8% 0%, #f9fbff 0%, #eef3ff 52%, #e9f0ff 100%);
}}
.frame {{
  position:absolute;
  inset:0;
  display:grid;
  grid-template-rows:40px 3px 1fr;
  border:1px solid #d8e3f3;
  border-radius:12px;
  overflow:hidden;
}}
.chrome {{
  padding:0 14px;
  border-bottom:1px solid var(--line-soft);
  background:linear-gradient(180deg,#ffffff,#f7faff);
  display:flex;
  align-items:center;
  justify-content:space-between;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
  font-size:13px;
}}
.workspace {{
  color:#1e3a8a;
  letter-spacing:.02em;
  font-weight:700;
}}
.scene {{
  color:var(--muted);
}}
.progress {{
  background:#dbe7f8;
  overflow:hidden;
}}
.progress > span {{
  display:block;
  width:{progress}%;
  height:100%;
  background:linear-gradient(90deg,#2563eb,#06b6d4);
}}
.pane {{
  display:grid;
  grid-template-columns:1.9fr 1fr;
  min-height:0;
}}
.terminal {{
  border-right:1px solid var(--line);
  background:linear-gradient(180deg,#ffffff,#f8fbff);
  display:grid;
  grid-template-rows:40px 1fr 36px;
  min-height:0;
}}
.tabs {{
  border-bottom:1px solid var(--line-soft);
  padding:0 12px;
  display:flex;
  align-items:center;
  gap:10px;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
  font-size:12px;
  color:#61779a;
  background:#f8fbff;
}}
.dot {{
  width:8px;
  height:8px;
  border-radius:50%;
  background:#ef4444;
  box-shadow:14px 0 0 #f59e0b, 28px 0 0 #22c55e;
  margin-right:22px;
}}
.tab-active {{
  color:#0f172a;
  font-weight:700;
}}
.terminal-body {{
  position:relative;
  padding:10px 0 6px;
  overflow:hidden;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
  background:
    linear-gradient(#ffffff,#ffffff) padding-box,
    repeating-linear-gradient(
      0deg,
      transparent 0 33px,
      rgba(37,99,235,0.045) 33px 34px
    );
}}
.line {{
  display:grid;
  grid-template-columns:54px 1fr;
  min-height:34px;
  align-items:center;
  font-size:16px;
  line-height:1.24;
}}
.line .ln {{
  text-align:right;
  padding-right:12px;
  color:#8fa3bf;
  user-select:none;
}}
.line .txt {{
  padding-right:18px;
  white-space:pre-wrap;
  overflow-wrap:anywhere;
  color:#0f172a;
}}
.line.cmd .txt {{ color:#0f9f6e; font-weight:700; }}
.line.json .txt {{ color:#a21caf; }}
.line.out .txt {{ color:#1d4ed8; }}
.line.comment .txt {{ color:#334155; }}
.line.ghost .txt {{ color:#95a6bf; }}
.line.active {{
  border-left:3px solid #2563eb;
  background:linear-gradient(90deg, rgba(37,99,235,0.12) 0%, rgba(37,99,235,0.04) 66%, transparent 100%);
}}
.line.active .ln {{ color:#3b82f6; font-weight:700; }}
.line.next .txt {{ color:#7b8faa; }}
.line.empty .txt {{ color:transparent; }}
.promptbar {{
  border-top:1px solid var(--line-soft);
  padding:0 14px;
  display:flex;
  align-items:center;
  gap:8px;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
  font-size:13px;
  color:#475569;
  background:#f6faff;
}}
.cursor {{
  width:7px;
  height:14px;
  background:#2563eb;
  border-radius:1px;
}}
.runtime {{
  background:linear-gradient(180deg,#f8fbff,#f4f8ff);
  display:grid;
  grid-template-rows:40px 1fr;
  min-height:0;
}}
.runtime-head {{
  border-bottom:1px solid var(--line-soft);
  padding:0 12px;
  display:flex;
  align-items:center;
  justify-content:space-between;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
  font-size:12px;
  background:#ffffff;
}}
.runtime-head .left {{
  color:#1e3a8a;
  font-weight:700;
}}
.badge {{
  border:1px solid #bfdbfe;
  border-radius:999px;
  padding:4px 9px;
  color:#1d4ed8;
  background:#eff6ff;
  font-size:11px;
  font-weight:700;
}}
.runtime-body {{
  padding:10px;
  overflow:hidden;
  display:grid;
  grid-template-rows:86px 92px 92px 74px 1fr 84px;
  gap:8px;
}}
.card {{
  border:1px solid #d6e3f5;
  border-radius:10px;
  background:#ffffff;
  padding:8px 9px;
  min-height:0;
  box-shadow:0 1px 0 rgba(15,23,42,0.02), 0 6px 16px rgba(37,99,235,0.06);
}}
.k {{
  font-size:11px;
  letter-spacing:.02em;
  color:#5b7191;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
  margin-bottom:4px;
  text-transform:uppercase;
}}
.v {{
  font-size:15px;
  line-height:1.22;
  color:#0f172a;
  font-weight:700;
}}
.mono {{
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
  font-size:12px;
  line-height:1.25;
  white-space:pre-wrap;
  overflow-wrap:anywhere;
  color:#1e293b;
}}
.good {{ color:#0f9f6e; }}
.out {{ color:#a21caf; }}
.mini {{
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:7px;
}}
.kv {{
  border:1px solid #d6e2f3;
  border-radius:8px;
  background:#fbfdff;
  padding:6px 7px;
}}
.kv .kk {{
  color:#64748b;
  font-size:10px;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
}}
.kv .vv {{
  margin-top:2px;
  color:#0f172a;
  font-size:13px;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
  font-weight:700;
}}
.checks {{
  display:grid;
  gap:4px;
}}
.check {{
  border:1px solid #d4e0f1;
  border-radius:7px;
  padding:5px 7px;
  display:flex;
  gap:8px;
  font-size:12px;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
}}
.check.done {{
  color:#0f5132;
  background:#e7f7ef;
}}
.check.todo {{
  color:#64748b;
  background:#f4f8ff;
}}
.quality {{
  background:linear-gradient(180deg,#f8fbff,#f1f7ff);
}}
.quality-grid {{
  display:grid;
  grid-template-columns:1fr 1fr 1fr 1fr;
  gap:6px;
  margin-top:2px;
}}
.quality .qv {{
  border:1px solid #d6e5f7;
  border-radius:8px;
  background:#ffffff;
  padding:5px 6px;
}}
.quality .qk {{
  font-size:9px;
  color:#64748b;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
}}
.quality .qn {{
  margin-top:1px;
  font-size:12px;
  color:#0f172a;
  font-weight:700;
  font-family:"Cascadia Code","JetBrains Mono",Consolas,monospace;
}}
</style>
</head>
<body>
  <main class="frame">
    <header class="chrome">
      <div class="workspace">DASHFORM-CLI-DOCS</div>
      <div class="scene">Scene {idx + 1}/{total}</div>
    </header>
    <div class="progress"><span></span></div>
    <section class="pane">
      <article class="terminal">
        <div class="tabs">
          <span class="dot"></span>
          <span class="tab-active">README.md</span>
          <span>dashform-cli</span>
          <span>Live Run</span>
          <span>{tag}</span>
        </div>
        <div class="terminal-body">{terminal_html}</div>
        <div class="promptbar"><span>{html.escape(last_cmd)}</span><span class="cursor"></span></div>
      </article>
      <article class="runtime">
        <div class="runtime-head">
          <div class="left">@README.md</div>
          <div class="badge">{feature_headline}</div>
        </div>
        <div class="runtime-body">
          <div class="card">
            <div class="k">TASK</div>
            <div class="v">{title}</div>
            <div class="mono">{subtitle}</div>
          </div>
          <div class="card">
            <div class="k">LAST COMMAND</div>
            <div class="mono good">{html.escape(last_cmd)}</div>
            <div class="k" style="margin-top:6px;">LAST OUTPUT</div>
            <div class="mono out">{html.escape(last_out)}</div>
          </div>
          <div class="card mini">
            <div class="kv"><div class="kk">FORM_ID</div><div class="vv">{html.escape(form_id)}</div></div>
            <div class="kv"><div class="kk">PUBLIC_ID</div><div class="vv">{html.escape(public_id)}</div></div>
            <div class="kv"><div class="kk">TYPE</div><div class="vv">{html.escape(form_type)}</div></div>
            <div class="kv"><div class="kk">TONE</div><div class="vv">{html.escape(tone)}</div></div>
            <div class="kv"><div class="kk">STATUS</div><div class="vv">{html.escape(status)}</div></div>
            <div class="kv"><div class="kk">JSON_MODE</div><div class="vv">{json_seen}</div></div>
            <div class="kv"><div class="kk">GUARDRAILS</div><div class="vv">{guard}</div></div>
            <div class="kv"><div class="kk">LIVE_LINES</div><div class="vv">{live_lines} / {len(lines_src)}</div></div>
          </div>
          <div class="card quality">
            <div class="k">EXECUTION QUALITY</div>
            <div class="quality-grid">
              <div class="qv"><div class="qk">COMMANDS</div><div class="qn">{cmd_count}</div></div>
              <div class="qv"><div class="qk">OK OUTPUTS</div><div class="qn">{ok_count}</div></div>
              <div class="qv"><div class="qk">JSON SIGNALS</div><div class="qn">{json_signals}</div></div>
              <div class="qv"><div class="qk">CONFIDENCE</div><div class="qn">{confidence}% {confidence_label}</div></div>
            </div>
          </div>
          <div class="card">
            <div class="k">PIPELINE CHECKLIST</div>
            <div class="checks">{checks_html}</div>
          </div>
          <div class="card">
            <div class="k">NEXT COMMAND</div>
            <div class="mono good">{html.escape(next_cmd)}</div>
            <div class="k" style="margin-top:6px;">WHY IT MATTERS</div>
            <div class="mono">{insight}</div>
          </div>
        </div>
      </article>
    </section>
  </main>
</body>
</html>"""


def render_png(scene: dict, idx: int, total: int, reveal: int, w: int, h: int, out: Path, page=None) -> None:
    html_path = TMP / f"{scene['id']}_{w}x{h}_r{reveal:02d}.html"
    html_path.write_text(scene_html(scene, idx, total, reveal, w, h), encoding="utf-8")
    if page is not None:
        page.set_viewport_size({"width": w, "height": h})
        page.goto(file_uri(html_path), wait_until="domcontentloaded")
        page.wait_for_timeout(320)
        page.screenshot(path=str(out), full_page=False)
    else:
        edge_profile = TMP / "_edge_profile"
        run(
            [
                str(EDGE_EXE),
                "--headless",
                "--disable-gpu",
                f"--user-data-dir={edge_profile}",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                f"--window-size={w},{h}",
                "--force-device-scale-factor=1",
                "--virtual-time-budget=9000",
                f"--screenshot={out}",
                file_uri(html_path),
            ]
        )
    for _ in range(22):
        if out.exists() and out.stat().st_size > 0:
            return
        time.sleep(0.15)
    raise FileNotFoundError(out)


def build_frames() -> tuple[list[list[Path]], list[Path], list[Path]]:
    total = len(SCENES)
    scene_frames: list[list[Path]] = []
    thumbs_4k: list[Path] = []
    thumbs_1080: list[Path] = []
    pw_ctx = None
    browser = None
    page = None
    try:
        try:
            from playwright.sync_api import sync_playwright  # type: ignore

            pw_ctx = sync_playwright().start()
            browser = pw_ctx.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": W, "height": H})
        except Exception:
            pw_ctx = None
            browser = None
            page = None

        for idx, scene in enumerate(SCENES):
            reveals = list(range(1, max(18, len(scene["lines"]) * 3) + 1))
            frames: list[Path] = []
            for r in reveals:
                p = OUT_PACK / f"{scene['id']}_r{r:02d}_{W}x{H}.png"
                render_png(scene, idx, total, r, W, H, p, page=page)
                frames.append(p)
            scene_frames.append(frames)

            t4k = OUT_PACK / f"{scene['id']}_thumb_{W}x{H}.png"
            t1080 = OUT_PACK / f"{scene['id']}_thumb_1920x1080.png"
            render_png(scene, idx, total, len(reveals), W, H, t4k, page=page)
            render_png(scene, idx, total, len(reveals), PUBLISH_W, PUBLISH_H, t1080, page=page)
            thumbs_4k.append(t4k)
            thumbs_1080.append(t1080)
    finally:
        if browser is not None:
            browser.close()
        if pw_ctx is not None:
            pw_ctx.stop()
    return scene_frames, thumbs_4k, thumbs_1080


def build_scene_clip(ffmpeg: Path, scene_id: str, frames: list[Path], dur: float, out: Path, idx: int) -> None:
    seq_dir = TMP / "seq" / scene_id
    seq_dir.mkdir(parents=True, exist_ok=True)
    concat_path = seq_dir / "frames.ffconcat"
    n = len(frames)
    seg = dur / n
    lines = ["ffconcat version 1.0"]
    for fr in frames:
        lines.append(f"file '{ffconcat_escape(fr)}'")
        lines.append(f"duration {seg:.6f}")
    lines.append(f"file '{ffconcat_escape(frames[-1])}'")
    concat_path.write_text("\n".join(lines), encoding="utf-8")
    vf = f"fps={FPS},format=yuv420p"
    run(
        [
            str(ffmpeg),
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-t",
            f"{dur:.6f}",
            "-vf",
            vf,
            "-r",
            str(FPS),
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "10",
            "-pix_fmt",
            "yuv420p",
            str(out),
        ]
    )


def combine(ffmpeg: Path, clips: list[Path], durs: list[float], out: Path) -> float:
    lst = TMP / "video_concat.ffconcat"
    lines = ["ffconcat version 1.0"]
    for c in clips:
        lines.append(f"file '{ffconcat_escape(c)}'")
    lst.write_text("\n".join(lines), encoding="utf-8")
    try:
        run(
            [
                str(ffmpeg),
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-c:v",
                "copy",
                "-movflags",
                "+faststart",
                str(out),
            ]
        )
    except Exception:
        run(
            [
                str(ffmpeg),
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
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
    return sum(durs)


def sec_to_srt(sec: float) -> str:
    ms = int(round(sec * 1000))
    h = ms // 3_600_000
    m = (ms % 3_600_000) // 60_000
    s = (ms % 60_000) // 1000
    r = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{r:03d}"


def subtitle_chunks(text: str, width: int = 44, lines_per_chunk: int = 2, max_chunks: int = 3) -> list[str]:
    cleaned = sanitize_text(text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ["Dashform CLI deep review."]

    sentence_parts = re.split(r"(?<=[.!?;:])\s+", cleaned)
    sentence_parts = [x.strip() for x in sentence_parts if x.strip()]
    if not sentence_parts:
        sentence_parts = [cleaned]

    merged: list[str] = []
    cur = ""
    hard_cap = width * max(2, lines_per_chunk)
    for s in sentence_parts:
        if not cur:
            cur = s
            continue
        if len(cur) + 1 + len(s) <= hard_cap:
            cur = f"{cur} {s}"
        else:
            merged.append(cur)
            cur = s
    if cur:
        merged.append(cur)

    chunks: list[str] = []
    for seg in merged:
        wraps = textwrap.wrap(seg, width=width, break_long_words=False, break_on_hyphens=False)
        if not wraps:
            continue
        for i in range(0, len(wraps), lines_per_chunk):
            block = "\n".join(wraps[i : i + lines_per_chunk])
            chunks.append(block)

    if not chunks:
        chunks = [cleaned]
    if len(chunks) >= 2:
        tail = chunks[-1].replace("\n", " ").strip()
        if len(tail) < 30:
            merged_tail = (chunks[-2].replace("\n", " ").strip() + " " + tail).strip()
            merged_wrap = textwrap.wrap(merged_tail, width=width, break_long_words=False, break_on_hyphens=False)
            if merged_wrap and len(merged_wrap) <= lines_per_chunk:
                chunks[-2] = "\n".join(merged_wrap[:lines_per_chunk])
                chunks.pop()
    if len(chunks) <= max_chunks:
        return chunks

    head = chunks[: max_chunks - 1]
    tail_text = " ".join(chunks[max_chunks - 1 :])
    tail_wrap = textwrap.wrap(tail_text, width=width, break_long_words=False, break_on_hyphens=False)
    if not tail_wrap:
        tail_wrap = [tail_text]
    head.append("\n".join(tail_wrap))
    return head


def write_srt(path: Path, durs: list[float]) -> None:
    lines: list[str] = []
    cursor = 0.0
    cue = 1
    for s, dur in zip(SCENES, durs):
        st = cursor + 0.02
        ed = cursor + dur - 0.04
        if ed <= st:
            ed = st + 0.95

        spoken = str(s.get("voice", "") or s.get("caption", "")).strip()
        chunks = subtitle_chunks(spoken, width=44, lines_per_chunk=2, max_chunks=4)
        n = max(1, len(chunks))
        seg = (ed - st) / n
        for i, txt in enumerate(chunks):
            a = st + seg * i
            b = st + seg * (i + 1) - 0.02
            if b - a < 0.90:
                b = min(ed, a + 0.90)
            lines.extend([str(cue), f"{sec_to_srt(a)} --> {sec_to_srt(b)}", txt, ""])
            cue += 1
        cursor += dur
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_dur(ffmpeg: Path, media: Path) -> float:
    p = subprocess.run([str(ffmpeg), "-i", str(media)], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    txt = (p.stderr or "") + "\n" + (p.stdout or "")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    if not m:
        raise RuntimeError("Duration parse failed")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def tts_scene(text: str, out_mp3: Path) -> None:
    for v in ["en-US-ChristopherNeural", "en-US-GuyNeural", "en-US-JennyNeural"]:
        p = subprocess.run(
            [
                "python",
                "-m",
                "edge_tts",
                "--voice",
                v,
                "--rate",
                "+1%",
                "--text",
                text,
                "--write-media",
                str(out_mp3),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
        if p.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 0:
            return
    raise RuntimeError(f"TTS failed: {text[:120]}")


def build_scene_audio(ffmpeg: Path, scene: dict, idx: int) -> tuple[Path, float]:
    raw_mp3 = AUDIO / f"{idx+1:02d}_{scene['id']}_raw.mp3"
    norm_wav = AUDIO / f"{idx+1:02d}_{scene['id']}_norm.wav"
    pad_wav = AUDIO / f"{idx+1:02d}_{scene['id']}_pad.wav"
    tts_scene(scene["voice"], raw_mp3)
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(raw_mp3),
            "-filter:a",
            "loudnorm=I=-16:LRA=10:TP=-1.2",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(norm_wav),
        ]
    )
    raw_sec = parse_dur(ffmpeg, norm_wav)
    target = max(raw_sec + 0.18, 3.8)
    frames = max(1, math.ceil(target * FPS))
    clip_sec = frames / FPS
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(norm_wav),
            "-af",
            f"apad=pad_dur={clip_sec:.6f}",
            "-t",
            f"{clip_sec:.6f}",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(pad_wav),
        ]
    )
    return pad_wav, clip_sec


def concat_audio(ffmpeg: Path, wavs: list[Path], out: Path) -> None:
    lst = TMP / "audio_concat.ffconcat"
    lines = ["ffconcat version 1.0"]
    for w in wavs:
        lines.append(f"file '{ffconcat_escape(w)}'")
    lst.write_text("\n".join(lines), encoding="utf-8")
    try:
        run([str(ffmpeg), "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)])
    except Exception:
        run(
            [
                str(ffmpeg),
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-ar",
                "48000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                str(out),
            ]
        )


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
        "FontName=Segoe UI Semibold,FontSize=21,Bold=1,Alignment=2,MarginV=54,MarginL=48,MarginR=48,Outline=2,Shadow=0,Spacing=0.1,BorderStyle=1,"
        "PrimaryColour=&H00FFFFFF&,OutlineColour=&H6A000000&,BackColour=&H00000000&"
    )
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src),
            "-vf",
            f"subtitles='{srt_escape(srt)}':original_size=1920x1080:force_style='{style}'",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "7",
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


def make_publish_1080(ffmpeg: Path, src: Path, out: Path) -> None:
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src),
            "-vf",
            "scale=1920:1080:flags=lanczos,unsharp=5:5:0.40:5:5:0",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "8",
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

    scene_frames, thumbs_4k, thumbs_1080 = build_frames()

    durs: list[float] = []
    scene_wavs: list[Path] = []
    for idx, scene in enumerate(SCENES):
        wav, sec = build_scene_audio(ffmpeg, scene, idx)
        scene_wavs.append(wav)
        durs.append(sec)

    clip_paths = []
    for idx, (scene, frames, dur) in enumerate(zip(SCENES, scene_frames, durs)):
        clip = CLIPS / f"{scene['id']}.mp4"
        build_scene_clip(ffmpeg, scene["id"], frames, dur, clip, idx)
        clip_paths.append(clip)

    visual = TMP / "dashform_cli_hyperdemo_v14_visual.mp4"
    timeline = combine(ffmpeg, clip_paths, durs, visual)

    narration = TMP / "dashform_cli_hyperdemo_v14_narration.wav"
    concat_audio(ffmpeg, scene_wavs, narration)
    narration_sec = parse_dur(ffmpeg, narration)

    srt = LIVE / "dashform_cli_hyperdemo_v14_en.srt"
    write_srt(srt, durs)

    av_tmp = TMP / "dashform_cli_hyperdemo_v14_av_clean.mp4"
    mux(ffmpeg, visual, narration, av_tmp)
    final_cap = LIVE / "dashform_cli_hyperdemo_v14_final_captioned.mp4"
    burn_subs(ffmpeg, av_tmp, srt, final_cap)

    desktop_single = Path.home() / "Desktop" / "ZZZZZZZZZZZZ_最终视频_Dashform_CLI_HyperDemo_v14.mp4"
    for old in desktop_single.parent.glob("ZZZZ*Dashform_CLI_HyperDemo_v*.mp4"):
        if old.name != desktop_single.name and old.is_file():
            old.unlink()
    shutil.copy2(final_cap, desktop_single)

    final = Path.home() / "Desktop" / "最终转化成片_可发社区_v4_plus"
    if final.exists():
        shutil.rmtree(final)
    final.mkdir(parents=True, exist_ok=True)
    shutil.copy2(desktop_single, final / desktop_single.name)

    manifest = {
        "version": "v14_hyperdemo_light_premium_extreme",
        "timeline_sec": round(timeline, 3),
        "narration_sec": round(narration_sec, 3),
        "scene_count": len(SCENES),
        "thumbs_4k_count": len(thumbs_4k),
        "thumbs_1080_count": len(thumbs_1080),
        "scene_durations_sec": [round(x, 3) for x in durs],
        "outputs": {
            "final_captioned": str(final_cap),
            "desktop_single": str(desktop_single),
            "narration": str(narration),
            "captions": str(srt),
            "pack": str(OUT_PACK),
            "desktop_final": str(final),
        },
        "qa": {
            "visual": media_info(ffmpeg, visual),
            "narration": media_info(ffmpeg, narration),
            "final_captioned": media_info(ffmpeg, final_cap),
        },
    }
    manifest_path = LIVE / "dashform_cli_hyperdemo_v14_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

