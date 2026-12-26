"""✂ SortCut 那批（V1.6.11，使用者 12/26 15:30～15:38）.

3060 上還沒傳 YouTube 的舊錄影（5,000 多部），SortCut 已經用同一套 AI 看過跳舞 →「以你這邊為主，他那邊剛好幫你算好 AI」「編號用 S」「先把算過的開始排上傳，YouTube 那邊同時慢慢做」.
SortCut 存的結果（Data\\dance\\<雜湊>.json）跟這邊的 AI 結果是同一個程式算的，連搜尋用的畫面特徵都有 → 直接拿來用，不用再看一次；看動作、60 張截圖、預覽圖、字幕、上傳照這邊原本的做.
3060：只讀 SortCut 的設定和結果，不改它任何東西；原檔只給 1060 拿，不搬不刪（要刪是使用者在 D15 看過、按下去，新的 YouTube 確定有了才刪）.
1060：清單跟舊 YouTube 帳號的放在一起核對，核對過的主播直接套用.
"""
import base64, hashlib, json, os, re, struct, sys, threading, time
from pathlib import Path

HAND = '_交接_TikLive.json'                                                   # V1.6.12 SortCut 出的交接單（放在它的 Data\\dance 裡）；格式寫在試算表「對接 TikLive×SortCut」
LST, IDX = 'yt_old_sc.json', 'yt_old_sc_idx.json'                                # 1060 的清單；3060 的索引（路徑只留在 3060）
VID = {'.mp4', '.mov', '.m4v', '.mkv', '.webm', '.avi', '.ts'}
_LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def O(win): return M(win, 'oldyt')
def is_sc(v): return len(str(v)) == 11 and str(v).startswith('S~')


# ---------- 1060 ----------
def load(win):
    s = O(win).S(win); c = s.get('scd')
    if c is None: c = s['scd'] = O(win)._jl(win, LST, {}) or {}
    c.setdefault('rows', []); return c


def _call(win, d, timeout=30):
    r = win._hlp_http('helper/oldget', data=d, timeout=timeout)
    if '編號不對' in str(r.get('message') or '') or '不認得' in str(r.get('message') or ''): raise RuntimeError('3060 要先更新到 V1.6.11 以上')
    return r


def _grab(win, r, **kw):
    """清單的第一頁 → 整份（一千部一頁），換成這邊的格式、對好主播和開播時間."""
    L = list(r['rows'])
    while len(L) < int(r['tot']):
        q = _call(win, {'op': 'sclist', 'off': len(L), **kw}, 60)
        if q.get('run') or not q.get('rows'): raise RuntimeError('清單剛好換新的，等一下再試')
        L += q['rows']
    rows = [{'v': str(x['v']), 't': '', 'f': str(x['f'])[:200], 'z': int(x['z']), 'd': int(x['d']), 'p': 'local', 's': 'processed', 'a': '', 'src': 'sc', **({'na': 1} if x.get('na') else {})} for x in L if is_sc(x.get('v'))]
    O(win).match(win, rows); return {'root': r.get('root') or '', 'left': int(r.get('left') or 0), 'bad': int(r.get('bad') or 0), 'hand': r.get('hand'), 'rows': rows}


def refresh(win):
    """跟 3060 拿一次清單. V1.6.16 使用者 12/26 20:50「三格都是 0」：看好的先收進來，還沒看過的慢慢量長度；做到哪、為什麼停寫在卡片上；3060 斷線一下會接著等."""
    w = win.__dict__; pg = w['_oldsc_pg'] = {'t0': time.time()}
    try: r = _refresh(win, pg); w.pop('_oldsc_er', None); return r
    except Exception as ex: w['_oldsc_er'] = str(ex)[:120] if isinstance(ex, RuntimeError) else f'連不到 3060（{type(ex).__name__}）'; raise
    finally: w.pop('_oldsc_pg', None)


def _refresh(win, pg):
    t0 = time.time(); miss = got = 0
    while True:
        if time.time() - t0 > 6 * 3600 or G(win)['_app_closing'](): raise RuntimeError('3060 找太久，等一下再試')
        try: r = _call(win, {'op': 'sclist', 'off': 0}, 60)
        except RuntimeError: raise
        except Exception as ex:                                                 # 3060 在更新、網路斷一下：等它回來（最多大約 10 分鐘）
            miss += 1; pg['miss'] = miss
            if miss > 40 or getattr(ex, 'code', 0) in (401, 403, 404): raise
            time.sleep(15); continue
        miss = 0; pg.pop('miss', None)
        if not r.get('ok'): raise RuntimeError(r.get('message') or '3060 沒有回清單')
        if not r.get('run'): break
        n = {k: int(r.get(k) or 0) for k in ('n', 'tot', 'w', 'W')}; pt = bool(r.get('pt'))
        if pt and 't1' not in pg: pg.update(t1=time.time(), w1=n['w'])
        pg.update(n, pt=pt)
        if pt and got < 3:                                                      # 看好的已經對完了：先收進來，不用等全部量完
            try:
                q = _call(win, {'op': 'sclist', 'off': 0, 'part': 1}, 60)
                if q.get('ok') and not q.get('run'):
                    c = _grab(win, q, part=1); got = 9
                    if len(c['rows']) > len(load(win)['rows']): put(win, dict(c, t=0))
            except Exception: got += 1
        time.sleep(5)
    c = _grab(win, r); put(win, dict(c, t=round(time.time()))); n = sum(1 for x in c['rows'] if x.get('na')); return f"✔ SortCut 算好的 {len(c['rows']) - n} 部，還沒算的 {n} 部這邊接手"


def put(win, c):
    o = O(win); s = o.S(win); o._js(win, LST, c); s['scd'] = c; [s.pop(k, None) for k in ('all', 'sum', 'plan')]


def tick(win):
    """一小時跟 3060 對一次（SortCut 還在算，會一直多出來）."""
    c = load(win); w = win.__dict__
    if not c.get('root') or time.time() - float(c.get('t') or 0) < 3600 or time.time() - float(w.get('_oldsc_t') or 0) < 1800 or O(win).S(win)['run']: return
    w['_oldsc_t'] = time.time(); O(win)._start(win, '看 SortCut 又算好幾部', lambda: refresh(win))


def _todo(win, R):
    """還沒核對主播的有幾部."""
    if not R: return 0
    o = O(win); P = o.S(win).get('plan')                                        # 核對表還沒算好：先不寫（不在這裡等）
    if not P: return None
    T = {z['k'] for z in P['P'] if not z['st']}; SP = o._sp(win); return sum(1 for r in R if o._k(r, SP) in T)


def _prog(win, c):
    """卡片上寫的：正在對到哪裡（還要幾分鐘）、上次為什麼沒成功、在等什麼."""
    w = win.__dict__; pg = w.get('_oldsc_pg'); er = w.get('_oldsc_er') or ''
    if pg:
        a = {k: pg.get(k) or 0 for k in ('n', 'tot', 'w', 'W', 'miss')}; dn = a['w'] - int(pg.get('w1') or 0); dt = time.time() - float(pg.get('t1') or 0)
        return {'pg': dict(a, pt=1 if pg.get('pt') else 0, eta=round((a['W'] - a['w']) * dt / dn / 60) if pg.get('pt') and dn >= 20 else None)}
    return {'er': er} if er else {'wt': O(win).S(win)['run'] or '1'} if c.get('root') and not c.get('t') else {}


def info(win):
    c = load(win); R = c['rows']; d = M(win, 'oldrun').load(win); I = [x for x in d['items'] if x.get('sc')]
    n = lambda s: sum(len(M(win, 'oldrun').vids(x)) for x in I if x.get('st') == s)
    return {'root': c.get('root') or '', 't': c.get('t') or 0, 'n': sum(1 for r in R if not r.get('na')), 'na': sum(1 for r in R if r.get('na')), 'b': sum(r['z'] for r in R), 'h': round(sum(r['d'] for r in R) / 3600), 'left': c.get('left') or 0, 'bad': c.get('bad') or 0, 'hand': c.get('hand'), 'run': n('run'), 'done': n('done'), 'err': n('err'), 'who': _todo(win, R), **_prog(win, c)}


def do(win, op, d):
    try:
        if op == 'scfind': return _call(win, {'op': 'scfind'}, 60)
        if op == 'scset':
            r = _call(win, {'op': 'scset', 'p': str(d.get('p') or '')[:240]})
            if not r.get('ok'): return r
            c = load(win); c['root'] = r['root']; c['t'] = 0; put(win, c)
        elif not load(win).get('root'): return {'ok': False, 'message': '先選 SortCut 放在哪'}
        return O(win)._start(win, '找 SortCut 算好的', lambda: refresh(win))
    except RuntimeError as ex: return {'ok': False, 'message': str(ex)[:120]}
    except Exception: return {'ok': False, 'message': '連不到 3060'}


def want(win):
    """下一場先做哪一種：SortCut 的三場、舊 YouTube 的一場（使用者：先把 SortCut 算過的排上去，YouTube 那邊不用停）. 回 True＝這次輪到 SortCut."""
    n = 0
    for x in reversed(M(win, 'oldrun').load(win)['items']):
        if not x.get('sc'): break
        n += 1
        if n >= 3: return False
    return True


def turn(win):
    """抓好等著傳到 1060 的裡面，這次先傳誰：一樣三比一（看最近開始傳的）."""
    L = sorted((x for x in M(win, 'oldrun').load(win)['items'] if (x.get('tk') or {}).get('2')), key=lambda x: -x['tk']['2'])[:3]
    return not (len(L) == 3 and all(x.get('sc') for x in L))


def ai(win, x):
    """把 SortCut 看好的 AI 結果放進這一場（接成一支的照接的順序把時間往後推）. 回 True＝放好了；拿不到就讓這邊自己看."""
    sid = int(x['sid']); S0 = x.get('src') or x['ps']
    if x.get('aip') or not all(p.get('sc') for p in S0): return bool(x.get('aip'))
    if win._jh_ai_p(sid).exists(): x['aip'] = 1; return True
    R = []; PR = M(win, 'oldpre')
    for p in S0:
        r = PR.res(win, p['v']) or _call(win, {'op': 'scres', 'vid': p['v']}, 90).get('r')      # V1.6.20 🗄 這邊先看好的優先（SortCut 沒看過的那些）
        if not isinstance(r, dict) or not (r.get('kf') or {}).get('t') or abs(float(r.get('dur') or 0) - p['d']) > max(5, p['d'] * .02): return False
        R.append(r)
    fs = [Path(str(f)) for f in (win._vb_index(True).get(sid) or []) if str(f).lower().endswith('.mp4')]
    if len(fs) != 1: return False
    win._jh_ai_put(sid, fs[0].name, merge(R)); x['aip'] = 1; PR.used(win, [p['v'] for p in S0]); return True


def merge(R):
    """好幾段的結果 → 一支的（同一套格式）."""
    if len(R) == 1: return R[0]
    o = {k: R[0].get(k) for k in ('v', 'ver', 'dev', 'fast') if k in R[0]}; kf = {'t': [], 'np': [], 'st': [], 'h': []}; C = {}; E = {}; dn = []; aw = []; au = {k: [] for k in ('rms', 'bt', 'mu')}; off = 0.0; hau = all((r.get('au') or {}).get('rms') for r in R)
    for r in R:
        k = r.get('kf') or {}; n = len(k.get('t') or [])
        for z in ('np', 'st', 'h'): kf[z] += list(k.get(z) or [0] * n)
        for z in set(C) | set(k.get('clip') or {}): C.setdefault(z, [0.0] * len(kf['t'])); C[z] += list((k.get('clip') or {}).get(z) or [0.0] * n)
        kf['t'] += [round(t + off, 2) for t in k.get('t') or []]
        e = k.get('e10') or {}
        try: raw = base64.b64decode(e.get('d') or '')
        except Exception: raw = b''
        for j, q in enumerate((e.get('k') or [])[:len(raw) // 1024]): E.setdefault(int((q * 10 + 5 + off) // 10), raw[j * 1024:(j + 1) * 1024])
        dn += [dict(w, a=round(w['a'] + off, 2), b=round(w['b'] + off, 2), t=[round(t + off, 2) for t in w.get('t') or []]) for w in r.get('dn') or []]
        aw += [[round(w[0] + off, 2), round(w[1] + off, 2), *w[2:]] for w in r.get('aw') or []]
        if hau:
            for z in au: au[z] += [0] * max(0, int(off) - len(au[z])); au[z] = au[z][:int(off)] + list((r.get('au') or {}).get(z) or [])
        off += float(r.get('dur') or 0)
    if C: kf['clip'] = C
    if E: ks = sorted(E); kf['e10'] = {'k': ks, 'd': base64.b64encode(b''.join(E[k] for k in ks)).decode()}
    o.update(dur=round(off, 1), src='', kf=kf, dn=dn, aw=aw, secs=0)
    if hau: o['au'] = au
    return o


# ---------- 3060 ----------
def _root(win): return Path(str((O(win)._jl(win, IDX, {}) or {}).get('root') or '\0'))
def _good(p):
    try: return (Path(p) / 'Data' / 'dance').is_dir() and (Path(p) / 'Data' / 'settings.json').is_file()
    except OSError: return False


def _drives(): return [f'{c}:\\' for c in 'CDEFGHIJKLMNOPQRSTUVWXYZ' if os.path.exists(f'{c}:\\')] if os.name == 'nt' else []


def h_find(win):
    """SortCut 裝在哪：每顆硬碟往下找三層（最多 12 秒）."""
    t0 = time.time(); Q = [(d, 0) for d in _drives()] + [(str(Path.home() / n), 1) for n in ('Desktop', 'Downloads', 'Documents')]; out = []
    while Q and time.time() - t0 < 12 and len(out) < 8:
        p, k = Q.pop(0)
        if _good(p): out.append(str(p)); continue
        if k >= 3: continue
        try: Q += [(e.path, k + 1) for e in os.scandir(p) if e.is_dir(follow_symlinks=False) and not e.name.startswith(('$', '.', '_')) and e.name.lower() not in ('windows', 'programdata', 'node_modules', 'system volume information')]
        except OSError: pass
    return {'ok': True, 'L': list(dict.fromkeys(out))}


def _key(p, st): return hashlib.sha1(f'{os.path.abspath(p).lower()}|{st.st_size}|{int(st.st_mtime)}'.encode('utf-8', 'replace')).hexdigest()[:20]      # 跟 SortCut 的 vs_dance._key 一樣


def hand(J):
    """交接單 → (那份單子的總數, {(檔名小寫, 大小): 那一筆})；沒有、還沒凍結、看不懂 → (None, {})."""
    try:
        d = json.loads((Path(J) / HAND).read_text(encoding='utf-8-sig'))
        if not d.get('frozen') or int(d.get('v') or 0) != 1: return None, {}
        H = {}
        for x in d['items']:
            k = str(x.get('k') or ''); H[(str(x['n']).lower(), int(x['z']))] = {'k': k if re.fullmatch(r'[0-9a-f]{20}', k) else '', 'st': str(x.get('st') or '')}
        n = lambda *s: sum(1 for x in H.values() if x['st'] in s); sm = d.get('sum') if isinstance(d.get('sum'), dict) else {}
        SM = {k: int(sm[k]) for k in ('ok', 'none', 'part', 'err', 'bad', 'hl', 'hl_b') if isinstance(sm.get(k), (int, float)) and not isinstance(sm.get(k), bool) and 0 <= sm[k] < 1e15}      # V1.6.13 SortCut V0.9.22 多寫的總數（bad＝待查壞檔、hl＝精華幾支、hl_b＝精華一共多大）：只收數字
        return {'t': int(d.get('t') or 0), 'n': len(H), 'ok': n('ok'), 'none': n('none', 'part'), 'bad': n('err'), **({'sum': SM} if SM else {})}, H
    except Exception: return None, {}


class _Moved(Exception): pass                                                  # 找到一半，使用者換了位置


def _scan(win, S):
    """一部一部對：SortCut 有沒有算好（只看檔名、大小、日期；長度看它寫的歷程，沒有才讀結果檔）.
    V1.6.16 兩段：①看好的先對完、存起來（1060 先收）②還沒看過的一部一部量長度，每 200 部存一次（程式重開不用從頭量）."""
    o = O(win); C = o._jl(win, IDX, {}) or {}; root = Path(C['root']); J = root / 'Data' / 'dance'; old = C.get('m') or {}
    cf = (json.loads((root / 'Data' / 'settings.json').read_text(encoding='utf-8-sig')) or {}).get('dance') or {}; src = str(cf.get('src') or ''); out = os.path.normcase(os.path.abspath(cf['out'])) if cf.get('out') else '\0'
    if not src or not os.path.isdir(src): raise RuntimeError('SortCut 選的影片資料夾不在（硬碟沒接？）')
    H = {}
    for f in sorted((J / '歷程').glob('*.jsonl')):
        for ln in f.read_text(encoding='utf-8', errors='replace').splitlines():
            try: x = json.loads(ln); H[os.path.normcase(str(x['p']))] = x
            except Exception: pass
    m = {}; W = []; ws = set(); left = bad = 0; HS, HT = hand(J); seen = set(); S.update(tot=HS['n'] if HS else 0, w=0, W=0, pt=0)
    def save(t):
        with _LK:
            if _idx(win).get('root') != C.get('root'): raise _Moved()
            c = dict(C, hand=dict(HS, miss=sum(1 for q in HT if q not in seen)) if HS else None, m=dict(m), t=t, left=left, bad=bad, src=src); o._js(win, IDX, c); win.__dict__['_oldsc_ix'] = c
    def chk():
        if G(win)['_app_closing'](): raise RuntimeError('程式要關了')
        if _idx(win).get('root') != C.get('root'): raise _Moved()
    for r, ds, fs in os.walk(src):
        ds[:] = [d for d in ds if os.path.normcase(os.path.abspath(os.path.join(r, d))) != out and not d.startswith(('_', '.')) and d != M(win, 'oldrun').BUFN]
        for f in fs:
            chk()
            if os.path.splitext(f)[1].lower() not in VID or f.endswith('_跳舞精華.mp4'): continue
            p = os.path.join(r, f)
            try: st = os.stat(p)
            except OSError: continue
            k = _key(p, st); v = 'S~' + hashlib.sha1(f'{f.lower()}|{st.st_size}'.encode('utf-8', 'replace')).hexdigest()[:9]; S['n'] += 1
            if S['n'] % 50 == 0: time.sleep(0.05)
            if v in m or v in ws: continue
            z = old.get(v); hx = HT.get((f.lower(), st.st_size)) or {}; seen.add((f.lower(), st.st_size))
            if not (J / f'{k}.json').exists():                                  # 換過資料夾或磁碟代號（結果檔的名字是用路徑算的）→ 用交接單、上次記的那一個
                k = next((q for q in (hx.get('k'), (z or {}).get('k')) if q and (J / f'{q}.json').exists()), k)
            if HS and hx.get('st') == 'part': k = 'part-' + k[:15]              # 交接了、SortCut 只看到一部分的 → 這邊整支自己看
            if not (J / f'{k}.json').exists():                                  # V1.6.12 使用者 12/26 16:33：「以後全權由你接管」→ SortCut 還沒看的也收，排在看好的後面，這邊自己看
                if time.time() - st.st_mtime < 600: left += 1; continue         # 還在寫的先不收
                y = z if z and z.get('k') == k and z.get('na') else {}
                if y and not (y.get('e') and int(y.get('tr') or 1) < 3): m[v] = dict(y, p=p); bad += int(bool(y.get('e')))
                else: ws.add(v); W.append((v, p, st.st_size, k, int(y.get('tr') or bool(y))))      # 沒量過的；量不出來的（硬碟太忙？）下次再試，最多三次
                continue
            if z and z.get('k') == k and not z.get('na'): m[v] = dict(z, p=p); bad += int(bool(z.get('e'))); continue
            h = H.get(os.path.normcase(p)) or {}; d = float(h.get('dur') or 0); e = bool(h.get('err') or h.get('part'))
            if not h or int(h.get('z') or 0) != st.st_size or (not d and not e):
                try: R = json.loads((J / f'{k}.json').read_text(encoding='utf-8')); d = float(R.get('dur') or 0); e = bool(R.get('_err') or R.get('_bad') or R.get('_part')); time.sleep(0.02)
                except Exception: e = True
            e = e or d < 5; bad += int(e); m[v] = {'p': p, 'z': st.st_size, 'd': int(d), 'k': k, **({'e': 1} if e else {})}
    if W: save(0); S.update(W=len(W), pt=1)                                     # t＝0：還沒量完，程式重開會接著量
    for i, (v, p, zz, k, tr) in enumerate(W):
        chk(); S['w'] = i; d = float(G(win)['ffmpeg_info'](win._experiment_ffmpeg(), p)[3] or 0); e = d < 5; bad += int(e)
        m[v] = {'z': zz, 'd': int(d), 'k': k, 'na': 1, 'p': p, **({'e': 1, 'tr': tr + 1} if e else {})}; time.sleep(0.2)      # 只讀檔頭，慢慢來
        if i % 200 == 199: save(0)
    save(round(time.time()))


def _idx(win):
    c = win.__dict__.get('_oldsc_ix')
    if c is None: c = win.__dict__['_oldsc_ix'] = O(win)._jl(win, IDX, {}) or {}
    return c


def jid(v): return hashlib.sha1(('sc:' + v).encode()).hexdigest()[:16]


def h_path(win, j):
    """這個工作編號是不是 SortCut 那批的原檔 → 路徑（檔還在、大小一樣）；不是就 None."""
    c = _idx(win); T = win.__dict__.get('_oldsc_jt')
    if not T or T[0] is not c: T = win.__dict__['_oldsc_jt'] = (c, {jid(v): v for v in c.get('m') or {}})
    v = T[1].get(str(j)); x = (c.get('m') or {}).get(v) if v else None
    try: return Path(x['p']) if x and os.stat(x['p']).st_size == x['z'] else None
    except OSError: return None


def is_jid(win, j): h_path(win, j); return str(j) in win.__dict__['_oldsc_jt'][1]


def h_do(win, d):
    op = d.get('op'); S = win.__dict__.setdefault('_oldsc_s', {'run': False, 'n': 0, 'err': ''}); o = O(win)
    if op == 'scfind': return h_find(win)
    if op == 'scset':
        p = str(d.get('p') or '')
        if not _good(p): return {'ok': False, 'message': '這裡不是 SortCut 的資料夾（要選裡面有 Data、app 的那一個）'}
        with _LK: c = _idx(win); c = dict(c if c.get('root') == p else {}, root=p, t=0); o._js(win, IDX, c); win.__dict__['_oldsc_ix'] = c
        return {'ok': True, 'root': p}
    if op == 'sclist':
        off = max(0, int(d.get('off') or 0)); c = _idx(win)
        if not c.get('root'): return {'ok': False, 'message': '還沒選 SortCut 放在哪'}
        pt = bool(d.get('part') and S['run'] and S.get('pt'))                   # 1060 先拿看好的那些（還沒量完的不給）
        if S['run'] and not pt: return {'ok': True, 'run': 1, 'n': S['n'], **{k: int(S.get(k) or 0) for k in ('tot', 'w', 'W', 'pt')}}
        if not pt and not off and time.time() - float(c.get('t') or 0) > 600:
            if S['err']: e = S['err']; S['err'] = ''; return {'ok': False, 'message': e}
            S.update(run=True, n=0, err='', tot=0, w=0, W=0, pt=0)
            def go():
                try: _scan(win, S)
                except _Moved: pass
                except Exception as ex: S['err'] = str(ex)[:120] if isinstance(ex, RuntimeError) else f'SortCut 的資料讀不到（{type(ex).__name__}）'
                finally: S['run'] = False
            threading.Thread(target=go, name='TikLiveHelperSC', daemon=True).start(); return {'ok': True, 'run': 1, 'n': 0}
        L = sorted((v, x) for v, x in (c.get('m') or {}).items() if not x.get('e') and not (pt and x.get('na')))
        return {'ok': True, 'root': c['root'], 'tot': len(L), 'left': c.get('left'), 'bad': c.get('bad'), 'hand': c.get('hand'), 'rows': [{'v': v, 'f': os.path.basename(x['p']), 'z': x['z'], 'd': x['d'], **({'na': 1} if x.get('na') else {})} for v, x in L[off:off + 1000]]}
    v = str(d.get('vid') or ''); x = (_idx(win).get('m') or {}).get(v)
    if not is_sc(v) or not x: return {'ok': False, 'message': '3060 上沒有這一部了'}
    if op == 'scopen':
        f = h_path(win, jid(v)); return {'ok': True, 'id': jid(v), 'size': x['z']} if f else {'ok': False, 'message': '3060 上沒有這一部了'}
    if op == 'scth': f = h_path(win, jid(v)); return M(win, 'oldth').frame(win, f, float(x.get('d') or 0)) if f else {'ok': False, 'message': '3060 上沒有這一部了'}      # V1.6.17 🖼 小圖
    if op == 'scres':
        try: R = json.loads((Path(_idx(win)['root']) / 'Data' / 'dance' / f"{x['k']}.json").read_text(encoding='utf-8'))
        except Exception: return {'ok': False, 'message': 'SortCut 的結果讀不到'}
        if R.get('_err') or R.get('_bad') or R.get('_part'): return {'ok': False, 'message': 'SortCut 沒看完這一部'}
        return {'ok': True, 'r': {k: z for k, z in R.items() if not k.startswith('_')}}
    if op == 'scdel':                                                           # 使用者看過、按下去；1060 確定新的 YouTube 有一樣長的才會叫
        f = h_path(win, jid(v)); s_ = os.path.normcase(os.path.abspath(str(_idx(win).get('src') or '\0')))
        if not f: return {'ok': True, 'gone': 1}
        if not os.path.normcase(os.path.abspath(str(f))).startswith(s_.rstrip('\\/') + os.sep) or int(d.get('size') or 0) != x['z']: return {'ok': False, 'message': '檔案跟清單對不上，不刪'}
        try: f.unlink()
        except OSError: return {'ok': False, 'message': '檔案正在用，刪不掉'}
        return {'ok': True}
    return {'ok': False, 'message': '不認得'}
