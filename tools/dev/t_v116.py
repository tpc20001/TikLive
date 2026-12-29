# V1.6.29 🖼 圖片排隊：不會一張圖開一條執行緒；後要的先做；排太多的回「沒有」
exec(open('/home/claude/hx2/load.py').read())
import threading, time, types, tempfile
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:500], flush=True)
A = app._side_module('webpc_api') if hasattr(app, '_side_module') else None
w = types.SimpleNamespace(_ui_call=types.SimpleNamespace(emit=lambda f: f())); OUT = {}; f = Path(tempfile.mkdtemp()) / 'a.jpg'; f.write_bytes(b'\xff\xd8' + b'x' * 500)
class So:
    def __init__(s, i): s.i = i; s._hdr = {}
    def write(s, d): OUT[s.i] = len(d)
    def flush(s): pass
    def disconnectFromHost(s): pass
w._phone_send = lambda s, c, b: OUT.__setitem__(s.i, c); ORD = []; run = [0, 0]; lk = threading.Lock()
def get(i, d=.02):
    def g():
        with lk: run[0] += 1; run[1] = max(run)
        ORD.append(i); time.sleep(d)
        with lk: run[0] -= 1
        return f if i % 50 else None
    return g
t0 = time.time()
for i in range(1, 700): A._img_bg(w, So(i), get(i))
mx = sum(1 for t in threading.enumerate() if t.name == 'TikLiveImg')
while len(OUT) < 699 and time.time() - t0 < 30: time.sleep(.02)
chk('699 張圖一起來：最多 16 條執行緒', mx <= 16 and run[1] <= 16, (mx, run)); chk('每一張都有回應（圖或「沒有」）', len(OUT) == 699, len(OUT)); nf = [i for i, v in OUT.items() if v == '404 Not Found']; chk('排太多的最早那幾張回「沒有」、後面的都有圖', all(OUT[i] != '404 Not Found' for i in range(500, 700) if i % 50) and 200 < len(nf) < 320, (len(nf), nf[:5])); chk('後要的先做', ORD.index(699) < 60, ORD.index(699)); time.sleep(.3); chk('做完執行緒就收掉', not [t for t in threading.enumerate() if t.name == 'TikLiveImg'] and w.__dict__['_imq']['']['n'] == 0)
B = So('slow'); [A._img_bg(w, So(1000 + i), get(1000 + i, .5), lane='oldth', n=8) for i in range(30)]; t0 = time.time(); A._img_bg(w, So(2001), get(2001)); time.sleep(.2); chk('慢的那條（跟 YouTube 要圖）塞住：別的圖照樣出來', 2001 in OUT, OUT.get(2001)); # 舊帳號的小圖：一次只有 8 條在找，問 YouTube 還是一批 50 部（一批 1 點額度）
import os; T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; OT = app._side_module('oldth'); w2 = object.__new__(app.MainWindow); w2._ui_call = w._ui_call; w2._phone_send = w._phone_send; CALL = []; JP = b'\xff\xd8\xff' + b'x' * 2000
def api(win, m, u, p): ids = p['id'].split(','); CALL.append(len(ids)); time.sleep(.1); return {'items': [{'id': i, 'snippet': {'thumbnails': {'medium': {'url': 'https://i.ytimg.com/vi/' + i + '/m.jpg'}}}} for i in ids]}
app._side_module('oldyt').api = api; app._side_module('oldsc').is_sc = lambda v: False; w2._yt_http = lambda m, u, a, b, t: (200, {}, JP); time.sleep(2.5); OUT.clear(); V = [f'v{i:010d}' for i in range(200)]
for v in V: OT.note(w2, v); A._img_bg(w2, So(v), (lambda v=v: OT.get(w2, v)), lane='oldth', n=8)
t0 = time.time()
while len(OUT) < 200 and time.time() - t0 < 30: time.sleep(.05)
chk('200 張小圖都出來、只問 YouTube 幾次', len(OUT) == 200 and all(x != '404 Not Found' for x in OUT.values()) and len(CALL) <= 7 and max(CALL) == 50, (len(OUT), CALL))
print('全部通過' if ok else '★ 有錯'); import os; os._exit(0)
