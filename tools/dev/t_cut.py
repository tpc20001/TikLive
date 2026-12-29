exec(open('/home/claude/hx2/load.py').read())
import json, time, tempfile, random, threading, subprocess, shutil
from pathlib import Path
R = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = R; (R / '_DB_SSD').mkdir(); yc = app._side_module('ytcut'); ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
chk('長度換算', yc.iso('PT1H2M3S') == 3723 and yc.iso('PT45S') == 45 and yc.iso('P1DT1S') == 86401 and yc.iso('x') is None)
# 找剪在哪（純算法）：2 小時的錄音、影片從第 10 分鐘開始、剪兩段、中間一段被消音
random.seed(7); A = []; v = 5.0
for i in range(14400): v = max(1.0, min(9.0, v + random.uniform(-0.6, 0.6))); A.append(v)
part = A[1200:1200 + 7200]; B = part[:2000] + part[2120:5000] + part[5300:]; B = [x + random.uniform(-0.15, 0.15) for x in B]
for i in range(3000, 3300): B[i] = 0.3
r = yc.align(A, B, 420, 1150); chk('兩段都找到（位置差 3 秒內）、消音那段不受影響', r and r[0] == 1200 and len(r[1]) == 2 and abs(r[1][0][0] - 2000) <= 6 and r[1][0][1] == 120 and abs(r[1][1][0] - 4880) <= 6 and r[1][1][1] == 300, r)
chk('沒被剪的不會亂找', yc.align(A, [x + random.uniform(-0.15, 0.15) for x in part], 0, 1200)[1] == [])
chk('完全不同的聲音 → 說對不上', yc.align(A, [random.uniform(1, 9) for _ in range(3000)], 100, 1200) is None)
# 真的 FFmpeg：做一支 6 分鐘、音量一直變的聲音；「YouTube 版」把 150～190 秒剪掉
ff = shutil.which('ffmpeg'); src = R / 'a.m4a'; cut = R / 'cut.m4a'
subprocess.run([ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', "anoisesrc=d=360:c=pink:r=8000:a=0.5,volume='0.15+0.85*abs(sin(t*0.37)*sin(t*0.113+1))':eval=frame", '-c:a', 'aac', str(src)], check=True)
subprocess.run([ff, '-v', 'error', '-y', '-i', str(src), '-af', "aselect='not(between(t,150,190))',asetpts=N/SR/TB", '-c:a', 'aac', str(cut)], check=True)
W = object.__new__(app.MainWindow); W._cfg = {}; LOG = []; W._wd_log = LOG.append; W._experiment_ffmpeg = lambda: ff
e = yc.env(W, src); chk('讀聲音：6 分鐘 → 720 格、有起伏', abs(len(e) - 720) <= 2 and max(e) - min(e) > 1, (len(e), min(e), max(e)))
# 整個流程：YouTube 回的長度變短 → 作廢片段、重看、找剪在哪
y = R / 'yt-dlp'; y.write_text(f'#!/bin/sh\nfor a in "$@"; do o="$p"; p="$a"; done\ncp {cut} {R}/_DB_SSD/ytcut/vid00000001.m4a\n'); y.chmod(0o755)
W._ytdlp_paths = lambda: (y, y); W._history_audio_file = lambda sid: src
Q = {'items': [{'sid': 7, 'vid': 'vid00000001', 'state': 'ready', 'k': 1, 'L0': 0.0, 'url': 'https://youtu.be/vid00000001'}, {'sid': 8, 'vid': 'vid00000002', 'state': 'ready', 'k': 1, 'L0': 0.0, 'url': 'https://youtu.be/vid00000002'}]}
ST = {'lock': threading.Lock()}; W._yt_state = lambda: ST; W._yt_q = lambda: Q; SAVED = []; W._yt_save = lambda n, q: SAVED.append(n)
S = {'lk': threading.RLock(), 'items': {'a': {'id': 'a', 'sid': 7, 'ytv': {'id': 'vid00000001', 's': 200, 'e': 230}}, 'b': {'id': 'b', 'sid': 7, 'ytv': {'id': 'vid00000001', 's': 50, 'e': 80}, 'fb': 1}, 'c': {'id': 'c', 'sid': 8, 'ytv': {'id': 'vid00000002', 's': 1, 'e': 9}}}}
W._jh_S = lambda: S; W._jh_load = lambda k, d=None: S[k]; W._jh_save = lambda k: SAVED.append(k); W._jh_d = lambda: R / 'jh'; (R / 'jh' / 'ai').mkdir(parents=True)
(R / 'jh' / 'ai' / '7.json').write_text(json.dumps({'files': {'yt1': {'yt': {'vid': 'vid00000001'}}}})); W._jh_ai_p = lambda sid: R / 'jh' / 'ai' / f'{sid}.json'
W.__dict__['_hlp_s'] = {'ai_ytc': (time.time(), [])}
V = lambda d1, d2: [{'id': 'vid00000001', 'contentDetails': {'duration': d1}}, {'id': 'vid00000002', 'contentDetails': {'duration': d2}}]
chk('第一次看到：只記長度', yc.seen(W, V('PT6M0S', 'PT10M')) == [] and Q['items'][0]['ydur'] == 360 and 'yt_queue.json' in SAVED)
chk('差 1 秒不算', yc.seen(W, V('PT5M59S', 'PT10M')) == [])
c = yc.seen(W, V('PT5M20S', 'PT10M')); chk('變短 40 秒 → 抓到', len(c) == 1 and c[0]['from'] == 360 and c[0]['to'] == 320, c)
chk('用 YouTube 找的片段作廢（按過 👍 的留著、別部的不動）、這場排回去重看', set(S['items']) == {'b', 'c'} and not (R / 'jh' / 'ai' / '7.json').exists() and 'ai_ytc' not in W.__dict__['_hlp_s'], S['items'].keys())
for i in range(40):
    time.sleep(0.5)
    if (yc.load(W)['v'].get('vid00000001') or {}).get('cuts') is not None or any('對不' in l or '出錯' in l for l in LOG): break
x = yc.load(W)['v']['vid00000001']; chk('找出剪在哪：第 150 秒起、40 秒（差 3 秒內）', x['cuts'] and len(x['cuts']) == 1 and abs(x['cuts'][0][0] - 150) <= 3 and abs(x['cuts'][0][1] - 40) <= 2, (x, LOG))
chk('換算：剪掉之前的不變、之後的扣 40 秒、剛好在被剪那段裡的 → 那段開頭', yc.adj(W, 'https://youtu.be/vid00000001', 100) == 100 and abs(yc.adj(W, 'https://youtu.be/vid00000001', 300) - 260) <= 2 and abs(yc.adj(W, 'https://youtu.be/vid00000001', 170) - 150) <= 3 and yc.adj(W, 'https://youtu.be/vid00000002', 300) == 300, [yc.adj(W, 'https://youtu.be/vid00000001', t) for t in (100, 170, 300)])
W._yt_linkmap = lambda: {7: [(0.0, 'https://youtu.be/vid00000001', 1)]}
chk('_yt_at 真的用到', W._yt_at(7, 300).endswith('?t=' + str(yc.adj(W, 'https://youtu.be/vid00000001', 300))), W._yt_at(7, 300))
chk('暫存的聲音有刪掉', not list((R / '_DB_SSD' / 'ytcut').glob('*')))
print('\n'.join(LOG)); print('全部通過' if ok else '有失敗')
