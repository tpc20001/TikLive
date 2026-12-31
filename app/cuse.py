"""💽 C 槽都是什麼在佔（V1.6.66，使用者 01/01 01:16）.

使用者：「C 槽 TikLive 做的，跟原本 Windows 本身吃掉的去做對比，占的總比是多少？然後我再去想需不需要把硬碟對調。」
只讀：半天算一次，慢慢掃（1060 忙就更慢），只記分類和大小，不記檔名. 結果在「緊急處理」最上面和紀錄檔.
"""
import json, os, shutil, sys, threading, time
from pathlib import Path

GAP = 12 * 3600
TL = {'rec': '🎬 正在錄的', 'wait': '⏳ 等轉檔的', 'ssd': '🎞 轉好、等搬走的和其他錄影暫存', 'aud': '🎙 錄音暫存', 'thumb': '🖼 預覽圖、每 2 秒的圖', 'edit': '✂ 剪輯、精彩片段暫存', 'db': '🗄 資料庫', 'set': '⚙ 分析資料、設定（含看動作、搜尋）', 'log': '📋 紀錄', 'tool': '🧰 程式本身、AI 元件', 'oth': '其他'}
WN = {'windows': 'Windows', 'users': '使用者資料夾（桌面、下載、各程式的資料）', 'program files': '安裝的程式', 'program files (x86)': '安裝的程式', 'programdata': '程式的共用資料'}
SYS = {'pagefile.sys': 'Windows 虛擬記憶體', 'swapfile.sys': 'Windows 虛擬記憶體', 'hiberfil.sys': 'Windows 休眠檔'}


def G(win): return sys.modules[type(win.__dict__.get('_w') or win).__module__].__dict__
def path(g): return Path(g['PACKAGE_ROOT']) / '_DB_SSD' / 'cuse.json'


def _size(win, p, skip=(), f=None):
    """一個資料夾全部多大. 每 500 個檔休息一下；f(路徑, 大小) 要分類時用. 連結不跟過去."""
    S = [str(p)]; n = t = 0; g = G(win)
    while S:
        try: it = list(os.scandir(S.pop()))
        except OSError: continue
        for e in it:
            try:
                if e.is_symlink() or getattr(e, 'is_junction', bool)(): continue
                if e.is_dir(follow_symlinks=False):
                    if os.path.normcase(e.path) not in skip: S.append(e.path)
                    continue
                z = e.stat(follow_symlinks=False).st_size
            except OSError: continue
            t += z; n += 1
            if f: f(e.path, z)
            if n % 500 == 0:
                if g['_app_closing'](): raise RuntimeError('程式要關了')
                try: b = win._busy_guard(ignore_c=True)[0]
                except Exception: b = False
                time.sleep(0.5 if b else 0.03)
    return t


def scan(win, root=None):
    g = G(win); R = Path(g['PACKAGE_ROOT']); C = {}; W = {}; t0 = time.time(); nc = os.path.normcase
    def add(D, k, v): D[k] = D.get(k, 0) + v
    root = str(root or R.anchor or R); du = shutil.disk_usage(root)
    try: act = {nc(str(x)) for x in win._active_rec_dirs()}
    except Exception: act = set()
    q = g['_merge_queue'](); wt = {nc(str(x)) for x in list(q.get('waiting') or []) + [y for y in g['_mq_act_t'](q) if y]}
    db = Path(str(g['DB_PATH'])).name.lower()
    def ssd(p, z): d = nc(os.path.dirname(p)); up = {d, os.path.dirname(d)}; add(C, 'rec' if up & act else 'wait' if up & wt and p.lower().endswith('.flv') else 'ssd', z)
    def dbs(p, z): add(C, 'db' if os.path.basename(p).lower().startswith(db) else 'set', z)
    def edt(p, z): add(C, 'thumb' if '_thumbs' in p else 'edit', z)
    top = {getattr(win, 'SSD_DIRNAME', '').lower(): ssd, '_db_ssd': dbs, '_edit_ssd': edt}; one = {'_audio_ssd': 'aud', '_clip_ssd': 'edit', '_split_ssd': 'edit', '_snap_ssd': 'thumb', 'log': 'log', 'tools': 'tool', 'app': 'tool', '_internal': 'tool', '_internal_old': 'tool', 'ffmpeg_gpu': 'tool', 'update': 'tool', '更新包': 'tool', 'gift_fx': 'tool'}
    for e in os.scandir(R):
        k = e.name.lower()
        if e.is_symlink(): continue
        if not e.is_dir(follow_symlinks=False): dbs(e.path, e.stat().st_size) if k.startswith(db) else add(C, 'tool', e.stat().st_size); continue
        if k in top: _size(win, e.path, f=top[k])
        else: add(C, one.get(k, 'oth'), _size(win, e.path, f=None))
    for e in os.scandir(root):
        k = e.name.lower()
        try:
            if e.is_symlink() or getattr(e, 'is_junction', bool)() or nc(e.path) == nc(str(R)): continue
            if e.is_dir(follow_symlinks=False): add(W, WN.get(k, '其他資料夾'), _size(win, e.path, skip={nc(str(R))}))
            else: add(W, SYS.get(k, '其他資料夾'), e.stat(follow_symlinks=False).st_size)
        except OSError: continue
    used = shutil.disk_usage(root).used; tl = sum(C.values()); rest = max(0, used - tl); ur = rest - sum(W.values())
    if ur > 0: W['讀不到的（還原點、系統保留）'] = ur
    r = {'t': time.time(), 's': round(time.time() - t0), 'total': du.total, 'used': used, 'free': du.total - used, 'tl': tl, 'rest': rest, 'c': C, 'w': W}
    p = path(g); p.parent.mkdir(parents=True, exist_ok=True); x = p.with_suffix('.tmp'); x.write_text(json.dumps(r, ensure_ascii=False), encoding='utf-8'); os.replace(x, p)
    win.__dict__['_cuse'] = r; win._wd_log(line(r)); return r


def last(win):
    d = win.__dict__
    if '_cuse' not in d:
        try: d['_cuse'] = json.loads(path(G(win)).read_text(encoding='utf-8'))
        except Exception: d['_cuse'] = None
    return d['_cuse']


def rows(r):
    s = lambda D, f: [[f(k), v, round(v * 100 / max(1, r['total']), 1)] for k, v in sorted(D.items(), key=lambda z: -z[1]) if v > 5e7]
    return s(r['c'], lambda k: TL.get(k, k)), s(r['w'], lambda k: k)


def line(r):
    a, b = rows(r); gb = lambda v: f'{v / 1e9:.0f} GB'; pc = lambda v: f"{v * 100 / max(1, r['total']):.0f}%"; j = lambda L: '、'.join(f'{k} {gb(v)}' for k, v, _p in L)
    return f"💽 C 槽都是什麼在佔（共 {gb(r['total'])}、剩 {gb(r['free'])}）：TikLive {gb(r['tl'])}（{pc(r['tl'])}）＝{j(a)}；Windows 和其他程式 {gb(r['rest'])}（{pc(r['rest'])}）＝{j(b)}"


def info(win):
    r = last(win); d = win.__dict__
    if not r: return {'busy': bool(d.get('_cuse_b'))}
    a, b = rows(r); return dict({k: r[k] for k in ('t', 'total', 'used', 'free', 'tl', 'rest')}, a=a, b=b, busy=bool(d.get('_cuse_b')))


def go(win):
    d = win.__dict__
    if d.get('_cuse_b'): return {'ok': True, 'message': '已經在算了'}
    d['_cuse_b'] = 1; d['_cuse_n'] = time.time()
    def w():
        try: scan(win)
        except Exception as ex: win._wd_log(f'💽 C 槽盤點沒做完（{type(ex).__name__}）')
        finally: d['_cuse_b'] = 0
    threading.Thread(target=w, name='TikLiveCUse', daemon=True).start(); return {'ok': True, 'message': '開始算了，大約幾分鐘（慢慢掃，不影響錄影）'}


def tick(win):
    """每分鐘（_anom_tick）：1060 半天算一次."""
    d = win.__dict__; now = time.time()
    if win._hlp_role() or d.get('_cuse_b') or now - float(getattr(win, '_t_started', 0) or 0) < 300 or now - float(d.get('_cuse_n') or 0) < 3600: return
    if now - float((last(win) or {}).get('t') or 0) > GAP: go(win)
