#!/bin/bash
# 全部的 Python 測試跑一遍（約 10 分鐘），結果寫進 $1（預設 /tmp/tests.txt）。過／沒過／逾時
cd "$(dirname "$0")"; O=${1:-/tmp/tests.txt}; : > "$O"
one(){ f=$1; L=$(mktemp); timeout 150 python3 "$f" >"$L" 2>&1 </dev/null; c=$?; if [ $c = 124 ]; then r=逾時; elif grep -qE '✘|★ 有錯|Traceback|Error:' "$L" || [ $c != 0 ]; then r=沒過; else r=過; fi; echo "$r $f $(grep -m1 -oE '(✘[^\n]{0,60}|[A-Za-z]*Error: .{0,70})' "$L" | head -1)" >> "$2"; rm -f "$L"; }
export -f one; ls t_v*.py | sort -V | xargs -P "${P:-4}" -I{} bash -c 'one {} '"$O"; sort -V -k2 "$O" -o "$O"; cut -d' ' -f1 "$O" | sort | uniq -c
