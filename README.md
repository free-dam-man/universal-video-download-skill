# Universal Video Download · 通用视频下载技能

把任意视频链接或分享文案交给带终端的 AI，下载并校验成本地文件。默认不用登录，一个入口走完全程。

覆盖：抖音 / 快手 / 微博等大陆短视频、B 站、微信视频号、小红书（视频 + 图文笔记）、YouTube / TikTok / X / Instagram / Facebook 及其他常见 yt-dlp 站点、Tubi，以及各类独立站 / 成人站（走已有 yt-dlp 提取器或通用嗅探，不是站点名录），还有未知页面的通用嗅探。

仓库：[https://github.com/free-dam-man/universal-video-download-skill](https://github.com/free-dam-man/universal-video-download-skill)

> **免责声明与合规说明**：本仓库仅用于个人合法保存自己有权下载的公开内容，以及 AI 自动化教学研究。请严格遵守所在地法律法规与目标平台服务条款。不要用于盗版、绕过 DRM，或下载明确违法的内容。本仓库不含真实账号、Cookie、密码或密钥，所有示例均为占位符。

---

## 把这个仓库交给 AI（一句话启动口令）

把下面这段连同你的链接一起发给 Muse / Claude / ChatGPT Agent / Gemini / Cursor 等带终端的 AI：

```text
按这个仓库的 SKILL.md，把我贴的视频链接或分享文案下载成校验过的本地文件。先装好依赖，只用 python3 scripts/download.py 这一个入口，默认不要先问我登录。下完报告真实分辨率、时长、大小和所用路由：
https://github.com/free-dam-man/universal-video-download-skill
```

也可以先让 AI 阅读本仓库的 `SKILL.md`，再把链接或分享文案贴给它。完整口令见 `LAUNCH-PROMPT.md`。

---

## 环境与安装

需要：`python3`、`curl`、`ffmpeg`、`ffprobe`，以及带 `curl_cffi` 的 `yt-dlp`（YouTube 伪装用）。

```bash
bash scripts/install.sh
```

脚本会检查系统工具（能用 apt 时尝试补齐），并把 `yt-dlp` + `curl_cffi` 装到用户目录，不装系统级包。默认输出目录是 `./downloads`，可用 `-o` 或环境变量 `VIDEO_DOWNLOAD_DIR` 覆盖。

---

## 入口

```bash
python3 scripts/download.py "<url or share text>" [more urls...] [-o outdir] [--list-only]
    [--quality best|2160|1440|1080|720|480|360]
    [--audio] [--audio-format m4a|mp3|opus]
    [--subs] [--playlist] [--thumb] [--meta]
    [--proxy URL] [--cookies cookies.txt] [--batch-file urls.txt]
```

每条结果的最后一行是一个 JSON 对象，例如：

`{"file":"...","route":"yt-dlp","resolution":"1920x1080 h264","duration_s":61.2,"size_mb":18.4,"url":"..."}`

退出码：`0` 全部下载并校验通过，`2` 未发现媒体，`3` 至少一条下载或校验失败。

只要用户要纯音频，加 `--audio`；点名分辨率上限（如 1080p），传 `--quality 1080`；要整个播放列表或频道，才加 `--playlist`（默认关闭，避免一条观看链接把整列拉下来）。机房 IP 被墙时，传 `--proxy` 或设置 `HTTPS_PROXY`。私密 / 年龄墙页面可能需要 `--cookies`（Netscape 格式）；不要把 Cookie 文件发到公开对话里。

分享文案里可以夹多条链接，脚本会抽出所有 `http(s)` URL。`--batch-file` 是每行一条 URL（或混排分享文案）。

分辨率一律以 `ffprobe` 实测为准，不要把解析接口返回的 `quality` 标签当成真实分辨率。路由、校验和操作规则见 `SKILL.md`。

---

## 覆盖范围

**包含：**

- 大陆短视频：抖音、快手、微博等（先走 BugPk 聚合 / 平台解析，失败再回退）
- B 站（含 `b23.tv` 短链）
- 微信视频号（`weixin.qq.com/sph/...`、`channels.weixin.qq.com`）
- 小红书：视频解析；失败则从 `window.__INITIAL_STATE__` 抽取图文笔记原图到 `xhs-<slug>/`（不承诺去水印）
- YouTube、TikTok、X/Twitter、Instagram、Facebook，以及 Vimeo、Twitch、Reddit、Dailymotion 等常见 yt-dlp 站点
- Tubi：非 DRM 流可以走 yt-dlp 或通用嗅探；很多 Tubi 节目是 Widevine / DRM，这种方法下不了，不要承诺一定成功，也不要尝试绕过 DRM
- 各类独立站 / 成人站：若 yt-dlp 已有提取器，会在原始嗅探之前走 yt-dlp；否则走通用页面嗅探。这里不维护站点名录，也不编写未经测试的站点专用提取器
- 未知页面：静态嗅探页面源码 / JS / JSON 里的 `.m3u8` / `.mp4` / `.webm` / `.mov` / `.mpd`，HLS 用 ffmpeg 分片合并成一个 MP4

**不包含 / 不要承诺：**

- DRM / 授权流媒体（Netflix 及同类站点，以及很多 Tubi 节目的 Widevine 流）无法用本方法下载，也不提供任何破解或绕过
- 明确违法内容（包括 CSAM）禁止下载
- 不承诺 Tubi 或任意独立站一定能下成功
- 登录墙 / 会员墙 / 年龄墙：默认不登录；如需 Cookie，由使用者自行提供 Netscape 格式文件
- 不承诺去掉水印
- BugPk 是免费第三方解析服务：无密钥、无登录，但配额和稳定性不作保证

---

## 仓库目录

- `SKILL.md`：给 AI Agent 的完整执行规范、路由、校验和操作规则
- `AGENTS.md` / `CLAUDE.md` / `GEMINI.md`：各家 AI 的入口，指向 `SKILL.md`
- `LAUNCH-PROMPT.md`：普通用户可直接复制的启动口令
- `scripts/install.sh`：安装依赖
- `scripts/download.py`：唯一入口
- `scripts/wx_dl.py`：微信视频号下载（由入口调用）
- `scripts/universal_sniff.py`：通用页面嗅探（由入口调用）
- `references/platforms.md`：分平台解析说明与回退路径
- `references/xiaohongshu-notes.md`：小红书图文笔记抽取（无需登录）
- `references/troubleshooting.md`：签名过期、解析服务故障、文件截断、代理与 Cookie
- `examples/usage.md`：用法示例（公开示例站点与占位链接）

---

## 许可

MIT License。Copyright (c) 2026 free-dam-man。
