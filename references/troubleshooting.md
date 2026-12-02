# Troubleshooting

## Expired Tencent CDN signature
- Symptom: curl returns HTTP 400 or 0-byte file.
- Fix: re-run the BugPk parse (fresh `data.url`), retry download. Up to 4 rounds, 60s apart (BugPk caches briefly).

## BugPk outage / quota
- Symptom: `code != 200`, timeout, or repeated 404.
- BugPk is a free third-party service — no SLA. Wait and retry; do not promise the user a timeline.
- If permanently dead, fall through to the universal sniff / yt-dlp routes in download.py.

## Truncated download (broken moov)
- Symptom: file has size but `ffmpeg -sseof -3` tail-decode fails.
- Cause: interrupted transfer (VM restart kills background curl).
- Fix: re-download; never deliver without the tail check passing.

## Proxy / HTTP client quirks
- Behind some proxies, Python `requests`/`urllib` CONNECT to certain hosts (e.g. `*.baidu.com`) gets cut while curl through the same proxy works. That is why the sniff and parse routes shell out to curl.

## YouTube bot wall
- Symptom: "Sign in to confirm you're not a bot".
- The download route already tries `player_client=android,ios,tv_embedded,web` plus `--impersonate chrome`.
- If every client is blocked from a datacenter IP, stop hammering (it makes the block worse). Pass `--proxy` or set `HTTPS_PROXY` to a residential exit, or wait.

## Cookies for login-walled pages
- Private, members-only, or age-gated videos may need `--cookies cookies.txt` (Netscape format exported from a browser). Never put cookie files in shared chats.

## Batch / playlist surprises
- Default is `--no-playlist`: a YouTube watch URL downloads one video, not the whole list.
- Pass `--playlist` only when the user asked for the list or channel.

## DRM / Tubi
- Symptom: yt-dlp reports a licensed or encrypted stream, the playlist is Widevine-protected, or the download fails after a license/MDP challenge.
- DRM is out of scope (Netflix and similar licensed sites, and **many Tubi titles**). Say so honestly; never fake success and never attempt a DRM bypass or circumvention.
- Non-DRM streams, including some Tubi titles if they are not Widevine-protected, can still go through yt-dlp or the universal sniff. Do not promise Tubi always works.
