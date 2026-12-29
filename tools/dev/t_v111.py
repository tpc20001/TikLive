# V1.6.25 ✂ 唱歌剪輯：搜歌 → 挑場次 → 3060＋4080 真的工人（singlab_core）準備、對齊、輸出 → 1060 收成品；實驗室共用規矩（插隊、兩成、兩台一起分）
import numpy as np, numpy.random, numpy.fft
import sys; sys.path.insert(0, '/tmp/sg'); import syn; _NP = {k: v for k, v in sys.modules.items() if k.split('.')[0] == 'numpy'}
import http.server as HS
exec(open('/home/claude/hx2/load.py').read())
import json, os, re, shutil, subprocess, tempfile, threading, time, types, io, urllib.parse
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
T = Path(tempfile.mkdtemp()); PD = T / 'pd'; os.environ['ProgramData'] = str(PD); (PD / 'TikLive').mkdir(parents=True); app.__dict__['PACKAGE_ROOT'] = T
SM = app._side_module; DL = SM('dancelab'); SL = SM('singlab'); SC = SM('sched'); SG = SM('songcut'); LOGS = []
COL = {'a': 'red', 'b': 'green', 'c': 'blue', 'd': 'yellow', 'e': 'gray'}
def mp4(n, off, sec, seed, col, wide=0, **k):
    x = syn.take(off, sec, seed=seed, **k); p = T / f'{n}.mp4'; r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', '22050', '-ac', '1', '-i', '-', '-f', 'lavfi', '-i', f"color=c={col}:s={'640x360' if wide else '360x640'}:r=30:d={sec}", '-map', '1:v', '-map', '0:a', '-c:v', 'libx264', '-preset', 'ultrafast', '-g', '60', '-c:a', 'aac', '-ar', '44100', '-b:a', '96k', '-shortest', str(p)], input=x.tobytes()); return p
F = {'a': mp4('a', 4, 60, 1, 'red'), 'b': mp4('b', 0, 70, 2, 'green', vg=2), 'c': mp4('c', 9.5, 62, 3, 'blue', wide=1), 'd': mp4('d', 0, 80, 4, 'yellow', rev=1), 'e': mp4('e', 0, 60, 9, 'gray', bs=5, bpm=100)}
I = {}
def it(i, sid, t, d, song, f='', **k): i = (i * 12)[:12]; I[i] = dict({'id': i, 'k': 'sing', 'sg2': 1, 'u': 'amy', 'sid': sid, 't': float(t), 'd': float(d), 'f': str(F[f]) if f in F else f, 'song': song, 'art': '許茹芸'}, **k); return i
A1 = it('a', 101, 100, 60, '淚海', 'a'); B1 = it('b', 102, 200, 70, '泪海', 'b'); C1 = it('c', 103, 300, 62, '淚海 (Live)', 'c'); D1 = it('d', 9500004, 20, 60, '淚海許茹芸', f='yt:AAAAAAAAAAA@8'); E1 = it('e', 105, 10, 60, '淚海', 'e')
it('1', 101, 105, 50, '淚海', 'a'); it('2', 101, 500, 60, '', unk=1); it('3', 101, 700, 60, '淚海', hid=1); it('4', 101, 800, 60, '淚海', fb=-1); it('5', 101, 900, 90, '小幸運'); it('6', 104, 900, 90, '小幸運', bg=1); it('7', 104, 1, 10, '小幸運'); it('8', 104, 100, 80, '淚海', u='bob'); it('9', 101, 0, 99, '淚海', k='dance')
W0 = 1.76e9; W = {101: W0, 102: W0 + 9e4, 103: W0 + 2e5, 104: W0 + 3e5, 105: W0 + 4e5, 9500004: W0 - 9e6}; app.__dict__['_s2tw'] = lambda s: s.replace('泪', '淚')
def mk(helper=False):
    w = object.__new__(app.MainWindow); w._wd_log = LOGS.append; w._jh_log = LOGS.append; w._hlp_role = lambda: helper; w.streamer_names = {'amy': '艾咪/壞:名'}; w._others = lambda: {}; w.SB_DIR = PD / 'SharedBudget'
    w._jh_load = lambda k, d: I if k == 'items' else d; w._web_db = lambda sql, a=(): [(s, '2026-01-01T00:00:00', W[s]) for s in a if s in W] if 'live_start_epoch' in sql else [('amy',)]
    w._jh_path = lambda i: Path(I[i]['f']) if i in I and Path(I[i]['f']).is_file() else None; w._experiment_ffmpeg = lambda: 'ffmpeg'; w._sid_label = lambda s: f'#{s}'; w._hlp_base = lambda: ''; w._sg2_users = lambda: set(); w._jh_cfg = lambda: {'on': False}; w.video_root = lambda: T / 'V'
    w._phone_send = lambda s, code, b, ct='', **k: s.__dict__.update(code=code, raw=b if isinstance(b, bytes) else b.encode()) or s.ev.set(); w._web_send_file = lambda s, p, ct, touch=True, **k: (s.__dict__.update(raw=Path(p).read_bytes() if Path(p).exists() else b'', code='200 OK' if Path(p).exists() else '404'), s.ev.set())
    w._ui_call = types.SimpleNamespace(emit=lambda f: f()); return w
M = mk(); (T / 'V').mkdir(); dn = shutil.disk_usage; shutil.disk_usage = lambda p: types.SimpleNamespace(free=9e11, total=1e12, used=1e11)
def put(s, o): s.__dict__.update(out=json.loads(json.dumps(o))); s.ev.set()
A = types.SimpleNamespace(_send=lambda w, s, o: put(s, o), _bg=lambda w, s, f: threading.Thread(target=lambda: put(s, f())).start(), _body=lambda b: json.loads(b)); REQ = []
class HD(_real_http_server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(s, *a): pass
    def go(s, m):
        u = urllib.parse.urlparse(s.path); q = {k: v for k, v in urllib.parse.parse_qsl(u.query)}
        if u.path == '/yt':                                                     # 假的 YouTube：會照 Range 給
            b = F['d'].read_bytes(); r = re.match(r'bytes=(\d+)-(\d*)', s.headers.get('Range') or ''); a = int(r.group(1)) if r else 0; e = int(r.group(2)) + 1 if r and r.group(2) else len(b); s.send_response(206 if r else 200); s.send_header('Accept-Ranges', 'bytes'); s.send_header('Content-Length', str(e - a)); r and s.send_header('Content-Range', f'bytes {a}-{e - 1}/{len(b)}'); s.end_headers()
            try: s.wfile.write(b[a:e])
            except OSError: pass
            return
        n = u.path.split('/lab/w/')[1]; body = s.rfile.read(int(s.headers.get('Content-Length') or 0)) if m == 'POST' else b''; k = types.SimpleNamespace(_hdr={'x-lab-key': s.headers.get('X-Lab-Key', '')}, ev=threading.Event()); REQ.append((n, len(body)))
        SL.route(M, k, m, 'lab/w/' + n, q, body, A); k.ev.wait(60); b = json.dumps(k.out).encode() if hasattr(k, 'out') else k.raw; s.send_response(int(getattr(k, 'code', '200')[:3])); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s): s.go('GET')
    def do_POST(s): s.go('POST')
sv = _real_http_server.ThreadingHTTPServer(('127.0.0.1', 0), HD); threading.Thread(target=sv.serve_forever, daemon=True).start(); URL = f'http://127.0.0.1:{sv.server_port}'
SG._yturl = lambda win, y, d, pad=5.0: {'ok': True, 'url': [URL + '/yt'], 'off': max(0.0, y[1] - 5.0), 'pre': 5.0, 'dur': d + 10.0}
import importlib.util as iu
def core(n):
    sys.modules.update(_NP); sp = iu.spec_from_file_location('core_' + n, APP + '/singlab_core.py'); m = iu.module_from_spec(sp); sp.loader.exec_module(m); tm = types.SimpleNamespace(**{k: getattr(time, k) for k in dir(time) if not k.startswith('_')}); tm.sleep = lambda x: time.sleep(min(x, .15)); m.time = tm; return m
END = [0]; HP = SM('hlp2'); FARV = [False]; HP.P = lambda w: types.SimpleNamespace(far=lambda: FARV[0]); HP.on = lambda w: False
def agent(n, key):
    C = core(n); W_ = T / n; W_.mkdir(exist_ok=True)
    mk_ = C.sg_make; C.sg_make = lambda *z: (time.sleep(3), mk_(*z))[1]      # 真的一段要幾十秒；太快的話另一台還沒來問就做完了
    while not END[0]: C.agent_main({'hub': C.Hub(URL, key), 'cfg': {'ff': 'ffmpeg'}, 'data': str(W_), 'sha': SL.core()['sha'], 'ver': '1', 'quit': lambda: END[0]})
def wait(f, sec=120):
    t = time.time()
    while time.time() - t < sec:
        if f(): return True
        time.sleep(.05)
    return False
(PD / 'TikLive' / 'sing_ctl.json').write_text(json.dumps({'t': time.time() + 9e3, 'dl': '', 'cap': 100, 'set': 100}))
# ---- 搜歌 ----
h = SG.hosts(M)['L']; chk('主播：只算唱得出歌名的', [(x['u'], x['s'], x['m']) for x in h] == [('amy', 2, 2), ('bob', 1, 0)], h); s = SG.songs(M, 'amy')['L']; chk('同一首歌歸在一起（簡繁、Live、多了歌手名）；唱最多次的先', [(x['nm'], x['n']) for x in s] == [('淚海', 5), ('小幸運', 2)], s)
chk('打簡體、打一個字、打歌手都找得到', [len(SG.songs(M, 'amy', q)['L']) for q in ('泪海', '淚', '許茹芸', '不存在')] == [1, 1, 2, 0]); t = SG.takes(M, 'amy', s[0]['k'])['L']; chk('每一場都列出來，新的先；重剪的不重複', [x['k'] for x in t] == [E1, C1, B1, A1, D1] and t[-1]['yt'] == 1, t)
D = lambda op, **k: SG.do(M, dict(k, op=op)); chk('只勾一段、勾太多不行', not D('new', u='amy', sk=s[0]['k'], K=[A1])['ok'] and SG.MAXK == 12)
r = D('new', u='amy', sk=s[0]['k'], K=[A1, B1, C1, D1]); pid = r['id']; SG.P(M, pid)['sep'] = 0; [SG.xs(SG.P(M, pid), 'ly', q_).update(dead=1) for q_ in (A1, B1)]; chk('建好專案', r['ok'], r); chk('有事要做', SL.lab_need(M) == 'songcut'); i = SG.info(M, pid); chk('工人沒連上：寫清楚', '3060' in i['why'] and i['st'] == '正在對齊', i['why'])
# ---- 兩台一起跑 ----
K4 = SL.key4(M); ths = [threading.Thread(target=agent, args=a, daemon=True) for a in (('w3060', SL.cfg(M)['key']), ('w4080', K4))]; who = {}
LONG = {'run': 'feedbeef', 'sid': 101, 'u': 'amy', 'auto': 1, 'wf': {'id': 'f1', 'nm': ''}, 'parts': [{'i': 0}], 'est': [['get', '', 9e3, 0]], 'dur': 9999, 'rg': None}; SL.auto_next = lambda w, *a: dict(LONG) if not SL.L(w).get('cur') else None; SL.audio = lambda w, sid, i: {'wait': 1, 'msg': '一直在等'}; (T / 'tab.json').write_text('{}')
f0 = SL._lab_fin; SL._lab_fin = lambda w, s, j, d: (who.setdefault(j['who'], []).append(j['kind']), f0(w, s, j, d))[1]; [t.start() for t in ths]; p = SG.P(M, pid); chk('做得完', wait(lambda: SG.stage(M, p) == '對好了' and SG.span(p)[1] > 0), (SG.info(M, pid), LOGS[-4:], SL.L(M).get('dlerr')))
chk('同時 3060 還在聽那一場很長的歌（沒有被停掉）', (SL.L(M)['cur'] or {}).get('job', {}).get('run') == 'feedbeef' and not SL.L(M)['cur'].get('stop'), SL.L(M)['cur'])
chk('兩台都有幫忙', set(who) == {'3060', '4080'} and sum(v_ in ('sgp', 'sga') for v in who.values() for v_ in v) == 5, who); al = p['al']; off = {k: al[k]['o'] - al[A1]['o'] for k in al}; WANT = {A1: 0, B1: -4, C1: 5.5, D1: 3 - 4}; err = {k: round(1000 * (off[k] - WANT[k]), 1) for k in al}; print('   差幾毫秒', err, {k: al[k]['q'] for k in al}); chk('四段對到同一個時間（差不到 40 毫秒＝一格畫面）', all(abs(v) < 40 for v in err.values()) and all(al[k]['q'] >= 60 for k in al), (err, al))
chk('小檔都有、比原本小；大家都有唱到的那一段對', all(SG.px(M, k).stat().st_size > 5000 for k in p['K']) and abs(SG.span(p)[0] - 5.5) < .1 and 58 < SG.span(p)[1] < 61, SG.span(p)); chk('拍子有找到', 74 < (p['bpm'] or 0) < 78 or 150 < (p['bpm'] or 0) < 154, p['bpm'])
# ---- 調聲音、手動微調、切法 ----
D('set', id=pid, main=B1, vol={A1: 30, B1: 100, C1: 0, D1: 500}); chk('主唱、音量存起來（最多 150）', p['main'] == B1 and p['vol'] == {A1: 30, B1: 100, C1: 0, D1: 150}); D('adj', id=pid, k=C1, v=.1); x = {z['k']: z for z in SG.info(M, pid)['L']}; chk('手動微調', abs(x[C1]['o'] - al[C1]['o'] - .1) < 1e-6 and x[C1]['aj'] == .1); D('adj', id=pid, k=C1, v=0)
a, b = SG.span(p); chk('沒裝 AI 元件：找臉那一步跳過、不卡住', wait(lambda: all(SG.xg(p, 'lk', k).get('na') or SG.xg(p, 'lk', k).get('nx') for k in p['K']), 60), p.get('xt')); near = lambda t: min(abs(t - z) for z in p['bt'])
def sq(c): D('set', id=pid, cut=c); return SG.view(M, pid)['S']
S5 = sq('s5'); S4 = sq('beat4'); S8 = sq('beat8'); chk('瞬間換裝：主唱先放約 5 秒、切在拍子上、不連續兩次一樣、每段都有出現', S8[0][:2] == [a, B1] and 3 < S8[1][0] - a < 9 and all(near(x[0]) < .002 for x in S8[1:] + S4[1:] + S5[1:]) and all(S8[n][1] != S8[n + 1][1] for n in range(len(S8) - 1)) and {x[1] for x in S8} == set(p['K']) and len(S4) > len(S8), (S8, len(S4), p['bt'][:9]))
# ---- 輸出 ----
def pr(f): o = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate:format=duration', '-of', 'json', str(f)], capture_output=True, text=True).stdout; return json.loads(o)
def px(f, t, x, y): b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', str(f), '-frames:v', '1', '-vf', f'crop=8:8:{x}:{y},scale=1:1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; return tuple(b[:3])
nm = lambda c: min({'red': (254, 0, 0), 'green': (0, 128, 0), 'blue': (0, 0, 254), 'yellow': (254, 254, 0), 'black': (0, 0, 0)}.items(), key=lambda z: sum((a - b) ** 2 for a, b in zip(z[1], c)))[0]
CN = {A1: 'red', B1: 'green', C1: 'blue', D1: 'yellow'}
D('set', id=pid, lay='grid'); r = D('out', id=pid); chk('按輸出', r['ok'], r); chk('同時按兩次不會做兩支', not D('out', id=pid)['ok']); chk('四格版做好', wait(lambda: p['R'][-1]['st'] in ('ok', 'err'), 300) and p['R'][-1]['st'] == 'ok', p['R'])
f = Path(p['R'][-1]['f']); q = pr(f); v = next(z for z in q['streams'] if z['codec_type'] == 'video'); chk('直式 1080×1920、30 格、長度對、有聲音', (v['width'], v['height'], v['r_frame_rate']) == (1080, 1920, '30/1') and abs(float(q['format']['duration']) - (b - a)) < .2 and any(z['codec_type'] == 'audio' for z in q['streams']), q); g = [nm(px(f, 10, *z)) for z in ((270, 480), (810, 480), (270, 1440), (810, 1440))]; chk('四格四個人，主唱在左上', g[0] == 'green' and set(g) == {'red', 'green', 'blue', 'yellow'}, g); chk('放在精彩的唱歌剪輯資料夾、檔名乾淨', f.parent.name == '唱歌剪輯' and 'TikLive_精華' in str(f) and not set(':*?"<>|') & set(f.name), f)
D('set', id=pid, lay='cut', cut='beat8'); D('out', id=pid); chk('瞬間換裝版做好', wait(lambda: p['R'][-1]['st'] in ('ok', 'err'), 300) and p['R'][-1]['st'] == 'ok', p['R'][-1]); f2 = Path(p['R'][-1]['f']); Q = p['R'][-1]['spec']['seq']; bad = []
for n, (t, k, _c) in enumerate(Q):
    e = Q[n + 1][0] if n + 1 < len(Q) else b
    for z in (t + .05, (t + e) / 2, e - .06):
        c = nm(px(f2, z - a, 540, 960))
        if c != CN[k]: bad.append((round(z - a, 2), c, CN[k]))
chk(f'切 {len(Q)} 次，每一次都切在對的那一格', not bad, bad)
import wave
def pcm(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-ac', '1', '-ar', '11025', '-f', 's16le', '-'], capture_output=True).stdout, np.int16).astype(np.float32) / 32768
C = core('t'); z1 = C.sg_pair(C.sg_prep(pcm(F['b'])), C.sg_prep(pcm(f2))); chk('聲音跟著主唱、沒有跑掉', abs(z1['o'] - (a - al[B1]['o'])) < .03 and z1['q'] >= 60, (z1, a - al[B1]['o'])); y = pcm(f2); chk('音量正常、不會破', .05 < float(np.sqrt((y ** 2).mean())) < .4 and float(np.abs(y).max()) <= 1.0, float(np.sqrt((y ** 2).mean())))
chk('原本的影片一個都沒動', all(F[k].exists() for k in F)); chk('工人那邊沒留下成品、暫存', not list(T.glob('w*/songcut/_out/*')), list(T.glob('w*/songcut/_out/*')))
# ---- 出錯、別首歌 ----
r = D('new', u='amy', sk=s[0]['k'], K=[A1, E1]); p2 = SG.P(M, r['id']); p2['sep'] = 0; SG.xs(p2, 'ly', A1)['dead'] = 1; wait(lambda: p2['al']); chk('歌名一樣但不是同一首：不硬對', p2['al'][E1]['q'] < 60, p2['al'])
if not p2['al'][E1]['q']: chk('對不起來：不能輸出，手動對過就可以', not D('out', id=r['id'])['ok'] and D('adj', id=r['id'], k=E1, v=1.5)['ok'] and SG.info(M, r['id'])['L'][1]['o'] == 1.5 and D('out', id=r['id'])['ok'])
END[0] = 1; time.sleep(1.5); D('del', id=r['id']); I['x' * 12] = dict(I[A1], id='f' * 12, f=str(T / '沒有.mp4'), sid=101, t=5000.); I['f' * 12] = I.pop('x' * 12); SG.S(M)['c'].clear(); r = D('new', u='amy', sk=s[0]['k'], K=['f' * 12, B1]); p3 = SG.P(M, r['id']); p3['sep'] = 0
for _ in range(3): j = SL.lab_nxt(M, {}, '3060') if not _ else dict(j); SG.fin(M, dict(j, kind='sgp', k='f' * 12, pid=r['id']), {'ok': False, 'err': '這一段的影片不在了'})
chk('拿不到的試三次就放掉、寫原因', p3['px']['f' * 12]['dead'] and '不在' in SG.info(M, r['id'])['L'][0]['err'], p3['px'])
# ---- 實驗室共用規矩 ----
SG.S(M)['P'].clear(); SG.S(M)['ids'] = []; NEED = [1]; SG.need = lambda w: bool(NEED[0]); L = SL.L(M); L.update(cur=None, q=[], dl_s=0, agt=0, keep=0); sha = SL.core()['sha']; MK = []; SL.a_mark = lambda w, sid, **k: MK.append(sid)
L['lab3'] = {'cur': None, 'agt': 0.0, 'lt': 0.0}; L['b'] = {'cur': None, 'agt': 0.0, 'lt': 0.0}
def song(f, k=0): L['cur'] = {'job': {'run': 'abc123', 'sid': 101, 'u': 'amy', 'auto': 1, 'wf': {'id': 'f1', 'nm': ''}, 'parts': [{'i': 0}], 'est': [['get', '', 10, 0], ['sep', '', 90, 0]], 'dur': 99}, 't': time.time(), 'seen': time.time(), 'k': k, 'f': f, 'msg': ''}; L.pop('yl_t', None); return SL.poll(M, {'st': {'run': 'abc123', 'k': k, 'f': f}, 'sha': sha})
L['lab3']['lt'] = time.time(); r = song(.9, 1); chk('實驗室那條線在：聽唱歌照樣跑、不用停', not r.get('stop') and SL.lab_wait(M) == '馬上開始', r); L['cur'] = None; SL.auto_next, an = (lambda w: None), SL.auto_next; NX = SG.nxt; SG.nxt = lambda w, who, fly: {'run': 'aaaaaa', 'kind': 'sgp', 'k': 'x', 'pid': 'p'}
r = SL.poll(M, {'st': {'idle': 1}, 'sha': sha}); chk('主線不搶實驗室的工作', 'job' not in r, r); song(.5, 1); r = SL.poll_lab(M, {'lane': 'lab', 'st': {'idle': 1}, 'sha': sha}, '3060'); chk('正在聽唱歌：實驗室一樣馬上拿到工作', r.get('job', {}).get('who') == '3060' and L['cur'] and [w for w, _ in SL.lab_runs(M)] == ['3060'], r); L['lab3']['cur'] = None; SG.nxt = NX; SL.auto_next = an
L['lab3']['lt'] = 0; r = song(.9, 1); chk('（備用）那條線沒連上：做到九成也先停、讓實驗室', r.get('stop') == 'abc123', r); fz = T / '_DB_SSD/singlab/aud'; fz.mkdir(parents=True, exist_ok=True); (fz / '101_0.m4a').write_bytes(b'x'); SL.finish(M, {'run': 'abc123', 'ok': False, 'stopped': 1}); chk('那一場不記失敗、聲音留著（之後接著聽）', not MK and (fz / '101_0.m4a').exists() and L['cur'] is None, MK)
NEED[0] = 0; chk('沒有實驗室的工作 → 不會亂停', not song(.01).get('stop')); NEED[0] = 1; song(.01); L['cur']['stop'] = 0; L['yl_t'] = time.time(); chk('20 分鐘內不會停第二次', not SL.poll(M, {'st': {'run': 'abc123', 'k': 0, 'f': .02}, 'sha': sha}).get('stop'))
L['cur'] = None; ks = types.SimpleNamespace(_hdr={'x-lab-key': 'f' * 48}); chk('鑰匙不對進不來', SL.key_ok(M, ks) == '')
G4 = mk(True); (T / 'tools' / 'sing').mkdir(parents=True, exist_ok=True); G4.__dict__['_slab_a'] = {'inst': '', 'msg': '', 'pct': 0, 'two': 1}; J = G4.__dict__['_hlp_j'] = {'1': {'kind': 'aiurl', 'st': 'run', 'pct': 55}}; dj = PD / 'TikLive' / 'dlab.json'; dj.write_text(json.dumps({'t': time.time(), 'busy': True}))
SC.resp = lambda w: None; SC.srching = lambda w: False; chk('4080 手上做到九成也一樣：停在原地讓實驗室先（不會砍掉）', J['1'].update(pct=90) is None and '實驗室先做' in SC.job_hold(G4, J['1']) and J['1']['pz'] and not J['1'].get('cancel') and J['1']['pct'] == 90); dj.write_text(json.dumps({'t': time.time(), 'busy': False})); G4.__dict__['_slab_a']['lb_t'] = 0; chk('實驗室做完：接著做', not SC.job_hold(G4, J['1']) and 'pz' not in J['1'])
G4.__dict__['_slab_a']['two'] = 0; dj.write_text(json.dumps({'t': time.time(), 'busy': True})); G4.__dict__['_slab_a']['lb_t'] = 0; chk('3060 不受影響（實驗室跟聽唱歌同一條線）', not SC.job_hold(G4, J['1']))
chk('LOG 沒有歌名、主播名、路徑', not any('淚海' in x or '艾咪' in x or str(T) in x for x in LOGS), LOGS); print('全部通過' if ok else '★ 有錯', flush=True); os._exit(0)
