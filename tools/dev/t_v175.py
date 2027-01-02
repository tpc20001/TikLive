# 🗄 零碎檔案放哪一槽：真的搬檔、斷掉、碟不見、內容不對、播放位置、錄音檔、剪輯專案、借用空間選槽
exec(open('/home/claude/hx2/load.py').read())
import json, os, shutil, tempfile, threading, time, types
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:500], flush=True)
SM = app._side_module; SH = SM('sidehdd'); LA = SM('lendauto'); print('測的是', SH.__file__)
T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = str(T / 'p'); (T / 'p' / '_DB_SSD' / 'jh').mkdir(parents=True); R = T / 'R'; F_ = T / 'F'; F_.mkdir(); LIB = R / 'lib'; LIB.mkdir(parents=True); app.LOG_DIR = T / 'log'; app.LOG_DIR.mkdir()
SH.vol = lambda d: T / d[0]; SH.KEEP = 0; SH.MAXR = 1e12; LG = []; HOLD = ['']
w0_ = SH.work
def WK(win):                                                                   # 真的程式都在背景那條線跑
    o = []; t = threading.Thread(target=lambda: o.append(w0_(win))); t.start(); t.join(); return o[0] if o else None
class W(app.MainWindow): __module__ = 'app'
w = object.__new__(W); w._hlp_role = lambda: False; w._lib_root = lambda: LIB; w.video_root = lambda: LIB; w._wd_log = LG.append; w._cg2_level = lambda: 0; w._busy_guard = lambda ignore_c=False: (bool(HOLD[0]), HOLD[0]); w._jh_thumb = lambda i: None; w._stt_busy = lambda: set(); w._web_mi_cache = None; w._lib_v2 = lambda: True
CD = [{'d': 'D:', 'kind': 'HDD', 'free': 9e11, 'total': 1e12, 'busy': 0}, {'d': 'F:', 'kind': 'HDD', 'free': 4e12, 'total': 5e12, 'busy': 0}]; w._lend_info = lambda: {'cand': CD}
app.QApplication._i._tlm_window = w; app._io_background = lambda on: None; SM('sched')._held = lambda *a: False; SM('sched').me = lambda x: '1060'; SM('sched').cfg = lambda x: {}
now = time.time(); old = now - 40 * 86400
def mkf(p, n, t=old): p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(os.urandom(n)); os.utime(p, (t, t)); return p
items = {}
def clip(i, k, n=3_000_000, t=old, **kw): f = mkf(LIB / 'TikLive_精華' / 'a_@a' / f's_{i}' / f'{i}.mp4', n, t); items[i] = dict({'id': i, 'k': k, 'f': str(f), 'made': t, 'sz': n, 'u': 'a', 'sid': 1}, **kw); return f
c1 = clip('d1', 'dance'); c2 = clip('d2', 'dance'); cn = clip('d3', 'dance', t=now - 3600); cs = clip('s1', 'sing'); cg = clip('g1', 'gift'); items['y1'] = {'id': 'y1', 'k': 'dance', 'f': 'yt:abc', 'made': old}
def put(): (T / 'p/_DB_SSD/jh/items.json').write_text(json.dumps(items)); w._jh_S()['items'] = None
put(); big = mkf(LIB / 'CAT' / 'x.mp4', 5000)
# 1 沒選：照舊
chk('沒選硬碟：什麼都不做、剪輯的地方不變', SH.tick(w) is None and not SH.st(w)['run'] and len(w._edit_roots()) == 2 and len(w._split_roots()) == 2 and SH.act(w) is None and SH.hold(w) == '')
I = SH.info(w); chk('列出硬碟，預設全部沒勾', [x['d'] for x in I['cand']] == ['D:', 'F:'] and not I['d'] and not any(k[3] for k in I['K']), I)
chk('沒選硬碟不能先勾；不認得的槽不行', not w._emg_set('side_k', 'dance:1')['ok'] and not w._emg_set('side_d', 'C:')['ok'])
r = w._emg_set('side_d', 'F:'); t0 = time.time()
while not SH.cfg(w).get('d') and time.time() - t0 < 5: time.sleep(.02)
chk('選 F：只建自己的資料夾、放記號', r['ok'] and sorted(x.name for x in F_.iterdir()) == [SH.BOX] and SH.up(w, True) and len(w._edit_roots()) == 3, r)
w._emg_set('side_k', 'dance:1'); SH.work(w); chk('只勾跳舞、沒按搬舊的 → 以前的不動', c1.exists() and c2.exists())
chk('沒算過不能按搬以前的', not w._emg_set('side_old', True)['ok']); SH._count(w); n = SH.info(w)['cnt']; chk('先寫幾個、幾 GB（剛做的那支不算）', n['n'] == 2 and n['b'] == 6_000_000, n)
h1 = c1.read_bytes(); w._emg_set('side_old', True)
# 2 忙、有人在看 → 停
HOLD[0] = '硬碟忙'; chk('忙就不搬', SH.work(w) == 0 and '硬碟忙' in SH.info(w)['why'] and c1.exists()); HOLD[0] = ''; w._media_t = time.time(); chk('你在看影片就不搬', SH.work(w) == 0 and '看影片' in SH.info(w)['why']); w._media_t = 0
# 3 複製壞掉
tc = app._thr_copy
def bad(src, dst, **k): tc(src, dst, **k); b = bytearray(dst.read_bytes()); b[len(b) // 2 + 10] ^= 255; dst.write_bytes(b)
app._thr_copy = bad; SH.work(w); chk('複製過去內容不一樣 → 原檔、紀錄都不動，壞的那份刪掉', c1.exists() and c2.exists() and w._jh_path('d1') == c1 and not list(F_.rglob('*.mp4')), list(F_.rglob('*'))); SH.st(w)['bad'].clear()
# 4 存不進去
sv = w._jh_save; app._thr_copy = tc; w._jh_save = lambda k: None
try: SH.work(w); e = 0
except RuntimeError: e = 1
chk('清單存不進去 → 原檔留著、指回原本', e and c1.exists() and w._jh_path('d1') == c1); del w._jh_save
# 5 中途碟不見
def gone(src, dst, **k): shutil.move(str(F_), str(T / 'F_off')); raise OSError('no disk')
app._thr_copy = gone
for p in (F_ / SH.BOX).rglob('*.mp4'): p.unlink()
SH.work(w); chk('搬到一半碟不見 → 停、原檔都在、不記成壞掉', c1.exists() and c2.exists() and '不見' in SH.st(w)['why'] and not SH.st(w)['bad'], SH.st(w)); app._thr_copy = tc
SH.tick(w); t0 = time.time()
while SH.st(w)['run'] and time.time() - t0 < 5: time.sleep(.02)
chk('碟不在：不會自己亂建資料夾', not F_.exists() and '找不到' in SH.st(w)['why'] and SH.info(w)['ok'] is False, SH.st(w)); F_.mkdir(); chk('插了別顆、同一個槽號 → 不會寫進去', SH.work(w) == 0 and not list(F_.iterdir())); F_.rmdir(); shutil.move(str(T / 'F_off'), str(F_)); SH.st(w)['up'] = None
# 6 真的搬
d2del = []; SH.work(w); N = json.loads((T / 'p/_DB_SSD/jh/items.json').read_text()); p1 = w._jh_path('d1')
chk('搬好：清單改指過去、內容一樣、原檔刪了、剛做的和別類不動', p1 and str(p1).startswith(str(F_)) and p1.read_bytes() == h1 and not c1.exists() and not c2.exists() and N['d1']['f'] == str(p1) and cn.exists() and cs.exists() and cg.exists() and big.exists(), (p1, N))
SE = []; w._web_send_file = lambda s, p, t, **k: SE.append(Path(p)); w._jh_path('d1'); chk('空的場次資料夾收掉', not c1.parent.exists() and cn.parent.exists())
w._jh_S()['items']['d1']; shutil.move(str(F_), str(T / 'F_off')); SH.st(w)['up'] = None; w._jh_brn = {}; w.__dict__['_jh_cfgx'] = 1
chk('碟不在：看不到，但是紀錄還在、不當成壞掉', w._jh_path('d1') is None and SH.down(w, p1) and not SH.down(w, cn) and json.loads((T / 'p/_DB_SSD/jh/items.json').read_text())['d1']['f'] == str(p1)); S0 = SM('vecs').brwait; SM('vecs').brwait = lambda a, b: False; SM('sched').off = lambda *a: ''
L = [x['id'] for x in w._jh_brain_todo()]; chk('碟不在：AI 先不排那幾支', 'd1' not in L and 'd3' in L, L); shutil.move(str(T / 'F_off'), str(F_)); SH.st(w)['up'] = None; chk('插回去又看得到', w._jh_path('d1') == p1 and 'd1' in [x['id'] for x in w._jh_brain_todo()]); chk('AI 還沒看過的新片段先留在 R', not any(z['id'] == 'd4' for z in (clip('d4', 'dance', t=now - 5 * 86400), items.update({k: v for k, v in json.loads((T / 'p/_DB_SSD/jh/items.json').read_text()).items()}), put(), SH.cands(w, 'dance', True))[3]))
w._jh_brn = {'d4': {}}; chk('看過了就可以搬', any(z['id'] == 'd4' for z in SH.cands(w, 'dance', True)))
# 7 錄音檔
AJ = LIB / 'ALL_JSON'; AJ.mkdir(); a = mkf(LIB / 'ALL_M4A' / 'n_1.m4a', 200000); ha = a.read_bytes(); (AJ / 'n_1.json').write_text(json.dumps({'session_id': 7, 'username': 'u', 'kind': 'audio', 'base': 'n_1', 'audio_file': 'ALL_M4A/n_1.m4a', 'audio_files': ['ALL_M4A/n_1.m4a']}))
b_ = mkf(LIB / 'ALL_M4A' / 'n_2.m4a', 1000); (AJ / 'n_2.json').write_text(json.dumps({'session_id': 8, 'username': 'u', 'kind': 'audio', 'audio_files': ['ALL_M4A/n_2.m4a']})); ST = {'bq2': [{'sid': 8}]}; app._stt_state = lambda: ST
w._emg_set('side_k', 'm4a:1'); w._emg_set('side_k', 'dance:0'); WK(w); q = w._lib_audio_files(7); chk('錄音檔搬過去、還找得到、聽得到同一個', len(q) == 1 and str(q[0][0]).startswith(str(F_)) and q[0][0].read_bytes() == ha and not a.exists(), q); chk('在等轉字幕的先不搬', b_.exists() and w._lib_audio_files(8)[0][0] == b_)
w._cat_of = lambda: {}; w._cats = lambda: []; w._web_db = lambda s: []; w._lib_json_migrate = lambda: 0; w._cat_folder = lambda u: ''; w._lib_default_cat = lambda: ''; REC = threading.Thread(target=w._cats_reconcile); REC.start(); REC.join(); chk('影片庫分類整理不會把它搬回來', w._lib_audio_files(7)[0][0] == q[0][0] and q[0][0].exists() and not a.exists())
chk('刪除整位主播也找得到那顆（只多自己的資料夾）', str((F_ / SH.BOX).resolve()) in [str(x) for x in (setattr(w, '_video_roots', lambda: [LIB]), setattr(w, '_audio_roots', lambda: []), w._purge_roots())[2]])
# 8 剪輯專案
d = LIB / 'ALL_EDIT' / 'x_#00007_e20261101_010101'; m1 = mkf(d / 'a.mp4', 50000); hm = m1.read_bytes(); mkf(d / 'project.json', 1); (d / 'project.json').write_text(json.dumps({'name': 'P', 't': 1, 'files': [{'f': 'a.mp4', 'i': 1}]})); os.utime(d / 'project.json', (old, old)); new = LIB / 'ALL_EDIT' / 'y_#00007_e20261102_010101'; mkf(new / 'b.mp4', 10, now)
import hashlib; w._fxh_S()['fav'] = {'e' + hashlib.md5(f'edit|{m1}'.encode()).hexdigest()[:14]}
w._emg_set('side_k', 'edit:1'); WK(w); P = w._edit_scan(fresh=True)[7]; f = w._edit_file('e20261101_010101', 'a.mp4'); chk('剪輯專案整個搬過去，程式照樣找得到', f and str(f).startswith(str(F_)) and f.read_bytes() == hm and not d.exists() and len(P) == 2 and new.exists(), (f, P)); chk('收藏的星號跟著', 'e' + hashlib.md5(f'edit|{f}'.encode()).hexdigest()[:14] in w._fxh_fav())
# 9 正在播放刪不掉
rm = SH._rm; SH._rm = lambda p: False if p.suffix == '.mp4' and str(p).startswith(str(R)) else rm(p); w._emg_set('side_k', 'sing:1'); hs = cs.read_bytes(); WK(w); chk('正在播放刪不掉 → 清單已經指過去、原檔先留著', cs.exists() and str(w._jh_path('s1')).startswith(str(F_)) and len(SH.cfg(w)['left']) == 1); SH._rm = rm; WK(w); chk('下次再刪', not cs.exists() and w._jh_path('s1').read_bytes() == hs and not SH.cfg(w)['left'])
chk('放過東西以後不能換別顆；「不放了」只是不再搬', not w._emg_set('side_d', 'D:')['ok'] and w._emg_set('side_d', 'off')['ok'] and SH.cfg(w)['d'] == 'F:' and not any(SH.info(w)['K'][i][3] for i in range(6)))
# 9b 版權被擋、留著的原檔
HD = LIB / w.YT_HOLD_NAME; k1 = mkf(HD / '#00011__a.mp4', 90000); k2 = mkf(HD / '#00012__b.mp4', 80000); k3 = mkf(HD / '#00013__c.mp4', 70000); hk = k1.read_bytes(); HS = {'items': [{'src': str(LIB / 'o' / 'a.mp4'), 'dst': str(k1), 'sid': 11, 'size': 90000, 't': old}, {'src': '', 'dst': str(k2), 'sid': 12, 'size': 80000, 't': old}, {'src': '', 'dst': str(k3), 'sid': 13, 'size': 70000, 't': now}]}
w._yt_hold_load = lambda: json.loads(json.dumps(HS)); sv_ = [1]
def ysv(n, d):
    if sv_[0]: HS.clear(); HS.update(json.loads(json.dumps(d)))
w._yt_save = ysv; w._yt_blk = lambda: {'v': {'v1': {'sid': 11}, 'v3': {'sid': 13}}}; SH._save(w, on={'blk': True}, old=1); SH.st(w)['q'] = {}; sv_[0] = 0
try: WK(w)
except RuntimeError: pass
chk('隔離區清單存不進去 → 原檔留著', k1.exists() and HS['items'][0]['dst'] == str(k1)); sv_[0] = 1; SH.st(w)['q'] = {}; SH.st(w)['bad'].clear(); WK(w); q1 = Path(HS['items'][0]['dst'])
chk('版權被擋的搬過去、清單跟著改；等著刪的和剛放的不動', str(q1).startswith(str(F_)) and q1.parent.name == w.YT_HOLD_NAME and q1.read_bytes() == hk and not k1.exists() and k2.exists() and k3.exists() and HS['items'][1]['dst'] == str(k2), HS); chk('不會再搬一次', not [z for z in SH.cands(w, 'blk', True) if z['src'] == q1])
YS = {'lock': threading.Lock()}; w._yt_state = lambda: YS; shutil.move(str(F_), str(T / 'F_off')); SH.st(w)['up'] = None; r = w._yt_hold_purge(old + 1); chk('碟沒接著時清隔離區：那筆紀錄留著', any(x['dst'] == str(q1) for x in HS['items']) and not k2.exists(), (r, HS)); r = w._yt_hold_restore(); chk('碟沒接著時反悔：紀錄也留著', any(x['dst'] == str(q1) for x in HS['items']), r); shutil.move(str(T / 'F_off'), str(F_)); SH.st(w)['up'] = None
SH._save(w, on={}, old=0)
# 10 借用空間
U = []; w._ssd_root = lambda: T; w._ovf_set_dir = lambda: ''; w._ssd_free = lambda: 50 * LA.GB; w._lend_use = U.append; w._ovf_st = lambda: {}
LA.tick(w); chk('沒改過：照舊借 D', U == ['D:'] and LA.info(w)['d'] == 'D', U); w._emg_set('lendd', 'F:'); LA.tick(w); chk('選了 F 就借 F，開關不變', U[-1] == 'F:' and LA.info(w) == {'on': True, 'at': 120, 'd': 'F'}, (U, LA.info(w))); CD.pop(); LA.tick(w); chk('F 不在：照舊借 D', U[-1] == 'D:', U); chk('不能借 C', not w._emg_set('lendd', 'C:')['ok'])
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
