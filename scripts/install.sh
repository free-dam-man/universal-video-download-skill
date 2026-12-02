#!/usr/bin/env bash
# Setup for the Universal Video Download skill.
set -e
need_apt=()
for t in python3 curl ffmpeg ffprobe; do
  if ! command -v "$t" >/dev/null 2>&1; then
    echo "MISSING system tool: $t"
    need_apt+=("$t")
  fi
done
if [ "${#need_apt[@]}" -gt 0 ]; then
  if command -v apt-get >/dev/null 2>&1; then
    echo "Trying apt-get install: ${need_apt[*]}"
    sudo apt-get update -y && sudo apt-get install -y "${need_apt[@]}"
  else
    echo "Install these first: ${need_apt[*]}" >&2
    exit 1
  fi
fi
export TMPDIR="${TMPDIR:-/tmp}"
python3 -m pip install --user --upgrade --break-system-packages yt-dlp curl_cffi 2>/dev/null \
  || python3 -m pip install --user --upgrade yt-dlp curl_cffi
export PATH="$HOME/.local/bin:$PATH"
yt-dlp --version
echo "OK: all tools present. Try: python3 scripts/download.py \"<video link>\" --list-only"
