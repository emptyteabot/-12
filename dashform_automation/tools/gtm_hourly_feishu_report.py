#!/usr/bin/env python3
"""
Hourly GTM status reporter to Feishu bot webhook.

Sends one text summary per interval (default: 3600s) including:
- process health
- line A / line B / reddit radar latest counts
- queue + KPI snapshot
- top signal rows
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DESKTOP_DIR = Path.home() / "Desktop" / "BD_Live_Results"
DEFAULT_HEARTBEAT = PROJECT_ROOT / "data" / "openclaw" / "feishu_hourly_report_heartbeat.json"

PROCESS_PID_FILES = [
    ("gateway", "gtm_gateway.pid"),
    ("line_a", "gtm_line_a.pid"),
    ("line_b", "gtm_line_b.pid"),
    ("reddit_radar", "gtm_reddit_radar.pid"),
    ("exec_queue", "gtm_exec_queue.pid"),
    ("feishu_reporter", "gtm_feishu_reporter.pid"),
]


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def now_local() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def norm(v: object) -> str:
    return " ".join(str(v or "").split()).strip()


def read_json(path: Path) -> Dict:
    if not path.exists():
        return {}
    try:
        obj = json.loads(path.read_text(encoding="utf-8", errors="ignore") or "{}")
    except Exception:
        return {}
    return obj if isinstance(obj, dict) else {}


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False

    if os.name == "nt":
        try:
            proc = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=8,
            )
            out = (proc.stdout or "").strip()
            if not out or "No tasks are running" in out or "INFO:" in out:
                return False
            return str(pid) in out
        except Exception:
            return False

    try:
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def process_snapshot(logs_dir: Path) -> List[Dict]:
    out: List[Dict] = []
    for name, pid_name in PROCESS_PID_FILES:
        pid_file = logs_dir / pid_name
        pid = 0
        alive = False
        if pid_file.exists():
            raw = norm(pid_file.read_text(encoding="utf-8", errors="ignore").splitlines()[0] if pid_file.read_text(encoding="utf-8", errors="ignore") else "")
            if raw.isdigit():
                pid = int(raw)
                alive = pid_alive(pid)
        out.append({"name": name, "pid": pid, "alive": alive})
    return out


def source_snapshot(project_root: Path) -> Dict[str, Dict]:
    mapping = {
        "line_a": project_root / "data" / "openclaw" / "line_a" / "openclaw_leads_latest.json",
        "line_b": project_root / "data" / "openclaw" / "line_b" / "openclaw_leads_latest.json",
        "radar_reddit": project_root / "data" / "openclaw" / "radar_reddit" / "openclaw_leads_latest.json",
    }

    out: Dict[str, Dict] = {}
    for name, path in mapping.items():
        obj = read_json(path)
        leads = obj.get("leads", []) if isinstance(obj, dict) else []
        out[name] = {
            "path": str(path),
            "exists": path.exists(),
            "lead_count": int(obj.get("lead_count", len(leads) if isinstance(leads, list) else 0) or 0),
            "generated_at": norm(obj.get("generated_at", "")),
        }
    return out


def queue_snapshot(desktop_dir: Path) -> Dict:
    queue_json = desktop_dir / "gtm_execution_queue_latest.json"
    live_kpi = desktop_dir / "live_kpi.json"

    q = read_json(queue_json)
    k = read_json(live_kpi)

    rows = q.get("rows", []) if isinstance(q, dict) else []
    if not isinstance(rows, list):
        rows = []

    top_rows: List[Dict] = []
    for row in rows[:5]:
        if not isinstance(row, dict):
            continue
        top_rows.append(
            {
                "platform": norm(row.get("platform", "")),
                "track_line": norm(row.get("track_line", "")),
                "author": norm(row.get("author", "")),
                "keyword": norm(row.get("keyword", "")),
                "intent_confidence": int(row.get("intent_confidence", 0) or 0),
                "post_url": norm(row.get("post_url", "")),
            }
        )

    return {
        "queue_count": int(q.get("count", len(rows)) if isinstance(q, dict) else 0),
        "queue_generated_at": norm(q.get("generated_at", "")),
        "kpi": k,
        "top_rows": top_rows,
    }


def render_report_text(project_root: Path, desktop_dir: Path) -> str:
    logs_dir = project_root / "logs"
    processes = process_snapshot(logs_dir)
    sources = source_snapshot(project_root)
    queue = queue_snapshot(desktop_dir)

    proc_up = sum(1 for x in processes if x.get("alive"))
    proc_total = len(processes)

    kpi = queue.get("kpi", {}) if isinstance(queue.get("kpi", {}), dict) else {}
    total_leads = int(kpi.get("total_leads", queue.get("queue_count", 0)) or 0)
    by_platform = kpi.get("by_platform", {}) if isinstance(kpi.get("by_platform", {}), dict) else {}

    lines: List[str] = []
    lines.append(f"[LeadPulse 24h Hourly] {now_local()}")
    lines.append(f"进程健康: {proc_up}/{proc_total} 在线")

    for p in processes:
        status = "UP" if p.get("alive") else "DOWN"
        pid = p.get("pid", 0)
        lines.append(f"- {p.get('name')}: {status} (pid={pid})")

    lines.append("")
    lines.append("数据源状态:")
    for key in ["line_a", "line_b", "radar_reddit"]:
        item = sources.get(key, {})
        if not item.get("exists"):
            lines.append(f"- {key}: MISS")
            continue
        lines.append(
            f"- {key}: leads={item.get('lead_count', 0)} updated={item.get('generated_at', 'na')}"
        )

    lines.append("")
    lines.append(
        f"队列: total={queue.get('queue_count', 0)} generated={queue.get('queue_generated_at', 'na')}"
    )
    lines.append(f"KPI total_leads={total_leads}")
    if by_platform:
        chunks = [f"{k}:{v}" for k, v in sorted(by_platform.items(), key=lambda x: str(x[0]))]
        lines.append("平台分布: " + ", ".join(chunks))

    top_rows = queue.get("top_rows", []) if isinstance(queue.get("top_rows"), list) else []
    if top_rows:
        lines.append("")
        lines.append("Top 5 Signals:")
        for idx, row in enumerate(top_rows, start=1):
            lines.append(
                f"{idx}. [{row.get('platform','')}] {row.get('track_line','')} | {row.get('author','')} | {row.get('keyword','')} | conf={row.get('intent_confidence', 0)}"
            )
            post_url = norm(row.get("post_url", ""))
            if post_url:
                lines.append(f"   {post_url}")

    return "\n".join(lines)


def post_feishu_text(webhook_url: str, text: str, timeout_sec: int = 20) -> Tuple[bool, str]:
    payload = {
        "msg_type": "text",
        "content": {
            "text": text,
        },
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=max(5, int(timeout_sec))) as resp:
            body = resp.read().decode("utf-8", "ignore")
            try:
                obj = json.loads(body or "{}")
            except Exception:
                obj = {}

            status_code = int(obj.get("StatusCode", obj.get("code", 0)) or 0)
            if status_code not in (0, 200):
                return False, body[:500]
            return True, body[:500]
    except urllib.error.HTTPError as exc:
        detail = (exc.read() or b"").decode("utf-8", "ignore")
        return False, f"http_{exc.code}: {detail[:400]}"
    except Exception as exc:
        return False, str(exc)


def write_heartbeat(path: Path, payload: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "updated_at": now_iso(),
        **dict(payload or {}),
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Hourly GTM report sender to Feishu webhook")
    p.add_argument("--project-root", default=str(PROJECT_ROOT))
    p.add_argument("--desktop-dir", default=str(DEFAULT_DESKTOP_DIR))
    p.add_argument("--webhook-url", default="")
    p.add_argument("--webhook-env", default="GTM_FEISHU_WEBHOOK")
    p.add_argument("--timeout-sec", type=int, default=20)
    p.add_argument("--interval-sec", type=int, default=3600)
    p.add_argument("--heartbeat-path", default=str(DEFAULT_HEARTBEAT))
    p.add_argument("--loop", action="store_true")
    p.add_argument("--once", action="store_true")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    if args.once:
        args.loop = False

    project_root = Path(args.project_root)
    desktop_dir = Path(args.desktop_dir)
    heartbeat = Path(args.heartbeat_path)

    webhook_url = norm(args.webhook_url) or norm(os.getenv(args.webhook_env, ""))
    if not webhook_url:
        print("[ERR] feishu webhook is empty")
        write_heartbeat(
            heartbeat,
            {
                "status": "error",
                "reason": "empty_webhook",
            },
        )
        return 1

    cycle = 0
    interval = max(300, int(args.interval_sec))

    while True:
        cycle += 1
        text = render_report_text(project_root, desktop_dir)
        ok, resp = post_feishu_text(webhook_url, text, timeout_sec=args.timeout_sec)

        hb = {
            "status": "ok" if ok else "error",
            "cycle": cycle,
            "interval_sec": interval,
            "webhook_env": args.webhook_env,
            "last_send_ok": ok,
            "last_response": norm(resp),
            "next_run_at": datetime.fromtimestamp(time.time() + interval).isoformat(timespec="seconds"),
            "report_preview": text[:600],
        }
        write_heartbeat(heartbeat, hb)

        print(json.dumps({"at": now_iso(), "ok": ok, "cycle": cycle, "response": resp[:200]}, ensure_ascii=False))

        if not args.loop:
            return 0 if ok else 2
        time.sleep(interval)


if __name__ == "__main__":
    raise SystemExit(main())


