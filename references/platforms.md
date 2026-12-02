# Platforms — parse routes and notes

## 微信视频号 (WeChat Channels) — ✅ proven 2026-10-04
- Share link: `https://weixin.qq.com/sph/<id>` (also extractable from share text via regex).
- Parse: `GET https://api.bugpk.com/api/wxsph?url=<urlencoded>`
  Response: `{"code":200,"data":{"url":"<cdn>","video_backup":[{"url":...}],"title":...,"author":{"name":...},"quality":"1080p"}}`
- `quality` is an API label, NOT real resolution. Always ffprobe the downloaded file.
- Anonymous `channels.weixin.qq.com` preview API gives metadata only, never video URLs — don't waste time on it.
- Download UA: `Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 MicroMessenger/8.0.50`

## 小红书视频 — ⚠️ 仍不可用 (2026-10-04 19:30)
- Parse attempt: `GET https://api.bugpk.com/api/xhs?url=<link>` → `code 404 / 解析失败，未找到有效内容`.
- 10-04 早些时候报"登录已过期"，现在错误变了但还是解析不出。yt-dlp 跳登录页也不支持。
- Fallback needed: page `window.__INITIAL_STATE__` works for image notes; video stream extraction route TBD.

## 快手 — ✅ 接口存活，待真实链接验证 (2026-10-04)
- 专属: `GET https://api.bugpk.com/api/kuaishou?url=<link>`
- 聚合: `GET https://api.bugpk.com/api/short_videos?url=<link>&platform=kuaishou`
- 链接形: `kuaishou.com/short-video/...`, `v.kuaishou.com/...`, `kuaishou.com/f/...`

## 微博视频 — ✅ 接口存活，待真实链接验证 (2026-10-04)
- 专属: `GET https://api.bugpk.com/api/weibo?url=<link>`
- 聚合: `GET https://api.bugpk.com/api/short_videos?url=<link>&platform=weibo`
- 链接形: `weibo.com/<uid>/<mid>`, `m.weibo.cn/...`, `t.cn/...`, `video.weibo.com/show?fid=...`

## 好看视频（百度） — ✅ 接口存活，待真实链接验证 (2026-10-04)
- 无专属接口，走聚合: `GET https://api.bugpk.com/api/short_videos?url=<link>&platform=haokan`
- 备注: "百度视频"通常指百度系好看视频；v.baidu.com 是聚合搜索页，无直接视频可下。

## 聚合接口全平台列表 (2026-10-04 实测)
`douyin` 抖音, `kuaishou` 快手, `bilibili` B站, `youtube`, `tiktok`, `xigua` 西瓜,
`haokan` 好看视频, `weishi` 微视, `lishipin` 梨视频, `acfun`, `zhihu` 知乎,
`meipai` 美拍, `huya` 虎牙, `pipigx` 皮皮搞笑, `pipixia` 皮皮虾, `toutiao` 头条,
`weibo` 微博, `xiaohongshu` 小红书, `zuiyou` 最右, `wxsph` 视频号兜底,
`jimeng` 即梦, `doubao` 豆包, `quanmin` 全民小视频, `xinpianchang` 新片场 等 30 个。

## Extra platforms in the enhanced skill
- yt-dlp-first (skip page sniff): YouTube, X/Twitter, Instagram, Facebook, Vimeo, Twitch, Reddit, Dailymotion.
- Additional BugPk aggregate ids: `tiktok`, `weishi`, `pipixia`, `zuiyou`, `meipai`, `lishipin`.
- Short-link expand before routing: `t.cn`, `xhslink.cn`/`xhslink.com`, `v.douyin.com`, `v.kuaishou.com`, `b23.tv`, `vm.tiktok.com`.
- Xiaohongshu image notes: if video parse fails, extract `window.__INITIAL_STATE__` image URLs into `xhs-<slug>/`. Do not promise watermark removal.

## Tubi, independent sites, and adult sites (generic)

- There is **no dedicated extractor** in this skill for Tubi or for individual adult/indie hosts. Do not invent untested site-specific parsers.
- These URLs take the generic path: universal sniff, then yt-dlp. Many adult sites already have yt-dlp extractors; those run when yt-dlp can see the page, before raw sniffing.
- **Tubi:** many titles are Widevine/DRM and **cannot** be downloaded this way. Non-DRM streams may still succeed via yt-dlp or sniff. Do not promise Tubi always works. Never attempt a DRM bypass.
- Independent / adult coverage is generic only — not a catalog of URLs or host names.
