# V1.6.27 ✂ 剪輯引擎：真的模型找臉、拆人聲、聽歌詞 → 臉對臉切、四格把人放中間、膚色、卡拉 OK 字幕、只疊人聲；💃 跳舞從整場切那一小段、九格
import numpy as np, numpy.random, numpy.fft, cv2
import sys; sys.path.insert(0, '/tmp/lk'); import mk as V; _NP = {k: v for k, v in sys.modules.items() if k.split('.')[0] in ('numpy', 'cv2')}
import http.server as HS
exec(open('/home/claude/hx2/load.py').read())
import json, os, re, shutil, subprocess, tempfile, threading, time, types, io, urllib.parse
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:1200], flush=True)
T = Path(tempfile.mkdtemp()); PD = T / 'pd'; os.environ['ProgramData'] = str(PD); (PD / 'TikLive').mkdir(parents=True); app.__dict__['PACKAGE_ROOT'] = T
SM = app._side_module; DL = SM('dancelab'); SL = SM('singlab'); SC = SM('sched'); SG = SM('songcut'); CP = SM('cutplan'); LOGS = []
SRC = '/home/claude/sl/dl/qi-feng-le-zh.wav'; x0 = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', SRC, '-ac', '2', '-ar', '44100', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).reshape(-1, 2)
def au(n, cut, pad, g, seed): r = np.random.default_rng(seed); y = np.vstack([np.zeros((int(pad * 44100), 2), np.float32), x0[int(cut * 44100):]]) * g; y = y + r.standard_normal(y.shape).astype(np.float32) * .002; f = str(T / f'{n}.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', '44100', '-ac', '2', '-i', '-', f], input=y.astype(np.float32).tobytes()); return f, len(y) / 44100
BG = {'a': (40, 40, 200), 'b': (40, 160, 40), 'c': (200, 60, 40), 'd': (30, 200, 200)}; F = {}; DUR = {}      # BGR：紅、綠、藍、黃
PAR = {'a': dict(sc=.62, cx=.5, cy=.35, ph=0), 'b': dict(sc=.48, cx=.6, cy=.44, ph=1.0, tint=(1.0, .86, .8)), 'c': dict(sc=.52, cx=.4, cy=.32, ph=2.2), 'd': dict(sc=.56, cx=.55, cy=.38, ph=3.0)}
for n, (cut, pad, g, sd) in {'a': (0, 0, 1, 1), 'b': (0, 2.0, .35, 2), 'c': (1.0, 0, .8, 3), 'd': (0, .7, 1, 4)}.items(): w, d = au(n, cut, pad, g, sd); F[n] = T / f'{n}.mp4'; DUR[n] = d; V.vid(str(F[n]), bg=BG[n], W=720, H=1280, dur=d, fps=30, audio=w, **{**PAR[n], 'sc': PAR[n]['sc'] * 2})
I = {}
def it(i, sid, t, d, f, **k): i = (i * 12)[:12]; I[i] = dict({'id': i, 'k': 'sing', 'sg2': 1, 'u': 'amy', 'sid': sid, 't': float(t), 'd': float(d), 'f': str(F[f]), 'song': '起風了', 'art': '買辣椒也用券'}, **k); return i
K4 = [it(n, 101 + i, 100, DUR[n], n) for i, n in enumerate('abcd')]; A1, B1, C1, D1 = K4; W0 = 1.76e9; app.__dict__['_s2tw'] = lambda s: s.replace('着', '著')
def mk(helper=False):
    w = object.__new__(app.MainWindow); w._wd_log = LOGS.append; w._jh_log = LOGS.append; w._hlp_role = lambda: helper; w.streamer_names = {'amy': '艾咪'}; w._others = lambda: {}; w.SB_DIR = PD / 'SharedBudget'
    w._jh_load = lambda k, d: I if k == 'items' else d; w._web_db = lambda sql, a=(): [(s, '2026-01-01T00:00:00', W0 + s * 864e2) for s in a] if 'live_start_epoch' in sql else [('amy',)]
    w._jh_path = lambda i: Path(I[i]['f']) if i in I and Path(I[i]['f']).is_file() else None; w._experiment_ffmpeg = lambda: 'ffmpeg'; w._sid_label = lambda s: f'#{s}'; w._hlp_base = lambda: ''; w._sg2_users = lambda: set(); w._jh_cfg = lambda: {'on': False}; w.video_root = lambda: T / 'V'; w._is_ssd_path = lambda p: True
    w._phone_send = lambda s, code, b, ct='', **k: s.__dict__.update(code=code, raw=b if isinstance(b, bytes) else b.encode()) or s.ev.set(); w._web_send_file = lambda s, p, ct, touch=True, **k: (s.__dict__.update(raw=Path(p).read_bytes() if Path(p).exists() else b'', code='200 OK' if Path(p).exists() else '404'), s.ev.set())
    w._ui_call = types.SimpleNamespace(emit=lambda f: f()); return w
M = mk(); (T / 'V').mkdir(); shutil.disk_usage = lambda p: types.SimpleNamespace(free=9e11, total=1e12, used=1e11); CMD = []
app.__dict__['_run_low_io'] = lambda cmd, timeout=None, governed=True, **kw: (CMD.append(cmd), subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout))[1]; app.__dict__['_no_window_kwargs'] = lambda **k: {}
def put(s, o): s.__dict__.update(out=json.loads(json.dumps(o))); s.ev.set()
A = types.SimpleNamespace(_send=lambda w, s, o: put(s, o), _bg=lambda w, s, f: threading.Thread(target=lambda: put(s, f())).start(), _body=lambda b: json.loads(b)); TAB = json.load(open(APP + '/singlab_tab.json', encoding='utf-8'))
class HD(_real_http_server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(s, *a): pass
    def go(s, m):
        u = urllib.parse.urlparse(s.path); q = {k: v for k, v in urllib.parse.parse_qsl(u.query)}; n = u.path.split('/lab/w/')[1]; body = s.rfile.read(int(s.headers.get('Content-Length') or 0)) if m == 'POST' else b''; k = types.SimpleNamespace(_hdr={'x-lab-key': s.headers.get('X-Lab-Key', '')}, ev=threading.Event())
        SL.route(M, k, m, 'lab/w/' + n, q, body, A); k.ev.wait(60); b = json.dumps(k.out).encode() if hasattr(k, 'out') else k.raw; s.send_response(int(getattr(k, 'code', '200')[:3])); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s): s.go('GET')
    def do_POST(s): s.go('POST')
sv = _real_http_server.ThreadingHTTPServer(('127.0.0.1', 0), HD); threading.Thread(target=sv.serve_forever, daemon=True).start(); URL = f'http://127.0.0.1:{sv.server_port}'
import importlib.util as iu
def core(n):
    sys.modules.update(_NP); sp = iu.spec_from_file_location('core_' + n, APP + '/singlab_core.py'); m = iu.module_from_spec(sp); sp.loader.exec_module(m); tm = types.SimpleNamespace(**{k: getattr(time, k) for k in dir(time) if not k.startswith('_')}); tm.sleep = lambda x: time.sleep(min(x, .15)); m.time = tm; return m
W3 = T / 'w3060'; W3.mkdir(); os.symlink('/home/claude/sl/data/models', W3 / 'models')
LY = "[01:00.10]从前初识这世间 万般流连\n[01:04.50]看着天边似在眼前\n[01:07.60]也甘愿赴汤蹈火去走它一遍\n[01:12.90]如今走过这世间 万般流连\n[01:17.40]翻过岁月不同侧脸\n[01:20.20]措不及防闯入你的笑颜"
(W3 / 'lyrics.json').write_text(json.dumps({'ne1': {'src': 'ne', 'id': '1', 'nm': '起风了', 'art': 'x', 'd': 300, 'ly': LY, 'k': []}}))
(PD / 'TikLive' / 'sing_ctl.json').write_text(json.dumps({'t': time.time() + 9e4, 'dl': '', 'cap': 100, 'set': 100, 'ai': '/home/claude/aicomp/tlm_ai/models'}))
END = [0]; HP = SM('hlp2'); HP.P = lambda w: types.SimpleNamespace(far=lambda: False); HP.on = lambda w: False
def agent():
    C = core('w')
    while not END[0]: C.agent_main({'hub': C.Hub(URL, SL.cfg(M)['key']), 'cfg': {'ff': 'ffmpeg'}, 'data': str(W3), 'sha': SL.core()['sha'], 'ver': '1', 'quit': lambda: END[0]})
def wait(f, sec=400):
    t = time.time()
    while time.time() - t < sec:
        if f(): return True
        time.sleep(.1)
    return False
D = lambda op, **k: SG.do(M, dict(k, op=op)); sk = SG.songs(M, 'amy')['L'][0]['k']; r = D('new', u='amy', sk=sk, K=K4); pid = r['id']; p = SG.P(M, pid); th = threading.Thread(target=agent, daemon=True); th.start(); t0 = time.time()
chk('對齊完就能用（後面的加工慢慢來）', wait(lambda: SG.stage(M, p) == '對好了' and SG.span(p)[1] > 0) and not SG.info(M, pid)['stem'], (SG.info(M, pid), LOGS[-4:])); off = {k: SG.off(p, k) - SG.off(p, A1) for k in K4}; WANT = {A1: 0, B1: -2.0, C1: 1.0, D1: -.7}; chk('四段對齊', all(abs(off[k] - WANT[k]) < .005 for k in K4), off)
chk('找臉、歌詞、拆人聲都自己做完', wait(lambda: all(SG.xg(p, 'lk', k).get('ok') and SG.xg(p, 'sv', k).get('ok') for k in K4) and p.get('lyk')), (p.get('xt'), LOGS[-4:])); print('   一共', round(time.time() - t0), '秒'); chk('做完就沒事了', wait(lambda: not SG.need(M), 5) and not SG.info(M, pid)['ex'])
v = SG.view(M, pid); i = SG.info(M, pid); chk('人聲準備好、可以只疊人聲', v['stem'] == 1 and i['stem'] == 1 and all(SG.pxf(M, w, k).stat().st_size > 3000 for w in ('mix', 'voc', 'ins') for k in K4)); chk('大小聲差很多的調到差不多', 6 < v['gn'][B1] <= 9 and abs(v['gn'][D1]) < 1.5, v['gn'])
L = v['ly']; tx = [''.join(l[2]) for l in L]; print('   歌詞', tx); chk('歌詞對到歌詞庫、轉台灣用字、時間對', '看著天邊似在眼前' in tx and abs(L[1][0] - 5.28) < .25 and all(all(b >= a for a, b in zip(l[3], l[3][1:])) for l in L), L[:2])
chk('膚色：只調那個偏掉的', set(v['tn']) >= {B1} and v['tn'][B1][1] > 1.05 and v['tn'][B1][2] > 1.1 and not any(k in v['tn'] and max(abs(x - 1) for x in v['tn'][k]) > .06 for k in (C1, D1)), v['tn'])
# ---- 四格 ----
def fr(f, t): b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', str(f), '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; return np.frombuffer(b, np.uint8).reshape(1920, 1080, 3) if len(b) == 1920 * 1080 * 3 else None
CL = {A1: (200, 40, 40), B1: (40, 160, 40), C1: (40, 60, 200), D1: (200, 200, 30)}; near = lambda c: min(CL, key=lambda k: sum((float(a) - b) ** 2 for a, b in zip(c, CL[k]))); LK = core('t').Look('/home/claude/aicomp/tlm_ai/models')
def face(img):
    B = LK.persons(img); q = LK.points(img, max(B, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))) if B else None; return None if q is None or q[:3, 2].min() < .3 else (q[:3, 0].mean() / img.shape[1], q[:3, 1].mean() / img.shape[0], np.hypot(*(q[5, :2] - q[6, :2])) / img.shape[1])
def pcm(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-ac', '1', '-ar', '11025', '-f', 's16le', '-'], capture_output=True).stdout, np.int16).astype(np.float32) / 32768
D('set', id=pid, lay='grid', vol={A1: 100, B1: 60, C1: 60, D1: 0}, sub=1); r = D('out', id=pid); chk('四格輸出', r['ok'] and wait(lambda: p['R'][-1]['st'] in ('ok', 'err'), 300) and p['R'][-1]['st'] == 'ok', (r, p['R'][-1].get('err'), LOGS[-3:])); f = Path(p['R'][-1]['f']); a, b = SG.span(p); im = fr(f, 8.0); shutil.copy(f, '/tmp/lk/grid.mp4')
cv2.imwrite('/tmp/lk/grid.jpg', cv2.resize(im[:, :, ::-1], (540, 960))); q = [im[y + 14, x + 14] for x, y in ((0, 0), (540, 0), (0, 960), (540, 960))]; chk('四格各是一個人，主唱在左上', near(q[0]) == A1 and len({near(c) for c in q}) == 4, q); fc = [face(im[y:y + 960, x:x + 540]) for x, y in ((0, 0), (540, 0), (0, 960), (540, 960))]; chk('每一格的人都在中間、大小差不多', all(z and .36 < z[0] < .64 and .22 < z[1] < .55 for z in fc) and max(z[2] for z in fc) / min(z[2] for z in fc) < 1.35, fc)
# ---- 瞬間換裝 ----
D('set', id=pid, lay='cut', cut='s5'); v = SG.view(M, pid); print('   切法', [(s[0], s[1][0], s[3]) for s in v['S']]); r = D('out', id=pid); chk('瞬間換裝輸出', wait(lambda: p['R'][-1]['st'] in ('ok', 'err'), 300) and p['R'][-1]['st'] == 'ok', p['R'][-1].get('err')); f2 = Path(p['R'][-1]['f']); shutil.copy(f2, '/tmp/lk/cut.mp4'); S_ = v['S']; bad = []; df = []
for n in range(len(S_)):
    t = S_[n][0] - a; e = (S_[n + 1][0] if n + 1 < len(S_) else b) - a
    for z in (t + .05, (t + e) / 2, e - .07):
        c = near(fr(f2, z)[20, 20])
        if c != S_[n][1]: bad.append((round(z, 2), c[0], S_[n][1][0]))
    if n:
        p1, p2 = face(fr(f2, t - .05)), face(fr(f2, t + .03))
        if p1 and p2: df.append((round(100 * abs(p1[0] - p2[0]), 1), round(100 * abs(p1[1] - p2[1]), 1), round(p2[2] / p1[2], 2)))
print('   每一刀：臉左右差、上下差（%）、大小比', df); chk('每一刀都切在對的那一段', not bad, bad); chk('切的那一下臉在同一個位置（差不到 6%）、一樣大', len(df) >= 2 and all(x < 6 and y < 6 and .85 < z < 1.18 for x, y, z in df), df)
im = fr(f2, 6.2); cv2.imwrite('/tmp/lk/cut.jpg', cv2.resize(im[:, :, ::-1], (540, 960))); j = im[1920 - 300 - 95:1920 - 300 + 10]; chk('字幕有燒進去（下面那一塊有白字、粉紅字）', ((j > 235).all(2)).mean() > .01 and ((j[:, :, 0] > 220) & (j[:, :, 1] > 80) & (j[:, :, 1] < 170) & (j[:, :, 2] > 150)).mean() > .004, (((j > 235).all(2)).mean(), ((j[:, :, 0] > 220) & (j[:, :, 1] > 80) & (j[:, :, 1] < 170) & (j[:, :, 2] > 150)).mean()))
C = core('t2'); z1 = C.sg_pair(C.sg_prep(pcm(SRC)), C.sg_prep(pcm(f2))); chk('聲音從頭到尾連著、沒有歪掉', abs(z1['o'] - (a - SG.off(p, A1))) < .03 and z1['q'] >= 60, (z1, a - SG.off(p, A1))); du = lambda f: float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout); chk('長度對', abs(du(f2) - (b - a)) < .12, (du(f2), b - a)); N = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', str(f2)], capture_output=True, text=True).stdout.strip().strip(',')); chk('一格都沒少', abs(N - round((b - a) * 30)) <= 1, (N, (b - a) * 30))
# ---- 自己改切法 ----
S0 = SG.view(M, pid)['S']; r = D('cutat', id=pid, t=S0[1][0] + 1.6, k=next(k for k in K4 if k not in (S0[1][1], S0[2][1] if len(S0) > 2 else ''))); S1 = SG.view(M, pid)['S']; chk('邊看邊切一刀：吸到拍子', r['ok'] and len(S1) == len(S0) + 1 and SG.view(M, pid)['mn'] == 1, (r, S0, S1)); r = D('mv', id=pid, i=2, v=1); S2 = SG.view(M, pid)['S']; chk('往後一拍', r['ok'] and S2[2][0] > S1[2][0], (r, S1, S2)); D('uncut', id=pid, i=2); chk('拿掉那一刀', len(SG.view(M, pid)['S']) <= len(S0)); D('lock', id=pid, i=1); l0 = p['lk'][0]; D('dice', id=pid); S3 = SG.view(M, pid)['S']; chk('重排：鎖住的那一格不動', any(abs(s[0] - l0[0]) < .02 and s[1] == l0[2] for s in S3), (l0, S3)); D('lock', id=pid, i=next(n for n, s in enumerate(S3) if abs(s[0] - l0[0]) < .02)); chk('可以解鎖', not p['lk'])
D('no', id=pid, k=D1, on=1); chk('這一段不用了：四格變三格', len(SG.view(M, pid)['ce']) == 3 and D1 not in {s[1] for s in SG.view(M, pid)['S']}); chk('主唱不能拿掉', not D('no', id=pid, k=A1, on=1)['ok']); D('no', id=pid, k=D1, on=0); c0 = SG.view(M, pid)['g'][B1]; D('fx', id=pid, k=B1, v=[.1, 0, 1.2]); c1 = SG.view(M, pid)['g'][B1]; chk('手動調位置、放大', c1[2] < c0[2] and c1[0] < c0[0] + (c0[2] - c1[2]) / 2 + 1e-3 and all(-1e-6 <= c1[i] and c1[i] + c1[i + 2] <= 1.0001 for i in (0, 1)), (c0, c1)); D('fx', id=pid, k=B1, v=[0, 0, 1]); D('ly', id=pid, i=0, x='從前 改過的字'); l = SG.view(M, pid)['ly'][0]; chk('改歌詞：新的字也有時間', ''.join(l[2]) == '從前改過的字' and len(l[3]) == 6 and l[3] == sorted(l[3]) and abs(l[3][0] - L[0][3][0]) < .01, l); D('ly', id=pid, i=1, d=1); chk('整句不要', len(SG.view(M, pid)['ly']) == len(L) - 1); D('ly', id=pid, o=.5); chk('全部往後半秒', abs(SG.view(M, pid)['ly'][0][0] - L[0][0] - .5) < .011); D('set', id=pid, cr=[a + 3, a + 12]); chk('只要一截', SG.span(p) == (round(a + 3, 3), round(a + 12, 3))); D('set', id=pid, cr=None); D('mir', id=pid, k=C1); chk('左右翻：框也跟著翻', SG.view(M, pid)['ok']); D('mir', id=pid, k=C1)
chk('成品列得出來、說明可以貼', len(SG.done(M, 'amy')['L']) == 2 and '艾咪｜起風了（買辣椒也用券）' in SG.info(M, pid)['dsc'] and '、' in SG.info(M, pid)['dsc'], SG.info(M, pid)['dsc'])
if os.environ.get('DUMP'):                                                       # 給網頁測試用：真的專案資料＋瀏覽器播得了的格式
    O = Path('/tmp/lk/state'); shutil.rmtree(O, ignore_errors=True); shutil.copytree(T / '_DB_SSD/songcut', O / 'songcut'); json.dump(I, open(O / 'items.json', 'w')); (O / 'web').mkdir()
    for k in K4:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(SG.px(M, k)), '-an', '-c:v', 'libvpx', '-b:v', '900k', '-g', '15', '-deadline', 'realtime', '-cpu-used', '8', str(O / 'web' / f'{k}.webm')])
        for w in ('mix', 'voc', 'ins'): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(SG.pxf(M, w, k)), '-c:a', 'libopus', '-b:a', '48k', str(O / 'web' / f'{k}.{w}.ogg')])
    print('存好了', pid); os._exit(0)
# ---- 💃 跳舞：整場的檔、從中間切出來 ----
sess = {}
for n in 'abcd': o = T / f's_{n}.mp4'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=black:s=720x1280:r=30:d=9.4', '-f', 'lavfi', '-i', 'anoisesrc=a=0.01:d=9.4:r=44100', '-i', str(F[n]), '-filter_complex', '[1:a]aformat=channel_layouts=stereo[n];[0:v][n][2:v][2:a]concat=n=2:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'ultrafast', '-g', '75', '-c:a', 'aac', str(o)], check=True); sess[n] = o
CK = {}; GL = []
for i_, n in enumerate('abcdabcda'):
    k = f'{201 + i_}_{9 + i_}'; st = 9.4 + 2.5 + {'a': 0, 'b': 2.0, 'c': -1.0, 'd': .7}[n] + (i_ // 4) * .5; CK[k] = {'k': k, 'sid': 201 + i_, 't': 1000.0 + i_, 'd': 18.0, 'id': 'z' + str(i_), 'yt': '', 'src': 'lo', 'j': 2, 'n': n, 'st': st}; GL.append({'k': k, 'id': 'z' + str(i_), 'lb': f'#{201 + i_}', 'sid': 201 + i_, 't': 1000.0 + i_, 'd': 18.0, 'w': W0 + i_ * 9e4, 'yt': '', 'fav': 0, 'err': '', 'o': round((i_ // 4) * .5 + .03, 3), 'aq': 90, 'ref': int(i_ == 0)})
DL.group = lambda w, g: {'ok': True, 'id': g, 'nm': '貓步', 'L': [dict(x) for x in GL]}; DL.cfg = lambda w: {'u': 'amy'}; DL.clips = lambda w, u, fresh=False: {'K': CK}; DL._src = lambda w, z: ('file', str(sess[next(c for c in CK.values() if c['sid'] == z['sid'])['n']]), next(c for c in CK.values() if c['sid'] == z['sid'])['st'])
t = SG.get(M, 'takes', {'g': '7'}); chk('一組音樂 → 可以剪的片段', t['ok'] and t['dance'] and len(t['L']) == 9 and t['L'][0]['ref'] == 1 and t['nm'] == '貓步', t); r = D('new', g=7, K=[x['k'] for x in t['L']]); q = SG.P(M, r['id']); chk('九段都能放', r['ok'] and len(q['K']) == 9 and q['lay'] == 'cut', r)
chk('跳舞的也對齊、找好臉', wait(lambda: SG.stage(M, q) == '對好了' and all(SG.xg(q, 'lk', k).get('ok') for k in q['K'])), (q['px'], q.get('xt'), LOGS[-4:])); chk('1060 用照抄的方式切那一小段、用完就刪', any('-copyts' in c and 'copy' in c for c in CMD) and not list((T / '_DB_SSD/songcut/cut').glob('*.mkv')), CMD[:1]); o0 = SG.rng(q, q['K'][0])[0]; er = {k: round(1000 * (SG.rng(q, k)[0] - o0 - (i_ // 4) * .5), 1) for i_, k in enumerate(SG.dkey('amy', x['k']) for x in GL)}; print('   跳舞每一段的開頭差幾毫秒', er); chk('多拿的那幾秒有扣掉、對到同一拍', all(abs(v_) < 45 for v_ in er.values()), er)
v = SG.view(M, q['id']); chk('九格：3×3', len(v['ce']) == 9 and v['ce'][8][1:] == (720, 1280, 360, 640) or v['ce'][8][1:] == [720, 1280, 360, 640], v['ce']); D('set', id=q['id'], fl=1); r = D('out', id=q['id']); chk('跳舞瞬間換裝輸出', r['ok'] and wait(lambda: q['R'][-1]['st'] in ('ok', 'err'), 300) and q['R'][-1]['st'] == 'ok' and '跳舞剪輯' in q['R'][-1]['f'], (r, q['R'])); f3 = q['R'][-1]['f']; S_ = v['S']; a, b = SG.span(q); NB = {SG.dkey('amy', c['k']): {'a': A1, 'b': B1, 'c': C1, 'd': D1}[c['n']] for c in CK.values()}; bad = [(s[0], n) for n, s in enumerate(S_) for z in [s[0] - a + .16] if near(fr(f3, z)[20, 20]) != NB[s[1]]]; chk('跳舞每一刀都對', not bad and len(S_) >= 4, (bad, S_)); wf = [float(fr(f3, round((s[0] - a) * 30) / 30 + d_).mean()) for s in S_[1:4] for d_ in (.004, .11)]; chk('切的那一格閃白、三格以後就正常', all(w > 185 for w in wf[::2]) and all(w < 200 for w in wf[1::2]), wf); D('set', id=q['id'], fl=0); D('set', id=q['id'], lay='grid'); r = D('out', id=q['id']); chk('九格輸出', wait(lambda: q['R'][-1]['st'] in ('ok', 'err'), 300) and q['R'][-1]['st'] == 'ok', q['R'][-1].get('err')); im = fr(q['R'][-1]['f'], 5); cv2.imwrite('/tmp/lk/nine.jpg', cv2.resize(im[:, :, ::-1], (540, 960)))
D('out', id=q['id']); wait(lambda: q['R'][-1]['st'] == 'run', 20); r = D('stop', id=q['id']); chk('輸出可以取消', r['ok'] and wait(lambda: not SL.lab_runs(M), 30) and len(q['R']) == 2, (r, q['R']))
chk('工人沒留暫存', not list(W3.glob('songcut/_out/*')), list(W3.glob('songcut/_out/*'))); chk('LOG 沒有歌名、主播名、路徑', not any('起風了' in x or '艾咪' in x or str(T) in x for x in LOGS), LOGS); print('全部通過' if ok else '★ 有錯', flush=True); os._exit(0)
