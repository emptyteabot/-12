# Curation Rules

## Selection principle

Each item was judged by one primary value only:
- analysis output
- reusable system logic
- portfolio evidence after processing

This avoids double-counting the same content across drafts, exports, and duplicates.

## Kept

- final Dashform analysis PDF and extracted text
- processed internship value-analysis PDF
- Dashform automation entry scripts
- Dashform content-builder scripts
- execution queue and Feishu reporter scripts
- isolated OpenClaw helper scripts that are part of the Dashform workflow

## Removed

- raw OCR and interview evidence
- raw recruiting pages
- raw datasets and lead exports
- sqlite files and runtime state
- logs, pid files, heartbeat files
- browser cookies, profiles, caches
- duplicate nested folders
- unrelated experimental material not required for the Dashform processing line

## Public-safety cleanup

- example API-key strings were normalized to placeholders
- no webhook values or credentials were uploaded
