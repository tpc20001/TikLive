# V1.6.35 3060 跟 1060 拿影片：1060 忙、停住、斷線 → 接著拿；以前逾時就放棄的自己再做
import numpy as np, http.server as HS
exec(open('/home/claude/hx2/load.py').read())
import json, os, re, tempfile, threading, time, types, importlib.util as iu, urllib.parse
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600], flush=True)
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; SG = app._side_module('songcut')
sp = iu.spec_from_file_location('core_x', APP + '/singlab_core.py'); C = iu.module_from_spec(sp); sp.loader.exec_module(C)
B = os.urandom(5_000_000); N = {}; RG = []
class H(_real_http_server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        n = urllib.parse.urlparse(s.path).path.split('/w/')[1]; N[n] = i = N.get(n, 0) + 1; rg = re.match(r'bytes=(\d+)-', s.headers.get('Range') or ''); a = int(rg.group(1)) if rg else 0
        if n == 'q':
            if i <= 2: time.sleep(1.5); return
            b = b'{"ok": true}'; s.send_response(200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        if n == 'none': s.send_error(404); return
        if n == 'dead': time.sleep(3); return
        RG.append((n, a)); no = n == 'norange'; a = 0 if no else a; s.send_response(206 if a else 200); s.send_header('Content-Length', str(len(B) - a)); s.end_headers()
        try:
            if i == 1: s.wfile.write(B[a:a + 1_000_000]); s.wfile.flush(); time.sleep(2.5); return     # 送一點就停住（逾時）
            if i == 2 and not no: s.wfile.write(B[a:a + 1_500_000]); return                             # 送到一半斷線
            s.wfile.write(B[a:])
        except OSError: pass
sv = _real_http_server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=sv.serve_forever, daemon=True).start(); hub = C.Hub(f'http://127.0.0.1:{sv.server_port}', 'k'); f = str(T / 'x')
S = []; r = hub.get('v', f, lambda: False, lambda g, n, w: S.append((g, n, w)), tmo=1); chk('停住一次、斷線一次：接著拿，內容一樣', r == len(B) and Path(f).read_bytes() == B, r)
chk('真的從斷掉的地方接（不是從頭）', [a for n, a in RG if n == 'v'][1] >= 700_000 and [a for n, a in RG if n == 'v'][2] >= 2_000_000, RG); chk('等的時候有說', any(w for _, _, w in S) and S[-1][:2] == (len(B), len(B)))
hub.get('norange', f, None, None, tmo=1); chk('不會接著傳的：從頭拿也對', Path(f).read_bytes() == B)
M = []; chk('問一件事：前兩次沒回，第三次回', hub.ask('q', None, M.append, tmo=1).get('ok') and M and '在忙' in M[0], M)
def err(g):
    try: g(); return ''
    except Exception as e: return type(e).__name__ + ':' + str(e)
chk('檔不在：馬上說', '沒有這個檔' in err(lambda: hub.get('none', f, tmo=1)) and N['none'] == 1); e = err(lambda: hub.get('dead', f, tmo=1, wait=2)); chk('一直沒回：寫得懂', e == 'RuntimeError:1060 太久沒有回應', e)
t = time.time(); chk('按停馬上停', 'Cancel' in err(lambda: hub.get('dead', f, lambda: True, tmo=1)) and time.time() - t < 3)
w = types.SimpleNamespace(); P = {'id': 'p1', 'K': ['a', 'b'], 'px': {'a': {'try': 3, 'err': 'TimeoutError（第 706 行）', 'dead': 1}, 'b': {'try': 3, 'err': '這一段沒有聲音', 'dead': 1}}}
o1, o2, o3 = SG.P, SG.ids, SG.save; SG.P = lambda w, i: P; SG.ids = lambda w: ['p1']; SG.save = lambda w, p: None; SG.S = lambda w: {'pc': {}}; SG.root = lambda w: T; SG.px = SG.pcm = lambda w, k: T / 'no'
SG._live(w); chk('以前逾時放棄的：自己再做；真的壞的不動', not P['px']['a'] and P['px']['b'].get('dead') and SG._left(P, time.time()) == ['a'], P)
for i in range(5): SG._fin(w, {'pid': 'p1', 'k': 'a', 'kind': 'sgp', 'run': 'x'}, {'ok': False, 'err': '1060 太久沒有回應（第 9 行）'})
chk('1060 忙不算失敗（五次也不放棄）', not P['px']['a'].get('dead') and P['px']['a']['bz'] == 5, P)
for i in range(3): SG._fin(w, {'pid': 'p1', 'k': 'a', 'kind': 'sgp', 'run': 'x'}, {'ok': False, 'err': '做小檔沒成功'})
chk('真的做不出來還是三次就停', P['px']['a'].get('dead') == 1); print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
