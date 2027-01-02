# 看歷史、精彩、剪輯一直在等：清單先給現有的、背景更新；影片庫一個資料夾問一次就好
exec(open(__import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/load.py').read())
import json, os, re, tempfile, threading, time, types
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:400], flush=True)
print('用的程式', APP); T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = T; (T / '_DB_SSD').mkdir(); R = T / 'R'; NEW = hasattr(app.MainWindow, '_vb_look')
NS = 300; NL = 1500; old = time.time() - 9000; lib = {}
for i in range(1, NS + 1):
    d = R / f'u{i % 20}' / f'session_{i}_x'; d.mkdir(parents=True); (d / ('a.flv' if i % 10 == 0 else 'a.mp4')).write_bytes(b'12'); os.utime(d, (old, old))
for i in range(1000, 1000 + NL):                                                # 影片庫：一半已經刪掉
    f = R / 'LIB' / f'g{i % 30}' / f'{i}.mp4'; f.parent.mkdir(parents=True, exist_ok=True)
    if i % 2: f.write_bytes(b'123')
    lib[i] = {'video': [(None, {'parts': [{'file': f'LIB/g{i % 30}/{i}.mp4'}]})]}
for g in range(30): os.utime(R / 'LIB' / f'g{g}', (old, old))
class W(app.MainWindow): __module__ = 'app'
w = object.__new__(W); w._video_roots = lambda: [R]; w._audio_roots = lambda: []; w._lib_root = lambda: R; w._lib_index = lambda: lib; w._drive_ok = lambda p: True; w._vbl_stage = lambda t: None
N = [0]; LAT = [0.0]; st0, sc0 = os.stat, os.scandir                            # 每問硬碟一次算一次、可以加延遲（硬碟在忙）
def st_(p, *a, **k):
    if str(R) in str(p): N[0] += 1; time.sleep(LAT[0])
    return st0(p, *a, **k)
def sc_(p='.'):
    if str(R) in str(p): N[0] += 1; time.sleep(LAT[0])
    return sc0(p)
os.stat = st_; os.scandir = sc_
def tm(f): n = N[0]; t = time.time(); r = f(); return r, round(time.time() - t, 2), N[0] - n
def web(f):
    o = []; th = threading.Thread(target=lambda: o.append(tm(f)), name='TikLiveWebPc'); th.start(); th.join(); return o[0]
w._vb_idx = {'t': 0, 'm': {}, 'loaded': True}
def FR():
    o = []; th = threading.Thread(target=lambda: o.append(w._vb_index(fresh=True))); th.start(); th.join(); return o[0]
ix = FR(); chk('清單內容對：還在的都在、刪掉的不在', len(ix) == NS * 9 // 10 + NL // 2 and 1000 not in ix and ix[1001][0].name == '1001.mp4', len(ix))
mi = w._web_media_index(); chk('歷史清單的影片記號對', mi.get(1) == 'v' and mi.get(10) == 'f' and mi.get(1001) == 'v' and 1000 not in mi, (len(mi), mi.get(1), mi.get(10)))
LAT[0] = 0.002
_r, t1, n1 = tm(FR); print(f'  重列一次：{t1} 秒、問硬碟 {n1} 次')
w._web_mi_cache = (0, mi); _r, t2, n2 = web(w._web_media_index); print(f'  歷史清單超過 60 秒再打開：等 {t2} 秒'); time.sleep(2)
w._web_db = lambda *a: [('u', '2026-12-01T00:00:00', '2026-12-01T01:00:00', 0)]; w._hist_ranges = lambda s: []; w.streamer_names = {}; w._snote_get = lambda s: {}; w._edit_roots = lambda: []
sid = 1000                                                                      # 已經刪掉的那場
def look(): return w._vg_info(sid)
_r, t3, n3 = web(look); print(f'  點一場影片已經刪掉的：等 {t3} 秒、問硬碟 {n3} 次')
T0 = time.time(); L = [threading.Thread(target=lambda: w._vb_index(fresh=True)) for _ in range(5)]; n = N[0]; [x.start() for x in L]; [x.join() for x in L]; t4 = round(time.time() - T0, 2); n4 = N[0] - n; print(f'  五個一起要最新的：{t4} 秒、問硬碟 {n4} 次')
w._vb_idx['t'] = 0; _r, t5, n5 = web(w._vb_index); print(f'  剛搬過檔、馬上打開網頁：等 {t5} 秒')
J = T / 'J'; ld = J / '_整理紀錄'; ld.mkdir(parents=True); w._lib_json_dirs = lambda: [J]; LAT[0] = 0; gone = R / 'TikLive_精華' / 'c.mp4'; now_ = R / '新' / 'c.mp4'; now_.parent.mkdir(); now_.write_bytes(b'x')
for i in range(3000): (ld / f'整理_{i:05d}.json').write_text(json.dumps({'steps': [{'moves': [[str(gone), str(now_)]] if i == 7 else [['E:/a', 'E:/b']], 'old_meta': 'x' * 2000}]}), encoding='utf-8')
rt = Path.read_text; RD = [0]
def rd(self, *a, **k):
    if self.parent == ld: RD[0] += 1; time.sleep(.0005)
    return rt(self, *a, **k)
Path.read_text = rd; w._jh_load = lambda k, d=None: {'1': {'id': '1', 'f': str(gone)}, '2': {'id': '2', 'f': '', 'yt': 'x'}}; p, a1, _ = web(lambda: w._jh_path('1')); chk('搬走的短片找得到', p == now_, p); w._jh_mm = (time.time() - 700, w._jh_mm[1]); r0 = RD[0]; H = []; L = [threading.Thread(target=lambda: H.append(web(lambda: w._jh_path('1')))) for _ in range(8)]; [x.start() for x in L]; [x.join() for x in L]; time.sleep(1)
a2 = max(x[1] for x in H); print(f'  短片（搬過的）過 10 分鐘再點、8 張縮圖一起：最久等 {a2} 秒、讀紀錄 {RD[0] - r0} 份')
if NEW:
    chk('紀錄讀過的不再讀、不用等', a2 < .2 and RD[0] == r0 and all(x[0] == now_ for x in H), (a2, RD, r0)); r0 = RD[0]; chk('只在 YouTube 的不去翻紀錄', w._jh_path('2') is None and RD[0] == r0)
    w.__dict__.pop('_jh_mm'); w.__dict__.pop('_jh_mmc'); p, _a, _ = web(lambda: w._jh_path('1')); chk('程式重開：用 SSD 記的，不重讀', p == now_ and RD[0] == r0, RD); (ld / '整理_99999.json').write_text(json.dumps({'steps': [{'moves': [[str(now_), str(R / '新' / 'd.mp4')]]}]}), encoding='utf-8')
    (ld / '整理_00007.json').rename(ld / '整理_00007_已還原.json'); m = w._jh_movemap(True); chk('新的會讀、還原過的拿掉', RD[0] == r0 + 1 and not m, (RD[0] - r0, m))
if NEW:
    chk('重列：問硬碟的次數少一半以上', n1 < 800, n1); chk('歷史清單不用等列完', t2 <= 1.3, t2); chk('刪掉的那場不再整個重列', t3 < .1 and n3 == 0, (t3, n3)); chk('五個一起要：最多列兩次', n4 < n1 * 2.5, (n4, n1)); chk('剛搬過檔：最多等 1.5 秒', t5 < 1.8, t5)
    LAT[0] = 0; time.sleep(2); f = R / 'LIB' / 'g0' / '1020.mp4'; f.write_bytes(b'1'); ix = FR(); chk('新的檔馬上看得到', 1020 in ix); f.unlink(); ix = FR(); chk('刪掉的馬上不見', 1020 not in ix)
    (R / 'u1' / 'session_777_x').mkdir(); (R / 'u1' / 'session_777_x' / 'a.mp4').write_bytes(b'1'); w._web_mi_cache = None; chk('新場次：清單馬上有', w._web_media_index().get(777) == 'v')
    E = T / 'ED'; rx = app.MainWindow._EDIT_DIR_RE; print('  剪輯資料夾命名：', rx.pattern)
    for i in range(1, 201): d = E / f'x_#{i:05d}_e20270101_{i:06d}'; d.mkdir(parents=True); (d / 'project.json').write_text(json.dumps({'name': str(i), 't': i}))
    w._edit_roots = lambda: [E]; a = w._edit_scan(fresh=True); b = w._edit_scan(fresh=True, only=5)
    if a: chk('剪輯：只看這一場，內容一樣', list(b) == [5] and b[5] == a[5], b); c0 = w._edit_sc['m']; w._edit_sc['t'] = time.time() - 60; r, t6, _ = web(w._edit_scan); chk('剪輯清單過 20 秒：先給現有的', r is c0 and t6 < .1)
    else: chk('剪輯資料夾假資料', 0, rx.pattern)
    w._view_t = time.time(); t_ = time.time(); w._view_ease(); d1 = time.time() - t_; w._view_t = time.time() - 60; t_ = time.time(); w._view_ease(); chk('你在看：傳給幫手的慢一點；沒在看：照原速', .25 < d1 < .5 and time.time() - t_ < .05, d1)
    class SK:
        def __init__(s): s._hdr = {}
    for p_, want in (('/x/api/pc/jh/file', 1), ('/x/api/sessions', 1), ('/x/api/pc/helper/live', 0), ('/x/api/pc/lab/poll', 0), ('/x/api/pc/jh/new', 0)):
        w._view_t = 0
        try: w._web_route(SK(), 'GET', p_, b'')
        except Exception: pass
        chk('認得是不是你在看：' + p_, bool(w._view_t) == bool(want))
    SL = app._side_module('singlab'); SL.root = lambda w_: T; s = SL.L(w); SL.cfg = lambda w_: {'key': 'k'}; SL.hold_on = SL.hold_off = lambda w_: None; SL.core = lambda: {'sha': 'a', 'b': b'', 'ns': {}}; SL._turn_lab = lambda w_, s_: None; c = [0]
    def slow(w_, s_): c[0] += 1; time.sleep(1); return {'run': 'r1', 'sid': 9, 'u': 'x', 'auto': 1, 'est': []}
    SL._turn_auto = slow; O = []; Q = lambda: O.append(SL.poll(w, {'st': {'idle': 1}, 'sha': 'a'})); H = [threading.Thread(target=Q) for _ in range(6)]; [x.start() for x in H]; time.sleep(.3); t = time.time(); got = s['lk'].acquire(timeout=2); dt = time.time() - t; s['lk'].release() if got else 0; [x.join() for x in H]
    chk('找下一場時別人不用等、只有一條在找', dt < .2 and c[0] == 1, (dt, c)); chk('工作只派一次', sum('job' in x for x in O) == 1 and s['cur']['job']['sid'] == 9, O)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
