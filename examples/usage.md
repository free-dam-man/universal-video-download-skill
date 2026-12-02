# Usage examples

All output below is real, from the packaged `scripts/download.py` in this
folder (verified 2026-11-07).

## 1. Sniff a page without downloading (--list-only)

```
$ python3 scripts/download.py "https://www.w3schools.com/html/html5_video.asp" --list-only
[sniff] static candidates: 2
  - https://www.w3schools.com/html/mov_bbb.mp4
  - https://www.w3schools.com/html/movie.mp4
```

An HLS example page resolves to its playlist the same way:

```
$ python3 scripts/universal_sniff.py "https://developer.apple.com/streaming/examples/basic-stream-osx-ios5.html" --list-only
[sniff] static candidates: 1
  - https://devstreaming-cdn.apple.com/videos/streaming/examples/bipbop_16x9/bipbop_16x9_variant.m3u8
```

## 2. Full download from a live page (sniff → download → verify)

```
$ python3 scripts/download.py "https://www.w3schools.com/html/html5_video.asp" -o downloads
[sniff] static candidates: 2
{"file": "downloads/sniffed-video.mp4", "source_url": "https://www.w3schools.com/html/mov_bbb.mp4",
 "resolution": "320x176 h264", "duration_s": 10.0, "size_mb": 0.75}
```

## 3. HLS shard merge

A page whose only candidate is an `.m3u8` playlist is merged into one MP4
by ffmpeg automatically (same code path; verified end-to-end against a
local test stream: 10.0 s, 320x176 h264, tail-decode passed).

## 4. Share text instead of a bare link

Share copy from Chinese apps mixes text and link — the entry point
extracts the URL and routes it:

```
$ python3 scripts/download.py "8.88 复制打开 https://weixin.qq.com/sph/Atest123 观看视频" --list-only
{"route": "wx_dl (BugPk wxsph)", "url": "https://weixin.qq.com/sph/Atest123"}
```

## 5. The everyday cases

```bash
python3 scripts/download.py "https://weixin.qq.com/sph/<id>"     # WeChat Channels
python3 scripts/download.py "https://v.kuaishou.com/<id>"        # Kuaishou (BugPk)
python3 scripts/download.py "https://www.youtube.com/watch?v=.." # yt-dlp route
python3 scripts/download.py "https://tubitv.com/movies/<id>"    # Tubi: only if not DRM; many titles will fail
python3 scripts/download.py "https://any-small-site.com/watch/1" # indie / unknown: sniff, then yt-dlp
```
