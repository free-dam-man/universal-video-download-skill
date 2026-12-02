#!/usr/bin/env python3
"""
Universal web video sniffer / downloader.

Given ANY webpage URL (not just known platforms):
  1. yt-dlp probe (1000+ extractors + generic)
  2. Static sniff: fetch HTML, extract .m3u8/.mp4/.webm/.mov/.mpd URLs
     from <video>/<source>, og:video, JSON blobs, escaped URLs, JS vars
  3. Download: HLS (.m3u8) via ffmpeg shard-merge (-c copy), direct files via curl
     with page Referer + mobile UA (many CDNs gate on Referer)
  4. Verify: ffprobe real resolution/duration + tail decode check

Usage:
  universal_sniff.py "<page_url>" [-o outdir] [--list-only]
Exit 0 = downloaded & verified (or list-only with >=1 candidate)
"""
import sys, os, re, json, html, subprocess, urllib.parse, argparse

UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
EXT_RANK = {".m3u8": 0, ".mp4": 1, ".webm": 2, ".mov": 3, ".mpd": 4}

def run(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

def fetch_page(url):
    r = run(["curl", "-sL", "-m", "60", "--retry", "2", "-A", UA, "-H", f"Referer: {url}", url], timeout=90)
    return r.stdout or ""

def extract_candidates(page_url, raw):
    if not raw:
        return []
    # 2026-10-22 91porn-style lesson: real <source> is hidden in a percent-encoded
    # strencode/document.write blob; the plain HTML holds a decoy in a comment.
    # Strip HTML comments (decoys) and percent-decode the whole page so encoded
    # media URLs become visible to the regex.
    # Strip HTML comments ONLY outside <script> blocks: old-school pages wrap
    # script bodies in <!-- --> too, and the real encoded URL lives in there.
    scripts = re.findall(r"<script\b.*?</script>", raw, flags=re.S | re.I)
    outside = re.sub(r"<script\b.*?</script>", "", raw, flags=re.S | re.I)
    outside = re.sub(r"<!--.*?-->", "", outside, flags=re.S)
    raw = outside + "\n" + "\n".join(scripts)
    try:
        decoded = urllib.parse.unquote(raw)
    except Exception:
        decoded = raw
    text = raw + "\n" + decoded
    text = text.replace("\\/", "/").replace("\\u0026", "&").replace("%5C/", "/")
    text = html.unescape(text)
    found = []
    # direct media URLs anywhere in page source / JS / JSON
    pat = re.compile(r'https?://[^\s"\'<>\\]+?\.(?:m3u8|mp4|webm|mov|mpd)(?:\?[^\s"\'<>\\]*)?', re.I)
    found += pat.findall(text)
    # relative media paths
    rel_pat = re.compile(r'["\']([^"\']+?\.(?:m3u8|mp4|webm|mov))(?:\?[^"\']*)?["\']', re.I)
    for m in rel_pat.findall(text):
        if m.startswith("http"):
            continue
        found.append(urllib.parse.urljoin(page_url, html.unescape(m)))
    # clean + dedupe, drop obvious thumbnails/posters
    seen, out = set(), []
    for u in found:
        u = u.rstrip(".,;)").strip()
        if u in seen: continue
        seen.add(u)
        out.append(u)
    def rank(u):
        p = urllib.parse.urlparse(u)
        ext_rank = EXT_RANK.get(os.path.splitext(p.path)[1].lower(), 9)
        # demote likely ad creatives (e.g. kwai /ad-i18n-dsp/ or /advert/ paths; seen on 91porn-style pages)
        ad = 1 if re.search(r"/ads?[-_/]|ad-i18n|/advert", p.path, re.I) else 0
        return (ad, ext_rank)
    out.sort(key=rank)
    return out

def ytdlp_probe(url):
    env_path = os.path.expanduser("~/.local/bin")
    exe = os.path.join(env_path, "yt-dlp")
    if not os.path.exists(exe):
        exe = "yt-dlp"
    r = run([exe, "--dump-json", "--no-warnings", url], timeout=120)
    if r.returncode == 0 and r.stdout.strip():
        try:
            info = json.loads(r.stdout.strip().splitlines()[0])
            return info
        except Exception:
            return None
    return None

def download_candidate(url, page_url, outdir):
    os.makedirs(outdir, exist_ok=True)
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
    base = "sniffed-video"
    out = os.path.join(outdir, base + ".mp4")
    n = 2
    while os.path.exists(out):
        out = os.path.join(outdir, f"{base}-{n}.mp4")
        n += 1
    if ext == ".m3u8" or ".m3u8" in url:
        r = run(["ffmpeg", "-y", "-v", "error", "-user_agent", UA, "-headers", f"Referer: {page_url}\r\n",
                 "-i", url, "-c", "copy", out], timeout=900)
    elif ext == ".mpd":
        return None, "DASH .mpd needs yt-dlp route"
    else:
        r = run(["curl", "-sL", "-m", "600", "--retry", "2", "-A", UA, "-H", f"Referer: {page_url}", "-o", out, url], timeout=660)
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        return out, None
    return None, (r.stderr or "download failed")[:300]

def verify(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height,codec_name:format=duration,size", "-of", "json", path])
    try:
        info = json.loads(r.stdout)
        st = info["streams"][0]; fmt = info["format"]
        res = f'{st["width"]}x{st["height"]} {st.get("codec_name","")}'
        dur = float(fmt["duration"]); size = int(fmt["size"])
    except Exception as e:
        return None, f"ffprobe failed: {e}"
    t = run(["ffmpeg", "-v", "error", "-sseof", "-3", "-i", path, "-f", "null", "-"])
    if t.returncode != 0:
        return None, "tail decode failed (truncated?)"
    return {"resolution": res, "duration_s": round(dur, 1), "size_mb": round(size/1048576, 2)}, None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("-o", "--outdir", default=os.environ.get("VIDEO_DOWNLOAD_DIR", "downloads"))
    ap.add_argument("--list-only", action="store_true")
    a = ap.parse_args()

    candidates = extract_candidates(a.url, fetch_page(a.url))
    print(f"[sniff] static candidates: {len(candidates)}")
    for c in candidates[:10]:
        print(f"  - {c}")

    info = None
    if not candidates:
        info = ytdlp_probe(a.url)
        if info:
            print(f"[yt-dlp] extractor={info.get('extractor')} title={info.get('title')}")
            candidates = [a.url]  # hand whole page to yt-dlp download below

    if a.list_only:
        print(json.dumps({"candidates": candidates, "ytdlp": bool(info)}, ensure_ascii=False))
        sys.exit(0 if candidates else 2)

    if not candidates:
        print("[fail] no media found by static sniff or yt-dlp probe")
        sys.exit(2)

    # direct-sniff download first; if candidate is the page itself, use yt-dlp
    for c in candidates:
        if c == a.url:
            exe = os.path.expanduser("~/.local/bin/yt-dlp")
            outtmpl = os.path.join(a.outdir, "sniffed-video.%(ext)s")
            r = run([exe, "--no-warnings", "-o", outtmpl, "--merge-output-format", "mp4", a.url], timeout=900)
            files = [os.path.join(a.outdir, f) for f in os.listdir(a.outdir) if f.startswith("sniffed-video.")]
            target = files[0] if files else None
        else:
            target, err = download_candidate(c, a.url, a.outdir)
            if not target:
                print(f"[try] {c} -> {err}"); continue
        if target:
            v, err = verify(target)
            if v:
                print(json.dumps({"file": target, "source_url": c, **v}, ensure_ascii=False))
                sys.exit(0)
            print(f"[verify-fail] {target}: {err}")
    print("[fail] all candidates failed download/verify")
    sys.exit(3)

if __name__ == "__main__":
    main()
