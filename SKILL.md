---
name: Universal Video Download
description: >-
  Use when the user pastes any video, page, or share link, or asks to download,
  save, or extract an online video or Xiaohongshu image note — including WeChat
  Channels, Douyin, Kuaishou, Bilibili, Xiaohongshu, YouTube, TikTok, X/Twitter,
  Instagram, Facebook, Tubi, independent or adult pages that yt-dlp or generic
  sniff can handle, and unknown webpages.
---
# Universal Video Download

Paste any video link or share text → download a verified local file. No login by default. One entry point does everything.

Helpers live next to this file. Run them from the skill directory (or use absolute paths to `scripts/`).

## Setup

Requirements: `python3`, `curl`, `ffmpeg`, `ffprobe`, and `yt-dlp` (with `curl_cffi` for YouTube impersonation).

```bash
bash scripts/install.sh
```

It checks system tools (and installs missing ones via apt when available) and installs `yt-dlp` + `curl_cffi` into the user site, never system-wide. Default output directory is `./downloads`, override with `-o` or `VIDEO_DOWNLOAD_DIR`.

## Entry point

```bash
python3 scripts/download.py "<url or share text>" [more urls...] [-o outdir] [--list-only]
    [--quality best|2160|1440|1080|720|480|360]
    [--audio] [--audio-format m4a|mp3|opus]
    [--subs] [--playlist] [--thumb] [--meta]
    [--proxy URL] [--cookies cookies.txt] [--batch-file urls.txt]
```

The last line of each item is one JSON object, for example:

`{"file":"...","route":"yt-dlp","resolution":"1920x1080 h264","duration_s":61.2,"size_mb":18.4,"url":"..."}`

Exit codes: `0` all downloaded and verified, `2` no media found, `3` at least one download/verify failed.

If the user asks for audio only, use `--audio`. If they name a resolution cap (1080p etc.), pass `--quality 1080`. If they want a whole playlist or channel, pass `--playlist` (off by default so a single watch URL never pulls the list). If a datacenter IP is bot-walled, pass `--proxy` or set `HTTPS_PROXY`. Private/age-gated pages may need `--cookies` (Netscape format); never put cookie files in shared chats.

Share text can contain several links; the script extracts every `http(s)` URL. A `--batch-file` is one URL per line (or mixed share text).

## Routing (inside download.py)

1. Expand common short links (`t.cn`, `xhslink.*`, `v.douyin.com`, `v.kuaishou.com`, `b23.tv`, `vm.tiktok.com`, …).
2. WeChat Channels (`weixin.qq.com/sph/...` or `channels.weixin.qq.com`) → BugPk `wxsph` parse → Tencent CDN with WeChat iPhone UA (`scripts/wx_dl.py`). Signed URLs expire: HTTP 400 / 0-byte → re-parse. Default extra retries: 2 rounds, 20s apart (`WX_PARSE_RETRIES`, `WX_PARSE_SLEEP`).
3. Chinese / short-video platforms (Douyin, Kuaishou, Weibo, Xiaohongshu, Bilibili, Haokan, Xigua, AcFun, Zhihu, Huya, Toutiao, Weishi, Pipixia, Zuiyou, Meipai, Pear Video, TikTok) → BugPk aggregate then platform-specific parse; fall through on failure.
4. Xiaohongshu image notes: if video parse fails, extract originals from `window.__INITIAL_STATE__` into `xhs-<slug>/`. Do not promise watermark removal.
5. yt-dlp-first hosts (YouTube, X/Twitter, Instagram, Facebook, Vimeo, Twitch, Reddit, Dailymotion) skip page sniff and go straight to yt-dlp with:
   - format `bv*+ba/b` (or a height cap from `--quality`)
   - 8 concurrent fragments, 8 retries
   - YouTube: `player_client=android,ios,tv_embedded,web` + `--impersonate chrome`
6. Everything else → `scripts/universal_sniff.py`: static sniff of page source/JS/JSON for `.m3u8/.mp4/.webm/.mov/.mpd`, then download.
7. Still nothing → yt-dlp direct download.

## Universal sniff

1. Known platforms use the dedicated parsers above; most adult sites have yt-dlp extractors — those run before raw sniffing when yt-dlp can see them. The same generic yt-dlp / sniff path covers many independent sites (not a host catalog).
2. Static sniff: fetch the page with curl, extract media URLs from `<video>/<source>`, `og:video`, JSON blobs, escaped URLs and JS variables.
   - Percent-decode the whole page before extracting: some sites hide the real `<source>` inside a percent-encoded `document.write(strencode2("%3c..."))` blob, while the plain-HTML `<source>` is a decoy comment.
   - Strip HTML comments only outside `<script>` blocks: old pages wrap script bodies in `<!-- -->` too.
   - Demote candidates whose path looks like an ad (`/ad-`, `ad-i18n`, `/advert`).
3. Download: direct files via curl with the page as `Referer` + iPhone UA. `.m3u8` via `ffmpeg -i <m3u8> -c copy` (HLS shards merged into one MP4).
4. JS-heavy pages: if static sniff is empty and the yt-dlp probe fails, open the page in a real browser, play the video, and sniff media requests at the network layer.
5. DRM is out of scope: Widevine-style encrypted streams (Netflix and similar licensed sites, and many Tubi titles) cannot be downloaded this way. Say so honestly; never fake success and never attempt a DRM bypass. Non-DRM Tubi (or other) streams may still succeed via yt-dlp or page sniff — do not promise Tubi always works.

## Verify — every file, no exceptions

- Non-zero size (>10 KB).
- `ffprobe` real stream width×height, codec, duration (audio-only jobs report `audio <codec>`). **Never report a parse API's `quality` label as the resolution.**
- Tail-decode check: `ffmpeg -v error -sseof -3 -i <file> -f null -` must exit 0. This catches truncated files whose moov atom is broken.

`download.py` and `universal_sniff.py` already run this verification; a file that fails it is never reported as success.

## Operating rules

- Paste link → download immediately. Do not ask for login first.
- Deliver the finished file to the user as an attachment. Sanitize filenames first — strip `# ? &` and other URL-special characters (a `#` in a filename breaks attachment links). The scripts already sanitize titles.
- Report the real resolution, duration, size, and route. For several files, report each one.
- Tencent CDN links are time-limited: HTTP 400 / 0-byte = expired signature → re-parse.
- BugPk is a free third-party parse service: no key, no login, but quota/stability is not guaranteed. Private, taken-down, or DRM content cannot be promised.
- YouTube bot wall: stop hammering a blocked datacenter IP; wait, or use `--proxy` / a residential exit.
- Default is one video, not a playlist. Only pass `--playlist` when asked.
- Do not download clearly illegal CSAM or similarly disallowed content.

## References

- `references/platforms.md` — per-platform parse details and fallback routes.
- `references/xiaohongshu-notes.md` — Xiaohongshu image-note extraction (no login).
- `references/troubleshooting.md` — expired signatures, parse-service outages, truncated files, proxy and cookie notes, DRM / Tubi.
- `examples/usage.md` — worked examples with real verified output.
