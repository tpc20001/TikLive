# 真的 1060 那一邊（songcut.py）＋真的頁面：給 t_v132.js 用
import sys, os, json, re, shutil, types, threading, time, urllib.parse
exec(open('/home/claude/hx2/load.py').read())
from pathlib import Path
import tempfile
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; O = Path('/tmp/lk/state'); shutil.copytree(O / 'songcut', T / '_DB_SSD/songcut'); I = json.load(open(O / 'items.json')); PD = T / 'pd'; (PD / 'TikLive').mkdir(parents=True)
SM = app._side_module; SL = SM('singlab'); SG = SM('songcut'); app.__dict__['_s2tw'] = lambda s: s; shutil.disk_usage = lambda p: types.SimpleNamespace(free=9e11)
w = object.__new__(app.MainWindow); w._wd_log = print; w._jh_log = print; w._hlp_role = lambda: False; w.streamer_names = {'amy': '艾咪'}; w._others = lambda: {}; w.SB_DIR = PD / 'SharedBudget'; w._jh_load = lambda k, d: I if k == 'items' else d; w._web_db = lambda sql, a=(): [(s, '2026-01-01T00:00:00', 1.76e9 + s * 864e2) for s in a] if 'live_start_epoch' in sql else [('amy',)]; w._sid_label = lambda s: f'#{s}'; w._hlp_base = lambda: ''; w._sg2_users = lambda: set(); w._jh_cfg = lambda: {'on': False}; w.video_root = lambda: T / 'V'; (T / 'V').mkdir(); w._jh_path = lambda i: None; w._ui_call = types.SimpleNamespace(emit=lambda f: f())
SL.auto_start = lambda w: None; L = SL.L(w); L['agt'] = time.time() + 1e6; SM('sched').off = lambda *a: ''
class HD(_real_http_server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(s, *a): pass
    def js(s, o): b = json.dumps(o, ensure_ascii=False).encode(); s.send_response(200); s.send_header('Content-Type', 'application/json'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        u = urllib.parse.urlparse(s.path); q = dict(urllib.parse.parse_qsl(u.query))
        if u.path == '/x': b = open('/tmp/phone.html', 'rb').read(); s.send_response(200); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.end_headers(); s.wfile.write(b); return
        m = re.search(r'/api/pc/sg/(\w+)$', u.path)
        if m and m.group(1) in ('px', 'au', 'out'):
            k = q.get('k') or ''; f = O / 'web' / (f'{k}.webm' if m.group(1) == 'px' else f"{k}.{q.get('w')}.ogg") if m.group(1) != 'out' else O / 'web' / (sorted(x.name for x in (O / 'web').glob('*.webm'))[0])
            if not f.exists(): s.send_error(404); return
            b = f.read_bytes(); r = re.match(r'bytes=(\d+)-(\d*)', s.headers.get('Range') or ''); a = int(r.group(1)) if r else 0; e = int(r.group(2)) + 1 if r and r.group(2) else len(b); s.send_response(206 if r else 200); s.send_header('Accept-Ranges', 'bytes'); s.send_header('Content-Type', 'video/webm' if f.suffix == '.webm' else 'audio/ogg'); s.send_header('Content-Length', str(e - a)); r and s.send_header('Content-Range', f'bytes {a}-{e - 1}/{len(b)}'); s.end_headers()
            try: s.wfile.write(b[a:e])
            except OSError: pass
            return
        if m: s.js(SG.get(w, m.group(1), q)); return
        s.js({'ok': False})
    def do_POST(s):
        d = json.loads(s.rfile.read(int(s.headers.get('Content-Length') or 0)) or b'{}')
        if s.path.endswith('/sg/do'):
            r = SG.do(w, d); LOGD.append(d)
            if d.get('op') == 'out' and r.get('ok'):                               # 假的 3060：兩秒後做好
                p = SG.P(w, d['id']); R = p['R'][-1]
                def go(): time.sleep(1.2); R['st'] = 'run'; time.sleep(1.5); f = T / 'V' / 'o.mp4'; f.write_bytes(b'x' * 23000000); R.update(st='ok', f=str(f), z=23000000, sec=31, t=time.time()); SG.save(w, p)
                threading.Thread(target=go, daemon=True).start()
            s.js(r); return
        if s.path.endswith('/test/log'): s.js(LOGD); return
        if s.path.endswith('/test/patch'): p = SG.P(w, d['id']); exec(d['code'], {'p': p, 'SG': SG, 'w': w, 'time': time}); s.js({'ok': True}); return
        s.js({'ok': True})
LOGD = []; sv = _real_http_server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), HD); print('ready', flush=True); sv.serve_forever()
