"""🗄 零碎檔案放哪一槽（使用者 01/02 21:42：要在 1060 裝一顆 2.5 吋、比較慢的硬碟當備份）.

使用者：「把跳舞的那些剪輯的精華、小檔案…去二點五寸那一顆…R 因為速度比較快，可以去處理 AI 的對接…那顆當備份，偶爾才會去調資料去看」「我在那個頁面就可以直接設定哪一個槽」.
沒選硬碟＝完全照舊. 選了以後：新的照樣先做在 R，放幾天（剛做好的最常看）才慢慢搬過去；以前的要他自己按. 要傳 YouTube 的 MP4 原檔一律不搬.
搬法：複製 → 比大小、抽三段比內容 → 改紀錄、讀回來確認 → 才刪原本的. 一次一個，有人在看、在錄影忙、在搬影片進 R 就停. 碟不見：什麼都不做，紀錄不動，檔留在原地.
"""
import hashlib, json, os, shutil, sys, threading, time
from pathlib import Path

GB = 1024 ** 3
KEEP = 50 * GB                                                                  # 那顆至少留 50 GB
MAXR = 25e6                                                                     # 一秒最多 25 MB（再慢的共用上限照樣算）
BOX = 'TikLive_零碎檔案'; MARK = '.tiklive_side.json'
KINDS = (('dance', '💃 跳舞精華', 3), ('sing', '🎤 唱歌精華', 3), ('other', '🎁 禮物和其他精華', 3), ('edit', '✂ 剪輯成品（初剪、批量剪輯）', 3), ('m4a', '🎙 錄音檔（M4A）', 14), ('blk', '🚫 版權被擋、留著的原檔', 3))      # 代號、名字、做好幾天以後才搬（M4A 要先讓字幕、聽唱歌用完）
LAB = {k: n for k, n, _ in KINDS}; AGE = {k: d for k, _n, d in KINDS}


def G(win): return sys.modules[type(win.__dict__.get('_w') or win).__module__].__dict__
def _p(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'side_hdd.json'
def vol(d): return Path(str(d) + '\\')                                          # 'F:' → F:\
def drv(p): return str(Path(str(p)).drive).upper()[:2]


def st(win):
    a = G(win)['QApplication'].instance(); s = getattr(a, '_tlm_side', None)
    if s is None:
        s = {'lk': threading.Lock(), 'run': False, 'cur': None, 'why': '', 'n': 0, 'b': 0, 'cnt': None}
        try: a._tlm_side = s
        except Exception: pass
    return s


def cfg(win):
    """設定（記在記憶體；改的時候才寫檔）."""
    d = win.__dict__; c = d.get('_sidec')
    if c is None:
        try: c = json.loads(_p(win).read_text(encoding='utf-8'))
        except Exception: c = {}
        d['_sidec'] = c = c if isinstance(c, dict) else {}
    return c


def _save(win, **kw):
    with st(win)['lk']:
        c = dict(cfg(win), **kw); p = _p(win); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp')
        t.write_text(json.dumps(c, ensure_ascii=False), encoding='utf-8'); os.replace(t, p); win.__dict__['_sidec'] = c


def box(win):
    d = cfg(win).get('d'); return vol(d) / BOX if d else None


def up(win, fresh=False):
    """那顆硬碟在不在、是不是同一顆（看自己放的記號）. 10 秒內用上次的."""
    b = box(win); s = st(win); c = s.get('up')
    if b is None: return False
    if c and not fresh and c[0] == str(b) and time.time() - c[1] < 10: return c[2]
    try: ok = json.loads((b / MARK).read_text(encoding='utf-8')).get('id') == cfg(win).get('id')
    except Exception: ok = False
    s['up'] = (str(b), time.time(), ok); return ok


def down(win, f):
    """這個檔放在那顆硬碟、可是那顆現在不在 → 不是檔案不見，先不要記成壞掉."""
    b = box(win)
    try: return bool(b and f and str(f).lower().startswith(str(b).lower()) and not up(win))
    except Exception: return False


def roots(win, k):
    """剪輯成品多一個地方可以找（接在原本兩個後面，所以原本的 [0]、[1] 不變）."""
    try:
        b = box(win); return [b / {'edit': win.EDIT_LIB, 'split': win.SPLIT_LIB}[k]] if b else []
    except Exception: return []


# ---------- 設定 ----------
def sets(win, k, v):
    """緊急處理頁的按鈕（要密碼）. 這裡在畫面那條線：只看記憶體，碰硬碟的丟到背景."""
    s = st(win); c = cfg(win)
    if k == 'side_d':
        v = str(v or '').upper()[:2]
        if v in ('', 'OF'):
            if c.get('used'): _save(win, on={}, old=0); return {'ok': True, 'message': f"{c['d'][0]} 槽已經放了東西，所以還留著給你看；每一類都關掉了，之後不會再搬"}
            _save(win, d='', on={}, old=0); s['cnt'] = None; return {'ok': True, 'message': '不放了，照原本的'}
        x = next((z for z in s.get('cand') or [] if z['d'] == v), None)
        if not x: return {'ok': False, 'message': f'{v or "這個"} 不能選（要是這台電腦的硬碟，不能是 C 槽、影片庫、資料庫那顆）'}
        if c.get('d') and c['d'] != v and c.get('used'): return {'ok': False, 'message': f"{c['d'][0]} 槽已經放了東西，不能直接換別顆（換了舊的會找不到）"}
        threading.Thread(target=_init, args=(win, v), name='TikLiveSideInit', daemon=True).start(); return {'ok': True, 'message': f'設定中：用 {v[0]} 槽放。接著勾要放哪幾類'}
    if not c.get('d'): return {'ok': False, 'message': '先選一顆硬碟'}
    if k == 'side_k':
        i, _, o = str(v).partition(':')
        if i not in LAB: return {'ok': False, 'message': '不認得'}
        on = dict(c.get('on') or {}); t = dict(c.get('t') or {}); on[i] = o == '1'
        if on[i]: t[i] = time.time()
        _save(win, on=on, t=t); s['cnt'] = None; s['q'] = {}; s['nx'] = 0; return {'ok': True, 'message': f'{LAB[i]}：' + (f'之後新做的，放 {AGE[i]} 天以後慢慢搬到 {c["d"][0]} 槽' if on[i] else '不搬了（已經搬過去的照樣看得到）')}
    if k == 'side_cnt':
        if not s.get('cing'): s['cing'] = True; threading.Thread(target=_count, args=(win,), name='TikLiveSideCount', daemon=True).start()
        return {'ok': True, 'message': '在算了，等一下就有'}
    if k == 'side_old':
        o = bool(v) and str(v) != '0'; n = s.get('cnt')
        if o and not (n and time.time() - n['t'] < 3600): return {'ok': False, 'message': '先按「算一下有多少」'}
        _save(win, old=1 if o else 0); s['q'] = {}; s['nx'] = 0; return {'ok': True, 'message': '以前的也會慢慢搬（一次一個，你在看影片或電腦忙就停）' if o else '以前的先不搬，做到一半的那個會做完'}
    return {'ok': False, 'message': '不認得'}


def _init(win, d):
    """在那顆建自己的資料夾、放一個記號（以後靠它認是不是同一顆）."""
    b = vol(d) / BOX; m = b / MARK
    try:
        b.mkdir(parents=True, exist_ok=True)
        try: i = str(json.loads(m.read_text(encoding='utf-8'))['id'])           # 以前用過的：接回去
        except Exception: i = hashlib.md5(f'{time.time()}{d}{os.getpid()}'.encode()).hexdigest()[:12]; m.write_text(json.dumps({'id': i, 'app': 'TikLive'}), encoding='utf-8')
        _save(win, d=d, id=i); st(win)['up'] = None; st(win)['why'] = ''; win._wd_log(f'🗄 零碎檔案：選了 {d[0]} 槽')
    except Exception as ex: st(win)['why'] = f'{d[0]} 槽寫不進去（{type(ex).__name__}）'; win._wd_log(f'🗄 零碎檔案：{d[0]} 槽寫不進去（{type(ex).__name__}）')


def info(win):
    """緊急處理頁（背景那條線叫的）."""
    s = st(win); c = cfg(win); b = box(win)
    if time.time() - float(s.get('cand_t') or 0) > 15:
        s['cand_t'] = time.time()
        try: s['cand'] = [{'d': x['d'], 'kind': x['kind'], 'free': x['free'], 'total': x['total'], 'busy': x['busy']} for x in win._lend_info()['cand']]
        except Exception: pass
    n = s.get('cnt'); k = s.get('cur')
    return {'cand': s.get('cand') or [], 'd': c.get('d') or '', 'ok': up(win) if b else None, 'K': [[i, l, a, bool((c.get('on') or {}).get(i))] for i, l, a in KINDS], 'old': bool(c.get('old')), 'cing': bool(s.get('cing')),
            'cnt': {'R': [[LAB[i], *n['R'][i]] for i in n['R']], 'n': sum(z[0] for z in n['R'].values()), 'b': sum(z[1] for z in n['R'].values())} if n else None, 'n': int(c.get('mn') or 0), 'b': int(c.get('mb') or 0), 'cur': dict(k) if k else None, 'why': s.get('why') or ''}


# ---------- 有哪些要搬 ----------
def _under(p, r):
    try: return Path(str(p)).relative_to(r)
    except ValueError: return None


def _jhk(it): return {'dance': 'dance', 'sing': 'sing'}.get(it.get('k'), 'other')


def cands(win, i, old):
    """這一類現在可以搬的，最舊的先 → [{k, src, dst, size, …}]. 只看還在影片庫那顆的；old＝以前做的也算."""
    c = cfg(win); b = box(win); lib = Path(win._lib_root()); now = time.time(); t0 = 0 if old else float((c.get('t') or {}).get(i) or now); lim = now - AGE[i] * 86400; out = []
    if b is None: return out
    if i in ('dance', 'sing', 'other'):
        B = win._jh_brain() or {}
        for x in list((win._jh_load('items', {}) or {}).values()):
            f = str(x.get('f') or ''); m = float(x.get('made') or 0)
            if not f or f.startswith('yt:') or x.get('del') or _jhk(x) != i or not t0 <= m <= lim: continue
            if i == 'dance' and not x.get('hid') and x['id'] not in B and now - m < 30 * 86400: continue      # AI 還沒看過這一支：先留在 R 給它讀
            r = _under(f, lib)
            if r is not None: out.append({'k': i, 'id': x['id'], 'src': Path(f), 'dst': b / r, 'size': int(x.get('sz') or 0), 't': m})
    elif i == 'edit':
        for n in (win.EDIT_LIB, win.SPLIT_LIB):
            try: ds = [d for d in (lib / n).iterdir() if d.is_dir() and (n == win.SPLIT_LIB or win._EDIT_DIR_RE.search(d.name))]
            except OSError: continue
            for d in ds:
                try: F = [f for f in d.iterdir()]; T = [f.stat() for f in F]
                except OSError: continue
                if not F or any(not f.is_file() or f.name.endswith(('.part.mp4', '.tmp', '.copying')) for f in F): continue
                m = max(z.st_mtime for z in T)
                if t0 <= m <= lim: out.append({'k': i, 'src': d, 'dst': b / n / d.name, 'size': sum(z.st_size for z in T), 't': m, 'dir': 1})
    elif i == 'm4a':
        bz = set()
        try: bz = {int(j.get('sid') or 0) for j in list(G(win)['_stt_state']().get('bq2') or [])}
        except Exception: pass
        try: bz |= {int(z) for z in win._stt_busy() or ()}
        except Exception: pass
        for sid, K in list((win._lib_index() or {}).items()):
            if int(sid) in bz: continue
            for jf, p in K.get('audio') or []:
                for n in dict.fromkeys(str(z) for z in (p.get('audio_files') or ([p['audio_file']] if p.get('audio_file') else []))):
                    f = Path(n)
                    if f.is_absolute() or '..' in f.parts: continue            # 已經在那顆了
                    try: z = (lib / f).stat()
                    except OSError: continue
                    if t0 <= z.st_mtime <= lim: out.append({'k': i, 'jf': Path(jf), 'ref': n, 'src': lib / f, 'dst': b / f, 'size': z.st_size, 't': z.st_mtime})
    elif i == 'blk':                                                            # 隔離區裡 YouTube 擋住、故意留著的（V1.6.74：R 要騰空間，這些最大、很少看）
        S = {int(v.get('sid') or 0) for v in ((win._yt_blk() or {}).get('v') or {}).values()} - {0}
        with G(win)['_YTH_LOCK']: H = [dict(x) for x in win._yt_hold_load()['items']]
        for x in H:
            f = Path(str(x.get('dst') or '')); m = float(x.get('t') or now)
            if int(x.get('sid') or 0) not in S or f.parent.name.lstrip('_') != win.YT_HOLD_NAME or drv(f) != drv(lib) or _under(f, b) is not None or not t0 <= m <= lim: continue
            try: z = f.stat()
            except OSError: continue
            out.append({'k': i, 'src': f, 'dst': b / win.YT_HOLD_NAME / f.name, 'size': z.st_size, 't': m})      # 資料夾名字一樣：之後解除封鎖、自動刪、你自己清都照舊認得
    out.sort(key=lambda z: z['t']); return out


def _count(win):
    s = st(win)
    try: R = {i: (lambda L: [len(L), sum(z['size'] for z in L)])(cands(win, i, True)) for i, _l, _a in KINDS if (cfg(win).get('on') or {}).get(i)}; s['cnt'] = {'t': time.time(), 'R': R}
    except Exception as ex: s['why'] = f'算不出來（{type(ex).__name__}）'
    finally: s['cing'] = False


# ---------- 什麼時候可以搬 ----------
class Stop(Exception): pass


def hold(win):
    """現在不適合搬 → 原因；''＝可以. 只看記憶體裡的數字."""
    g = G(win); d = win.__dict__
    try:
        S_ = g['_side_module']('sched')
        if S_._held(S_.cfg(win), 'TikLive', 'side', S_.me(win)): return '效能調度按了「先停」'
    except Exception: pass
    if time.time() - float(d.get('_media_t') or 0) < 120: return '你在看影片'
    try:
        if win._cg2_level() >= 1: return 'C 槽空間吃緊'
        b = win._busy_guard()
        if b[0]: return b[1]
    except Exception: pass
    l = getattr(g['QApplication'].instance(), '_tlm_hdd_lane', None)
    if l is not None and getattr(l, 'cur', None): return '影片正在搬進影片庫'
    z = (getattr(getattr(win, 'sysmon', None), 'data', None) or {})
    if z.get('t') and time.time() - float(z['t']) < 30:
        if float(z.get('cpu') or 0) >= 80: return '電腦忙'
        D = {drv(win._lib_root())}
        if max([float(v) for k, v in (z.get('disk_busy') or {}).items() if str(k).upper()[:2] in D] or [0]) >= 70: return '影片庫那顆硬碟忙'
    return ''


def _dead(win):
    g = G(win); a = g['QApplication'].instance(); w = getattr(a, '_tlm_window', None)
    return g['_app_closing']() or (w is not None and w is not win) or not cfg(win).get('d')


def _same(a, b):
    """大小一樣，而且頭、中間、尾各 1 MB 一樣."""
    n = a.stat().st_size
    if b.stat().st_size != n: return False
    with open(a, 'rb') as x, open(b, 'rb') as y:
        for o in (0, max(0, n // 2), max(0, n - (1 << 20))):
            x.seek(o); y.seek(o)
            if x.read(1 << 20) != y.read(1 << 20): return False
    return True


def _copy(win, src, dst, s):
    """一個檔慢慢複製過去、確認一樣. 已經有一樣的就不用再複製. 中間不能搬就停著等；要停掉就丟 Stop（半截的會刪掉）."""
    g = G(win)
    try:
        if dst.is_file() and _same(src, dst): return
    except OSError: pass
    if dst.exists(): dst.unlink()                                               # 只會是自己資料夾裡、上次沒搬好的那個
    c = {'t': 0.0, 'n': 0, 't0': time.time()}
    def wait():
        c['n'] += 1; w = c['n'] * g['_IoThrottle'].get().chunk() / MAXR - (time.time() - c['t0'])
        if w > 0: time.sleep(min(w, 2))
        if time.time() - c['t'] < 2: return
        while True:
            w = hold(win); s['why'] = f'停著等：{w}' if w else ''; c['t'] = time.time()
            if not w: return
            if _dead(win): raise Stop()
            time.sleep(2); c['t0'] = time.time(); c['n'] = 0
    def prog(a, b):
        if s.get('cur'): s['cur']['pct'] = round(a * 100 / max(1, b))
    try: g['_thr_copy'](src, dst, prog=prog, stop=lambda: _dead(win), wait=wait)
    except RuntimeError as ex:
        if _dead(win): raise Stop()
        raise
    if not _same(src, dst):
        dst.unlink(); raise RuntimeError('複製過去的內容不一樣')


def _rm(p):
    """刪原本的；正在播放刪不掉就先留著，下次再刪."""
    try: p.unlink(); return True
    except FileNotFoundError: return True
    except OSError: return False


def _jh(win, L):
    """改精華清單指到新位置 → 存檔、讀回來確認 → 回可以刪原檔的."""
    S = win._jh_S(); D = []
    with S['lk']:
        I = win._jh_load('items', {})
        for z in L:
            x = I.get(z['id'])
            if x and not x.get('del') and str(x.get('f')) == str(z['src']): x['f'] = str(z['dst']); D.append(z)
            else: _rm(z['dst'])                                                 # 搬的時候你把它刪了
        win._jh_save('items')
        try: N = json.loads((win._jh_d() / 'items.json').read_text(encoding='utf-8')); ok = all(str((N.get(z['id']) or {}).get('f')) == str(z['dst']) for z in D)
        except Exception: ok = False
        if not ok:
            for z in D: I[z['id']]['f'] = str(z['src'])
            win._jh_save('items'); raise RuntimeError('精華清單存不進去')
    return D


def _m4a(win, L):
    """改那一場的錄音檔資訊（JSON）指到新位置."""
    D = []
    for z in L:
        try:
            jf = z['jf']; p = json.loads(jf.read_text(encoding='utf-8')); n = str(z['dst']); q = dict(p)
            if z['ref'] not in [str(y) for y in list(p.get('audio_files') or []) + [p.get('audio_file')]]: continue      # 中間有人改過名字
            if p.get('audio_files'): q['audio_files'] = [n if str(y) == z['ref'] else y for y in p['audio_files']]
            if str(p.get('audio_file')) == z['ref']: q['audio_file'] = n
            t = jf.with_name(jf.name + '.tmp'); t.write_text(json.dumps(q, ensure_ascii=False, indent=2), encoding='utf-8')
            if json.loads(t.read_text(encoding='utf-8')) != q: t.unlink(); continue
            os.replace(t, jf); D.append(z)
        except (OSError, ValueError): continue
    if D: win._lib_invalidate(); win._lib_index()                                # 索引先換成新的，才刪原本的（不然會有一下子找不到）
    return D


def _blk(win, L):
    """改隔離區清單指到新位置 → 存檔、讀回來確認."""
    M = {str(z['src']): z for z in L}; D = []
    with G(win)['_YTH_LOCK']:
        H = win._yt_hold_load()
        for x in H['items']:
            z = M.get(str(x.get('dst')))
            if z: x['dst'] = str(z['dst']); D.append(z)
        for z in L:
            if z not in D: _rm(z['dst'])                                        # 搬的時候已經被清掉了
        if D:
            win._yt_save('yt_hold.json', H); N = {str(x.get('dst')) for x in win._yt_hold_load()['items']}
            if not all(str(z['dst']) in N for z in D): raise RuntimeError('隔離區清單存不進去')
    return D


def _star(win, k, a, b):
    """收藏的星號是照檔案位置記的：跟著搬."""
    h = lambda p: k[0] + hashlib.md5(f'{k}|{p}'.encode('utf-8', 'replace')).hexdigest()[:14]
    F = win._fxh_fav()
    if h(a) not in F: return
    F.add(h(b)); p = Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'fxh_fav.json'; t = p.with_suffix('.tmp'); t.write_text(json.dumps({'ids': sorted(F)}), encoding='utf-8'); os.replace(t, p)


def _dir(win, z, s):
    """一個剪輯專案整個資料夾：全部複製好、都一樣，才刪原本的. 兩邊都有的時候程式本來就會合在一起看."""
    F = sorted(z['src'].iterdir(), key=lambda f: f.name == 'project.json')
    for f in F: _copy(win, f, z['dst'] / f.name, s)
    if {f.name for f in z['src'].iterdir()} != {f.name for f in F}: raise RuntimeError('搬的時候又有新的檔，下次再搬')
    k = 'split' if z['src'].parent.name == win.SPLIT_LIB else 'edit'
    for f in F:
        if f.suffix.lower() == '.mp4':
            try: _star(win, k, f, z['dst'] / f.name)
            except Exception: pass
    for f in F:
        if not _same(f, z['dst'] / f.name): raise RuntimeError('搬的時候檔案變了，下次再搬')
        _rm(f)
    try: z['src'].rmdir()
    except OSError: pass
    win.__dict__.get('_edit_sc', {}).update(t=0)


def work(win):
    """搬一批（最多 20 個或 3 GB）. 一次只有一條在跑."""
    s = st(win); c = cfg(win); BAD = s.setdefault('bad', {})
    if not up(win, True): s['why'] = f"{c['d'][0]} 槽現在找不到：先不搬，檔案留在原地"; return 0
    w = hold(win)
    if w: s['why'] = f'停著等：{w}'; return 0
    for p in list(c.get('left') or []):                                         # 上次在播放刪不掉的：確定那邊有一樣的才刪
        a, b = Path(p[0]), Path(p[1])
        try:
            if not a.exists() or _same(a, b) and _rm(a): _save(win, left=[y for y in cfg(win).get('left') or [] if y != p])
        except OSError: pass
    for i, _l, _a in KINDS:
        if not (cfg(win).get('on') or {}).get(i): continue
        L = []; tot = 0; Q = s.setdefault('q', {}); o = bool(cfg(win).get('old')); y = Q.get(i)
        if not y or y[1] != o or time.time() - y[0] > 900 or not y[2]: y = Q[i] = [time.time(), o, cands(win, i, o)]      # 清單 15 分鐘內用同一份：不要每搬一批就把整個影片庫看一遍
        G0 = [z for z in y[2] if int(BAD.get(str(z['src'])) or 0) < 3]
        if not G0: continue
        try:
            for n, z in enumerate(list(G0)):
                if n >= 20 or tot > 3e9 or n and z.get('dir') or _dead(win): break
                if shutil.disk_usage(str(box(win))).free < KEEP + z['size']: s['why'] = f"{c['d'][0]} 槽快滿了，先不搬"; break
                y[2].remove(z); s['cur'] = {'nm': LAB[i], 'n': n + 1, 'of': len(G0), 'pct': 0}
                try:
                    if z.get('dir'): _dir(win, z, s); _note(win, 1, z['size']); return 1
                    if i in ('dance', 'sing', 'other'):
                        try: win._jh_thumb(z['id'])                            # 封面先做好，之後看清單不用叫醒慢的那顆
                        except Exception: pass
                    z['size'] = z['src'].stat().st_size; _copy(win, z['src'], z['dst'], s); L.append(z); tot += z['size']
                except (OSError, RuntimeError) as ex:
                    Q.pop(i, None)                                              # 沒搬成的：下一輪重新看一次
                    if not up(win, True): s['why'] = f"{c['d'][0]} 槽不見了：先停，檔案都還在原地"; return 0
                    BAD[str(z['src'])] = int(BAD.get(str(z['src'])) or 0) + 1; s['why'] = f'有一個沒搬成（{str(ex)[:40] if isinstance(ex, RuntimeError) else type(ex).__name__}），原檔留著'
        except Stop: s['why'] = '先停'; Q.pop(i, None)
        finally: s['cur'] = None
        if not L or not up(win, True): continue
        try: D = _jh(win, L) if i in ('dance', 'sing', 'other') else _blk(win, L) if i == 'blk' else _m4a(win, L)
        except RuntimeError: Q.pop(i, None); raise
        X = [[str(z['src']), str(z['dst'])] for z in D if not _rm(z['src'])]
        if X: _save(win, left=(cfg(win).get('left') or []) + X)
        for z in D:
            if i not in ('m4a', 'blk'):
                try: z['src'].parent.rmdir()                                    # 空的才會刪掉
                except OSError: pass
        if D: _note(win, len(D), sum(z['size'] for z in D)); return len(D)
    return 0


def _note(win, n, b):
    s = st(win); c = cfg(win); _save(win, mn=int(c.get('mn') or 0) + n, mb=int(c.get('mb') or 0) + b, used=1); s['n'] += n; s['b'] += b
    if time.time() - float(s.get('lg') or 0) > 1800: win._wd_log(f"🗄 零碎檔案：搬到 {c['d'][0]} 槽 {s['n']} 個、{s['b'] / 1e9:.1f} GB"); s.update(lg=time.time(), n=0, b=0)


def tick(win):
    """每分鐘（背景）：有選硬碟、有勾，就接著搬."""
    s = st(win)
    if win._hlp_role() or s['run'] or not cfg(win).get('d') or not any((cfg(win).get('on') or {}).values()) or time.time() < float(s.get('nx') or 0): return
    s['run'] = True
    def go():
        try:
            G(win)['_io_background'](True)
            while not _dead(win) and work(win): time.sleep(5)
            if not s.get('why'): s['nx'] = time.time() + 1800                   # 沒有要搬的：半小時後再看
        except Exception as ex: s['why'] = f'出錯了（{type(ex).__name__}），原檔都留著'; s['nx'] = time.time() + 1800; win._wd_log(f"🗄 零碎檔案：出錯 {type(ex).__name__} {str(ex)[:60] if isinstance(ex, RuntimeError) else ''}")
        finally: s['cur'] = None; s['run'] = False
    threading.Thread(target=go, name='TikLiveSideHdd', daemon=True).start()


def act(win):
    """給效能調度看的一格（沒開就沒有）. 只看記憶體."""
    c = cfg(win)
    if not c.get('d') or not any((c.get('on') or {}).values()): return None
    s = st(win); k = s.get('cur'); return ('run' if k else 'idle', (k or {}).get('pct'), '' if k else (s.get('why') or '')[:30])
