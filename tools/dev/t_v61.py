# V1.5.61：①唱歌「程式自己出錯」三次的，程式更新後隔一天再給一次機會 ②隔離區：版權被擋故意留著的不算「等著刪／卡住」
exec(open('/home/claude/hx2/load.py').read())
import json, time, tempfile, types, threading
from pathlib import Path
app.__dict__['PACKAGE_ROOT'] = Path(tempfile.mkdtemp()); ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
sl = app._side_module('singlab'); now = time.time(); TE = "TypeError: unsupported operand type(s) for +: 'NoneType' and 'float'"
chk('還不知道現在是哪一版：照舊（三次就不再試）', sl.a_skip({'st': 'err', 'try': 3, 'err': TE, 't': now - 2 * 86400}) is True)
sl.A_VER[0] = '1.5.61'
chk('三次都是程式自己出錯、沒記是哪一版（舊紀錄）、隔了一天 → 再試一次', sl.a_skip({'st': 'err', 'try': 3, 'err': TE, 't': now - 90000, 'nx': now - 80000}) is False)
chk('才過 3 小時 → 還不試', sl.a_skip({'st': 'err', 'try': 3, 'err': TE, 't': now - 3 * 3600}) is True)
chk('同一版已經又失敗過 → 不再試（等下一版）', sl.a_skip({'st': 'err', 'try': 4, 'err': TE, 't': now - 3 * 86400, 'ver': '1.5.61'}) is True)
chk('舊一版失敗的、隔了一天 → 再試', sl.a_skip({'st': 'err', 'try': 4, 'err': TE, 't': now - 3 * 86400, 'ver': '1.5.50'}) is False)
chk('不是程式的錯（例如下載不到）三次 → 照舊不再試', sl.a_skip({'st': 'err', 'try': 3, 'err': '被 YouTube 擋下來', 't': now - 5 * 86400}) is True)
chk('做完的、沒有歌的：照舊跳過', sl.a_skip({'st': 'cut'}) and sl.a_skip({'st': 'done', 'try': 0}) and sl.a_skip({'st': 'none'}))
chk('還沒到下次時間：照舊先不試', sl.a_skip({'st': 'err', 'try': 1, 'nx': now + 600}) is True and sl.a_skip({'st': 'err', 'try': 1, 'nx': now - 5}) is False)
chk('沒紀錄：可以試', sl.a_skip(None) is False and sl.a_skip({}) is False)
# 失敗時會記是哪一版
W = object.__new__(app.MainWindow); W._cfg = {}; D = {}; logs = []
W._jh_load = lambda k, df: D.setdefault(k, {}); W._jh_save = lambda k: None; W._jh_S = lambda: W.__dict__.setdefault('_s', {'lk': threading.RLock()}); W._jh_log = lambda t: logs.append(t)
sl.L = lambda win: W.__dict__.setdefault('_L', {'q': []}); sl.root = lambda win: Path(tempfile.mkdtemp())
sl.auto_finish(W, {'sid': 77, 'u': 'x', 'parts': [], 'src': 'lo'}, {'ok': False, 'err': TE})
r = D['sg2done']['77']; chk('失敗：記下原因、第幾次、哪一版', r['st'] == 'err' and r['try'] == 1 and r['ver'] == app.APP_VERSION and '第 1 次' in logs[-1], r)
# 隔離區
J = W.__dict__; G1 = 1e9
items = [{'sid': 1, 'dst': 'R:\\x\\a.mp4', 'size': 10 * G1, 't': now - 7 * 86400}, {'sid': 2, 'dst': 'R:\\x\\b.mp4', 'size': 30 * G1, 't': now - 3600}, {'sid': 3, 'dst': 'D:\\x\\c.mp4', 'size': 5 * G1, 't': now - 7200}, {'sid': 4, 'dst': 'R:\\x\\d.mp4', 'size': 100 * G1, 't': now - 6.9 * 86400}]
W._yt_hold_load = lambda: {'items': items}; W.cfg = lambda k, d=None: True
W._yt_blk = lambda: {'v': {'vidA': {'sid': 1, 'why': '版權封鎖'}, 'vidD': {'sid': 4, 'why': '版權封鎖', 'st': 'skip'}}, 't': 0}
h, old = W._dkf_hold()
chk('版權被擋的 2 個（110 GB）不算等著刪：R 只剩 30 GB、D 5 GB', round(h.get('R:', 0) / G1) == 30 and round(h.get('D:', 0) / G1) == 5, h)
chk('最舊的也不看被擋的（不會再說「放了 7 天」）', old is not None and now - old < 2 * 86400, now - (old or 0))
chk('記下：故意留著 2 個 110 GB、等著刪 2 個', J.get('_dkf_keep') == (2, 110 * G1, 2), J.get('_dkf_keep'))
W._yt_blk = lambda: {'v': {}, 't': 0}; h, old = W._dkf_hold()
chk('沒有被擋的：跟以前一樣全部算（R 140 GB、最舊 7 天）', round(h['R:'] / G1) == 140 and now - old > 6.8 * 86400 and J['_dkf_keep'][0] == 0, (h, J.get('_dkf_keep')))
W._yt_blk = lambda: (_ for _ in ()).throw(RuntimeError('x')); h, old = W._dkf_hold(); chk('讀不到被擋清單：照以前的算，不出錯', round(h['R:'] / G1) == 140)
W.cfg = lambda k, d=None: False; chk('沒開自動刪：不當成空間（照舊）', W._dkf_hold() == ({}, None))
print('全部通過' if ok else '有失敗')
