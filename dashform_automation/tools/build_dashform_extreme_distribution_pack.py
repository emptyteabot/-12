#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from textwrap import dedent


ROOT_LIVE = Path.home() / "Desktop" / "Dashform_24h_Live"
ROOT_PRO = Path.home() / "Desktop" / "Dashform_Pro_Pack"
IN_MASTER = ROOT_LIVE / "dashform_review_style_v2_master_4k_vertical.mp4"
IN_PACK = ROOT_LIVE / "review_style_pack_v2"
OUT = ROOT_LIVE / "extreme_distribution_pack"


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr[-4000:]}")


def get_ffmpeg() -> Path:
    import imageio_ffmpeg  # type: ignore

    p = Path(imageio_ffmpeg.get_ffmpeg_exe())
    if not p.exists():
        raise FileNotFoundError(f"ffmpeg not found: {p}")
    return p


def parse_media_info(ffmpeg: Path, media: Path) -> dict:
    proc = subprocess.run(
        [str(ffmpeg), "-i", str(media)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    txt = (proc.stderr or "") + "\n" + (proc.stdout or "")
    dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    vid = re.search(r"Video:.*?,\s*(\d+)x(\d+).*?,\s*(\d+(?:\.\d+)?)\s*fps", txt)
    aud = re.search(r"Audio:\s*([^,]+),\s*(\d+)\s*Hz,\s*([^,]+)", txt)

    dsec = None
    if dur:
        dsec = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))

    info = {
        "path": str(media),
        "size_mb": round(media.stat().st_size / (1024 * 1024), 2),
        "duration_sec": round(dsec, 2) if dsec is not None else None,
        "width": int(vid.group(1)) if vid else None,
        "height": int(vid.group(2)) if vid else None,
        "fps": float(vid.group(3)) if vid else None,
        "audio_codec": aud.group(1) if aud else None,
        "audio_hz": int(aud.group(2)) if aud else None,
        "audio_layout": aud.group(3) if aud else None,
    }
    return info


def transcode(ffmpeg: Path, src: Path, dst: Path, vf: str, fps: int, crf: int, audio_k: str = "160k") -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src),
            "-vf",
            vf,
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-b:a",
            audio_k,
            "-movflags",
            "+faststart",
            str(dst),
        ]
    )


def cut_clip(ffmpeg: Path, src: Path, dst: Path, start: float, dur: float, vf: str, fps: int, crf: int) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            str(ffmpeg),
            "-y",
            "-ss",
            f"{start:.2f}",
            "-i",
            str(src),
            "-t",
            f"{dur:.2f}",
            "-vf",
            vf,
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(crf),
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
            str(dst),
        ]
    )


def generate_outputs(ffmpeg: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}

    # Core platform renders.
    out["youtube_shorts_1080x1920_60"] = OUT / "video" / "platform" / "youtube_shorts_1080x1920_60.mp4"
    transcode(ffmpeg, IN_MASTER, out["youtube_shorts_1080x1920_60"], "scale=1080:1920:flags=lanczos", 60, 15, "192k")

    out["x_vertical_1080x1920_30"] = OUT / "video" / "platform" / "x_vertical_1080x1920_30.mp4"
    transcode(ffmpeg, IN_MASTER, out["x_vertical_1080x1920_30"], "scale=1080:1920:flags=lanczos", 30, 16, "160k")

    out["linkedin_vertical_1080x1350_30"] = OUT / "video" / "platform" / "linkedin_vertical_1080x1350_30.mp4"
    transcode(
        ffmpeg,
        IN_MASTER,
        out["linkedin_vertical_1080x1350_30"],
        "scale=1080:1920:flags=lanczos,crop=1080:1350:0:285",
        30,
        16,
        "160k",
    )

    out["linkedin_square_1080x1080_30"] = OUT / "video" / "platform" / "linkedin_square_1080x1080_30.mp4"
    transcode(
        ffmpeg,
        IN_MASTER,
        out["linkedin_square_1080x1080_30"],
        "scale=1080:1920:flags=lanczos,crop=1080:1080:0:420",
        30,
        16,
        "160k",
    )

    out["reddit_vertical_1080x1920_30"] = OUT / "video" / "platform" / "reddit_vertical_1080x1920_30.mp4"
    transcode(ffmpeg, IN_MASTER, out["reddit_vertical_1080x1920_30"], "scale=1080:1920:flags=lanczos", 30, 16, "160k")

    out["instagram_reels_1080x1920_30"] = OUT / "video" / "platform" / "instagram_reels_1080x1920_30.mp4"
    transcode(ffmpeg, IN_MASTER, out["instagram_reels_1080x1920_30"], "scale=1080:1920:flags=lanczos", 30, 16, "160k")

    out["tiktok_vertical_1080x1920_30"] = OUT / "video" / "platform" / "tiktok_vertical_1080x1920_30.mp4"
    transcode(ffmpeg, IN_MASTER, out["tiktok_vertical_1080x1920_30"], "scale=1080:1920:flags=lanczos", 30, 16, "160k")

    # Landscape adaptation for YouTube long feed / website embed.
    out["youtube_landscape_1920x1080_30"] = OUT / "video" / "platform" / "youtube_landscape_1920x1080_30.mp4"
    transcode(
        ffmpeg,
        IN_MASTER,
        out["youtube_landscape_1920x1080_30"],
        "scale=608:1080:flags=lanczos,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x030913",
        30,
        16,
        "192k",
    )

    # High-conversion clip cuts.
    clips = [
        ("clip_hook_0_12s_1080x1920_30", 0.0, 12.0),
        ("clip_setup_6_24s_1080x1920_30", 6.0, 18.0),
        ("clip_proof_20_38s_1080x1920_30", 20.0, 18.0),
        ("clip_verdict_34_46s_1080x1920_30", 34.0, 12.0),
        ("clip_reddit_0_28s_1080x1920_30", 0.0, 28.0),
    ]
    for name, start, dur in clips:
        p = OUT / "video" / "clips" / f"{name}.mp4"
        cut_clip(ffmpeg, IN_MASTER, p, start, dur, "scale=1080:1920:flags=lanczos", 30, 16)
        out[name] = p

    # GIF teaser for comments / docs.
    out["teaser_gif_4s"] = OUT / "video" / "clips" / "teaser_4s_540x960.gif"
    run(
        [
            str(ffmpeg),
            "-y",
            "-ss",
            "1.2",
            "-i",
            str(IN_MASTER),
            "-t",
            "4.0",
            "-vf",
            "scale=540:960:flags=lanczos,fps=12",
            str(out["teaser_gif_4s"]),
        ]
    )

    return out


def extract_cover_images(ffmpeg: Path) -> list[Path]:
    cover_dir = OUT / "images" / "covers"
    cover_dir.mkdir(parents=True, exist_ok=True)

    # Timestamp covers from master.
    stamps = [1.5, 6.5, 12.5, 20.0, 32.0, 40.0]
    out: list[Path] = []
    for i, ts in enumerate(stamps, start=1):
        p = cover_dir / f"cover_{i:02d}_1080x1920.jpg"
        run(
            [
                str(ffmpeg),
                "-y",
                "-ss",
                f"{ts:.2f}",
                "-i",
                str(IN_MASTER),
                "-frames:v",
                "1",
                "-vf",
                "scale=1080:1920:flags=lanczos",
                str(p),
            ]
        )
        out.append(p)

    # Reuse static post images for carousel.
    carousel_dir = OUT / "images" / "carousel_2160x2700"
    carousel_dir.mkdir(parents=True, exist_ok=True)
    for src in sorted(IN_PACK.glob("*_post_2160x2700.png")):
        shutil.copy2(src, carousel_dir / src.name)

    return out


def write_copy_pack() -> list[Path]:
    copy_dir = OUT / "copy"
    copy_dir.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []

    x_thread = copy_dir / "x_thread_en.txt"
    x_thread.write_text(
        dedent(
            """
            Post 1/7
            I stress-tested Dashform CLI in a 24h GTM loop.
            Result: it behaves like agent-native infrastructure, not a fragile UI workaround.
            Full demo below 👇

            Post 2/7
            What I tested:
            - Auth stability
            - Prompt-to-form speed
            - JSON inspectability
            - Submission export quality
            - Cross-channel deployment readiness

            Post 3/7
            Command layer felt clean:
            dashform auth login
            dashform forms create
            dashform forms list --json
            dashform submissions export

            Post 4/7
            Why this matters:
            Most AI agents break at “collect human input”.
            Dashform CLI closes that gap with deterministic commands.

            Post 5/7
            I paired it with a 24h signal pipeline:
            OpenClaw (intent detection) + Dashform (intake) + queue engine (distribution).

            Post 6/7
            Biggest win: quality over vanity.
            We measured fit + routing confidence, not just clicks.

            Post 7/7
            If you're building agent-native GTM:
            this stack is worth piloting this week.
            #AIAgents #BuildForAgents #CLI #B2BMarketing
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    files.append(x_thread)

    linkedin = copy_dir / "linkedin_post_en.md"
    linkedin.write_text(
        dedent(
            """
            # LinkedIn Post (Long Form)

            I tested Dashform CLI in a 24-hour autonomous GTM cycle.

            The core question:
            Can an AI agent reliably collect structured human data without relying on brittle browser automation?

            ## What worked
            - Fast prompt-to-form generation
            - Strong JSON ergonomics for orchestration
            - Practical CSV/JSON export for downstream CRM + analytics
            - Good fit inside always-on signal loops

            ## Why it matters
            Most teams can generate content with AI, but still fail at structured intake and qualification.
            Dashform CLI behaves more like infrastructure than a visual form toy.

            ## Verdict
            Strong fit for disciplined teams running agent-native workflows with measurable quality signals.

            Demo + assets in comments.
            #AgenticAI #DeveloperTools #GrowthEngineering #RevenueOps
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    files.append(linkedin)

    reddit = copy_dir / "reddit_post_templates_en.md"
    reddit.write_text(
        dedent(
            """
            # Reddit Templates

            ## r/Entrepreneur style
            Title: I ran a 24h test of an AI-native form CLI to improve lead quality (results + workflow)
            Body:
            I tested Dashform CLI in a 24h GTM loop to solve a common problem:
            AI can generate content, but qualification often breaks at the form layer.
            Setup: OpenClaw signal mining + Dashform CLI intake + queue execution.
            Observations: faster iteration, reliable JSON flow, cleaner CRM handoff.
            Happy to share exact command flow and mistakes if useful.

            ## r/SaaS style
            Title: Build-for-agents experiment: CLI-first form ops vs GUI form tools
            Body:
            I compared a CLI-first approach (Dashform CLI) with typical GUI workflows in a marketing automation loop.
            Biggest delta was deterministic automation and less brittle parsing.
            Not perfect, but strong for teams running long-lived agents.
            If useful, I can post command examples + asset pipeline.
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    files.append(reddit)

    yt = copy_dir / "youtube_shorts_package_en.md"
    yt.write_text(
        dedent(
            """
            # YouTube Shorts Package

            ## Title options
            1. I Tested Dashform CLI for 24 Hours (Real GTM Demo)
            2. Build for Agents: Dashform CLI Deep Review
            3. Can a CLI Replace Your Form Builder? 24h Test
            4. Agent-Native Marketing Stack: Full Dashform CLI Demo
            5. This CLI Fixed Our Lead Intake Bottleneck

            ## Description
            I stress-tested Dashform CLI in a real 24h growth workflow.
            Focus: auth stability, prompt-to-form speed, JSON orchestration, submission export, and launch readiness.

            ## Pinned comment
            Want the command sequence + asset pipeline template? Reply with "stack" and I'll share it.
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    files.append(yt)

    tt = copy_dir / "tiktok_instagram_captions_en.txt"
    tt.write_text(
        dedent(
            """
            1) I tested Dashform CLI in a 24h loop. This is the part most AI stacks miss.
            2) CLI > GUI when agents need deterministic human data collection.
            3) Prompt-to-form + JSON export + always-on execution = clean GTM ops.
            4) If your funnel breaks at intake, start here.
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    files.append(tt)

    return files


def write_distribution_plan() -> Path:
    p = OUT / "distribution_7day_plan_utc.md"
    p.write_text(
        dedent(
            """
            # 7-Day Extreme Distribution Plan (UTC)

            ## Cadence
            - Daily: 3 major posts + 6 comment/reply amplifications
            - Daily windows: 14:00 UTC, 18:00 UTC, 22:00 UTC

            ## Day 1
            - X: clip_hook_0_12s + thread
            - LinkedIn: full 1080x1350 version + long-form post
            - Reddit: long-form text post + 1 proof clip

            ## Day 2
            - YouTube Shorts: full vertical demo
            - X: clip_proof_20_38s
            - Reddit comments: answer 5 related threads with concrete command snippets

            ## Day 3
            - LinkedIn carousel: 6 static post images
            - Instagram Reels: clip_setup_6_24s
            - X: clip_verdict_34_46s

            ## Day 4
            - Reddit: case-study post (what failed + what worked)
            - YouTube Shorts: clip_reddit_0_28s
            - X: quote post with KPI screenshot

            ## Day 5
            - LinkedIn: second angle (quality > volume)
            - TikTok: clip_hook_0_12s
            - Reddit: AMA-style comment thread

            ## Day 6
            - X: repost with new hook
            - Instagram Reels: full vertical
            - LinkedIn comments on related AI-agent posts

            ## Day 7
            - Roundup post on X + LinkedIn
            - YouTube Shorts recap
            - Reddit follow-up with learning summary
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    return p


def write_automation_queue(outputs: dict[str, Path]) -> Path:
    qdir = OUT / "automation"
    qdir.mkdir(parents=True, exist_ok=True)
    q = qdir / "post_queue_14d_utc.csv"

    rows = []
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    slots = [14, 18, 22]

    asset_map = [
        ("x", outputs["clip_hook_0_12s_1080x1920_30"], "x_thread_en.txt"),
        ("linkedin", outputs["linkedin_vertical_1080x1350_30"], "linkedin_post_en.md"),
        ("reddit", outputs["clip_reddit_0_28s_1080x1920_30"], "reddit_post_templates_en.md"),
        ("youtube", outputs["youtube_shorts_1080x1920_60"], "youtube_shorts_package_en.md"),
        ("instagram", outputs["instagram_reels_1080x1920_30"], "tiktok_instagram_captions_en.txt"),
        ("tiktok", outputs["tiktok_vertical_1080x1920_30"], "tiktok_instagram_captions_en.txt"),
    ]

    i = 0
    for day in range(14):
        for hour in slots:
            platform, asset, copy_file = asset_map[i % len(asset_map)]
            when = (now + timedelta(days=day)).replace(hour=hour)
            rows.append(
                {
                    "datetime_utc": when.isoformat().replace("+00:00", "Z"),
                    "platform": platform,
                    "asset_path": str(asset),
                    "copy_file": str((OUT / "copy" / copy_file)),
                    "status": "queued",
                }
            )
            i += 1

    with q.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["datetime_utc", "platform", "asset_path", "copy_file", "status"])
        writer.writeheader()
        writer.writerows(rows)

    return q


def write_source_notes() -> Path:
    p = OUT / "platform_specs_sources.md"
    p.write_text(
        dedent(
            """
            # Platform Specs Sources (Checked on 2026-03-03)

            - YouTube recommended upload encoding settings:
              https://support.google.com/youtube/answer/1722171
            - YouTube Shorts getting started (up to 1080p upload note):
              https://support.google.com/youtube/answer/10059070
            - X video upload limits/aspect ratio:
              https://help.x.com/en/using-x/x-videos.html
            - X media studio upload details:
              https://help.x.com/en/using-x/media-studio-faqs
            - LinkedIn video ad specs (dimensions/aspect/file limits):
              https://business.linkedin.com/advertise/ads/sponsored-content/video-ads/specs
            - Instagram Reels size/aspect ratio:
              https://www.facebook.com/help/1038071743007909
            - TikTok in-feed ad video specs:
              https://ads.tiktok.com/help/article/video-ads-specifications
            - Reddit posting controls and community video settings:
              https://support.reddithelp.com/hc/en-us/articles/15484546290068-Community-settings
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    return p


def sync_to_pro() -> None:
    target = ROOT_PRO / "extreme_distribution_pack"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(OUT, target)


def main() -> int:
    if not IN_MASTER.exists():
        raise FileNotFoundError(f"Missing input master: {IN_MASTER}")
    if not IN_PACK.exists():
        raise FileNotFoundError(f"Missing scene pack: {IN_PACK}")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    ffmpeg = get_ffmpeg()
    outputs = generate_outputs(ffmpeg)
    covers = extract_cover_images(ffmpeg)
    copy_files = write_copy_pack()
    plan_file = write_distribution_plan()
    queue_file = write_automation_queue(outputs)
    source_file = write_source_notes()

    manifest = {
        "generated_at_utc": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "input_master": str(IN_MASTER),
        "output_root": str(OUT),
        "video_outputs": {k: str(v) for k, v in outputs.items()},
        "covers": [str(c) for c in covers],
        "copy_files": [str(p) for p in copy_files],
        "plan": str(plan_file),
        "queue": str(queue_file),
        "source_notes": str(source_file),
        "media_info": {},
    }

    # Media QA
    for key, p in outputs.items():
        if p.suffix.lower() in {".mp4", ".mov"} and p.exists():
            manifest["media_info"][key] = parse_media_info(ffmpeg, p)

    manifest_path = OUT / "manifest_extreme_distribution.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    sync_to_pro()
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
