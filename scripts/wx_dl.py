#!/usr/bin/env python3
"""微信视频号任意分享链接下载器。
用法: python3 wx_dl.py <weixin.qq.com/sph/链接> [-o 输出目录]
原理: BugPk 公开解析接口 (GET api.bugpk.com/api/wxsph?url=...)，免 key 免登录。
"""
import json, os, re, subprocess, sys, urllib.parse, urllib.request

API = "https://api.bugpk.com/api/wxsph?url="

def parse(url):
    if "weixin.qq.com/sph/" not in url:
        # 尝试从分享文案中提取
        m = re.search(r"https?://weixin\.qq\.com/sph/[A-Za-z0-9]+", url)
        if not m:
            raise ValueError("不是有效的视频号分享链接")
        url = m.group(0)
    req = urllib.request.Request(API + urllib.parse.quote(url, safe=""),
                                 headers={"User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req, timeout=40))
    if d.get("code") != 200:
        raise RuntimeError(f"解析失败: {d.get('msg')}")
    return d["data"]

def download(data, outdir, share_url, max_parse_retries=None):
    title = re.sub(r'[\\/:*?"<>|\n\r#&%]', "_", data.get("title", "video")).strip()[:80]
    author = data.get("author", {}).get("name", "")
    fn = f"{author}-{title}.mp4" if author else f"{title}.mp4"
    path = os.path.join(outdir, fn)
    urls = [data["url"]] + [b["url"] for b in data.get("video_backup", [])]
    for url in urls:
        try:
            subprocess.run(["curl", "-sL", "-m", "300",
                            "-A", "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                                  "AppleWebKit/605.1.15 Mobile/15E148 MicroMessenger/8.0.50",
                            "-o", path, url], check=True)
            if os.path.getsize(path) == 0:
                continue
            r = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-3",
                                "-i", path, "-f", "null", "-"],
                               capture_output=True)
            if r.returncode == 0:
                return path
        except Exception:
            continue
    # 直链全部失效（大概率是解析服务缓存了过期的签名URL），等缓存过期后重解析
    import time
    if max_parse_retries is None:
        max_parse_retries = int(os.environ.get("WX_PARSE_RETRIES", "2"))
    sleep_s = int(os.environ.get("WX_PARSE_SLEEP", "20"))
    for i in range(max_parse_retries):
        time.sleep(sleep_s)
        data = parse(share_url)
        urls = [data["url"]] + [b["url"] for b in data.get("video_backup", [])]
        for url in urls:
            try:
                subprocess.run(["curl", "-sL", "-m", "300",
                                "-A", "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                                      "AppleWebKit/605.1.15 Mobile/15E148 MicroMessenger/8.0.50",
                                "-o", path, url], check=True)
                if os.path.getsize(path) == 0:
                    continue
                r = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-3",
                                    "-i", path, "-f", "null", "-"],
                                   capture_output=True)
                if r.returncode == 0:
                    return path
            except Exception:
                continue
    raise RuntimeError("多次重试后仍下载失败，解析服务可能暂时不可用")

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    outdir = sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == "-o" else "."
    os.makedirs(outdir, exist_ok=True)
    data = parse(sys.argv[1])
    print(f"标题: {data.get('title','')[:50]}")
    print(f"作者: {data.get('author',{}).get('name','')}")
    print(f"清晰度: {data.get('quality','')}")
    path = download(data, outdir, sys.argv[1])
    sz = os.path.getsize(path)
    print(f"已下载: {path} ({sz/1048576:.1f} MB)")

if __name__ == "__main__":
    main()
