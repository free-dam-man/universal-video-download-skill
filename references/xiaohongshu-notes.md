# Xiaohongshu image notes (图文笔记) — no login needed

- Expand short links (`xhslink.cn/...`) to `xiaohongshu.com/discovery/item/<id>`.
- Fetch the note page HTML; extract `window.__INITIAL_STATE__` JSON → `imageList` → original image URLs (1080p).
- Download each; verify count matches `imageList` length (dedupe by URL).
- Save to `downloads/xhs-<slug>/`.
- ⚠️ Watermark removal is NOT reliable (2026-10-04: watermark position drifts per image; auto-detection fails on busy backgrounds). Manual bbox + inpaint only; do not promise clean output.
