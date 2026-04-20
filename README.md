# Curated Hangzhou Internship Assets

This repository is a cleaned public subset of a larger local workspace.

It includes only:
- processed analysis outputs
- selected Dashform marketing automation scripts
- no raw interview evidence
- no original screenshots
- no exported leads or scraped datasets
- no logs, cookies, browser profiles, caches, or runtime state

## Included

- `docs/analysis/`
  - Dashform GTM competitive analysis
  - processed value-analysis report for the internship materials
- `dashform_automation/`
  - 24h orchestration entrypoints
  - content-pack builders
  - execution queue and Feishu reporting scripts
  - isolated OpenClaw helper scripts

## Not Included

- original source evidence such as interview/chat/raw OCR files
- job-posting cache pages
- large runtime folders such as `node_modules`, browser profiles, and `.openclaw_runtime`
- raw data exports, lead packs, logs, heartbeat files, sqlite state, and other environment residue

## Notes

- This is a portfolio-style extraction, not a turnkey production deployment.
- Some scripts still reference local-desktop conventions and expected external tools.
- The goal of this repo is to preserve the highest-value processed assets while excluding sensitive or low-signal materials.
