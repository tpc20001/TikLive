"""🔍 整場畫面搜尋（V1.5.69，使用者 12/25：「只要是有 AI 看跳舞的，都同步做關鍵詞搜尋，不管是以前的、新的、排隊的；以前欠的都回去補齊，4080 也是」）.

AI 看跳舞時每場本來就存了畫面特徵（每 10 秒一個，從 AI 第一版就有）→ 補以前的不用重看影片、不用顯示卡，也不用再跟 YouTube 要檔案。
1060：build 把一場的特徵整理成小索引 jh/vec/<場次>.bin＋.json；tick 在背景慢慢補以前欠的（電腦忙就停），再一批一批傳給 3060。
3060：收著全部索引，搜尋時由它比對（vecq.py，用它已經有的 numpy 執行環境）。3060 還沒收齊、太舊 → 1060 自己搜最近 400 場（以前的做法）。
4080 看的場次結果也是交回 1060 存，所以走同一條路。
"""
import base64, io, json, os, re, shutil, struct, subprocess, sys, threading, time
from pathlib import Path

GAP = 2.5                                                                       # 補一場歇幾秒
PACK = 6 << 20                                                                  # 一次傳給 3060 最多這麼大
LK = threading.Lock()


def G(win): return sys.modules[type(win).__module__].__dict__
def st(win): return win.__dict__.setdefault('_vecs_st', {'lk': threading.Lock(), 'run': False})


def _js(p, o):
    p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(o, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)


def _jl(p, d):
    try: return json.loads(p.read_text(encoding='utf-8'))
    except Exception: return d


# ---------- 1060：一場 → 索引 ----------
def rmap(rng):
    """V1.6.33 一支檔案裡可以接了好幾段（中途斷線重連、下播後合成一支）→ {檔名: [(開播後起, 迄, 檔內偏移), …]}，照檔內順序.
    以前每支只記得最後一段：前面幾段的 AI 結果全部對不到時間、被丟掉（12/27 LOG：11 場裡有 3 場是接起來的）."""
    M = {}
    for ra, rb, nm, off in rng or (): M.setdefault(nm, []).append((float(ra), float(rb), float(off)))
    for L in M.values(): L.sort(key=lambda r: r[2])
    return M


def at(L, ft):
    """檔案裡第 ft 秒 → 開播後第幾秒；那一秒不在錄到的範圍 → None."""
    if not L or ft < L[0][2] - 1: return None
    r = L[0]
    for x in L[1:]:
        if ft < x[2]: break
        r = x
    t = r[0] + ft - r[2]
    return t if t <= r[1] + 2 else None if r is L[-1] else r[1]


def brbad(win, k):
    """V1.6.34 🧠 AI 看片段：這支這次沒成功. 半小時後再試，三次都不行才記成「不行」（以前那邊剛好在重開、排隊排太久，一次就永遠不看了）."""
    T = win._jh_S().setdefault('brt', {}); n = T[k] = [int((T.get(k) or [0])[0]) + 1, time.time()]
    if n[0] >= 3: win._jh_brain()[k] = {'miss': 1}; win._jh_brain_save()


def brwait(win, k): return time.time() - float((win._jh_S().get('brt') or {}).get(k, [0, 0])[1]) < 1800


def ytrg(win, url): return (win.__dict__.get('_yt_lm') or {}).get('g', {}).get(url)      # YouTube 那一部是哪幾段接起來的（只有一段的 → None）


def ytpos(win, L, t):
    """開播後第 t 秒 → (YouTube 那一部的第幾秒, 是哪一部). L＝_yt_linkmap 那一場的清單."""
    t = float(t); st = lambda y: (lambda r: r[0][0] - r[0][2] if r else float(y[0]))(ytrg(win, y[1])); y = L[0]
    for z in L:
        if st(z) <= t + 1: y = z
    r = ytrg(win, y[1])
    if not r: return max(0.0, t - float(y[0])), y
    z = next((z for z in reversed(r) if z[0] <= t + 1), r[0]); return max(0.0, z[2] + min(t, z[1]) - z[0]), y


def rgfill(win):
    """V1.6.33 已經傳上 YouTube、原檔還在的：補記它是哪幾段接起來的（只做一次，之後排上傳的時候就會記）."""
    S = st(win); d = win._jh_vec_dir()
    if S.get('rgf') or (d / '_rg1.txt').exists(): S['rgf'] = 1; return
    A = {}; n = 0; C = {}
    for x in list(win._yt_q()['items']):
        if G(win)['_app_closing'](): return
        if x.get('pfx') or x.get('rg') or x.get('L0') is None or not x.get('name'): continue
        sid = int(x['sid'])
        if sid not in C:
            try: _l, _fs, sg = win._web_replay_files(sid); C[sid] = rmap(win._hist_ranges(sid)) if len(sg) > len({g['f'] for g in sg}) else {}
            except Exception: C[sid] = {}
            time.sleep(0.01)
        r = C[sid].get(x['name']) or []
        if len(r) > 1: A[(sid, x['name'])] = [list(z) for z in r]
    if A:
        s = win._yt_state()
        with s['lock']:
            q = win._yt_q()
            for x in q['items']:
                r = A.get((int(x['sid']), x.get('name')))
                if r and not x.get('rg') and not x.get('pfx'): x['rg'] = r; n += 1
            win._yt_save('yt_queue.json', q)
        win.__dict__.get('_yt_lm', {})['t'] = 0
        for sid in {k[0] for k in A}:                                           # 從 YouTube 看的那種索引：時間也重算
            if any(str(z[0]).startswith('yt') for z in _jl(d / f'{sid}.json', {}).get('sp') or []): S.setdefault('oldy', set()).add(sid)
    d.mkdir(parents=True, exist_ok=True); (d / '_rg1.txt').write_text(str(n)); S['rgf'] = 1
    if n: win._jh_log(f'▶ YouTube 上中途斷線、接成一支的 {n} 部：補記每一段的時間，之後跳到某一刻、跟留言對時間都會準')


def spans(win, sid, F):
    """每支影片是開播後第幾秒：{檔名: ([(起, 迄, 檔內偏移), …], 是不是約略的)}. 原檔已經刪掉的：用上傳 YouTube 時記的開始時間；都沒有就照順序接起來（約略）."""
    try: RM = rmap(win._hist_ranges(sid))
    except Exception: RM = {}
    out = {}; miss = []; Q = []
    for nm, R in F.items():
        d = float(R.get('dur') or 0) or 86400.0
        if R.get('yt'): a = float(R['yt'].get('ra') or 0); out[nm] = ([(a, a + d, 0.0)], 0)
        elif nm in RM: out[nm] = (RM[nm], 0)
        else: miss.append((nm, d))
    if not miss and not any(R.get('yt') for R in F.values()): return out
    try: Q = sorted(((float(x.get('L0') or 0), Path(str(x.get('path') or '')).name, x.get('rg')) for x in win._yt_q()['items'] if int(x.get('sid') or 0) == int(sid) and not x.get('pfx')), key=lambda z: z[:2])
    except Exception: Q = []
    for nm, R in F.items():                                                     # YouTube 那種：當初上傳的原檔叫什麼（預覽圖是照原檔名放的，原檔刪了圖還在）
        if R.get('yt'):
            a = out[nm][0][0][0]; n, g = next(((n, g) for x, n, g in Q if n and abs(x - a) < 1.5), ('', None))
            if g: out[nm] = ([tuple(map(float, z)) for z in g], 0)             # V1.6.33 上傳的時候有記它是哪幾段接起來的
            if n and n not in F: out['=' + n] = out[nm]
    B = {n: (a, g) for a, n, g in Q}; miss.sort(); cur = 0.0; same = len(Q) == len(F) == len(miss)
    for i, (nm, d) in enumerate(miss):
        ap = 0; g = None
        if nm in B: a, g = B[nm]
        elif same: a, g = Q[i][0], Q[i][2]
        else: a = cur; ap = 1
        out[nm] = ([tuple(map(float, z)) for z in g] if g else [(a, a + d, 0.0)], ap); cur = a + (d if d < 86400 else 0)
    return out


def build(win, sid, A=None):
    """整理一場的索引；回有幾個畫面（0＝AI 結果裡沒有畫面特徵）."""
    sid = int(sid); A = A or win._jh_ai_load(sid); F = {k: v for k, v in ((A or {}).get('files') or {}).items() if isinstance(v, dict)}
    if not F: return 0
    SP = spans(win, sid, F); E = []; ap = 0
    for nm, R in F.items():
        e = (R.get('kf') or {}).get('e10') or {}
        try: raw = base64.b64decode(e.get('d') or '')
        except Exception: continue
        L_, a_ = SP[nm]
        for j, k in enumerate((e.get('k') or [])[:len(raw) // 1024]):
            t = at(L_, k * 10 + 5)
            if t is not None: E.append((t, raw[j * 1024:(j + 1) * 1024])); ap |= a_
    if not E: return 0
    E.sort(key=lambda r: r[0]); d = win._jh_vec_dir(); d.mkdir(parents=True, exist_ok=True)
    try: u = str((win._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or [['']])[0][0] or '')
    except Exception: u = ''
    with LK:
        tp = d / f'{sid}.bin.tmp'; tp.write_bytes(b''.join(b for _t, b in E)); os.replace(tp, d / f'{sid}.bin')
        T = [round(t, 1) for t, _b in E]; o = _jl(d / f'{sid}.json', None)
        if ap and o and len(o.get('t') or []) == len(T): T = o['t']; ap = 0      # 以前建的那份時間是準的（那時原檔還在）：留著
        _js(d / f'{sid}.json', {'t': T, 'u': u, 'g': f'{len(E)}-{int(time.time())}', 'mr': 1, 'sp': [[nm, round(a, 2), round(b, 2), round(c, 2)] for nm, (L_, _z) in SP.items() for a, b, c in L_], **({'ap': 1} if ap else {})})
    st(win).setdefault('new', set()).add(sid); return len(E)


def _oldx(j):
    """這份索引要重整理嗎：沒記檔名的（V1.5.01～68），或只記到接起來的最後一段的（V1.6.32 以前）."""
    return 'sp' not in j or not j.get('mr') and any(float(x[3] or 0) > 1 for x in j['sp'])


def _ids(d):
    try: return {int(e.name[:-5]) for e in os.scandir(d) if e.name.endswith('.json') and e.name[:-5].isdigit()}
    except OSError: return set()


def todo(win):
    """還欠的場次（新的先）；AI 結果裡沒有畫面特徵的記在 none.json，不一直重試."""
    d = win._jh_vec_dir(); a = _ids(win._jh_ai_p(0).parent); v = _ids(d); N = _jl(d / '_none.txt', []); S = st(win)
    if S.get('v3') is None:                                                     # V1.6.33 以前建的，有的沒記檔名、有的只有最後一段 → 重整理一次（不用重看，AI 的結果都還在）
        S['v3'] = 1; z = (d / '_v3.txt').exists(); S['old'] = set() if z else {i for i in v if _oldx(_jl(d / f'{i}.json', {}))}
        if not z and N: N = []; _js(d / '_none.txt', N)                         # 以前說「沒有畫面」的也再看一次
        if not S['old'] and v and not (d / '_v3.txt').exists(): (d / '_v3.txt').write_text('1')
    S['old'] |= S.pop('oldy', set()); v = v - (S['old'] & a); L = sorted(a - v - set(N), reverse=True); S.update(ai=len(a), have=len(v), none=len(set(N) & a), left=len(L), cnt_t=time.time()); return L, N


# ---------- 1060：背景補＋傳給 3060 ----------
def _busy(win):
    try:
        w = win._jh_why_not()
        if w: return w
        c = float((win.sysmon.data or {}).get('cpu') or 0)
        return f'CPU {c:.0f}%' if c >= 75 else ''
    except Exception as ex: return str(ex)[:60] or '忙'


def tick(win):
    """每分鐘（主執行緒，只看旗標）."""
    S = st(win)
    if win._hlp_role() or S['run'] or time.time() < S.get('next', 0): return
    S['run'] = True; threading.Thread(target=_work, args=(win,), name='TikLiveVec', daemon=True).start()


def _work(win):
    S = st(win); G_ = G(win); close = G_['_app_closing']
    try:
        G_['_io_background'](True)
        try: rgfill(win)
        except Exception as ex: S['err'] = f'補記時間：{type(ex).__name__}'
        L, N = todo(win); n = 0; t0 = time.time(); d = win._jh_vec_dir()
        for sid in L:
            if close() or time.time() - t0 > 900: break                         # 一輪最多 15 分鐘，下一輪接著（更新後才換得到新的做法）
            w = _busy(win); S['why'] = w
            if w: break
            if shutil.disk_usage(str(d.parent)).free < 60e9: S['why'] = '硬碟剩不到 60 GB，先不補'; break
            try: k = build(win, sid)
            except Exception as ex: k = 0; S['err'] = f'{type(ex).__name__}: {ex}'[:120]
            S['old'].discard(sid)
            if k: S['have'] += 1
            else: N.append(sid); _js(d / '_none.txt', N); S['none'] = S.get('none', 0) + 1
            S['left'] -= 1; n += 1; time.sleep(GAP)
        if not S['left'] and not S['old'] and d.is_dir() and not (d / '_v3.txt').exists(): (d / '_v3.txt').write_text('1')
        if n: win._jh_log(f"🔍 搜尋資料：補了 {n} 場以前看過的，還欠 {S['left']} 場")
        if not close(): sync(win)
        if not close() and time.time() >= S.get('ar_t', 0): ar_round(win); S['ar_t'] = time.time() + (60 if S.get('ar_left') else 3600)
        if not close(): tx_get(win)                                             # V1.5.97 3060 沒開時 1060 自己找要用的那一小塊
        S['next'] = time.time() + (50 if S.get('tx_why') and not S.get('tx_run') and not S.get('tx_next') or S['left'] or S.get('push') or S.get('ar_left') else 600)
    except Exception as ex: S['err'] = f'{type(ex).__name__}: {ex}'[:120]; S['next'] = time.time() + 300
    finally:
        try: G_['_io_background'](False)
        except Exception: pass
        S['run'] = False


def sync(win):
    """把 3060 還沒有的索引傳過去（只傳新的）."""
    S = st(win); d = win._jh_vec_dir(); S['push'] = 0
    if not win._hlp_base() or not win._hlp_ping(): return
    M = S.get('far')
    if M is None or time.time() - S.get('far_t', 0) > 3600:
        try: r = win._hlp_http('helper/veclist', data={}, timeout=30)
        except Exception: r = {}
        if not isinstance(r, dict) or not r.get('ok'): S['far'] = None; S['far_why'] = str((r or {}).get('message') or '3060 還沒更新到這一版')[:80]; return
        S['far'] = M = dict(r.get('m') or {}); S['far_t'] = time.time(); S['far_why'] = ''; S['new'] = set()
        P = [i for i in _ids(d) if M.get(str(i)) != _jl(d / f'{i}.json', {}).get('g', '0')]
    else: P = [i for i in _ids(d) if str(i) not in M or i in S.get('new', ())]
    P.sort(reverse=True); S['push'] = len(P); t0 = time.time(); i = 0
    while i < len(P) and time.time() - t0 < 600 and not G(win)['_app_closing'] ():
        B = b''; got = {}
        while i < len(P) and len(B) < PACK:
            sid = P[i]; i += 1
            with LK: J = _jl(d / f'{sid}.json', None); raw = (d / f'{sid}.bin').read_bytes() if J else b''
            if not J or len(raw) != 1024 * len(J.get('t') or []): S.setdefault('new', set()).discard(sid); continue
            h = json.dumps({'sid': sid, 'g': J.get('g', '0'), 't': J['t'], 'n': len(raw)}).encode(); B += struct.pack('<I', len(h)) + h + raw; got[str(sid)] = J.get('g', '0')
        if not B: break
        r = win._hlp_http('helper/vecput', raw=B, timeout=120)
        if not r.get('ok'): S['far_why'] = str(r.get('message') or '')[:80]; break
        M.update(got); S['push'] = len(P) - i
        for k in got: S.setdefault('new', set()).discard(int(k))
        time.sleep(1.0)


# ---------- 3060：收著、比對 ----------
def hdir(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'vec'


def h_list(win):
    if not win._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
    if not win._ai_fast_exe(): return {'ok': False, 'message': '3060 還沒有搜尋要用的執行環境'}
    M = _jl(hdir(win) / '_list.txt', {}); have = _ids(hdir(win)); return {'ok': True, 'm': {k: v for k, v in M.items() if int(k) in have}}


def h_put(win, B):
    if not win._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
    d = hdir(win); d.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(str(d)).free < 20e9: return {'ok': False, 'message': '3060 的硬碟剩不到 20 GB，搜尋資料先不收'}
    p = 0; n = 0
    with LK:
        M = _jl(d / '_list.txt', {})
        while p + 4 <= len(B):
            k = struct.unpack_from('<I', B, p)[0]; p += 4
            if k > 4 << 20 or p + k > len(B): return {'ok': False, 'message': '格式不對'}
            h = json.loads(B[p:p + k]); p += k; z = int(h['n']); sid = int(h['sid']); raw = B[p:p + z]; p += z
            if sid <= 0 or len(raw) != z or z != 1024 * len(h['t']): return {'ok': False, 'message': '大小不對'}
            tp = d / f'{sid}.bin.tmp'; tp.write_bytes(raw); os.replace(tp, d / f'{sid}.bin'); _js(d / f'{sid}.json', {'t': [float(t) for t in h['t']]}); M[str(sid)] = str(h.get('g') or '0')[:40]; n += 1
        _js(d / '_list.txt', M)
    return {'ok': True, 'n': n}


def h_text(win, q, hi=False):
    """3060：文字 → 向量；hi＝使用者正在等（搜尋）→ 這台手上的工作先停幾秒."""
    if not hi: return win._hlp_aitext(q)
    C = G(win)['_side_module']('sched'); C.srch(win, True)
    try: return win._hlp_aitext(q)
    finally: C.srch(win, False)


def h_query(win, q, top=80, lv=4, q2='', sids=None):
    C = G(win)['_side_module']('sched'); C.srch(win, True)                       # V1.5.97 使用者在等：先讓搜尋
    try: return _h_query(win, q, top, lv, q2, sids)
    finally: C.srch(win, False)


def _h_query(win, q, top, lv, q2, sids):
    """中文字 → 文字向量 → 比全部場次."""
    if not win._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
    x = win._ai_fast_exe(); d = hdir(win)
    if not x or not d.is_dir(): return {'ok': False, 'message': '沒有搜尋資料'}
    r = win._hlp_aitext(q)
    if not r.get('ok') or not r.get('v'): return {'ok': False, 'message': str(r.get('message') or '文字向量算不出來')}
    A_ = {'d': str(d), 'v': r['v'], 'top': int(top), 'lv': max(1, min(10, int(lv or 4)))}
    if q2:
        r2 = win._hlp_aitext(q2)
        if not r2.get('ok') or not r2.get('v'): return {'ok': False, 'message': str(r2.get('message') or '文字向量算不出來')}
        A_['v2'] = r2['v']
    if isinstance(sids, list): A_['sids'] = [int(x) for x in sids[:6000]]
    env = dict(os.environ, TLM_VEC_ARGS=json.dumps(A_))
    p = subprocess.run([str(x[0]), 'test', str(Path(__file__).resolve().parent / 'vecq.py')], stdin=subprocess.DEVNULL, capture_output=True, timeout=120, env=env, **G(win)['_no_window_kwargs']())
    L = [l for l in p.stdout.decode('utf-8', 'replace').splitlines() if l.startswith('{"ok"')]
    return json.loads(L[-1]) if L else {'ok': False, 'message': (p.stderr.decode('utf-8', 'replace')[-160:] or '比對沒有結果')}


# ---------- 1060：文字 → 向量（使用者 12/26：「3060 有開優先用 3060，否則用 1060，慢慢等」；跟 4080 無關） ----------
TXU = 'https://github.com/{r}/releases/download/ai-v1.0.6/TikLive_AI_V1.0.6.zip'
TXM = ('mtext.onnx', 'mvocab.txt', 'mdense.npy')
_TL = threading.Lock()


def tx_dir(win): return Path(G(win)['PACKAGE_ROOT']) / 'tools' / 'ai_txt'


def tx_exe(win):
    d = tx_dir(win); p = d / 'tlm_ai' / ('tlm_ai.exe' if os.name == 'nt' else 'tlm_ai')
    return p if (d / 'ok.txt').exists() and p.exists() else None


def tls():
    """V1.6.30 連 GitHub 用的憑證：Windows 自己的清單不一定有那一串（1060 的 LOG：CERTIFICATE_VERIFY_FAILED）→ 再加上 certifi 的，一樣完整驗證（跟雲端更新同一個做法）."""
    import ssl
    c = ssl.create_default_context()
    try: import certifi; c.load_verify_locations(cafile=certifi.where())
    except Exception: pass
    return c


class _RF(io.RawIOBase):
    """網路上的 zip 當檔案讀：只抓要的那幾段（整包 1.2 GB，裡面看影片的模型 1060 用不到）. 一次 1 MB、最快約 5 MB/s，電腦一忙就停."""
    def __init__(s, url, wait): s.u, s.w, s.p, s.r, s.rp = url, wait, 0, None, -1; s.n = 0; s.n = int(s._open(0).headers.get('Content-Range', '/0').rsplit('/', 1)[1])
    def _open(s, a):
        import urllib.request
        if s.r is not None:
            try: s.r.close()
            except Exception: pass
        s.r = urllib.request.urlopen(urllib.request.Request(s.u, headers={'User-Agent': 'TikLive', 'Range': f'bytes={a}-'}), timeout=60, context=tls()); s.rp = a
        if s.r.status != 206: raise OSError('那邊不給分段下載')
        return s.r
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, wh=0): s.p = o if wh == 0 else s.p + o if wh == 1 else s.n + o; return s.p
    def read(s, k=-1):
        k = s.n - s.p if k is None or k < 0 else min(k, s.n - s.p); out = b''
        while k > 0:
            z = min(k, 1 << 20)
            if z > 1 << 16: s.w()
            for i in range(6):
                try:
                    if s.rp != s.p or s.r is None: s._open(s.p)
                    b = s.r.read(z)
                    if not b: raise OSError('斷線')
                    break
                except Exception:
                    s.r = None
                    if i == 5: raise
                    time.sleep(3 * (i + 1))
            s.p += len(b); s.rp = s.p; k -= len(b); out += b
        return out


def tx_get(win):
    """1060：把「文字 → 向量」那一小塊準備好（一次就好；斷了下次從還沒好的那個檔接著）."""
    import zipfile
    S = st(win); d = tx_dir(win); GG = G(win)
    if not win._hlp_base() or tx_exe(win) or S.get('tx_run') or time.time() < S.get('tx_next', 0): return
    w = ar_calm(win, 'x')
    if w: S['tx_why'] = w; return
    if shutil.disk_usage(str(GG['PACKAGE_ROOT'])).free < 20e9: S['tx_why'] = '硬碟剩不到 20 GB'; return
    S['tx_run'] = True; S['tx_why'] = '下載中'
    def wait():
        time.sleep(.2)
        if time.time() - S.get('tx_ck', 0) < 2: return
        while True:
            if GG['_app_closing'](): raise OSError('程式在關')
            w = ar_calm(win, 'x'); S['tx_ck'] = time.time(); S['tx_why'] = w or '下載中'
            if not w: return
            time.sleep(5)
    def run():
        try:
            GG['_io_background'](True); z = zipfile.ZipFile(_RF(TXU.format(r=win.AI_REPO), wait))
            L = [m for m in z.infolist() if not m.is_dir() and m.filename.startswith('tlm_ai/') and '..' not in m.filename.split('/') and ('/models/' not in m.filename or m.filename.rsplit('/', 1)[1] in TXM)]
            tot = sum(m.file_size for m in L) or 1; got = 0
            if sum(m.filename.rsplit('/', 1)[1] in TXM for m in L) < 3: raise OSError('那一包裡沒有要的檔')
            for m in L:
                f = d / m.filename
                if not (f.exists() and f.stat().st_size == m.file_size):
                    f.parent.mkdir(parents=True, exist_ok=True); tp = f.with_name(f.name + '.part')
                    with z.open(m) as a, open(tp, 'wb') as b:
                        while True:
                            c = a.read(1 << 20)
                            if not c: break
                            b.write(c); got += len(c); S['tx_pct'] = round(got * 100 / tot)
                            if len(c) > 1 << 16: time.sleep(.05)
                    os.replace(tp, f)
                else: got += m.file_size
            (d / 'ok.txt').write_text('1'); S['tx_why'] = ''; win._jh_log('🔍 1060 的搜尋備用元件好了：3060 沒開也能搜')
        except Exception as ex: S['tx_why'] = f'沒下載完（{type(ex).__name__}），一小時後接著'; S['tx_next'] = time.time() + 3600
        finally:
            try: GG['_io_background'](False)
            except Exception: pass
            S['tx_run'] = False
    threading.Thread(target=run, name='TikLiveTxt', daemon=True).start()


def tx_local(win, q):
    """1060 自己算：只用處理器、最多 2 個核心、低優先權；電腦忙就等（最多一分鐘）."""
    S = st(win); x = tx_exe(win)
    if not x: return {'ok': False, 'message': '3060 沒開；1060 自己找要用的元件還沒好' + (f"（{S['tx_why']}" + (f" {S['tx_pct']}%" if S.get('tx_pct') else '') + '）' if S.get('tx_why') else '')}
    with _TL:
        t0 = time.time()
        while float((win.sysmon.data or {}).get('cpu') or 0) >= 80 or float((win.sysmon.data or {}).get('ram') or 0) >= 90:
            if time.time() - t0 > 60: return {'ok': False, 'message': '3060 沒開、1060 現在很忙（錄影優先），等一下再試'}
            time.sleep(2)
        try:
            p = subprocess.Popen([str(x), 'text', '--q', q, '--cpu'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **G(win)['_no_window_kwargs'](low_priority=True))
            if os.name == 'nt':
                try:
                    import ctypes
                    n = os.cpu_count() or 4; ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(int(p._handle)), ctypes.c_size_t(3 << max(0, min(n, 62) - 2)))      # 只給最後兩個核心
                except Exception: pass
            try: o, _ = p.communicate(timeout=120)
            except subprocess.TimeoutExpired: p.kill(); p.communicate(); return {'ok': False, 'message': '1060 算太久，先停了'}
            L = [l for l in o.decode('utf-8', 'replace').splitlines() if l.startswith('{')]
            return json.loads(L[-1]) if L else {'ok': False, 'message': '1060 沒算出來'}
        except Exception as ex: return {'ok': False, 'message': f'1060 沒算出來（{type(ex).__name__}）'}


def textvec(win, q):
    """一句話 → 512 個數字（None＝這次沒辦法，原因在 st['msg']）. 算過的記在檔案裡，下次兩台都不用算."""
    S = st(win); q = str(q or '').strip()[:100]; f = win._jh_d() / 'textvec.json'; C = S.get('txc')
    if C is None: C = S['txc'] = _jl(f, {})
    def un(v): b = base64.b64decode(v); return struct.unpack('<512e', b) if len(b) == 1024 else None
    if q in C:
        try: return un(C[q])
        except Exception: C.pop(q, None)
    r = {}; S['src'] = '3060'
    if win._hlp_base() and win._hlp_ping():
        try: r = win._hlp_http('helper/aitext', data={'q': q, 'hi': 1}, timeout=90)
        except Exception as ex: r = {'message': win._hlp_err_text(ex)}
    if not (isinstance(r, dict) and r.get('ok') and r.get('v')): S['src'] = '1060'; r = tx_local(win, q)
    try: v = un(r['v']) if r.get('ok') else None
    except Exception: v = None
    if v is None: S['msg'] = str(r.get('message') or '沒算出來')[:120]; return None
    with _TL:
        C[q] = r['v']
        while len(C) > 500: C.pop(next(iter(C)))
        try: f.parent.mkdir(parents=True, exist_ok=True); _js(f, C)
        except Exception: pass
    return v


# ---------- 1060：搜尋 ----------
TOPN = {1: 1200, 2: 900, 3: 600, 4: 400, 5: 250, 6: 150, **{i: 120 for i in range(7, 11)}}                                   # V1.5.95 越寬鬆列越多


def search(win, q, top=80, lv=4, q2='', sids=None):
    """回 [(場次, 主播, 起, 迄, 分數)]；3060 收到的比 1060 有的少一半以上、或問不到 → None（呼叫的人用以前的做法）."""
    S = st(win); S['msg'] = ''; M = S.get('far')
    if not M or len(M) < 0.5 * len(_ids(win._jh_vec_dir())) or not win._hlp_ping(): return None
    S['src'] = '3060'
    try: r = win._hlp_http('helper/vecq', data={'q': q, 'top': top, 'lv': lv, 'q2': q2, 'sids': sids}, timeout=150)
    except Exception as ex: S['msg'] = win._hlp_err_text(ex); return None
    if not r.get('ok'): S['msg'] = str(r.get('message') or '')[:120]; return None
    S['mu'], S['sd'], S['tot'] = r.get('mu'), r.get('sd'), r.get('tot'); S['oldh'] = 0 if r.get('lv') else 1
    S['searched'] = int(r.get('n') or 0); d = win._jh_vec_dir(); U = {}
    def u(s):
        if s not in U: U[s] = str(_jl(d / f'{s}.json', {}).get('u') or '')
        return U[s]
    return [(int(s), u(int(s)), float(a), float(b), float(x)) for s, a, b, x in r.get('r') or []]


def info(win):
    S = st(win)
    if time.time() - S.get('cnt_t', 0) > 3600 and not S['run']:
        try: todo(win)
        except Exception: pass
    return {'ai': S.get('ai', 0), 'have': S.get('have', 0), 'left': max(0, S.get('left', 0)), 'none': S.get('none', 0), 'far': len(S.get('far') or {}), 'fw': S.get('far_why', ''), 'src': S.get('src', ''), 'msg': S.get('msg', '')}


def line(win):
    """LOG 一行（只有數字）."""
    I = info(win); S = st(win)
    return f"🔍 整場畫面搜尋：AI 看過 {I['ai']} 場、可以搜 {I['have']} 場、還欠 {I['left']} 場、沒有畫面特徵 {I['none']} 場；3060 收到 {I['far']} 場；預覽圖留底 {S.get('ar_have', 0)} 支、還欠 {S.get('ar_left', 0)}{'（' + S['ar_why'] + '）' if S.get('ar_why') and S.get('ar_left') else ''}" + ''.join(f'；{t}：{S[k]}' for k, t in (('why', '停著等'), ('far_why', '3060'), ('tx_why', '1060 備用搜尋'), ('err', '出錯')) if S.get(k))


# ---------- 截圖（使用者 12/25：「每一格放那個畫面的截圖，四張」） ----------
# 只用已經做好的：①這台的預覽圖（每 15／30 秒一張，留 2 個月，原檔刪了還在）②幫手看 YouTube 時順手截的小圖（每 30 秒）。不為了搜尋另外解影片、不另外跟 YouTube 要。
def shots_put(win, sid, nm, pv):
    """幫手交回來的小圖 → jh/shots/<場次>_<第幾支>.bin＋.json（一支一個檔）."""
    try:
        D = [base64.b64decode(x) for x in (pv or {}).get('d') or []]; d = win._jh_d() / 'shots'
        if not D or shutil.disk_usage(str(win._jh_d())).free < 80e9: return
        k = re.sub(r'\D', '', str(nm)) or '1'; d.mkdir(parents=True, exist_ok=True); o = [0]
        for b in D: o.append(o[-1] + len(b))
        (d / f'{int(sid)}_{k}.bin').write_bytes(b''.join(D)); _js(d / f'{int(sid)}_{k}.json', {'s': float(pv.get('s') or 30), 'o': o})
    except Exception as ex: st(win)['err'] = f'截圖：{type(ex).__name__}'


def _dirs(win, sid, nm):
    import hashlib
    b = f"{int(sid)}_{hashlib.md5(str(nm).encode('utf-8')).hexdigest()[:10]}_g"; r = win._edit_roots()[0] / '_thumbs'; return [(h, r / f'{b}{h}') for h in (240, 360, 720)]


# ---------- V1.5.94 預覽圖留底（使用者 12/26：「搬到 R 槽，要好好限制住，不能硬碟一衝上去導致監控崩潰；我願意等」） ----------
# C 槽的預覽圖滿 40 GB／兩個月會刪。刪掉以前，每一場每 30 秒挑一張，全部包成「一個檔」放影片庫那顆（一場約 2～3 MB，只寫一次）；目錄（第幾秒、在檔案哪裡）放 C 槽。
# 寫：一次一場、中間歇 1 秒；電腦忙、那顆硬碟忙 → 這一輪不做。讀：一次一張排隊讀，硬碟忙就等（最多 20 秒，還是忙就先不給圖）。
ARN = '_預覽圖留底'
T0 = time.time()                                                               # 這個模組載入的時間（剛更新、剛打開）
_AR = threading.Lock()


def ar_bin(win, k): return Path(win._lib_root()) / ARN / f'{k}.bin'
def ar_idx(win): return win._jh_d() / 'arch'


def ar_pack(win, key, ds):
    """一支影片的預覽圖（ds＝同一支的幾種大小的資料夾，拿最小的）→ 一個 .bin＋目錄. 回幾張."""
    p = min(ds, key=lambda x: x[0])[1]; T = sorted(int(e.name[:-4]) for e in os.scandir(p) if e.name.endswith('.jpg') and e.name[:-4].isdigit()); ts = []; o = [0]; B = []; nx = -1
    for t in T:
        if t < nx: continue
        b = (p / f'{t}.jpg').read_bytes()
        if len(b) < 300: continue
        ts.append(t); B.append(b); o.append(o[-1] + len(b)); nx = t + 28
        if len(B) % 20 == 0: time.sleep(.05)                                   # 小檔很多：讀 20 張歇一下
    if not B: return 0
    f = ar_bin(win, key); f.parent.mkdir(parents=True, exist_ok=True); tp = f.with_suffix('.part'); B = b''.join(B)
    with open(tp, 'wb') as h:
        for i in range(0, len(B), 1 << 20): h.write(B[i:i + (1 << 20)]); time.sleep(.2)      # 一次 1 MB、中間歇 0.2 秒（最快約 5 MB/s），不讓硬碟衝上去
    os.replace(tp, f)
    ar_idx(win).mkdir(parents=True, exist_ok=True); _js(ar_idx(win) / f'{key}.json', {'t': ts, 'o': o}); return len(ts)


def ar_calm(win, k):
    """V1.5.95 使用者 12/26：「一定要慢，不能貪快把系統搞崩潰」。比平常嚴：兩顆硬碟都要很閒（40% 以下）、CPU 60% 以下；看不到用量就不搬."""
    KL = G(win)['_side_module']('keeplist'); w = _busy(win) or KL.gate(win, ar_bin(win, k))
    if w: return w
    if time.time() - T0 < 600: return '剛更新或剛打開，先等 10 分鐘'
    d = getattr(getattr(win, 'sysmon', None), 'data', {}) or {}
    if not d.get('t') or time.time() - float(d.get('t') or 0) > 30: return '看不到硬碟忙不忙，先不搬'
    if float(d.get('cpu') or 0) >= 60: return f"CPU {float(d['cpu']):.0f}%"
    D = {str(p.drive).upper()[:2] for p in (ar_bin(win, k), Path(win._edit_roots()[0]))} | {'C:', 'R:'}      # 來源、目的、系統那顆
    b = max([float(v) for x, v in (d.get('disk_busy') or {}).items() if str(x).upper()[:2] in D] or [0])
    return f'硬碟忙 {b:.0f}%' if b >= 40 else ''


def ar_round(win, most=100):
    """一輪：還沒留底的（最舊、最快會被刪的先）. 回做了幾支."""
    S = st(win); D = {}; r = win._edit_roots()[0] / '_thumbs'; now = time.time(); n = 0
    try: have = {e.name[:-5] for e in os.scandir(ar_idx(win)) if e.name.endswith('.json')}
    except OSError: have = set()
    try:
        for e in os.scandir(r):
            m = re.fullmatch(r'(\d+_[0-9a-f]{10})_g(240|360|720)', e.name)
            if m and m.group(1) not in have: D.setdefault(m.group(1), []).append((int(m.group(2)), Path(e.path), e.stat().st_mtime))
    except OSError: return 0
    L = sorted((max(x[2] for x in v), k) for k, v in D.items()); L = [k for mt, k in L if now - mt > 3 * 3600]; S['ar_left'] = len(L); S['ar_have'] = len(have)
    if not L or shutil.disk_usage(str(Path(win._lib_root()))).free < 50e9: return 0
    if time.time() < S.get('ar_rest', 0): return 0
    for k in L[:most]:
        w = ar_calm(win, k); S['ar_why'] = w
        if w or G(win)['_app_closing'](): break
        try:
            t1 = time.time()
            if ar_pack(win, k, [(h, p) for h, p, _ in D[k]]): S['ar_have'] += 1
            else: ar_idx(win).mkdir(parents=True, exist_ok=True); _js(ar_idx(win) / f'{k}.json', {'t': [], 'o': [0]})
            n += 1; S['ar_left'] -= 1
        except Exception as ex: S['err'] = f'預覽圖留底：{type(ex).__name__}'; break
        dt = time.time() - t1
        if dt > 20: S['ar_rest'] = time.time() + 1800; S['ar_why'] = f'硬碟變慢（一支 {dt:.0f} 秒），休息 30 分鐘'; break      # 平常一兩秒；慢成這樣＝硬碟吃力 → 自己停
        time.sleep(max(3, min(30, dt * 3)))                                    # 做一份、歇三份
    return n


def ar_read(win, k, j):
    o = _jl(ar_idx(win) / f'{k}.json', {}).get('o') or []
    if not 0 <= j < len(o) - 1: return None
    f = ar_bin(win, k); dv = (f.drive or '').upper()[:2]; t0 = time.time()
    with _AR:                                                                   # 一次只讀一張：不會好幾十張一起衝
        while time.time() - t0 < 20:
            try: bz = max([float(v) for x, v in ((win.sysmon.data or {}).get('disk_busy') or {}).items() if str(x).upper()[:2] == dv] or [0])
            except Exception: bz = 0
            if bz < 80: break
            time.sleep(0.5)
        else: return None
        try:
            with open(f, 'rb') as h: h.seek(o[j]); return h.read(o[j + 1] - o[j])
        except OSError: return None


def frames(win, sid, a, b, C, n=4):
    """[a, b]（開播後秒數）裡挑 n 張：平均分；段落太短就拿前後 75 秒內的補. 回 ['p第幾支.大小.檔名秒數' 或 's第幾支.第幾張', …]."""
    if sid not in C:
        L = []
        P_ = _jl(win._jh_vec_dir() / f'{sid}.json', {}).get('sp') or []; N_ = {}
        for z in P_: N_[z[0]] = N_.get(z[0], 0) + 1
        for i, (nm, x0, x1, off) in enumerate(P_):
            H = {}; lo = off - 1 if N_[nm] > 1 else -9e9; nm = nm.lstrip('=')
            for h, d in _dirs(win, sid, nm):
                try: F = [e.name[:-4] for e in os.scandir(d) if e.name.endswith('.jpg')]
                except OSError: continue
                for f in F:
                    if f.isdigit(): H.setdefault(int(f), h)
            if H: L += [(x0 + t - off, f'p{i}.{h}.{t}') for t, h in H.items() if lo <= t and t - off <= x1 - x0 + 15]
            elif re.fullmatch(r'yt\d+', nm):
                J = _jl(win._jh_d() / 'shots' / f'{sid}_{nm[2:]}.json', {}); s = float(J.get('s') or 30)
                L += [(x0 + s * j + s / 2 - off, f's{nm[2:]}.{j}') for j in range(max(0, len(J.get('o') or []) - 1)) if lo <= s * j + s / 2 and (lo < -1e9 or s * j + s / 2 - off <= x1 - x0 + 15)]
            if not H and not nm.startswith('yt'):                               # C 槽的刪掉了 → 留底的
                J = _jl(ar_idx(win) / f"{_dirs(win, sid, nm)[0][1].name[:-5]}.json", {}); L += [(x0 + t - off, f'a{i}.{j}') for j, t in enumerate(J.get('t') or []) if lo <= t and t - off <= x1 - x0 + 15]
        C[sid] = sorted(L)
    L = C[sid]; I = [x for x in L if a <= x[0] <= b]
    if len(I) > n: I = [I[round(i * (len(I) - 1) / (n - 1))] for i in range(n)]
    elif len(I) < n: m = (a + b) / 2; I += sorted((x for x in L if x not in I and a - 75 <= x[0] <= b + 75), key=lambda x: abs(x[0] - m))[:n - len(I)]
    return [k for _t, k in sorted(I)]


def shot(win, sid, k):
    """一張截圖的內容（bytes）或 None."""
    sid = int(sid); m = re.fullmatch(r'p(\d{1,3})\.(240|360|720)\.(\d{1,6})', str(k))
    if m:
        S = _jl(win._jh_vec_dir() / f'{sid}.json', {}).get('sp') or []; i = int(m.group(1))
        if i >= len(S): return None
        p = next(d for h, d in _dirs(win, sid, S[i][0].lstrip('=')) if h == int(m.group(2))) / f'{int(m.group(3))}.jpg'
        return p.read_bytes() if p.exists() else None
    m = re.fullmatch(r'a(\d{1,3})\.(\d{1,5})', str(k))
    if m:
        S = _jl(win._jh_vec_dir() / f'{sid}.json', {}).get('sp') or []; i = int(m.group(1))
        return ar_read(win, _dirs(win, sid, S[i][0].lstrip('='))[0][1].name[:-5], int(m.group(2))) if i < len(S) else None
    m = re.fullmatch(r's(\d{1,3})\.(\d{1,5})', str(k))
    if not m: return None
    d = win._jh_d() / 'shots'; o = _jl(d / f'{sid}_{int(m.group(1))}.json', {}).get('o') or []; j = int(m.group(2))
    if j + 1 >= len(o): return None
    with open(d / f'{sid}_{int(m.group(1))}.bin', 'rb') as f: f.seek(o[j]); return f.read(o[j + 1] - o[j])


_HOT = {'n': 0}


def hot(win, f):
    """V1.5.97 使用者正在搜尋：效能調度讓它排最前面（最多 60 秒；找完馬上還回去）."""
    C = G(win)['_side_module']('sched')
    with LK: _HOT['n'] += 1
    C.flash(win, 60)
    try: return f()
    finally:
        with LK: _HOT['n'] -= 1; e = _HOT['n'] <= 0
        if e: C.flash(win, 0)
