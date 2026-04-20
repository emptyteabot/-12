#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DESKTOP_DIR = Path.home() / "Desktop" / "Dashform_24h_Live"
DEFAULT_ASSETS_DIR = DEFAULT_DESKTOP_DIR / "dashform_marketing_assets"
DEFAULT_HEARTBEAT = PROJECT_ROOT / "data" / "openclaw_iso" / "dashform_assets_loop_heartbeat.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def now_local() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def write_heartbeat(path: Path, payload: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"updated_at": now_iso(), **dict(payload or {})}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def run_cmd(cmd: list[str], timeout_sec: int = 1800) -> Dict:
    started = now_iso()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=max(60, int(timeout_sec)),
        )
        return {
            "ok": proc.returncode == 0,
            "started_at": started,
            "finished_at": now_iso(),
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1600:],
            "stderr_tail": (proc.stderr or "")[-1600:],
            "cmd": cmd,
        }
    except Exception as exc:
        return {
            "ok": False,
            "started_at": started,
            "finished_at": now_iso(),
            "returncode": -1,
            "stdout_tail": "",
            "stderr_tail": str(exc),
            "cmd": cmd,
        }


def read_json(path: Path) -> Dict:
    if not path.exists():
        return {}
    try:
        obj = json.loads(path.read_text(encoding="utf-8", errors="ignore") or "{}")
    except Exception:
        return {}
    return obj if isinstance(obj, dict) else {}


def write_snapshot(desktop_dir: Path) -> Path:
    desktop_dir.mkdir(parents=True, exist_ok=True)
    kpi_path = desktop_dir / "live_kpi.json"
    brief_path = desktop_dir / "gtm_execution_brief.md"
    out_path = desktop_dir / "dashform_cli_marketing_snapshot.md"

    kpi = read_json(kpi_path)
    now_local_str = now_local()
    lines = [
        "# Dashform CLI Marketing Snapshot",
        "",
        f"- generated_at_local: {now_local_str}",
        f"- generated_at_utc: {now_iso()}",
        f"- total_leads: {int(kpi.get('total_leads', 0) or 0)}",
        f"- A_line_dm_ready: {int(kpi.get('A_line_dm_ready', 0) or 0)} / 500",
        f"- B_line_dm_ready: {int(kpi.get('B_line_dm_ready', 0) or 0)} / 500",
        f"- reddit_long_tail_candidates: {int(kpi.get('reddit_long_tail_candidates', 0) or 0)}",
        "",
        "## Dashform CLI Positioning",
        "- Core hook: terminal-native form automation for agent workflows.",
        "- Problem focus: Playwright/DOM instability and brittle form submission chains.",
        "- Distribution mode: lead radar + execution queue + marketing assets loop.",
    ]
    if brief_path.exists():
        try:
            brief_lines = brief_path.read_text(encoding="utf-8", errors="ignore").splitlines()
            lines.append("")
            lines.append("## Queue Snapshot")
            lines.extend(brief_lines[:24])
        except Exception:
            pass

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def run_once(args: argparse.Namespace) -> Dict:
    assets_dir = Path(args.assets_dir)
    desktop_dir = Path(args.desktop_dir)

    cmd = [
        sys.executable,
        str(PROJECT_ROOT / "tools" / "generate_dashform_visual_pack.py"),
        "--out-dir",
        str(assets_dir),
        "--browser-profile",
        str(args.browser_profile),
    ]
    if args.no_render:
        cmd.append("--no-render")

    pack = run_cmd(cmd, timeout_sec=args.render_timeout_sec)
    snapshot = write_snapshot(desktop_dir)
    status = "ok" if pack.get("ok") else "error"
    return {
        "status": status,
        "pack": pack,
        "snapshot_md": str(snapshot),
    }


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Dashform CLI marketing assets loop")
    p.add_argument("--desktop-dir", default=str(DEFAULT_DESKTOP_DIR))
    p.add_argument("--assets-dir", default=str(DEFAULT_ASSETS_DIR))
    p.add_argument("--browser-profile", default="dashform-marketing")
    p.add_argument("--render-timeout-sec", type=int, default=1800)
    p.add_argument("--heartbeat-path", default=str(DEFAULT_HEARTBEAT))
    p.add_argument("--interval-sec", type=int, default=1800)
    p.add_argument("--loop", action="store_true")
    p.add_argument("--once", action="store_true")
    p.add_argument("--no-render", action="store_true")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    if args.once:
        args.loop = False

    cycle = 0
    hb_path = Path(args.heartbeat_path)
    write_heartbeat(
        hb_path,
        {
            "status": "booting",
            "loop": bool(args.loop),
            "interval_sec": int(args.interval_sec),
            "cycle": cycle,
            "next_run_at": now_iso(),
        },
    )

    while True:
        cycle += 1
        started = now_iso()
        result = run_once(args)
        next_run = datetime.now(timezone.utc).timestamp() + max(120, int(args.interval_sec))
        payload = {
            "status": result.get("status", "unknown"),
            "cycle": cycle,
            "started_at": started,
            "finished_at": now_iso(),
            "interval_sec": int(args.interval_sec),
            "next_run_at": datetime.fromtimestamp(next_run, tz=timezone.utc).isoformat(timespec="seconds"),
            "last_result": result,
        }
        write_heartbeat(hb_path, payload)
        print(json.dumps(payload, ensure_ascii=False))
        if not args.loop:
            break
        time.sleep(max(120, int(args.interval_sec)))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

