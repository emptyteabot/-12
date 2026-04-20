#!/usr/bin/env python3
"""
Build dual-track GTM execution queue from OpenClaw v2 outputs.

Inputs (default):
- data/openclaw/line_a/openclaw_leads_latest.json
- data/openclaw/line_b/openclaw_leads_latest.json
- data/openclaw/radar_reddit/openclaw_leads_latest.json

Outputs (Desktop/BD_Live_Results):
- gtm_execution_queue_latest.csv
- gtm_execution_queue_latest.json
- gtm_line_a_dm_500.csv
- gtm_line_b_dm_500.csv
- gtm_execution_brief.md
- gtm_reddit_long_tail_queue.md
- live_leads_latest.json
- live_leads_latest.csv
- live_kpi.json
- Desktop/昨晚获客运行汇报.html (group-share dashboard, auto overwrite each incremental run)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import os
import re
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List
from urllib.parse import quote


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DESKTOP_DIR = Path.home() / "Desktop" / "BD_Live_Results"
DEFAULT_MEETING_HTML = Path.home() / "Desktop" / "昨晚获客运行汇报.html"
DEFAULT_LINE_A_JSON = PROJECT_ROOT / "data" / "openclaw" / "line_a" / "openclaw_leads_latest.json"
DEFAULT_LINE_B_JSON = PROJECT_ROOT / "data" / "openclaw" / "line_b" / "openclaw_leads_latest.json"
DEFAULT_RADAR_JSON = PROJECT_ROOT / "data" / "openclaw" / "radar_reddit" / "openclaw_leads_latest.json"


TECH_HINTS = (
    "cli",
    "api",
    "agent",
    "automation",
    "playwright",
    "dom",
    "typeform",
    "dashform",
    "form stack",
)

BIZ_HINTS = (
    "agency",
    "bad leads",
    "low fit",
    "tire kicker",
    "unqualified",
    "sales call",
    "smma",
    "seo",
    "ui ux",
)

A_LINE_SUBREDDITS = {
    "agencyowners",
    "entrepreneur",
    "smallbusiness",
    "marketingagency",
    "saas",
    "digitalmarketing",
    "seo",
    "web_design",
    "freelance",
    "sales",
}

B_LINE_SUBREDDITS = {
    "autogpt",
    "langchain",
    "claudeai",
    "chatgptcoding",
    "ai_agents",
    "webdev",
    "saas",
    "openai",
    "localllama",
    "machinelearning",
    "programming",
    "learnprogramming",
    "webscraping",
    "playwright",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def now_local() -> datetime:
    return datetime.now().astimezone()


def norm(v: object) -> str:
    return " ".join(str(v or "").split()).strip()


def slug(v: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", norm(v).lower()).strip("_")


def clamp(n: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(n)))


def parse_collected_at(value: str) -> datetime | None:
    s = norm(value)
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def extract_comment_count(access_hint: str) -> int:
    m = re.search(r"comments:(\d+)", norm(access_hint), re.I)
    return int(m.group(1)) if m else 0


def lead_key(row: Dict) -> str:
    base = "|".join(
        [
            norm(row.get("platform", "")).lower(),
            norm(row.get("post_url", "")).split("?", 1)[0].lower(),
            norm(row.get("author", "")).lower(),
            norm(row.get("content", ""))[:160].lower(),
        ]
    )
    return hashlib.sha1(base.encode("utf-8", "ignore")).hexdigest()


def extract_subreddit(row: Dict) -> str:
    keyword = norm(row.get("keyword", ""))
    source_url = norm(row.get("source_url", ""))
    post_url = norm(row.get("post_url", ""))

    m = re.search(r"subreddit:([A-Za-z0-9_]+)", keyword, re.I)
    if m:
        return m.group(1)
    m = re.search(r"/r/([A-Za-z0-9_]+)/", post_url)
    if m:
        return m.group(1)
    m = re.search(r"/r/([A-Za-z0-9_]+)", source_url)
    if m:
        return m.group(1)
    return ""


def infer_segment(row: Dict) -> str:
    source_line = norm(row.get("source_line", ""))
    if source_line == "line_b":
        return "ai_developer"
    if source_line == "line_a":
        return "b2b_agency_owner"

    bag = " ".join(
        [
            norm(row.get("keyword", "")),
            norm(row.get("content", "")),
            norm(row.get("author", "")),
            norm(row.get("source_url", "")),
        ]
    ).lower()

    if any(x in bag for x in TECH_HINTS):
        return "ai_developer"
    if any(x in bag for x in BIZ_HINTS):
        return "b2b_agency_owner"

    return "ai_developer" if norm(row.get("platform", "")).lower() in {"x", "reddit"} else "b2b_agency_owner"


def infer_track(segment: str) -> str:
    return "B_tech_cli" if segment == "ai_developer" else "A_business_filter"


def infer_pain_tags(row: Dict) -> List[str]:
    bag = " ".join(
        [
            norm(row.get("keyword", "")),
            norm(row.get("content", "")),
            norm(row.get("source_url", "")),
        ]
    ).lower()
    tags: List[str] = []

    mapping = {
        "tire-kickers": ["bad leads", "unqualified", "low fit", "junk lead", "tire"],
        "wasted-discovery-calls": ["sales call", "discovery", "wasting time", "close rate"],
        "dom-instability": ["dom", "selector", "automation failed", "scraper broke"],
        "need-cli-api-gateway": ["cli", "api", "agent", "typeform alt", "dashform"],
    }

    for tag, keys in mapping.items():
        if any(k in bag for k in keys):
            tags.append(tag)

    if not tags:
        seg = infer_segment(row)
        if seg == "ai_developer":
            tags = ["dom-instability", "need-cli-api-gateway"]
        else:
            tags = ["tire-kickers", "wasted-discovery-calls"]

    return tags


def compute_ai_weight(row: Dict) -> Dict[str, object]:
    intent = clamp(float(row.get("intent_confidence", 0) or 0), 0, 100)
    score = clamp(float(row.get("score", 0) or 0), 0, 10)
    score_100 = score * 10.0

    dt = parse_collected_at(norm(row.get("collected_at", "")))
    age_hours = 168.0
    if dt is not None:
        age_hours = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0)
    recency_100 = clamp(100.0 - age_hours * 2.0, 0, 100)

    source_line = norm(row.get("source_line", "")).lower()
    source_bonus = 8.0 if source_line in {"line_a", "line_b"} else 4.0

    subreddit = norm(row.get("subreddit", "")).lower()
    community_bonus = 6.0 if subreddit and subreddit in (A_LINE_SUBREDDITS | B_LINE_SUBREDDITS) else 0.0

    comments = extract_comment_count(norm(row.get("access_hint", "")))
    comments_bonus = clamp(comments * 0.8, 0, 12)

    tags = row.get("pain_tags", [])
    if not isinstance(tags, list):
        tags = [str(tags or "")]
    pain_bonus = 0.0
    if any("need-cli-api-gateway" in str(t) for t in tags):
        pain_bonus += 5.0
    if any("wasted-discovery-calls" in str(t) or "tire-kickers" in str(t) for t in tags):
        pain_bonus += 5.0

    raw = (0.52 * intent) + (0.26 * score_100) + (0.22 * recency_100)
    total = int(round(clamp(raw + source_bonus + community_bonus + comments_bonus + pain_bonus, 0, 100)))

    if total >= 88:
        tier = "S"
    elif total >= 78:
        tier = "A"
    elif total >= 66:
        tier = "B"
    else:
        tier = "C"

    reason = (
        f"intent:{int(intent)} score:{int(score)} recency:{int(recency_100)} "
        f"comments:{comments} source:{source_line or 'na'}"
    )
    return {
        "ai_weight": total,
        "ai_weight_tier": tier,
        "ai_weight_reason": reason,
    }


def build_utm_link(base_url: str, row: Dict) -> str:
    platform = norm(row.get("platform", "")).lower() or "unknown"
    track = norm(row.get("track_line", "")).lower() or "unknown"
    kw = slug(norm(row.get("keyword", ""))[:40] or "signal")
    lead_id = lead_key(row)[:12]

    sep = "&" if "?" in base_url else "?"
    return (
        f"{base_url}{sep}"
        f"utm_source={platform}"
        f"&utm_medium=manual_outreach"
        f"&utm_campaign=bd_24h_{track}"
        f"&utm_content={kw}"
        f"&lead_id={lead_id}"
    )


def build_steps(row: Dict, checkout_url: str) -> Dict[str, str]:
    segment = infer_segment(row)
    track = infer_track(segment)
    name = norm(row.get("author", "")) or "there"

    if track == "B_tech_cli":
        step1 = f"Hey {name}, your thread reflects a common issue: brittle browser-form automation under real traffic."
        step2 = "The shift is moving from page selectors to terminal-native CLI + structured gateway retries."
        step3 = f"Dashform CLI can be the stable form layer for agent workflows. Starter: {checkout_url}"
        subject = "CLI/API fix for unstable form automation"
        close_cta = "Open to a 15-minute technical walkthrough this week?"
    else:
        step1 = f"Hey {name}, this looks like the classic agency pain: low-fit leads burning sales hours."
        step2 = "The leverage point is pre-call qualification and reject routing before calendar booking."
        step3 = f"Dashform adds scoring + routing before sales calls. Starter: {checkout_url}"
        subject = "Cut low-fit leads before they waste sales calls"
        close_cta = "Open to a 15-minute demo to test fit for your pipeline?"

    message_1 = f"{step1} {step2} {step3}"
    message_2 = "If useful, I can map a minimal rollout path based on your current flow."

    long_tail_reply = ""
    if norm(row.get("platform", "")).lower() == "reddit" and norm(row.get("post_url", "")):
        long_tail_reply = (
            f"{step1} {step2} {step3} "
            "Not hard pitching, just sharing a workflow that reduced wasted pipeline time."
        )

    return {
        "segment": segment,
        "track_line": track,
        "subject": subject,
        "step_1_trauma_alliance": step1,
        "step_2_paradigm_shift": step2,
        "step_3_tool_insertion": step3,
        "message_1": message_1,
        "message_2": message_2,
        "long_tail_reply": long_tail_reply,
        "close_cta": close_cta,
    }


def load_source_rows(path: Path, source_line: str) -> List[Dict]:
    if not path.exists():
        return []
    try:
        obj = json.loads(path.read_text(encoding="utf-8", errors="ignore") or "{}")
    except Exception:
        return []

    leads = obj.get("leads", []) if isinstance(obj, dict) else []
    out: List[Dict] = []

    for row in leads if isinstance(leads, list) else []:
        if not isinstance(row, dict):
            continue
        out.append(
            {
                "source_line": source_line,
                "platform": norm(row.get("platform", "")).lower(),
                "keyword": norm(row.get("keyword", "")),
                "post_url": norm(row.get("post_url", "")),
                "source_url": norm(row.get("source_url", "")),
                "author": norm(row.get("author", "")),
                "author_url": norm(row.get("author_url", "")),
                "content": norm(row.get("content", "")),
                "score": int(row.get("score", 0) or 0),
                "intent_confidence": int(row.get("intent_confidence", row.get("confidence", 0)) or 0),
                "funnel_stage": norm(row.get("funnel_stage", "")),
                "collected_at": norm(row.get("collected_at", "")),
                "access_hint": norm(row.get("access_hint", "")),
            }
        )

    return out


def safe_read_json(path: Path) -> Dict:
    if not path.exists():
        return {}
    try:
        obj = json.loads(path.read_text(encoding="utf-8", errors="ignore") or "{}")
    except Exception:
        return {}
    return obj if isinstance(obj, dict) else {}


def read_csv_rows(path: Path) -> List[Dict]:
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return [dict(row) for row in csv.DictReader(f)]
    except Exception:
        return []


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            proc = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=8,
            )
            out = (proc.stdout or "").lower()
            if "no tasks are running" in out:
                return False
            return re.search(rf"\b{pid}\b", out) is not None
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def detect_data_root(project_root: Path) -> Path:
    iso = project_root / "data" / "openclaw_iso"
    if iso.exists():
        return iso
    return project_root / "data" / "openclaw"


def load_process_status(project_root: Path) -> List[Dict]:
    logs = project_root / "logs"
    dm_mapping = [
        ("line_a", "dm24h_line_a.pid"),
        ("line_b", "dm24h_line_b.pid"),
        ("radar_reddit", "dm24h_radar.pid"),
        ("exec_queue", "dm24h_queue.pid"),
        ("assets_loop", "dm24h_assets.pid"),
    ]
    legacy_mapping = [
        ("gateway", "gtm_gateway.pid"),
        ("line_a", "gtm_line_a.pid"),
        ("line_b", "gtm_line_b.pid"),
        ("reddit_radar", "gtm_reddit_radar.pid"),
        ("exec_queue", "gtm_exec_queue.pid"),
        ("feishu_reporter", "gtm_feishu_reporter.pid"),
    ]
    mapping = dm_mapping if any((logs / f).exists() for _, f in dm_mapping) else legacy_mapping
    rows: List[Dict] = []
    for label, pid_file in mapping:
        pid_path = logs / pid_file
        pid_text = ""
        if pid_path.exists():
            try:
                pid_text = (pid_path.read_text(encoding="utf-8", errors="ignore").splitlines() or [""])[0].strip()
            except Exception:
                pid_text = ""
        pid_int = int(pid_text) if pid_text.isdigit() else 0
        rows.append(
            {
                "label": label,
                "pid": pid_text,
                "alive": bool(pid_int and pid_alive(pid_int)),
            }
        )
    return rows


def load_scheduler_rows(project_root: Path) -> List[Dict]:
    data_root = detect_data_root(project_root)
    hb_map = {
        "line_a": data_root / "line_a_scheduler_heartbeat.json",
        "line_b": data_root / "line_b_scheduler_heartbeat.json",
        "radar_reddit": data_root / "radar_reddit_scheduler_heartbeat.json",
    }
    rows: List[Dict] = []
    for line, path in hb_map.items():
        hb = safe_read_json(path)
        rows.append(
            {
                "line": line,
                "status": norm(hb.get("status", "unknown")) or "unknown",
                "cycle": int(hb.get("cycle", 0) or 0),
                "updated_at": norm(hb.get("updated_at", "")),
                "next_run_at": norm(hb.get("next_run_at", "")),
            }
        )
    return rows


def collect_day_stats(project_root: Path, line: str, date_tag: str) -> Dict:
    data_root = detect_data_root(project_root)
    line_dir = data_root / line
    if not line_dir.exists():
        return {"line": line, "runs": 0, "posts": 0, "reads": 0, "leads": 0, "latest": "MISSING"}

    lead_files = sorted(line_dir.glob(f"openclaw_leads_{date_tag}*.json"))
    read_files = sorted(line_dir.glob(f"openclaw_reads_{date_tag}*.json"))

    lead_sum = 0
    for p in lead_files:
        lead_sum += int(safe_read_json(p).get("lead_count", 0) or 0)

    post_sum = 0
    read_sum = 0
    for p in read_files:
        obj = safe_read_json(p)
        post_sum += int(obj.get("post_count", 0) or 0)
        read_sum += int(obj.get("read_count", 0) or 0)

    latest = lead_files[-1].name if lead_files else "none"
    return {
        "line": line,
        "runs": len(lead_files),
        "posts": post_sum,
        "reads": read_sum,
        "leads": lead_sum,
        "latest": latest,
    }


def render_progress_bar(pct: float, warn: bool = False) -> str:
    w = max(0.0, min(100.0, float(pct)))
    cls = "warnfill" if warn else ""
    return f"<div class='track'><i class='{cls}' style='width:{w:.1f}%'></i></div>"


def write_group_dashboard_html(
    meeting_html_path: Path,
    queue: List[Dict],
    kpi_payload: Dict,
    out_dir: Path,
) -> str:
    local_now = now_local()
    y_date_tag = (local_now - timedelta(days=1)).strftime("%Y%m%d")
    y_label = (local_now - timedelta(days=1)).strftime("%Y-%m-%d")
    generated = local_now.strftime("%Y-%m-%d %H:%M:%S %z")

    proc_rows = load_process_status(PROJECT_ROOT)
    sched_rows = load_scheduler_rows(PROJECT_ROOT)
    alive = sum(1 for r in proc_rows if r.get("alive"))
    total_proc = len(proc_rows)
    online_rate = round((alive * 100.0 / total_proc), 1) if total_proc else 0.0

    line_a_stat = collect_day_stats(PROJECT_ROOT, "line_a", y_date_tag)
    line_b_stat = collect_day_stats(PROJECT_ROOT, "line_b", y_date_tag)
    radar_stat = collect_day_stats(PROJECT_ROOT, "radar_reddit", y_date_tag)
    total_runs = int(line_a_stat["runs"]) + int(line_b_stat["runs"]) + int(radar_stat["runs"])
    total_posts = int(line_a_stat["posts"]) + int(line_b_stat["posts"]) + int(radar_stat["posts"])
    total_leads_y = int(line_a_stat["leads"]) + int(line_b_stat["leads"]) + int(radar_stat["leads"])

    a_ready = int(kpi_payload.get("A_line_dm_ready", 0) or 0)
    b_ready = int(kpi_payload.get("B_line_dm_ready", 0) or 0)
    queue_count = int(kpi_payload.get("total_leads", len(queue)) or 0)

    # Fallback: if current queue is empty, show legacy rows from prior pipeline.
    sample_rows = list(queue[:20])
    legacy_path = out_dir / "live_send_queue.csv"
    legacy_rows = read_csv_rows(legacy_path)
    if not sample_rows and legacy_rows:
        sample_rows = legacy_rows[:20]

    platform_map: Dict[str, int] = {}
    source = queue if queue else legacy_rows
    for row in source:
        platform = norm(row.get("platform", "")).lower() or "unknown"
        platform_map[platform] = platform_map.get(platform, 0) + 1
    platform_items = sorted(platform_map.items(), key=lambda x: x[1], reverse=True)

    proc_html = []
    for r in proc_rows:
        badge = "ok" if r.get("alive") else "bad"
        state = "ONLINE" if r.get("alive") else "DOWN"
        proc_html.append(
            "<tr>"
            f"<td class='mono'>{html.escape(str(r.get('label', '')))}</td>"
            f"<td class='mono'>{html.escape(str(r.get('pid', '')))}</td>"
            f"<td><span class='badge {badge}'>{state}</span></td>"
            "</tr>"
        )

    sched_html = []
    for r in sched_rows:
        status = norm(r.get("status", "unknown")).lower()
        badge = "ok" if status == "ok" else ("warn" if status in {"booting", "running"} else "bad")
        sched_html.append(
            "<tr>"
            f"<td>{html.escape(str(r.get('line', '')))}</td>"
            f"<td><span class='badge {badge}'>{html.escape(str(r.get('status', 'unknown')))}</span></td>"
            f"<td>{int(r.get('cycle', 0) or 0)}</td>"
            f"<td class='mono'>{html.escape(str(r.get('updated_at', '')))}</td>"
            f"<td class='mono'>{html.escape(str(r.get('next_run_at', '')))}</td>"
            "</tr>"
        )

    line_html = [
        (
            "<tr>"
            f"<td>{label}</td><td>{stat['runs']}</td><td>{stat['posts']}</td><td>{stat['reads']}</td>"
            f"<td>{stat['leads']}</td><td class='mono'>{html.escape(str(stat['latest']))}</td>"
            "</tr>"
        )
        for label, stat in [
            ("A线（业务端）", line_a_stat),
            ("B线（技术端）", line_b_stat),
            ("Radar线（Reddit）", radar_stat),
        ]
    ]

    platform_html = []
    base_total = sum(platform_map.values())
    for name, cnt in platform_items:
        pct = round((cnt * 100.0 / base_total), 1) if base_total else 0.0
        platform_html.append(
            "<div class='bar-item'>"
            f"<div class='bar-top'><span>{html.escape(name)}</span><span>{cnt} 条（{pct}%）</span></div>"
            f"<div class='bar'><i style='width:{pct}%'></i></div>"
            "</div>"
        )
    if not platform_html:
        platform_html = ["<div class='empty'>暂无平台分布</div>"]

    sample_html = []
    top_rows = (queue if queue else legacy_rows)[:300]
    for r in sample_rows:
        url = norm(r.get("post_url", "")) or norm(r.get("contact_url", ""))
        subject = norm(r.get("subject", ""))
        tag = r.get("pain_tags", "")
        if isinstance(tag, list):
            tag = "; ".join(str(x) for x in tag)
        sample_html.append(
            "<tr>"
            f"<td>{html.escape(norm(r.get('platform', '')))}</td>"
            f"<td>{html.escape(norm(tag))}</td>"
            f"<td><a href='{html.escape(url)}' target='_blank' rel='noreferrer'>{html.escape(url)}</a></td>"
            f"<td>{html.escape(subject)}</td>"
            "</tr>"
        )
    if not sample_html:
        sample_html = ["<tr><td colspan='4'>暂无样本</td></tr>"]
    top_rows_html = []
    for i, r in enumerate(top_rows, start=1):
        post_url = norm(r.get("post_url", "")) or norm(r.get("contact_url", ""))
        author = norm(r.get("author", "")) or norm(r.get("username", "")) or "-"
        author_url = norm(r.get("author_url", "")) or norm(r.get("profile_url", ""))
        track = norm(r.get("track_line", "")) or norm(r.get("segment", "")) or "-"
        subreddit = norm(r.get("subreddit", ""))
        keyword = norm(r.get("keyword", "")) or "-"
        intent = norm(r.get("intent_confidence", "")) or "-"
        score = norm(r.get("score", "")) or "-"
        ai_weight = norm(r.get("ai_weight", "")) or "-"
        ai_tier = norm(r.get("ai_weight_tier", "")) or "-"
        collected_at = norm(r.get("collected_at", "")) or norm(r.get("time", "")) or "-"
        tag = r.get("pain_tags", "")
        if isinstance(tag, list):
            tag = "; ".join(str(x) for x in tag)
        elif not isinstance(tag, str):
            tag = str(tag or "")

        post_link = html.escape(post_url) if post_url else "-"
        if post_url:
            post_link = f"<a href='{html.escape(post_url)}' target='_blank' rel='noreferrer'>打开帖子</a>"
        author_link = html.escape(author)
        if author_url:
            author_link = f"<a href='{html.escape(author_url)}' target='_blank' rel='noreferrer'>{html.escape(author)}</a>"

        top_rows_html.append(
            "<tr>"
            f"<td class='mono'>{i}</td>"
            f"<td class='mono'>{html.escape(ai_weight)}</td>"
            f"<td>{html.escape(ai_tier)}</td>"
            f"<td>{html.escape(track)}</td>"
            f"<td>{html.escape(norm(r.get('platform', '')))}</td>"
            f"<td>{html.escape(subreddit)}</td>"
            f"<td>{author_link}</td>"
            f"<td>{post_link}</td>"
            f"<td>{html.escape(keyword)}</td>"
            f"<td>{html.escape(norm(tag))}</td>"
            f"<td class='mono'>{html.escape(intent)}</td>"
            f"<td class='mono'>{html.escape(score)}</td>"
            f"<td class='mono'>{html.escape(collected_at)}</td>"
            "</tr>"
        )
    if not top_rows_html:
        top_rows_html = ["<tr><td colspan='13'>暂无线索</td></tr>"]
    full_rows_html = top_rows_html
    full_rows_count = len(top_rows)

    a_pct = round(min(100.0, a_ready * 100.0 / 500), 1) if a_ready else 0.0
    b_pct = round(min(100.0, b_ready * 100.0 / 500), 1) if b_ready else 0.0
    reserve = len(legacy_rows)
    reserve_pct = round(min(100.0, reserve * 100.0 / 500), 1) if reserve else 0.0

    html_content = f"""<!doctype html>
<html lang='zh-CN'>
<head>
  <meta charset='utf-8' />
  <meta name='viewport' content='width=device-width, initial-scale=1' />
  <meta http-equiv='refresh' content='120' />
  <title>AI精准获客战报</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700;800&family=IBM+Plex+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;600&display=swap');
    :root {{ --ink:#12233a; --muted:#5a6f8f; --line:#d3deed; --surface:rgba(255,255,255,.86); }}
    * {{ box-sizing:border-box; }}
    body {{
      margin:0;
      color:var(--ink);
      font-family:'Sora','IBM Plex Sans','Noto Sans SC','Microsoft YaHei',sans-serif;
      background:
        radial-gradient(820px 450px at -8% -14%, #bbdcf8 0%, transparent 60%),
        radial-gradient(740px 430px at 106% -8%, #ffe5bb 0%, transparent 55%),
        linear-gradient(165deg, #edf4ff 0%, #f8fbff 42%, #f1f7ff 100%);
      min-height:100vh;
      padding:22px;
    }}
    .wrap {{ max-width:1240px; margin:0 auto; }}
    .hero {{
      background:linear-gradient(125deg, #102f57 0%, #184f85 56%, #0f7f8b 100%);
      color:#f4f9ff;
      border-radius:18px;
      padding:22px;
      box-shadow:0 14px 28px rgba(17,37,66,.24);
    }}
    h1 {{ margin:0 0 8px 0; font-size:30px; }}
    .sub {{ font-size:13px; opacity:.92; }}
    .chips {{ display:flex; gap:10px; flex-wrap:wrap; margin-top:14px; }}
    .chip {{
      font-size:12px;
      padding:7px 10px;
      border-radius:999px;
      background:rgba(255,255,255,.18);
      border:1px solid rgba(255,255,255,.22);
    }}
    .grid {{ display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:12px; margin-top:14px; }}
    .card {{
      background:var(--surface);
      border:1px solid var(--line);
      border-radius:14px;
      padding:14px;
      box-shadow:0 8px 18px rgba(20,40,75,.08);
    }}
    .kpi-title {{ font-size:12px; color:var(--muted); margin-bottom:8px; }}
    .kpi-num {{ font-size:32px; font-weight:800; line-height:1.1; }}
    .kpi-sub {{ font-size:12px; color:var(--muted); margin-top:6px; }}
    .section {{ margin-top:14px; }}
    .section h2 {{ margin:0 0 10px 0; font-size:18px; }}
    .mono {{ font-family:'JetBrains Mono','Consolas',monospace; }}
    .badge {{ display:inline-block; padding:3px 9px; border-radius:999px; font-size:12px; font-weight:700; }}
    .ok {{ background:#dcfce7; color:#166534; }}
    .warn {{ background:#fff4d8; color:#9a6700; }}
    .bad {{ background:#ffe2e6; color:#9f1239; }}
    .table {{ width:100%; border-collapse:collapse; }}
    .table th, .table td {{ border:1px solid var(--line); padding:8px; font-size:13px; text-align:left; vertical-align:top; }}
    .table th {{ background:#eef5ff; }}
    .progress {{ margin:12px 0; }}
    .progress .top {{ display:flex; justify-content:space-between; font-size:13px; margin-bottom:6px; }}
    .track {{ height:12px; background:#e8eef7; border-radius:999px; overflow:hidden; }}
    .track i {{ display:block; height:100%; background:linear-gradient(90deg,#0f7f8b,#123a6f); }}
    .track i.warnfill {{ background:linear-gradient(90deg,#f59e0b,#b45309); }}
    .bar-item {{ margin:9px 0; }}
    .bar-top {{ display:flex; justify-content:space-between; font-size:13px; margin-bottom:5px; }}
    .bar {{ height:10px; background:#edf2fa; border-radius:999px; overflow:hidden; }}
    .bar i {{ display:block; height:100%; background:linear-gradient(90deg,#123a6f,#0f7f8b); }}
    .split {{ display:grid; grid-template-columns:1.12fr .88fr; gap:12px; }}
    .pill-box {{ display:flex; gap:8px; flex-wrap:wrap; }}
    .pill {{ border-radius:999px; border:1px solid #c7d8ee; background:#f5f9ff; padding:7px 10px; font-size:12px; }}
    .foot {{ margin-top:12px; font-size:12px; color:var(--muted); }}
    .empty {{ color:var(--muted); font-size:13px; }}
    a {{ color:#0d5799; text-decoration:none; }}
    a:hover {{ text-decoration:underline; }}
    @media (max-width:1020px) {{
      .grid {{ grid-template-columns:repeat(2, minmax(0, 1fr)); }}
      .split {{ grid-template-columns:1fr; }}
    }}
    @media (max-width:680px) {{
      body {{ padding:14px; }}
      h1 {{ font-size:24px; }}
      .grid {{ grid-template-columns:1fr; }}
      .table th, .table td {{ font-size:12px; padding:7px; }}
    }}
  </style>
</head>
<body>
<div class='wrap'>
  <section class='hero'>
    <h1>AI精准获客战报（群发版）</h1>
    <div class='sub'>生成时间：{html.escape(generated)} ｜ 自动刷新：120秒 ｜ 每次增量自动覆盖 + 生成带时间戳快照</div>
    <div class='chips'>
      <span class='chip'>进程在线率：{online_rate}%</span>
      <span class='chip'>新增线索：{queue_count}</span>
      <span class='chip'>A线DM就绪：{a_ready}/500</span>
      <span class='chip'>B线DM就绪：{b_ready}/500</span>
      <span class='chip'>昨晚轮次：{total_runs}</span>
      <span class='chip'>昨晚抓取帖子：{total_posts}</span>
    </div>
  </section>

  <section class='grid'>
    <article class='card'><div class='kpi-title'>在线进程</div><div class='kpi-num'>{alive}/{total_proc}</div><div class='kpi-sub'>lineA / lineB / radar / queue / assets</div></article>
    <article class='card'><div class='kpi-title'>当前精准线索池</div><div class='kpi-num'>{queue_count}</div><div class='kpi-sub'>来源：line_a + line_b + radar_reddit</div></article>
    <article class='card'><div class='kpi-title'>昨晚新管道产出</div><div class='kpi-num'>{total_leads_y}</div><div class='kpi-sub'>统计日：{y_label}</div></article>
    <article class='card'><div class='kpi-title'>旧队列补位库存</div><div class='kpi-num'>{reserve}</div><div class='kpi-sub'>来源：live_send_queue.csv</div></article>
  </section>

  <section class='card section'>
    <h2>500目标进度（双轨）</h2>
    <div class='progress'><div class='top'><span>A线（业务端）DM ready</span><span class='mono'>{a_ready} / 500</span></div>{render_progress_bar(a_pct)}</div>
    <div class='progress'><div class='top'><span>B线（技术端）DM ready</span><span class='mono'>{b_ready} / 500</span></div>{render_progress_bar(b_pct)}</div>
    <div class='progress'><div class='top'><span>旧队列补位</span><span class='mono'>{reserve} / 500</span></div>{render_progress_bar(reserve_pct, warn=True)}</div>
  </section>

  <section class='split section'>
    <article class='card'>
      <h2>LeadPulse 方法论（已落地到本页）</h2>
      <div class='pill-box'>
        <span class='pill'>24H Shift A：Data + Signal（抓取/去重/打分/候选队列）</span>
        <span class='pill'>24H Shift B：Product + Quality（上线产物/QA/部署）</span>
        <span class='pill'>24H Shift C：Distribution + Revenue（分发/外联/约谈）</span>
        <span class='pill'>Marketing Workflow：Proof -> Narrative -> Distribution -> Conversation -> Review</span>
        <span class='pill'>CEO Doctrine：speed_is_moat / distribution_over_polish / outcome_over_seat_pricing</span>
      </div>
      <div class='foot'>来源：C:\\Users\\cyh\\Desktop\\LeadPulse\\internship_os\\workflows 与 knowledge 文档。当前页面按该方法论输出可执行线索。</div>
    </article>
    <article class='card'>
      <h2>平台分布</h2>
      {''.join(platform_html)}
    </article>
  </section>

  <section class='split section'>
    <article class='card'>
      <h2>三线运行明细（{y_label}）</h2>
      <table class='table'>
        <tr><th>线路</th><th>轮次</th><th>posts</th><th>reads</th><th>leads</th><th>最后产物</th></tr>
        {''.join(line_html)}
      </table>
    </article>
    <article class='card'>
      <h2>调度心跳状态</h2>
      <table class='table'>
        <tr><th>线路</th><th>状态</th><th>cycle</th><th>updated_at</th><th>next_run_at</th></tr>
        {''.join(sched_html)}
      </table>
    </article>
  </section>

  <section class='card section'>
    <h2>进程健康快照</h2>
    <table class='table'>
      <tr><th>组件</th><th>PID</th><th>状态</th></tr>
      {''.join(proc_html)}
    </table>
  </section>

  <section class='card section'>
    <h2>可直接群发的线索样本（前20）</h2>
    <table class='table'>
      <tr><th>平台</th><th>痛点标签</th><th>目标链接</th><th>主题</th></tr>
      {''.join(sample_html)}
    </table>
    <div class='foot'>数据源优先使用最新增量线索；若增量为空自动回退到旧队列样本，保证群里始终有可执行链接。</div>
  </section>

  <section class='card section'>
    <h2>全量线索总表（{full_rows_count} 条，全部可点开）</h2>
    <div class='foot'>每条都提供「帖子链接」与「作者主页」；支持浏览器 Ctrl+F 按社区/关键词/作者快速定位。</div>
    <table class='table'>
      <tr>
        <th>#</th>
        <th>线路</th>
        <th>平台</th>
        <th>社区</th>
        <th>作者</th>
        <th>帖子</th>
        <th>关键词</th>
        <th>痛点标签</th>
        <th>intent</th>
        <th>score</th>
        <th>采集时间</th>
      </tr>
      {''.join(full_rows_html)}
    </table>
  </section>
</div>
</body>
</html>
"""
    meeting_html_path.parent.mkdir(parents=True, exist_ok=True)
    meeting_html_path.write_text(html_content, encoding="utf-8")
    stamp = now_local().strftime("%Y%m%d_%H%M%S")
    snapshot_path = meeting_html_path.with_name(f"{meeting_html_path.stem}_{stamp}{meeting_html_path.suffix or '.html'}")
    snapshot_path.write_text(html_content, encoding="utf-8")

    pattern = f"{meeting_html_path.stem}_*{meeting_html_path.suffix or '.html'}"
    for old in meeting_html_path.parent.glob(pattern):
        if old.name == snapshot_path.name:
            continue
        try:
            old.unlink()
        except Exception:
            pass

    return str(snapshot_path)


def build_queue(rows: List[Dict], checkout_url: str) -> List[Dict]:
    deduped: Dict[str, Dict] = {}

    for row in rows:
        base_row = dict(row)
        base_row["subreddit"] = extract_subreddit(base_row)
        base_row["pain_tags"] = infer_pain_tags(base_row)

        steps = build_steps(base_row, "")
        base_row.update(steps)
        base_row["checkout_url_utm"] = build_utm_link(checkout_url, base_row)

        source_line = norm(base_row.get("source_line", ""))
        platform = norm(base_row.get("platform", "")).lower()
        subreddit = norm(base_row.get("subreddit", "")).lower()
        if platform == "reddit":
            if source_line == "line_a" and subreddit and subreddit not in A_LINE_SUBREDDITS:
                continue
            if source_line == "line_b" and subreddit and subreddit not in B_LINE_SUBREDDITS:
                continue
            if source_line == "radar_reddit" and subreddit and subreddit not in (A_LINE_SUBREDDITS | B_LINE_SUBREDDITS):
                continue

        steps = build_steps(base_row, base_row["checkout_url_utm"])
        base_row.update(steps)
        base_row.update(compute_ai_weight(base_row))

        key = lead_key(base_row)
        old = deduped.get(key)
        if old is None:
            deduped[key] = base_row
            continue

        old_weight = int(old.get("ai_weight", 0) or 0)
        new_weight = int(base_row.get("ai_weight", 0) or 0)
        old_conf = int(old.get("intent_confidence", 0) or 0)
        new_conf = int(base_row.get("intent_confidence", 0) or 0)
        if (
            new_weight > old_weight
            or new_conf > old_conf
            or str(base_row.get("collected_at", "")) > str(old.get("collected_at", ""))
        ):
            deduped[key] = base_row

    queue = list(deduped.values())
    source_weight = {"line_a": 3, "line_b": 3, "radar_reddit": 2}

    queue.sort(
        key=lambda r: (
            int(r.get("ai_weight", 0) or 0),
            source_weight.get(str(r.get("source_line", "")), 1),
            int(r.get("intent_confidence", 0) or 0),
            int(r.get("score", 0) or 0),
            str(r.get("collected_at", "")),
        ),
        reverse=True,
    )
    return queue


def write_outputs(out_dir: Path, queue: List[Dict], meeting_html_path: Path) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)

    q_csv = out_dir / "gtm_execution_queue_latest.csv"
    q_json = out_dir / "gtm_execution_queue_latest.json"
    line_a_500_csv = out_dir / "gtm_line_a_dm_500.csv"
    line_b_500_csv = out_dir / "gtm_line_b_dm_500.csv"
    brief_md = out_dir / "gtm_execution_brief.md"
    marketing_csv = out_dir / "marketing_distribution_latest.csv"
    marketing_brief_md = out_dir / "marketing_distribution_brief.md"
    long_tail_md = out_dir / "gtm_reddit_long_tail_queue.md"
    live_json = out_dir / "live_leads_latest.json"
    live_csv = out_dir / "live_leads_latest.csv"
    live_kpi = out_dir / "live_kpi.json"

    fields = [
        "platform",
        "source_line",
        "track_line",
        "segment",
        "keyword",
        "subreddit",
        "author",
        "author_url",
        "post_url",
        "source_url",
        "content",
        "pain_tags",
        "score",
        "intent_confidence",
        "funnel_stage",
        "subject",
        "step_1_trauma_alliance",
        "step_2_paradigm_shift",
        "step_3_tool_insertion",
        "message_1",
        "message_2",
        "long_tail_reply",
        "close_cta",
        "checkout_url_utm",
        "collected_at",
        "access_hint",
    ]

    with q_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in queue:
            row = {k: r.get(k, "") for k in fields}
            row["pain_tags"] = "; ".join(r.get("pain_tags", [])) if isinstance(r.get("pain_tags"), list) else ""
            w.writerow(row)

    q_payload = {
        "generated_at": now_iso(),
        "count": len(queue),
        "rows": queue,
    }
    q_json.write_text(json.dumps(q_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    by_track = {"A_business_filter": 0, "B_tech_cli": 0}
    by_platform: Dict[str, int] = {}
    by_line: Dict[str, int] = {}
    reddit_long_tail = 0

    for r in queue:
        t = norm(r.get("track_line", ""))
        if t in by_track:
            by_track[t] += 1
        p = norm(r.get("platform", "")).lower() or "unknown"
        by_platform[p] = by_platform.get(p, 0) + 1
        sl = norm(r.get("source_line", "")) or "unknown"
        by_line[sl] = by_line.get(sl, 0) + 1
        if p == "reddit" and norm(r.get("post_url", "")):
            reddit_long_tail += 1

    brief_lines = [
        "# GTM Execution Brief",
        "",
        f"- generated_at: {now_iso()}",
        f"- total_queue: {len(queue)}",
        f"- A_line_business: {by_track['A_business_filter']}",
        f"- B_line_tech: {by_track['B_tech_cli']}",
        f"- A_line_dm_ready(<=500): {min(by_track['A_business_filter'], 500)}",
        f"- B_line_dm_ready(<=500): {min(by_track['B_tech_cli'], 500)}",
        f"- reddit_long_tail_candidates: {reddit_long_tail}",
        "",
        "## By Source Line",
    ]

    for k, n in sorted(by_line.items(), key=lambda x: x[1], reverse=True):
        brief_lines.append(f"- {k}: {n}")

    brief_lines.append("")
    brief_lines.append("## By Platform")
    for k, n in sorted(by_platform.items(), key=lambda x: x[1], reverse=True):
        brief_lines.append(f"- {k}: {n}")

    brief_lines.append("")
    brief_lines.append("## Top 30")
    for i, r in enumerate(queue[:30], start=1):
        brief_lines.append(
            f"{i}. [{r.get('platform','')}] {r.get('track_line','')} | {r.get('author','')} | {r.get('keyword','')}"
        )
        brief_lines.append(f"   subject: {r.get('subject','')}")
        brief_lines.append(f"   link: {r.get('checkout_url_utm','')}")

    brief_md.write_text("\n".join(brief_lines), encoding="utf-8")

    long_tail_lines = [
        "# Reddit Long-tail Queue",
        "",
        f"- generated_at: {now_iso()}",
        "",
    ]
    idx = 0
    for r in queue:
        if norm(r.get("platform", "")).lower() != "reddit":
            continue
        post_url = norm(r.get("post_url", ""))
        if not post_url:
            continue
        idx += 1
        long_tail_lines.append(f"{idx}. {post_url}")
        long_tail_lines.append(f"   line: {r.get('track_line','')}")
        if norm(r.get("subreddit", "")):
            long_tail_lines.append(f"   subreddit: r/{r.get('subreddit','')}")
        long_tail_lines.append(f"   reply: {r.get('long_tail_reply','') or r.get('message_1','')}")
        if idx >= 400:
            break

    long_tail_md.write_text("\n".join(long_tail_lines), encoding="utf-8")

    live_payload = {
        "generated_at": now_iso(),
        "count": len(queue),
        "by_platform": by_platform,
        "rows": queue,
    }
    live_json.write_text(json.dumps(live_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    live_fields = [
        "platform",
        "source_line",
        "track_line",
        "segment",
        "keyword",
        "author",
        "author_url",
        "post_url",
        "pain_tags",
        "score",
        "intent_confidence",
        "subject",
        "message_1",
        "message_2",
        "close_cta",
        "checkout_url_utm",
        "collected_at",
    ]

    with live_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=live_fields)
        w.writeheader()
        for r in queue:
            row = {k: r.get(k, "") for k in live_fields}
            row["pain_tags"] = "; ".join(r.get("pain_tags", [])) if isinstance(r.get("pain_tags"), list) else ""
            w.writerow(row)

    dm_fields = [
        "platform",
        "track_line",
        "keyword",
        "author",
        "author_url",
        "post_url",
        "pain_tags",
        "intent_confidence",
        "score",
        "subject",
        "message_1",
        "message_2",
        "close_cta",
        "checkout_url_utm",
        "collected_at",
    ]

    def _write_dm_csv(path: Path, rows: List[Dict]) -> None:
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=dm_fields)
            w.writeheader()
            for r in rows:
                row = {k: r.get(k, "") for k in dm_fields}
                row["pain_tags"] = "; ".join(r.get("pain_tags", [])) if isinstance(r.get("pain_tags"), list) else ""
                w.writerow(row)

    line_a_rows = [r for r in queue if norm(r.get("track_line", "")) == "A_business_filter"][:500]
    line_b_rows = [r for r in queue if norm(r.get("track_line", "")) == "B_tech_cli"][:500]

    _write_dm_csv(line_a_500_csv, line_a_rows)
    _write_dm_csv(line_b_500_csv, line_b_rows)

    marketing_fields = [
        "track_line",
        "platform",
        "subreddit",
        "keyword",
        "author",
        "post_url",
        "pain_tags",
        "intent_confidence",
        "score",
        "subject",
        "message_1",
        "close_cta",
        "checkout_url_utm",
        "collected_at",
    ]
    with marketing_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=marketing_fields)
        w.writeheader()
        for r in queue[:1200]:
            row = {k: r.get(k, "") for k in marketing_fields}
            row["pain_tags"] = "; ".join(r.get("pain_tags", [])) if isinstance(r.get("pain_tags"), list) else ""
            w.writerow(row)

    marketing_lines = [
        "# Marketing Distribution Brief",
        "",
        f"- generated_at: {now_iso()}",
        f"- total_candidates: {len(queue)}",
        f"- A_line_dm_ready(<=500): {len(line_a_rows)}",
        f"- B_line_dm_ready(<=500): {len(line_b_rows)}",
        f"- export_csv: {marketing_csv}",
        "",
        "## Suggested Sequence",
        "1. 先发 B 线高 intent（Agent/CLI）到技术群。",
        "2. 再发 A 线高 intent（Agency/Lead Quality）到业务群。",
        "3. 统一使用 checkout_url_utm 做归因。",
    ]
    marketing_brief_md.write_text("\n".join(marketing_lines), encoding="utf-8")

    kpi_payload = {
        "generated_at": now_iso(),
        "total_leads": len(queue),
        "by_platform": by_platform,
        "by_source_line": by_line,
        "A_line_business": by_track["A_business_filter"],
        "B_line_tech": by_track["B_tech_cli"],
        "A_line_dm_ready": len(line_a_rows),
        "B_line_dm_ready": len(line_b_rows),
        "reddit_long_tail_candidates": reddit_long_tail,
    }
    live_kpi.write_text(json.dumps(kpi_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    snapshot_html = write_group_dashboard_html(
        meeting_html_path=meeting_html_path,
        queue=queue,
        kpi_payload=kpi_payload,
        out_dir=out_dir,
    )

    return {
        "queue_csv": str(q_csv),
        "queue_json": str(q_json),
        "line_a_dm_500": str(line_a_500_csv),
        "line_b_dm_500": str(line_b_500_csv),
        "brief": str(brief_md),
        "marketing_csv": str(marketing_csv),
        "marketing_brief": str(marketing_brief_md),
        "long_tail": str(long_tail_md),
        "live_json": str(live_json),
        "live_csv": str(live_csv),
        "live_kpi": str(live_kpi),
        "meeting_html": str(meeting_html_path),
        "meeting_html_snapshot": snapshot_html,
    }


def run_once(args: argparse.Namespace) -> Dict[str, str]:
    rows: List[Dict] = []
    rows.extend(load_source_rows(Path(args.line_a_json), "line_a"))
    rows.extend(load_source_rows(Path(args.line_b_json), "line_b"))
    rows.extend(load_source_rows(Path(args.radar_json), "radar_reddit"))

    queue = build_queue(rows, args.checkout_url)
    return write_outputs(Path(args.desktop_dir), queue, Path(args.meeting_html))


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build GTM execution queue from OpenClaw v2 outputs")
    p.add_argument("--line-a-json", default=str(DEFAULT_LINE_A_JSON))
    p.add_argument("--line-b-json", default=str(DEFAULT_LINE_B_JSON))
    p.add_argument("--radar-json", default=str(DEFAULT_RADAR_JSON))
    p.add_argument("--desktop-dir", default=str(DEFAULT_DESKTOP_DIR))
    p.add_argument("--meeting-html", default=str(DEFAULT_MEETING_HTML))
    p.add_argument("--checkout-url", default="https://getaiform.com/?plan=pro19")
    p.add_argument("--loop", action="store_true")
    p.add_argument("--interval-sec", type=int, default=120)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    while True:
        outputs = run_once(args)
        print(json.dumps({"at": now_iso(), "outputs": outputs}, ensure_ascii=False))
        if not args.loop:
            return 0
        time.sleep(max(30, int(args.interval_sec)))


if __name__ == "__main__":
    raise SystemExit(main())


