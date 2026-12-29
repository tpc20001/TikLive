# V1.6.31 📄 1060 的 LOG 一起帶 3060、4080 的紀錄
exec(open('/home/claude/hx2/load.py').read())
import json, os, tempfile, time, types, shutil
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:1500], flush=True)
T = Path(tempfile.mkdtemp()); (T / 'LOG').mkdir(); (T / '_DB_SSD/vec').mkdir(parents=True); app.__dict__['PACKAGE_ROOT'] = T; app.__dict__['LOG_DIR'] = T / 'LOG'; SM = app._side_module; H = SM('hlog'); now = time.time(); ts = lambda t: time.strftime('[%Y-%m-%d %H:%M:%S]', time.localtime(t))
(T / 'LOG/update_log.txt').write_text(f"{ts(now - 9e4 * 3)} 太舊的\n{ts(now - 7200)} 🤖 加速版 AI 打不開（WinError 5）→ 這次用原本的\n  接著上一行\n{ts(now - 60)} 連線 https://x.ts.net/#v=abcdefghijklmnop0123 token=SECRETSECRET1 key: 0123456789abcdef0123456789abcdef0123456789abcdef\n", encoding='utf-8')
(T / '_DB_SSD/helper_log.jsonl').write_text('\n'.join(json.dumps(e) for e in [{'t': now - 3 * 86400, 'k': 'jh', 'st': 'done', 'label': '舊'}, {'t': now - 600, 'k': 'jh', 'st': 'done', 'label': '#10201 @amy 1/1', 'min': 178, 'secs': 1300, 'wait': 60}, {'t': now - 300, 'k': 'aiurl', 'st': 'err', 'label': '#9', 'min': 10, 'secs': 20, 'wait': 0, 'msg': '被 YouTube 擋下來'}]), encoding='utf-8')
dt = T / 'sl'; dt.mkdir(); (dt / 'agent.log').write_text('01:12:00 失敗 OSError: [Errno 22] Invalid argument\n'); (T / 'tools/sing').mkdir(parents=True); (T / 'tools/sing/agent.json').write_text(json.dumps({'data': str(dt), 'key': 'f' * 48}))
W = object.__new__(app.MainWindow); W._hlp_role = lambda: True; W._hlp_usage = lambda: {'cpu': 12, 'gpu': 50}; W._ai_exe = lambda: 1; W._ai_pub = lambda: {'ver': '1.0.6'}; W._ai_fast_exe = lambda: None; W.__dict__.update(_ai_fast_bad=3, _ai_fast_why='打不開（PermissionError 5）', _hlp_j={'a': {'kind': 'jh', 'st': 'run', 'pct': 40, 'mp': 91, 'ai_p': 35, 'step': '看動作中', 'ai_s': '🤖 AI 看關鍵畫面 58%', 't': now - 7200, 't1': now - 3600, 'dur': 20000}, 'b': {'st': 'taken'}}, _t_started=now - 7200)
SM('sched').resp = lambda w: {'enabled': True, 'reserve_now': 5, 'cpu_share': 63, 'actions': {'motion': {'go': True, 'share': 17}, 'sing': {'go': False, 'share': 0, 'why': '讓給 ComfyRemote'}}}
r = H.collect(W, 24); t = r['txt']; print(t[:1800]); chk('3060 自己：現在在做什麼、調度、AI 加速版、最近的紀錄', r['ok'] and all(z in t for z in ('版本 V', '看動作 91、AI 35', '連續失敗 3 次 打不開', 'sing 停 0%（讓給 ComfyRemote）', '加速版 AI 打不開', '接著上一行', '#10201 @amy', '被 YouTube 擋下來', 'Errno 22')), t); chk('太舊的不帶', '太舊的' not in t and '舊' + '\n' not in t.split('== 做完的工作 ==')[1].split('==')[0], t)
chk('金鑰、權杖、亂數都拿掉', 'SECRETSECRET1' not in t and '0123456789abcdef' not in t and 'abcdefghijklmnop0123' not in t and 'f' * 48 not in t, [l for l in t.splitlines() if 'token' in l]); W._hlp_role = lambda: False; chk('1060 自己不會被拿', not H.collect(W)['ok'])
# ---- 1060 去拿 ----
C = []; W._hlp_base = lambda: 'http://3060'; W._hlp_http = lambda p, data=None, raw=None, timeout=0: (C.append((p, data, timeout)), {'ok': True, 'txt': '你好' * 10})[1]; P2 = types.SimpleNamespace(_hlp_http=lambda *a, **k: (_ for _ in ()).throw(OSError('timed out')), _hlp_err_text=lambda e: '等太久沒回應'); SM('hlp2').on = lambda w: True; SM('hlp2').nm = lambda w: '4080'; SM('hlp2').P = lambda w: P2
g = H.grab(W, 6.0); chk('兩台各要一份；沒回的寫原因', g == {'3060.txt': '你好' * 10, '4080.txt': '拿不到：等太久沒回應'} and C[0][0] == 'helper/logtail' and C[0][1] == {'h': 6.0}, (g, C)); W._hlp_http = lambda *a, **k: {'ok': False, 'error': 'not found'}; chk('那台還沒更新：寫清楚', H.grab(W, 6)['3060.txt'].startswith('拿不到：')); SM('hlp2').on = lambda w: False; W._hlp_base = lambda: ''; chk('沒有幫手：不拿', H.grab(W, 6) == {})
# ---- 清乾淨 ----
c = H.clean; chk('一般的紀錄不會被洗掉', c('[2026-12-27 03:03:27] ⚡ 輕量更新 V1.6.19 → V1.6.20：只改了網頁 session_10153_demo_only_20261226-165122 #10201 @demo1234567 https://youtu.be/zByOtUq8EZ4') == '[2026-12-27 03:03:27] ⚡ 輕量更新 V1.6.19 → V1.6.20：只改了網頁 session_10153_demo_only_20261226-165122 #10201 @demo1234567 https://youtu.be/zByOtUq8EZ4', c('session_10153_demo_only_20261226-165122 https://youtu.be/zByOtUq8EZ4'))
for z in ('Authorization: Bearer ya29.a0AfB_byC-xyz_123.abc', 'refresh 1//0gabcdefghijklmnopqrstuvwxyz0123', 'github_pat_11ABCDEFG0abcdefghijkl', 'pw=hunter2222', '"key4": "' + 'a1' * 24 + '"', 'sessionid_ss=abcdef0123456789', 'http://a/?code=4/0AeaYSHB'): chk('拿掉：' + z[:18], '…' in c(z) and not any(q in c(z) for q in ('a0AfB', '0gabc', '11ABC', 'hunter', 'a1a1', 'abcdef0123', '0Aeay')), c(z))
# ---- 大小 ----
(T / 'LOG/update_log.txt').write_text('\n'.join(f'{ts(now - 100)} 第 {i} 行 ' + '字' * 60 for i in range(20000)), encoding='utf-8'); W._hlp_role = lambda: True; r = H.collect(W, 24); chk('太長只帶最後面的', len(r['txt'].encode()) < 700000 and '第 19999 行' in r['txt'] and '第 1 行' not in r['txt'], len(r['txt'].encode()))
print('全部通過' if ok else '★ 有錯')
