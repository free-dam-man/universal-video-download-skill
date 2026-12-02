# AGENTS.md

Read `SKILL.md` in this repository and follow it. This skill downloads a verified local file from a pasted video link or share text (including Xiaohongshu image notes). Coverage includes Chinese short-video platforms, YouTube and other normal yt-dlp sites, Tubi, and independent or adult pages via existing yt-dlp extractors or generic sniff — not a site catalog.

1. If tools are missing, run `bash scripts/install.sh`.
2. Use one entry point: `python3 scripts/download.py "<url or share text>"`.
3. Deliver the file and report real `ffprobe` resolution, duration, size, and route. Never treat a parse API `quality` label as the resolution.
4. Do not ask for login first. DRM (Netflix, many Tubi titles, and similar Widevine streams) is out of scope: say so honestly, never bypass, and do not promise Tubi always works. Non-DRM streams may still succeed via yt-dlp or sniff. Do not download clearly illegal CSAM or similarly disallowed content.

Flags, routing, verification, and troubleshooting are in `SKILL.md`.
