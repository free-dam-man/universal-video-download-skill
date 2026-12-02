# AGENTS.md

Read `SKILL.md` in this repository and follow it. This skill downloads a verified local file from a pasted video link or share text (including Xiaohongshu image notes).

1. If tools are missing, run `bash scripts/install.sh`.
2. Use one entry point: `python3 scripts/download.py "<url or share text>"`.
3. Deliver the file and report real `ffprobe` resolution, duration, size, and route. Never treat a parse API `quality` label as the resolution.
4. Do not ask for login first. DRM (Netflix and similar) is out of scope. Do not download clearly illegal CSAM or similarly disallowed content.

Flags, routing, verification, and troubleshooting are in `SKILL.md`.
