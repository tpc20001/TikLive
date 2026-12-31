# V1.6.63 🆘 C 槽快滿：3060 幫 1060 轉檔（真的 FLV、真的 FFmpeg；顯示卡壓縮用 CPU 假裝）
exec(open('/home/claude/hx2/load.py').read())
import json, os, re, shutil, stat, subprocess, tempfile, threading, time
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:500], flush=True)
T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = str(T / 'p1'); Path(app.PACKAGE_ROOT).mkdir(); app.LOG_DIR = T / 'log'; app.LOG_DIR.mkdir()
real = shutil.which('ffmpeg'); fk = T / 'ffmpeg'
fk.write_text('#!/usr/bin/env python3\nimport os,sys,time\na=sys.argv[1:]\nif "h264_nvenc" in a and "progress" in " ".join(a):\n    if os.path.exists("%s/bad"): sys.stderr.write("No capable devices found\\n"); sys.exit(1)\n    i=a.index("h264_nvenc"); j=a.index("-pix_fmt"); a[i:j]=["libx264","-preset","ultrafast"]\nif "-hwaccel" in a:\n    i=a.index("-hwaccel"); del a[i:i+2]\nif os.path.exists("%s/slow") and "libx264" in a: a=["-re" if False else x for x in a]; time.sleep(4)\nos.execv("%s",["ffmpeg"]+a)\n' % (T, T, real)); fk.chmod(0o755); FF = str(fk)
def flv(p, wh, sec=30, aud=True): subprocess.run([real, '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc=s={wh}:r=15:d={sec}'] + (['-f', 'lavfi', '-i', f'sine=d={sec}', '-c:a', 'aac'] if aud else []) + ['-c:v', 'libx264', '-preset', 'ultrafast', '-g', '30', '-pix_fmt', 'yuv420p', '-f', 'flv', str(p)], check=True)
SM = app._side_module; HC = SM('hconv'); S_ = SM('sched'); LG = []
# 3060
class W3(app.MainWindow): __module__ = 'app'
B = object.__new__(W3); B._hlp_role = lambda: True; B._hlp_nm = lambda: '3060'; B._experiment_ffmpeg = lambda: FF; JD = T / 'jobs'; B._hlp_jdir = lambda: JD; B._wd_log = LG.append; B._hlp_joblog = lambda x: LG.append(('job', x['st'], x.get('msg'))); B._hlp_cap_eff = lambda: (100, ''); B._hlp_over = lambda: 0
HOLD = {'why': ''}; jh0 = S_.job_hold
def jh(win, x, drop=True):
    if HOLD['why'] and x.get('kind') == 'conv': x['pz'] = 1; x['step'] = '🚦 停在原地：' + HOLD['why']; return HOLD['why']
    x.pop('pz', None); return ''
S_.job_hold = jh; S_.over = lambda *a: 0; S_.box = lambda *a: None
# 拿檔案的網址
class H(_real_http_server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        j = re.search(r'id=(\w+)', self.path)[1]; f = SM('oldrun').h_file(B, j)
        if f is None: self.send_response(404); self.end_headers(); return
        b = f.read_bytes(); o = int(re.search(r'bytes=(\d+)', self.headers.get('Range') or 'bytes=0')[1]); H.n = getattr(H, 'n', 0) + 1; H.rng = getattr(H, 'rng', []) + [o]
        self.send_response(206 if o else 200); self.send_header('Content-Length', str(len(b) - o)); self.end_headers()
        self.wfile.write(b[o:o + len(b) // 2] if H.n == 1 else b[o:])                   # 第一次傳一半就斷
srv = _real_http_server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
# 1060
class W1(app.MainWindow): __module__ = 'app'
A = object.__new__(W1); A._w_ = 1; C = {'free': 99 * HC.GB, 'net': True, 'calls': []}
A._hlp_role = lambda: False; A._ssd_root = lambda: T; A._ssd_free = lambda: C['free']; A._wd_log = LG.append; A._hlp_cfg = lambda: {'pw': 'x'}; A._hlp_base = lambda: f'http://127.0.0.1:{srv.server_port}'; A._hlp_ping = lambda fresh=False: {'hconv': 1} if C['net'] else None
A._busy_guard = lambda ignore_c=False: (False, ''); A._flv_cancelled = lambda f: C.get('cancel'); A._experiment_ffmpeg = lambda: FF; A._experiment_status = lambda m: LG.append(m); A.experiment_audio_conversions = set(); A.video_recorders = {}; A._active_rec_dirs = lambda: []; A._is_ssd_path = lambda p: True; A._is_ovf_path = lambda p: False
A._fetched_info = lambda f: None; A._nv_flv_finish = lambda f: False; A._nv_after_mp4 = lambda f: False; A._lane_encoder = lambda ff, f: 'libx264'; A._s_users = lambda: set(); A._flv_job = lambda *a, **k: None; A._video_meta_update = lambda f, d, parts_update=None: C.update(meta=(d, parts_update))
A.cfg = lambda k: {'rec.conv_split': True, 'rec.conv_parallel': True}.get(k); A._video_encoder_args = app.MainWindow._video_encoder_args; app.QApplication._i._tlm_window = A
S_.off = lambda win, a: ''
def http(path, data=None, raw=None, timeout=20):
    C['calls'].append(path.split('?')[0])
    if not C['net']: raise OSError('timed out')
    q = dict(z.split('=') for z in path.split('?')[1].split('&')) if '?' in path else {}
    if path.startswith('helper/up'): return app.MainWindow._hlp_up(B, q['id'], int(q['off']), int(q['size']), raw)
    if path.startswith('helper/stt'): return app.MainWindow._hlp_stat(B, q['id'])
    if path == 'helper/start': d = dict(data); return app.MainWindow._hlp_start(B, d['id'], d['size'], d['kind'], d['label'], {k: d.get(k) for k in ('who', 'fn', 'sid', 'ai', 'win', 'sing', 'tw', 'th', 'aud', 'dur', 'mild')})
    if path == 'helper/oldget': return SM('oldrun').h_do(B, data)
    if path == 'helper/cancel': return app.MainWindow._hlp_cancel(B, data['id'], False) or {'ok': True}
A._hlp_http = http; pub = []; app._HddLane.get = staticmethod(lambda: types.SimpleNamespace(put=lambda k, f: pub.append(f)))
du = shutil.disk_usage; shutil.disk_usage = lambda p: types.SimpleNamespace(free=500 * HC.GB, total=999 * HC.GB, used=0)
def sess(n, sizes=('360x640', '720x1280'), aud=(True, False)):
    d = T / 'rec' / 'u' / f'session_{n}_u_20261230'; d.mkdir(parents=True)
    for i, (z, a) in enumerate(zip(sizes, aud)): flv(d / (d.name + ('' if not i else f'_p{i + 1}') + '.flv'), z, aud=a)
    app._mq_cls_set(d, 'encode'); return d
q = app._merge_queue()
# 1 什麼時候開始
d1 = sess(1); q['waiting'].append(str(d1)); HC.check(A); chk('C 剩 99 GB、有要重新壓縮的 → 叫 3060', HC.info(A)['on'] and app._mq_class_slots('X') == ['X', 'H'], HC.info(A)); chk('快的那條不受影響', app._mq_class_slots('F') == ['main', 'M2'])
C['free'] = 140 * HC.GB; HC.check(A); chk('已經開始了，回到 140 GB 還繼續（160 才停）', HC.info(A)['on'])
C['free'] = 170 * HC.GB; HC.check(A); chk('170 GB → 停', not HC.info(A)['on'] and app._mq_class_slots('X') == ['X'])
C['free'] = 140 * HC.GB; HC.check(A); chk('沒開始過，140 GB 不叫', not HC.info(A)['on'])
HC.setgb(A, '150'); time.sleep(.3); HC.check(A); chk('門檻改 150 → 叫', HC.info(A)['on'] and HC.info(A)['gb'] == 150); chk('亂填不收', not HC.setgb(A, 'abc')['ok'] and not HC.setgb(A, 20)['ok'])
HC.setgb(A, False); time.sleep(.3); HC.check(A); chk('關掉', not HC.info(A)['on'] and HC.info(A)['gb'] == 0); HC.setgb(A, 120); time.sleep(.3)
C['free'] = 99 * HC.GB; C['net'] = False; HC.check(A); chk('3060 沒開 → 不叫，1060 自己壓', not HC.info(A)['on'] and '沒開' in HC.info(A)['why'])
C['net'] = True; HC.check(A); q['waiting'].clear()
# 2 真的跑：1060 自己那條被占著，這一部走 3060
xl = app._merge_lock_for('X'); xl.acquire(); q['active3'] = 'other'; q['cur3'] = {'folder': 'other', 'mode': 'encode'}
t = threading.Thread(target=lambda: A._video_finalize(d1)); t.start(); seen = set(); t0 = time.time()
while t.is_alive() and time.time() - t0 < 120:
    if q.get('active5'): seen.add((q.get('cur5') or {}).get('enc')); 
    time.sleep(.2)
m = d1 / (d1.name + '.mp4'); w, h, _, du_ = app.ffmpeg_info(FF, m) if m.exists() else (0, 0, 0, 0)
chk('兩段（大小不同、一段沒聲音）接成一支 720x1280、60 秒', (w, h) == (720, 1280) and 58 < du_ < 63, (w, h, du_, LG[-6:])); chk('FLV 驗過才刪', not list(d1.glob('*.flv'))); chk('後面照原本的：排去 R 槽', pub == [str(d1)], pub); chk('畫面看得到是 3060 在做', '3060' in seen, seen)
chk('斷線從斷的地方接', any(o > 0 for o in H.rng), H.rng); chk('3060 沒有留檔', not [f for f in JD.rglob('*') if f.is_file()], list(JD.rglob('*'))); chk('沒有留下暫存', not (d1 / '_merge_work').exists()); chk('紀錄只有數字', any('幫忙轉好' in str(l) for l in LG) and not any('session_' in str(l) and '🆘' in str(l) for l in LG), LG)
chk('有聲音', 'Audio' in subprocess.run([real, '-i', str(m)], capture_output=True, text=True).stderr)
HC.plans = lambda w: [(FF, False, False, 0)]                                   # V1.6.66 這裡測「真的全部壓不了」
# 3 3060 壓不了 → 放回去，1060 自己壓；FLV 都在
(T / 'bad').write_text(''); d2 = sess(2); pub.clear(); HC._st(app.__dict__)['t'] = time.time(); t = threading.Thread(target=lambda: A._video_finalize(d2)); t.start(); t0 = time.time()
while time.time() - t0 < 60 and not HC._st(app.__dict__)['bad']: time.sleep(.2)
time.sleep(3); chk('壓不了：FLV 都在、排在最前面、5 分鐘內不再找 3060', len(list(d2.glob('*.flv'))) == 2 and q['waiting'][:1] == [str(d2)] and not HC.ready(app.__dict__), (q['waiting'], LG[-4:]))
q['active3'] = None; q['cur3'] = None; xl.release(); t.join(120); m = d2 / (d2.name + '.mp4'); chk('1060 自己那條空了 → 自己壓好', m.exists() and pub == [str(d2)] and not list(d2.glob('*.flv')), (LG[-5:], pub)); (T / 'bad').unlink()
S0 = HC._st(app.__dict__); S0['bad'].clear(); S0['own'] = {'zzz': 1}; HC._pc(S0, '3060')['cool'] = 0; app._mq_cls_set('zzz', 'encode', 'x'); chk('做不成兩次的那部：只給 1060 自己壓，別部照樣給 3060', app._mq_class_slots(app._merge_class('zzz')) == ['X'] and app._mq_class_slots('X') == ['X', 'H']); S0['own'] = {}
# 4 取消、停在原地
d3 = sess(3, ('360x640',), (True,)); f3 = next(d3.glob('*.flv')); st3 = app.flv_scan(f3); wk = T / 'wk'; wk.mkdir(); (T / 'slow').write_text(''); HOLD['why'] = '你在用顯示卡'; R = {}
def go():
    try: HC.remote(A, d3, f3, st3, wk / 'p.mp4', 360, 640, wk / 'pr.txt', FF); R['r'] = 'ok'
    except Exception as e: R['r'] = f'{type(e).__name__} {e}'
t = threading.Thread(target=go); t.start(); time.sleep(10); chk('調度叫停：停著等，沒有當掉', t.is_alive() and '停著' in HC.info(A)['step'], (R, HC.info(A))); HOLD['why'] = ''; t.join(60); chk('放行就接著壓好', R.get('r') == 'ok', R); (wk / 'p.mp4').unlink()
C['cancel'] = False; HOLD['why'] = 'x'; t = threading.Thread(target=go); t.start(); time.sleep(6); C['cancel'] = True; t.join(30); chk('使用者取消：3060 那邊也停、不留檔', R['r'] == 'RuntimeError 已取消' and f3.exists(), R); time.sleep(3); HOLD['why'] = ''; chk('3060 沒有留檔（取消）', not [f for f in JD.rglob('*') if f.is_file()], list(JD.rglob('*'))); C['cancel'] = False
C['free'] = 5 * HC.GB; go(); chk('C 放不下就不收', 'Again' in R['r'] and '放不下' in R['r'], R); C['free'] = 99 * HC.GB
chk('舊版 3060 不會被塞錯工作：start 只收對的', not HC.h_start(B, 'a' * 16, 5, '', {'tw': 3, 'th': 4})['ok'] and not HC.h_start(A, 'a' * 16, 5, '', {})['ok'])
# 5 調度：3060 先停 TikLive 其他的 AI；別套、1060 不動
class W0(app.MainWindow): __module__ = 'app'
Z = object.__new__(W0); Z._hlp_role = lambda: False; Z._wd_log = lambda m: None; cf = S_.cfg(Z); cf['enabled'] = True; cf['yield_me'] = True
A_ = lambda i, s='run', k='compute': {'id': i, 'label': i, 'kind': k, 'state': s}
def rep(conv, **k):
    S_.st(Z).pop('calc', None)
    S_.ingest(Z, {'v': 2, 'from': '3060', 'app': 'SortCut', 'actions': [A_('ai_brain')]}); S_.ingest(Z, {'v': 2, 'from': '4080', 'app': 'TikLive', 'actions': [A_('yt_old')]})
    S_.st(Z).pop('calc', None); r = S_.ingest(Z, dict({'v': 2, 'from': '3060', 'app': 'TikLive', 'actions': [A_('ai_dance'), A_('stt', 'wait'), A_('old_life', 'run', 'cpu'), A_('conv', conv)]}, **k)); S_.st(Z).pop('calc', None); return r['actions'], S_.calc(Z)['act']
a, al = rep('idle'); chk('沒在幫忙：AI 照跑', a['ai_dance']['go'] and a['stt']['go'], a)
a, al = rep('run'); chk('在幫忙：TikLive 的 AI、字幕停在原地，轉檔照跑', not a['ai_dance']['go'] and not a['stt']['go'] and a['conv']['go'] and '轉檔' in a['ai_dance']['why'], a); chk('不用顯示卡的下載照跑', a['old_life']['go']); chk('SortCut、4080 不動', al[('3060', 'SortCut', 'ai_brain')]['go'] and al[('4080', 'TikLive', 'yt_old')]['go']); chk('份量給轉檔', a['conv']['share'] > 40, a['conv'])
cf['forces'] = {'TikLive/stt@3060': 1}; a, al = rep('run'); chk('你按了強制繼續的照跑', a['stt']['go'] and not a['ai_dance']['go'], a); cf['forces'] = {}
cf['holds'] = {'TikLive/conv@3060': 1}; a, al = rep('wait'); chk('你在調度按了先停轉檔：聽你的，AI 照跑', not a['conv']['go'] and a['ai_dance']['go'], a); cf['holds'] = {}
a, al = rep('run', other={'gpu': 60, 's': 30}); chk('你在玩遊戲：全部讓，轉檔也讓', not a['conv']['go'] and '你在用' in a['conv']['why'], a['conv'])
# 6 刪過兩次的主播，再加進來要特別提醒
A._web_db = lambda q, a=(): []; A._rv_grades = lambda: {}; pr = lambda: A._roster_prev_info(['amy_x'])
A._roster_removed_log('Amy_x', '小美'); A._roster_removed_log('amy_x', '小美'); chk('同一次刪除只算一次', pr()['amy_x']['times'] == 1 and '⚠️' not in A._roster_prev_text(pr()['amy_x']), pr())
rp = A._roster_removed_path(); d = json.loads(rp.read_text()); d['amy_x']['t'] -= 9999; rp.write_text(json.dumps(d)); A._roster_removed_log('amy_x', '小美'); t = A._roster_prev_text(pr()['amy_x']); chk('刪過兩次：最前面寫「已經被你刪除過 2 次」', t.startswith('⚠️ 已經被你刪除過 2 次！'), t)
A._roster_removed_log('bob', 'B'); A.add_streamers_from_text = lambda *a, **k: {'added': [], 'renamed': [], 'same': [], 'message': '沒有變更'}; o = []; A._phone_send = lambda s, c, b, *a: o.append(json.loads(b)); A.statusBar = lambda: types.SimpleNamespace(showMessage=lambda *a: None)
A._phone_added(None, 'x', A._roster_prev_info(['bob', 'amy_x'])); chk('手機、網頁：先問，刪過兩次的排第一', o[0]['ask'][0]['u'] == 'amy_x' and '其中 1 位被你刪除過 2 次以上' in o[0]['message'], o)
# 7 播放只問要用的
I = {}; API = SM('webpc_api'); chk('播放用的資料：有精簡的', "q.get('lite')" in open(API.__file__, encoding='utf-8').read())
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
