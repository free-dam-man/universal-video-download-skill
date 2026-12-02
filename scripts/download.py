#!/usr/bin/env python3
"""
Universal video download — enhanced single entry point.

Usage:
  python3 scripts/download.py "<url or share text>" [more urls...]
      [-o outdir] [--list-only]
      [--quality best|2160|1440|1080|720|480|360]
      [--audio] [--audio-format m4a|mp3]
      [--subs] [--playlist] [--thumb] [--meta]
      [--proxy URL] [--cookies FILE] [--batch-file FILE]

Last line per item is one JSON object. Exit 0 = all ok; 2 = no media;
3 = download/verify failed for at least one item.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
UA_MOBILE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
    "Mobile/15E148 Safari/604.1"
)
UA_WECHAT = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 Mobile/15E148 MicroMessenger/8.0.50"
)

BUGPK_AGG = "https://api.bugpk.com/api/short_videos?url={u}&platform={p}"
BUGPK_SPECIFIC = {
    "kuaishou": "https://api.bugpk.com/api/kuaishou?url={u}",
    "weibo": "https://api.bugpk.com/api/weibo?url={u}",
    "xiaohongshu": "https://api.bugpk.com/api/xhs?url={u}",
    "wxsph": "https://api.bugpk.com/api/wxsph?url={u}",
}
DOMAIN_PLATFORM = [
    ("kuaishou.com", "kuaishou"),
    ("chenzhongtech.com", "kuaishou"),
    ("weibo.com", "weibo"),
    ("weibo.cn", "weibo"),
    ("xiaohongshu.com", "xiaohongshu"),
    ("xhslink.cn", "xiaohongshu"),
    ("xhslink.com", "xiaohongshu"),
    ("douyin.com", "douyin"),
    ("iesdouyin.com", "douyin"),
    ("bilibili.com", "bilibili"),
    ("b23.tv", "bilibili"),
    ("haokan.baidu.com", "haokan"),
    ("xigua.com", "xigua"),
    ("acfun.cn", "acfun"),
    ("zhihu.com", "zhihu"),
    ("huya.com", "huya"),
    ("toutiao.com", "toutiao"),
    ("weishi.qq.com", "weishi"),
    ("pipix.com", "pipixia"),
    ("izuiyou.com", "zuiyou"),
    ("zuiyou.com", "zuiyou"),
    ("meipai.com", "meipai"),
    ("pearvideo.com", "lishipin"),
    ("tiktok.com", "tiktok"),
]
YTDLP_FIRST = (
    "youtube.com", "youtu.be", "music.youtube.com",
    "twitter.com", "x.com",
    "instagram.com",
    "facebook.com", "fb.watch", "fb.me",
    "vimeo.com",
    "twitch.tv",
    "reddit.com",
    "dailymotion.com",
)
SHORT_HOSTS = (
    "t.cn", "xhslink.cn", "xhslink.com", "v.douyin.com", "v.kuaishou.com",
    "b23.tv", "vm.tiktok.com", "vt.tiktok.com", "bit.ly", "tinyurl.com",
    "url.cn", "douyin.com",
)
DRM_HINTS = ("netflix.com", "disneyplus.com", "primevideo.com", "max.com",
             "hulu.com", "iqiyi.com", "youku.com", "v.qq.com", "mgtv.com")
# tubitv.com / tubi.tv are intentionally not in this hard-fail list: many Tubi
# titles are Widevine (out of scope), but non-DRM ones may still succeed via
# sniff / yt-dlp. Do not add a DRM bypass, and do not promise Tubi always works.


def run(cmd, timeout=900, extra_env=None):
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)


def extract_urls(text):
    found = re.findall(r"https?://[^\s\"'<>，。；、）】]+", text or "")
    cleaned, seen = [], set()
    for u in found:
        u = u.rstrip(".,;:）】」'\"")
        if u not in seen:
            seen.add(u)
            cleaned.append(u)
    return cleaned


def sanitize(name):
    name = re.sub(r'[\\/:*?"<>|\n\r#&%]+', "_", str(name or "")).strip()
    name = re.sub(r"\s+", " ", name)
    return (name[:80] or "video").strip(" ._")


def unique_path(path):
    if not os.path.exists(path):
        return path
    root, ext = os.path.splitext(path)
    n = 2
    while os.path.exists(f"{root}-{n}{ext}"):
        n += 1
    return f"{root}-{n}{ext}"


def expand_url(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    if not any(h in host for h in SHORT_HOSTS) and "/s/" not in url:
        return url
    r = run(["curl", "-sIL", "-m", "25", "--max-redirs", "12", "-o", "/dev/null",
             "-w", "%{url_effective}", "-A", UA_MOBILE, url], timeout=40)
    final = (r.stdout or "").strip()
    return final if final.startswith("http") else url


def verify(path, audio_ok=False):
    if not path or not os.path.exists(path) or os.path.getsize(path) < 10000:
        return None, "missing or too small"
    probe = [
        "ffprobe", "-v", "error", "-show_entries",
        "stream=width,height,codec_name,codec_type:format=duration,size",
        "-of", "json", path,
    ]
    r = run(probe, timeout=120)
    try:
        info = json.loads(r.stdout)
        streams = info.get("streams") or []
        fmt = info.get("format") or {}
        vstream = next((s for s in streams if s.get("codec_type") == "video"
                        and s.get("width")), None)
        astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
        dur = float(fmt.get("duration") or 0)
        size = int(fmt.get("size") or os.path.getsize(path))
        if vstream:
            res = f'{vstream["width"]}x{vstream["height"]} {vstream.get("codec_name", "")}'.strip()
        elif astream and audio_ok:
            res = f'audio {astream.get("codec_name", "")}'.strip()
        else:
            return None, "no playable stream"
    except Exception as e:
        return None, f"ffprobe failed: {e}"
    t = run(["ffmpeg", "-v", "error", "-sseof", "-3", "-i", path, "-f", "null", "-"], timeout=120)
    if t.returncode != 0:
        return None, "tail decode failed (truncated?)"
    return {"resolution": res, "duration_s": round(dur, 1), "size_mb": round(size / 1048576, 2)}, None


def ytdlp_bin():
    exe = os.path.expanduser("~/.local/bin/yt-dlp")
    return exe if os.path.exists(exe) else "yt-dlp"


def ytdlp_format(quality, audio):
    if audio:
        return "bestaudio/best"
    if not quality or quality == "best":
        return "bv*+ba/b"
    try:
        h = int(quality)
    except ValueError:
        return "bv*+ba/b"
    return f"bv*[height<={h}]+ba/b[height<={h}]/wv*+ba/w"


def ytdlp_cmd(url, outdir, opts):
    outtmpl = os.path.join(outdir, "%(title).80s-%(id)s.%(ext)s")
    cmd = [
        ytdlp_bin(), "--no-warnings", "--restrict-filenames",
        "-o", outtmpl, "--merge-output-format", "mp4",
        "-f", ytdlp_format(opts.quality, opts.audio),
        "-N", "8", "--retries", "8", "--fragment-retries", "8",
        "--newline",
    ]
    if not opts.playlist:
        cmd.append("--no-playlist")
    if opts.audio:
        cmd += ["-x", "--audio-format", opts.audio_format]
    if opts.subs:
        cmd += ["--write-subs", "--write-auto-subs",
                "--sub-langs", "zh.*,en.*,zh-Hans,zh-Hant,en",
                "--embed-subs", "--convert-subs", "srt"]
    if opts.thumb:
        cmd += ["--write-thumbnail", "--convert-thumbnails", "jpg"]
    if opts.meta:
        cmd.append("--write-info-json")
    if opts.proxy:
        cmd += ["--proxy", opts.proxy]
    if opts.cookies:
        cmd += ["--cookies", opts.cookies]
    host = urllib.parse.urlparse(url).netloc.lower()
    if "youtube.com" in host or "youtu.be" in host:
        cmd += ["--extractor-args", "youtube:player_client=android,ios,tv_embedded,web",
                "--impersonate", "chrome"]
    cmd.append(url)
    return cmd


def newest_media(outdir, before):
    media = []
    for f in os.listdir(outdir):
        path = os.path.join(outdir, f)
        if not os.path.isfile(path):
            continue
        if os.path.splitext(f)[1].lower() not in {".mp4", ".mkv", ".webm", ".mov",
                                                    ".m4a", ".mp3", ".opus", ".aac"}:
            continue
        if os.path.getmtime(path) >= before - 1:
            media.append(path)
    media.sort(key=os.path.getmtime)
    return media[-1] if media else None


def bugpk_parse(api_url):
    r = run(["curl", "-sL", "-m", "60", "--retry", "2", "-A", UA_MOBILE, api_url], timeout=90)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return None
    if d.get("code") != 200:
        return None
    return d.get("data") or None


def bugpk_download(url, platform, outdir):
    q = urllib.parse.quote(url, safe="")
    apis = [BUGPK_AGG.format(u=q, p=platform)]
    if platform in BUGPK_SPECIFIC:
        apis.append(BUGPK_SPECIFIC[platform].format(u=q))
    for api in apis:
        data = bugpk_parse(api)
        if not data:
            continue
        direct = data.get("url") or data.get("play_url") or data.get("video_url")
        if not direct:
            continue
        title = sanitize(str(data.get("title", "video")))
        author = ""
        if isinstance(data.get("author"), dict):
            author = sanitize(str(data["author"].get("name") or ""))
        elif data.get("author"):
            author = sanitize(str(data.get("author")))
        fn = f"{author}-{title}.mp4" if author else f"{title}.mp4"
        path = unique_path(os.path.join(outdir, fn))
        urls = [direct] + [b.get("url") for b in data.get("video_backup", []) if isinstance(b, dict) and b.get("url")]
        for u in urls:
            run(["curl", "-sL", "-m", "600", "--retry", "2", "-A", UA_WECHAT, "-o", path, u], timeout=660)
            v, _ = verify(path)
            if v:
                v["title"] = data.get("title") or title
                if author:
                    v["uploader"] = author
                return path, v
        print(f"[bugpk] parse ok via {api.split('?')[0]} but direct links failed, falling through")
    return None, None


def xhs_images(url, outdir):
    r = run(["curl", "-sL", "-m", "60", "-A", UA_MOBILE, url], timeout=90)
    html = r.stdout or ""
    m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.+?\});?\s*</script>", html, re.S)
    if not m:
        m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.+)$", html, re.S)
    if not m:
        return None
    raw = m.group(1)
    raw = raw.replace("undefined", "null")
    try:
        state = json.loads(raw)
    except Exception:
        # sometimes the object is huge and cut; try to find imageList URLs directly
        state = None
    urls = []
    if state:
        blob = json.dumps(state, ensure_ascii=False)
    else:
        blob = html
    for u in re.findall(r"https?://sns-[^\s\"']+?(?:webp|jpg|jpeg|png)[^\s\"']*", blob, re.I):
        u = u.replace("\\u002F", "/").replace("\\/", "/")
        if "/notes_pre_post/" in u or "avatar" in u.lower():
            continue
        urls.append(u.split("?")[0] if "imageView" in u else u)
    # prefer url listed in imageList-style keys
    extra = re.findall(r'"url(?:Default|Pre)?":"(https:[^"]+)"', blob)
    for u in extra:
        u = u.replace("\\u002F", "/").replace("\\/", "/")
        if any(x in u for x in ("ci.xiaohongshu", "sns-webpic", "sns-img")):
            urls.append(u)
    seen, clean = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            clean.append(u)
    if len(clean) < 1:
        return None
    dest = unique_path(os.path.join(outdir, "xhs-" + sanitize(urllib.parse.urlparse(url).path.split("/")[-1] or "note")))
    os.makedirs(dest, exist_ok=True)
    saved = []
    for i, u in enumerate(clean, 1):
        ext = ".jpg"
        low = u.lower()
        if ".png" in low:
            ext = ".png"
        elif ".webp" in low:
            ext = ".webp"
        path = os.path.join(dest, f"{i:02d}{ext}")
        run(["curl", "-sL", "-m", "120", "--retry", "2", "-A", UA_MOBILE, "-H", f"Referer: {url}", "-o", path, u], timeout=150)
        if os.path.exists(path) and os.path.getsize(path) > 2000:
            saved.append(path)
    if not saved:
        return None
    return {
        "file": dest,
        "route": "xhs-images",
        "resolution": f"{len(saved)} images",
        "duration_s": 0,
        "size_mb": round(sum(os.path.getsize(p) for p in saved) / 1048576, 2),
        "count": len(saved),
    }


def ytdlp_download(url, outdir, opts):
    before = __import__("time").time()
    cmd = ytdlp_cmd(url, outdir, opts)
    r = run(cmd, timeout=1200)
    if r.stdout:
        sys.stdout.write(r.stdout[-2000:] if len(r.stdout) > 2000 else r.stdout)
    if r.returncode != 0 and r.stderr:
        print(r.stderr[-1500:])
    path = newest_media(outdir, before)
    if not path:
        return None, None
    v, err = verify(path, audio_ok=opts.audio)
    if not v:
        print(f"[verify-fail] {path}: {err}")
        return None, None
    return path, v


def download_one(url, opts):
    url = expand_url(url)
    host = urllib.parse.urlparse(url).netloc.lower()
    os.makedirs(opts.outdir, exist_ok=True)

    if any(h in host for h in DRM_HINTS):
        return {"ok": False, "code": 3, "error": "DRM / licensed stream is out of scope", "url": url}

    if opts.list_only:
        print(json.dumps({"route": "list-only", "url": url, "host": host}, ensure_ascii=False))

    # Route 1: WeChat Channels
    if "weixin.qq.com/sph" in url or "channels.weixin.qq.com" in url:
        if opts.list_only:
            return {"ok": True, "code": 0, "data": {"route": "bugpk-wxsph", "url": url}}
        r = run([sys.executable, os.path.join(HERE, "wx_dl.py"), url, "-o", opts.outdir], timeout=1500)
        sys.stdout.write(r.stdout)
        sys.stderr.write(r.stderr)
        if r.returncode == 0:
            files = [os.path.join(opts.outdir, f) for f in os.listdir(opts.outdir) if f.endswith(".mp4")]
            files.sort(key=lambda f: os.path.getmtime(f))
            if files:
                v, _ = verify(files[-1])
                if v:
                    return {"ok": True, "code": 0, "data": {"file": files[-1], "route": "bugpk-wxsph", "url": url, **v}}
        return {"ok": False, "code": r.returncode or 3, "error": "wechat download failed", "url": url}

    # Route 2: Chinese / short-video platforms via BugPk
    platform = next((p for d, p in DOMAIN_PLATFORM if d in host), None)
    if platform and not opts.list_only and not opts.audio:
        path, v = bugpk_download(url, platform, opts.outdir)
        if path and v:
            return {"ok": True, "code": 0, "data": {"file": path, "route": f"bugpk-{platform}", "url": url, **v}}
        print(f"[route] bugpk-{platform} failed, falling through")
        if platform == "xiaohongshu":
            img = xhs_images(url, opts.outdir)
            if img:
                return {"ok": True, "code": 0, "data": {"url": url, **img}}

    # Route 2b: yt-dlp-first sites (YouTube, X, IG, ...) skip sniff
    if any(s in host for s in YTDLP_FIRST) and not opts.list_only:
        print("[route] yt-dlp first for this host")
        path, v = ytdlp_download(url, opts.outdir, opts)
        if path and v:
            return {"ok": True, "code": 0, "data": {"file": path, "route": "yt-dlp", "url": url, **v}}
        print("[route] yt-dlp first failed, falling through to sniff")

    # Route 3: universal sniff
    cmd = [sys.executable, os.path.join(HERE, "universal_sniff.py"), url, "-o", opts.outdir]
    if opts.list_only:
        cmd.append("--list-only")
    r = run(cmd, timeout=1200)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode == 0:
        # sniff already printed JSON; treat as success
        return {"ok": True, "code": 0, "data": {"route": "sniff", "url": url, "relayed": True}}
    if opts.list_only:
        return {"ok": False, "code": r.returncode, "error": "no media listed", "url": url}

    # Route 4: yt-dlp direct
    print("[route] sniff failed, trying yt-dlp direct")
    path, v = ytdlp_download(url, opts.outdir, opts)
    if path and v:
        return {"ok": True, "code": 0, "data": {"file": path, "route": "yt-dlp", "url": url, **v}}
    return {"ok": False, "code": 3, "error": "all routes failed", "url": url}


def parse_args(argv):
    ap = argparse.ArgumentParser(description="Download a video from almost any link")
    ap.add_argument("url", nargs="*", help="video page/share URL, or share text containing one")
    ap.add_argument("-o", "--outdir", default=os.environ.get("VIDEO_DOWNLOAD_DIR", "downloads"))
    ap.add_argument("--list-only", action="store_true")
    ap.add_argument("--quality", default="best",
                    choices=["best", "2160", "1440", "1080", "720", "480", "360"])
    ap.add_argument("--audio", action="store_true", help="extract audio only")
    ap.add_argument("--audio-format", default="m4a", choices=["m4a", "mp3", "opus"])
    ap.add_argument("--subs", action="store_true", help="download and embed subtitles")
    ap.add_argument("--playlist", action="store_true", help="allow full playlist/channel download")
    ap.add_argument("--thumb", action="store_true")
    ap.add_argument("--meta", action="store_true")
    ap.add_argument("--proxy", default=os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or "")
    ap.add_argument("--cookies", default="")
    ap.add_argument("--batch-file", default="")
    return ap.parse_args(argv)


def collect_urls(args):
    texts = list(args.url or [])
    if args.batch_file:
        with open(args.batch_file, encoding="utf-8") as fh:
            texts.append(fh.read())
    urls = []
    for t in texts:
        found = extract_urls(t)
        if found:
            urls.extend(found)
        elif t.strip():
            # raw URL without scheme? ignore
            pass
    # de-dupe preserve order
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def main(argv=None):
    args = parse_args(argv if argv is not None else sys.argv[1:])
    urls = collect_urls(args)
    if not urls:
        print("[fail] no URL found in input")
        sys.exit(2)
    worst = 0
    for url in urls:
        result = download_one(url, args)
        if result.get("data") and not result["data"].get("relayed"):
            print(json.dumps(result["data"], ensure_ascii=False))
        elif not result.get("ok"):
            print(json.dumps({"file": None, "url": result.get("url"), "error": result.get("error")}, ensure_ascii=False))
        if not result.get("ok"):
            worst = max(worst, result.get("code") or 3)
    sys.exit(worst)


if __name__ == "__main__":
    main()
