#!/bin/bash
# 開發機準備（Linux）：測試裡的路徑寫死 /home/claude/hx2、/home/claude/tiklive → 做兩個捷徑指到這個倉庫
set -e; mkdir -p /tmp/claude-0; R=$(cd "$(dirname "$0")/../.." && pwd); mkdir -p /home/claude
for p in "hx2:$R/tools/dev" "tiklive:$R"; do n=/home/claude/${p%%:*}; t=${p#*:}; [ "$(readlink -f "$n")" = "$(readlink -f "$t")" ] || { [ -e "$n" ] && { echo "$n 已經有東西了，先移開"; exit 1; }; ln -s "$t" "$n"; }; done
command -v python3.11 >/dev/null || echo "要裝 python3.11（EXE 裡是 3.11，語法要相容）"
python3 -c 'import numpy' 2>/dev/null || echo "要裝 numpy（只有工人、AI 的測試用）"
command -v ffmpeg >/dev/null || echo "要裝 ffmpeg"; command -v node >/dev/null || echo "要裝 node（檢查網頁的 JavaScript）"
[ -d "$(npm root -g 2>/dev/null)/playwright" ] || echo "要裝 playwright：npm i -g playwright && npx playwright install chromium（畫面測試用）"
echo 好了
