# V1.6.29 🤝 幫手看一支影片：兩半各自的進度、整支只往前走；AI 真的卡住 20 分鐘 → 自己放掉；轉字幕很忙時 AI 照跑
exec(open('/home/claude/hx2/load.py').read())
import json, os, subprocess, tempfile, threading, time as RT, types
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; SC = app._side_module('sched'); LOGS = []
fn = app._lz('mw_hlp', '_hlp_ai_scan'); GG = fn.__globals__
FAKE = T / 'tlm_ai.py'; FAKE.write_text('''#!/usr/bin/env python3
import sys, json, time, os
a = sys.argv; g = lambda k: a[a.index(k) + 1] if k in a else ''
prog, out, ctl = g('--prog'), g('--out'), g('--ctl'); mode = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mode')).read()
def say(s, p): open(prog + '.t', 'w').write(json.dumps({'t': 0, 'stage': s, 'pct': p})); os.replace(prog + '.t', prog)
if mode == 'hang': say('看關鍵畫面', 91); time.sleep(600)
for s in ('看關鍵畫面', '看段落動作'):
    for p in range(0, 100, 11):
        while True:
            try: d = json.load(open(ctl))
            except Exception: d = {}
            if not d.get('pause'): break
            time.sleep(.05)
        say(s, p); time.sleep(.35)
open(out, 'w').write(json.dumps({'secs': 6, 'dur': 60, 'kf': {}}))
''', encoding='utf-8'); FAKE.chmod(0o755)
V = T / 'v.mp4'
def vid(): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=s=90x160:r=10:d=60', '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-g', '20', str(V)], check=True)
w = object.__new__(app.MainWindow); w._wd_log = LOGS.append; w._hlp_role = lambda: True; w._hlp_nm = lambda: '3060'; w._ai_exe = lambda: FAKE; w._ai_fast_exe = lambda: None; w._hlp_jdir = lambda: T / 'jobs'; (T / 'jobs').mkdir(); w._hlp_joblog = lambda x: None; w._jh_cfg = lambda: {}; w._ai_pub = lambda: {'ver': '1.0.5'}; w._hlp_cap = lambda: 100; w._hlp_comfy_q = lambda: 0; w._experiment_no_window_kwargs = lambda: {}; w.__dict__['sysmon'] = None
U = {'cpu': 5, 'gpu': 80, 'gpu_all': 97, 'cpu_all': 60}; w._hlp_usage = lambda: U; w._hlp_cap_eff = lambda: (51, ''); w._hlp_over = lambda: 9.0; w._hlp_gpu_mine = lambda P: 12.0
R = {'enabled': True, 'reserve_now': 5, 'cpu_share': 63, 'actions': {k: {'go': True, 'share': 17, 'rank': n} for n, k in enumerate(('motion', 'ai_dance', 'stt'), 1)}}; SC.resp = lambda win: R; SC.central_on = lambda win: False; SC.reap = lambda win: 0; SC.srching = lambda win: False; app._side_module('singlab').lab_first = lambda win, x: ''
def run(mode, sec=60):
    (T / 'mode').write_text(mode); vid(); J = w.__dict__['_hlp_j'] = {'j': {'st': 'wait', 'pct': 0, 't': RT.time(), 'cancel': False, 'kind': 'jh', 'gb': .1, 'ai': '1', 'label': 'x'}}; x = J['j']; H = []; C = []; th = threading.Thread(target=lambda: w._hlp_run_jh('j', V, 'ffmpeg'), daemon=True); th.start(); t0 = RT.time()
    while th.is_alive() and RT.time() - t0 < sec:
        if x.get('st') == 'run': H.append(x.get('pct') or 0); A = {a['id']: a for a in SC.helper_actions(w)}; C.append((A['motion']['state'], A['ai_dance']['state'], A['ai_dance'].get('prog')))
        RT.sleep(.1)
    return x, H, C, th
x, H, C, th = run('ok'); chk('看得完、兩半的結果都在', x['st'] == 'done' and x.get('res') and x.get('ai_res') and not th.is_alive(), {k: v for k, v in x.items() if k not in ('res', 'ai_res')}); chk('整支的進度只往前走（以前走到 99 又回到 0）', H == sorted(H) and max(H) > 80, H); chk('AI 那一半：顯示卡被別人用滿也照跑、寫在「AI 看跳舞」', any(c[1] == 'run' and (c[2] or 0) > 50 for c in C) and not any(c[1] == 'wait' for c in C), C[-5:]); chk('AI 做的時候「看動作」不再寫在跑', C[-1][0] == 'idle', C[-3:]); chk('工作紀錄可以轉成文字（沒有塞奇怪的東西）', bool(json.dumps({k: v for k, v in x.items() if k != 'res'})))
# 真的卡住：時間跑快 400 倍
b0 = RT.time(); fast = types.SimpleNamespace(**{k: getattr(RT, k) for k in dir(RT) if not k.startswith('_')}); fast.time = lambda: b0 + (RT.time() - b0) * 400; fast.sleep = lambda s: RT.sleep(s / 400 if s < 30 else .05); keep_ = GG['time']; GG['time'] = fast
x, H, C, th = run('hang', 40); GG['time'] = keep_; chk('AI 卡住 20 分鐘沒動：自己放掉，看動作的結果照樣交回去', x['st'] == 'done' and x.get('res') and not x.get('ai_res') and '20 分鐘沒動' in str(x.get('ai_err')) and not th.is_alive(), {k: v for k, v in x.items() if k != 'res'}); chk('LOG 寫卡在哪一步', any('看關鍵畫面 91' in s for s in LOGS), LOGS); chk('沒有留下那個程式', subprocess.run(['pgrep', '-f', 'tlm_ai.py'], capture_output=True).stdout == b'')
print('全部通過' if ok else '★ 有錯', flush=True); os._exit(0)
