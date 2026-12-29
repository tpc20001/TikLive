# V1.6.37 很長的聲音切成一小時一塊轉字幕；卡在一開始的那一場自己重來
exec(open('/home/claude/hx2/load.py').read())
import json, os, subprocess, tempfile, threading, time, types, wave
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600], flush=True)
T = Path(tempfile.mkdtemp()); A = app.__dict__; A['PACKAGE_ROOT'] = T; (T / '_DB_SSD').mkdir()
def src(h): p = T / f'{h}.m4a'; subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', f"sine=f=300:r=16000:d={int(h * 3600)},volume='if(lt(mod(t,50),2),0,1)':eval=frame", '-c:a', 'aac', '-b:a', '24k', str(p)], check=True); return p
F = T / 'whisper-fake.py'; F.write_text('''#!/usr/bin/python3
import sys, wave, os, time
a = sys.argv; f = a[a.index('-f') + 1]; o = a[a.index('-of') + 1]; w = wave.open(f); d = w.getnframes() / w.getframerate(); open(os.environ['WLOG'], 'a').write(f'{os.path.basename(f)} {d:.1f}\\n')
if os.environ.get('WFAIL') and f.endswith(os.environ['WFAIL']): sys.exit(3)
if os.path.exists(os.environ['WLOG'] + '.hang'): time.sleep(600)
ts = lambda t: f'{int(t//3600):02d}:{int(t//60)%60:02d}:{int(t)%60:02d},{int(t*1000)%1000:03d}'
open(o + '.srt', 'w').write(''.join(f'{i+1}\\n{ts(t)} --> {ts(t+3)}\\n第 {i} 句話 {os.path.basename(f)}\\n\\n' for i, t in enumerate(range(10, int(d) - 5, 600))))
for p in (25, 50, 100): print(f'progress = {p}%', flush=True); time.sleep(.05)
'''); F.chmod(0o755); LG = T / 'wl'; os.environ['WLOG'] = str(LG); MD = T / 'm.bin'; MD.write_bytes(b'x'); V = T / 'v.bin'; V.write_bytes(b'x')
A['_stt_exe'] = lambda: F; A['_stt_exe_cuda'] = lambda: F; A['_stt_model_path'] = lambda m: MD; A['_stt_vad_path'] = lambda: V; A['_s2tw'] = lambda s: s; A['_stt_short'] = lambda p, **k: str(p); L = []; A['_stt_log'] = L.append; A['_stt_archive'] = lambda s: None; A['_stt_subs_dir'] = lambda: T / 'subs'; A['_stt_sub_path'] = lambda s: T / 'subs' / f'{s}.json'
w = object.__new__(app.MainWindow); w._wd_log = L.append; w._experiment_ffmpeg = lambda: 'ffmpeg'; w._stt_cfg = lambda: {'model': 'm', 'gpu': True, 'threads': 2, 'trad': False}; w._stt_gpu_name = lambda: 'x'; w.cfg = lambda k: None; w._stt_info = lambda *a: {'installed': True, 'use_gpu': True}; SR = {}; w._stt_sources = lambda s: [(SR[s], [(100.0, 0.0)], 'a')]; w._ui_call = types.SimpleNamespace(emit=lambda f: f()); w._stt_catchup_block = lambda: False; w._stt_session_secs = lambda s: 100; w._nc = lambda: (); w._web_active_sids = lambda: set(); w._sid_label = lambda s: f'Y{s:05d}'; w._web_db = lambda q, a=(): [('2026-07-22T03:43:00', '2026-07-22T11:05:00' if a[0] == 1 else '2026-07-22T04:05:00' if a[0] == 3 else '2026-07-22T04:15:00')]
PC = []
class Ctx(dict):
    def update(s, *a, **k): dict.update(s, *a, **k)
    def __setitem__(s, k, v):
        if k == 'pct': PC.append(v)
        dict.__setitem__(s, k, v)
def ctx(): return Ctx({'sid': 1, 'lane': 'fg', 'stage': '', 'pct': 0.0, 't0': time.time(), 'cancel': False, 'proc': None})
SR[1] = src(3.4); SR[2] = src(.5); t = time.time(); n = w._stt_job(1, ctx()); R = LG.read_text().split('\n')[:-1]; chk(f'3.4 小時：切成 4 塊（{time.time() - t:.0f} 秒）', len(R) == 4 and abs(sum(float(x.split()[1]) for x in R) - 3.4 * 3600) < 1 and all(float(x.split()[1]) <= 4500 for x in R), R)
S = json.loads((T / 'subs/1.json').read_text())['segs']; b = 0; good = True
for x in R:
    q = [s for s in S if x.split()[0] in s[2]]; good &= abs(q[0][0] - (100 + b + 10)) < .1; b += float(x.split()[1])
chk('每一塊的字幕時間接得起來', good and len(S) == n and S == sorted(S), S[:3]); chk('切在安靜的地方', all((sum(float(x.split()[1]) for x in R[:i]) % 50) < 2.3 for i in (1, 2, 3)), R); chk('進度一直往前走', PC == sorted(PC) and PC[-1] == 100 and len({round(p) for p in PC}) > 8, PC[-20:]); chk('暫存都清掉', not list((T / '_DB_SSD/stt_tmp').glob('*')))
LG.unlink(); w._stt_job(2, ctx()); chk('半小時的不切，跟以前一樣', len(LG.read_text().split('\n')) == 2 and '2_0.wav' in LG.read_text())
LG.unlink(); os.environ['WFAIL'] = '_2.wav'
try: w._stt_job(1, ctx()); e = ''
except RuntimeError as x: e = str(x)
os.environ['WFAIL'] = ''; LG.unlink(); app._stt_state()['cuda_bad'] = None; w._stt_job(1, ctx()); chk('第三塊失敗 → 下次從那一塊接著', '失敗' in e and LG.read_text().split()[0] == '1_0_2.wav' and len(LG.read_text().split('\n')) == 3, [e, LG.read_text()])
H = Path(str(LG) + '.hang'); H.write_text('x'); LG.unlink(); st = app._stt_state(); La = w._stt_lanes(); st['bq2'].append({'sid': 1, 'u': '', 'name': ''}); w._stt_kick()
for _ in range(300):
    if LG.exists() and La.get('bg'): break
    time.sleep(.1)
c = La['bg']; w._stt_unstick(); chk('新的做法正在跑的不會被停', not c.get('cancel')); c.pop('pt'); c['t0'] -= 9000; c['pct'] = 8.0; H.unlink(); w._stt_unstick(); t = time.time()
while time.time() - t < 60 and not (st['hist'] and st['hist'][-1].get('ok')): time.sleep(.2)
chk('以前卡住的那一場：停掉、切塊重做好', [h['ok'] for h in st['hist']][-2:] == [False, True] and any('切成一小時一塊重做' in str(x) for x in L), st['hist'])
SR[3] = SR[1]; LG.unlink(missing_ok=True); st['bq2'].append({'sid': 3, 'u': '', 'name': '林'}); st['bq2'].append({'sid': 2, 'u': '', 'name': ''}); w._stt_kick(); t = time.time()
while time.time() - t < 60 and not (st['hist'][-1]['sid'] == 2 and st['hist'][-1].get('t', 0) > t): time.sleep(.2)
PB = app._side_module('sched').probs(w); chk('聲音比直播長太多：先跳過、記下來、接著做下一場', len(PB) == 1 and PB[0]['lb'] == 'Y00003' and '長太多' in PB[0]['why'] and st['hist'][-1]['ok'] and '3_0' not in LG.read_text(), [PB, list(st['hist'])[-2:]]); chk('存在檔案裡、紀錄有寫', (T / '_DB_SSD/problems.json').exists())
print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
