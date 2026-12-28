"""V1.6.47 使用者 12/28 23:22：「TPC20001 舊的那個，遇到版權的也讓我手動解除，跟之前那個做法一模一樣；同一個地方，可以切 20003 跟 20001」.
舊 YouTube 帳號被版權擋的清單：7 天問一次（每 50 部 1 點額度）、下載時抓不到的馬上問那一部；按過「去 Studio」的 90 分鐘後自己再問，解除了就把那一場放回去排隊.
只有 1060 做. 只問 YouTube，不改、不刪舊帳號上的東西."""
import re, sys, threading, time

F = 'yt_old_blocked.json'
LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def O(win): return G(win)['_side_module']('oldyt')
def S(win): return win.__dict__.setdefault('_oldblk', {'B': None, 'run': 0, 'nt': 0.0, 'er': '', 't0': time.time()})


def load(win):
    s = S(win)
    with LK:
        if s['B'] is None: s['B'] = O(win)._jl(win, F, None) or {'v': {}, 't': 0, 'ok': 0}
        return s['B']


def save(win):
    with LK: O(win)._js(win, F, load(win))


def bad(win):
    """現在被擋著的：先不要去抓（一定抓不到）."""
    with LK: return set(load(win)['v'])


def _ask(win, vs):
    """問這幾部（最多 50）→ {編號: 原因（沒被擋＝空字串）}；YouTube 上已經沒有的不在裡面."""
    r = O(win).api(win, 'GET', 'videos', {'part': 'status,contentDetails', 'id': ','.join(vs), 'maxResults': 50})
    return {str(v['id']): win._yt_blk_why(v) for v in r.get('items') or []}


def _free(win, ok):
    """解除了：因為它停下來的那一場，馬上可以再排（同一場還有別段被擋的先不放）."""
    R = G(win)['_side_module']('oldrun'); n = 0; B = bad(win)
    for x in R.load(win)['items']:
        V = set(R.vids(x))
        if x.get('st') == 'err' and V & ok and not V & B: x['et'] = x['nt'] = 1; n += 1
    if n: R.save(win)
    return n


def _apply(win, got, asked, full=False):
    """把問到的寫進清單. 回 (新的幾部, 解除幾部)."""
    now = round(time.time()); new = 0; ok = set()
    with LK:
        B = load(win); V = B['v']
        for v in asked:
            x = V.get(v)
            if v not in got: V.pop(v, None); continue                           # YouTube 上沒有了（刪掉了）
            if got[v]:
                if x is None: V[v] = {'why': got[v], 't': now, 'st': 'todo'}; new += 1
                else:
                    x['why'] = got[v]
                    if x.get('st') == 'doing' and now - float(x.get('st_t') or 0) > 5400: x.update(st='todo', st_t=now, n=int(x.get('n') or 0) + 1)
            elif x is not None: V.pop(v); ok.add(v)
        B['ok'] = int(B.get('ok') or 0) + len(ok)
        if full: B['t'] = now
        save(win)
    if new: win._wd_log(f'⛔ 舊 YouTube 帳號：{new} 部被版權擋住（YouTube 版權那一區切到 TPC20001 看）')
    if ok: k = _free(win, ok); win._wd_log(f'✅ 舊 YouTube 帳號：版權解除 {len(ok)} 部' + (f'，{k} 場放回去排隊' if k else ''))
    return new, len(ok)


def one(win, v):
    """下載說「影片不見了」：馬上問是不是版權. 回原因（不是版權、問不到＝空字串）."""
    try: g = _ask(win, [v])
    except Exception: return ''
    if g.get(v): _apply(win, g, [v])
    return g.get(v) or ''


def _scan(win, only=None):
    s = S(win)
    try:
        if only is None: L = [r['v'] for r in O(win).rows(win) if r.get('src') != 'sc']; L = list(dict.fromkeys(L + sorted(bad(win))))
        else: L = list(only)
        s['tot'] = len(L); s['n'] = 0
        for i in range(0, len(L), 50):
            if G(win)['_app_closing'](): return
            _apply(win, _ask(win, L[i:i + 50]), L[i:i + 50]); s['n'] = min(len(L), i + 50)
            if i + 50 < len(L): time.sleep(0.4)                                 # 慢慢問，不搶上傳
        if only is None and L:
            with LK: load(win)['t'] = round(time.time()); save(win)
        s['er'] = ''; s['nt'] = time.time() + (0 if only is None else 1800)
    except Exception as ex: s['er'] = str(ex)[:120] if isinstance(ex, RuntimeError) else type(ex).__name__; s['nt'] = time.time() + (6 * 3600 if '額度' in s['er'] else 1800)      # 額度不夠、斷線：晚一點再問
    finally: s['run'] = 0


def _go(win, only=None):
    s = S(win)
    with LK:
        if s['run']: return False
        s['run'] = 1; s['n'] = s['tot'] = 0
    threading.Thread(target=_scan, args=(win, only), name='TikLiveOldBlk', daemon=True).start(); return True


def tick(win):
    """每分鐘（很輕）：7 天全部問一次；按過的滿 90 分鐘就再問."""
    s = S(win); now = time.time()
    if win._hlp_role() or s['run'] or now < s['nt'] or now - s['t0'] < 300: return
    B = load(win)
    if now - float(B.get('t') or 0) > 7 * 86400:
        if s.get('lt', 0) < now - 600: s['lt'] = now; O(win)._jl(win, O(win).TOK, {}).get('refresh') and _go(win)
        return
    with LK: due = [k for k, x in B['v'].items() if x.get('st') == 'doing' and now - float(x.get('st_t') or 0) > 5400][:50]
    if due: _go(win, due)


def check(win):
    if not O(win)._jl(win, O(win).TOK, {}).get('refresh'): return {'ok': False, 'message': '舊帳號還沒連結'}
    n = len(O(win).rows(win)); return {'ok': True, 'message': f'開始問 YouTube（{n} 部，大約 {max(1, round(n / 50 * 1.2 / 60))} 分鐘），問到的會一部一部出來' if _go(win) else '正在問了，等一下'}


def put(win, vid, st):
    if st not in ('doing', 'skip', 'todo'): return {'ok': False, 'message': '不認得'}
    with LK:
        x = load(win)['v'].get(str(vid or ''))
        if not x: return {'ok': False, 'message': '清單裡沒有這部（可能已經解除了）'}
        x['st'] = st; x['st_t'] = round(time.time()); save(win)
    return {'ok': True, 'message': {'doing': '好，YouTube 跑完（約 1～2 小時）會自己再查一次，解除了就自己去抓', 'skip': '這部先不救，放到最下面', 'todo': '放回待處理'}[st]}


def todo_n(win):
    with LK: return sum(1 for x in load(win)['v'].values() if (x.get('st') or 'todo') == 'todo')


def pub(win):
    o = O(win); s = S(win)
    with LK: B = load(win); V = {k: dict(x) for k, x in B['v'].items()}
    R = {r['v']: r for r in o.rows(win) if r['v'] in V}; NM = getattr(win, 'streamer_names', {}) or {}; Z = {}; done = set()
    if V:
        P = o.plan_now(win)                                                     # 還在算就先不分類
        if P is not None:
            SP = o._sp(win); Z = {z['k']: z for z in P['P']}; D = o._dup(win, o.rows(win)); done = {h[0] for h in o.S(win).get('hv') or []} | {v for v in V if v in D}
    out = []
    for v, x in V.items():
        r = R.get(v) or {}; z = Z.get(o._k(r, SP)) if Z and r else None
        no = '這邊已經有這一場' if v in done else '排除的' if z and z['st'] == 'out' else ''
        nm = (z and (z['tn'] or z['name'])) or NM.get(r.get('u'), r.get('u')) or r.get('g') or ''
        out.append({'vid': v, 'sid': 0, 'u': r.get('u') or '', 'name': nm, 'tt': str(r.get('t') or r.get('f') or '')[:80], 'w': r.get('w') or 0, 'd': r.get('d') or 0, 'why': x.get('why'), 'st': x.get('st') or 'todo', 'st_t': x.get('st_t') or 0, 'n': x.get('n') or 0, 'no': no, 'studio': f'https://studio.youtube.com/video/{v}/copyright'})
    k = {'todo': 0, 'doing': 1, 'skip': 2}; out.sort(key=lambda r: (k.get(r['st'], 0), bool(r['no']), -(r['w'] or 0)))
    return {'ok': True, 'ch': 'old', 't': B.get('t') or 0, 'fixed': int(B.get('ok') or 0), 'L': out, 'run': [s.get('n') or 0, s.get('tot') or 0] if s['run'] else None, 'er': s['er'], 'link': bool(o._jl(win, o.TOK, {}).get('refresh'))}
