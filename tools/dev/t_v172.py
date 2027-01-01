# V1.6.71 1060 畫面卡住：help60 每分鐘五條線各讀幾百個檔、_jh_load 等鎖
exec(open('/home/claude/hx2/load.py').read())
import json, os, tempfile, threading, time, types
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:400], flush=True)
T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = str(T); SM = app._side_module; H6 = SM('help60'); S_ = SM('sched'); S_.off = lambda *a: ''
class W(app.MainWindow): __module__ = 'app'
w = object.__new__(W); S = {'lk': threading.RLock(), 'done': {}, 'cfg': {'on': True}}; w._jh_S = lambda: S; w._jh_d = lambda: T; w._jh_sing_hold = lambda: False; w._jh_why_not = lambda: ''; w._jh_cands = lambda dk='done': [(i,) for i in range(1, 301)]; (T / 'feat').mkdir()
for i in range(1, 301): (T / 'feat' / f'{i}.json').write_text(json.dumps({'b': 1, 'v': 4 if i <= 280 else 3}))
mk = lambda: types.SimpleNamespace(_hlp_cfg=lambda: {'jh': True}, _hlp_pc=(time.time(), {'jh': 1}))
R = [0]; rt = Path.read_text
def rd(self, *a, **k): R[0] += self.parent.name == 'feat'; return rt(self, *a, **k)
Path.read_text = rd; h = mk(); a = H6.todo(w, h); chk('數得對：20 場還沒看', a == (20, 0), a); n = R[0]; a = H6.todo(w, h); chk('第二次一個檔都不打開', a == (20, 0) and R[0] - n == 0, (n, R)); time.sleep(.02); (T / 'feat' / '300.json').write_text(json.dumps({'b': 1, 'v': 4, 'x': 1})); n = R[0]; a = H6.todo(w, h); chk('有變的那一場才重讀', a == (19, 0) and R[0] - n == 1, (a, R[0] - n))
c = [0, 0]; td = H6.todo
def slow(win, h): c[0] += 1; c[1] = max(c[1], c[0]); time.sleep(.3); c[0] -= 1; return 0, 0
H6.todo = slow; L = [threading.Thread(target=H6.why, args=(w, mk())) for _ in range(5)]; t0 = time.time(); [t.start() for t in L]; [t.join() for t in L]; chk('五條線一起問：只有一條在算，其他不等', c[1] == 1 and time.time() - t0 < .6, (c, time.time() - t0))
def boom(win, h): raise ValueError
H6.todo = boom; chk('算錯也會放開', H6.why(w, mk()) == '' and H6._LK.acquire(False)); H6._LK.release()
go = threading.Event()
def hold():
    with S['lk']: go.set(); time.sleep(2)
threading.Thread(target=hold).start(); go.wait(); t0 = time.time(); v = app.MainWindow._jh_load(w, 'cfg', {}); chk('別的線在存檔：畫面讀設定不用等', v.get('on') is True and time.time() - t0 < .2, time.time() - t0)
(T / 'items.json').write_text('[1]'); chk('第一次還是從檔案讀、型別不對用預設', app.MainWindow._jh_load(w, 'items', {}) == {}); (T / 'zz.json').write_text('{"a":1}'); chk('讀得到檔', app.MainWindow._jh_load(w, 'zz', {}) == {'a': 1})
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
