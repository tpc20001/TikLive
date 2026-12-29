#!/bin/bash
# 發新版：tools/dev/rel.sh 1.6.61 "標題" '白話說明一' '說明二'…
# 改 APP_VERSION → 更新紀錄加一筆 → 三個檢查 → commit → push → 等雲端打包好. 最後一行是「success 版本」才算發出去
set -eo pipefail; V=$1; T=$2; shift 2; cd "$(dirname "$0")/../.."; DEV=$(pwd)/tools/dev; W=$(mktemp -d)
[[ "$V" =~ ^[0-9]+\.[0-9]+\.(0[1-9]|[1-9][0-9])$ ]] || { echo "版本號最後一段要 01～99（99 之後跳下一段的 01）：$V"; exit 1; }
[ $# -gt 0 ] || { echo '至少寫一項說明'; exit 1; }
python3 - "$V" "$@" <<'PY'
import sys, json, re, datetime
v = sys.argv[1]; items = sys.argv[2:]
p = 'app/app.py'; s = open(p, encoding='utf-8').read(); s = re.sub(r'^APP_VERSION = "[^"]+"', f'APP_VERSION = "{v}"', s, count=1, flags=re.M); open(p, 'w', encoding='utf-8').write(s)
c = 'app/CHANGELOG.json'; d = json.load(open(c, encoding='utf-8'))
if d[0].get('version') != v: d.insert(0, {'version': v, 'date': datetime.date.today().isoformat(), 'items': items})
json.dump(d, open(c, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
PY
for f in app/*.py; do python3.11 -m py_compile "$f"; done
python3 "$DEV/lightchk.py" HEAD > "$W/l" 2>&1 </dev/null || true; cat "$W/l"; grep -q '^LIGHT' "$W/l" || { echo '不是輕量更新（1060 會重開、錄影會斷），停'; exit 1; }
python3 "$DEV/depchk.py" > "$W/d" 2>&1 </dev/null || true; grep -q '模組檢查： 都正常' "$W/d" || { cat "$W/d"; echo '用到 EXE 裡沒有的模組，停'; exit 1; }
python3 "$DEV/chk.py" > "$W/c" 2>&1 </dev/null || true; grep -q '都正常' "$W/c" || { tail -12 "$W/c"; echo '自動檢查沒過，停'; exit 1; }
git add -A app; git commit -q -m "V$V $T"; git push -q origin main
for i in $(seq 1 70); do curl -sL https://github.com/tpc20001/TikLive/releases/latest/download/update.json | grep -q "\"version\": *\"$V\"" && { echo "success $V"; exit 0; }; sleep 20; done
echo "雲端還沒好（等了 20 分鐘）：到 GitHub 的 Actions 看停在哪一步"; exit 1
