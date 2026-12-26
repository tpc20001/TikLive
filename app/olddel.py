"""🗑 舊 YouTube 帳號：慢慢刪（V1.6.08，舊帳號排程第 63～67、107 項）.

使用者 12/26：「20003 已經有完整的檔案，20001 才可以刪」「重疊的照 TikLive 的版本」「先統計、我看過、按下去才刪」.
三種分開看、分開按：done＝已經收進來、傳好新的；dup＝TikLive 本來就有的那場；out＝他排除的主播（沒有別的備份，另外警告）.
按了才刪，一部一部、一天最多 40 部（跟生活類一起算）；done、dup 每一部刪之前都再問 YouTube 兩邊實際多長，新的比較短就不刪、寫下來.
"""
import json, sys, threading, time

FN = 'yt_old_del.json'
GAP, DAY = 90, 40
KIND = {'done': '收進來、傳好新的', 'sc': 'SortCut 那批，傳好新的（刪 3060 上的原檔）', 'dup': 'TikLive 本來就有', 'out': '排除的主播'}
WAIT = 86400                                                                    # V1.6.23 排除滿一天才會自己刪（按錯了來得及復原）
_LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def O(win): return M(win, 'oldyt')


def load(win):
    c = win.__dict__.get('_olddel_d')
    if c is None: c = win.__dict__['_olddel_d'] = O(win)._jl(win, FN, {}) or {}
    c.setdefault('q', []); c.setdefault('gone', {}); c.setdefault('no', {}); return c


def save(win):
    win.__dict__.pop('_olddel_i', None)
    with _LK: O(win)._js(win, FN, load(win))


def auto(win):
    """V1.6.23 使用者 12/27 03:32：「既然我都排除了，就代表我已經授權可以刪除了」→ 他打開這個開關以後，排除滿一天的自己排進來慢慢刪（只有 YouTube 上的，3060 本機的檔不碰）."""
    d = load(win); now = time.time()
    if not d.get('ao') or now - float(win.__dict__.get('_olddel_at') or 0) < 600: return
    win.__dict__['_olddel_at'] = now; o = O(win); W = o._jl(win, o.WHO, {}); SP = o._sp(win); A = cand(win, 'out')
    L = [r for r in A.values() if now - float((W.get(o._k(r, SP)) or {}).get('t') or now) >= WAIT]; n = 200 - sum(1 for x in d['q'] if x['k'] == 'out')
    if not L or n <= 0: return
    L.sort(key=lambda r: (r['w'] or 0, r['v']))
    with _LK: d['q'] += [{'v': r['v'], 'k': 'out', 'sid': 0, 'd': r['d'], 'f': (r['f'] or r['t'])[:120], 'a': 1} for r in L[:n]]; save(win)


def cand(win, kind, fresh=False):
    """{編號: 那一筆}：現在可以刪的（已經排了、刪了、上次檢查不過的不算）."""
    o = O(win); d = load(win); R = {r['v']: r for r in o.rows(win)}; P = {}
    if kind in ('done', 'sc'): P = {x['v']: x['sid'] for x in M(win, 'oldrun').ready_del(win)['ok']}
    elif kind == 'dup':
        if fresh: win.__dict__.pop('_oldrun_dp', None)
        ok = set(M(win, 'oldrun').dups(win)['ok']); P = {v: sid for v, sid, *_ in o.S(win).get('hv') or [] if v in ok}
    elif kind == 'out':
        o.plan(win); K = {z['k'] for z in o.plan(win)['P'] if z['st'] == 'out'}; SP = o._sp(win); P = {v: 0 for v, r in R.items() if o._k(r, SP) in K}
    if kind != 'out' and P and kind != 'sc':                                                     # 同一個檔傳了兩次的：多的那部一起
        T = {(o.norm(r['f'] or r['t']), r['z']): P[r['v']] for r in (R[v] for v in P if v in R) if r['z']}; DP = o._dup(win, o.rows(win))
        for v in DP:
            r = R.get(v); s = T.get((o.norm(r['f'] or r['t']), r['z'])) if r else None
            if s is not None: P[v] = s
    P = {v: s for v, s in P.items() if v in R and (R[v].get('src') == 'sc') == (kind == 'sc')}      # V1.6.11 3060 本機的檔和 YouTube 上的分開：絕對不會拿本機的編號去叫 YouTube 刪
    Q = {x['v'] for x in d['q']}; return {v: dict(R[v], sid=s) for v, s in P.items() if v in R and v not in Q and v not in d['gone'] and v not in d['no']}


def info(win):
    z = win.__dict__.get('_olddel_i')
    if z and time.time() - z[0] < 60: return z[1]                              # 一萬多部算三次：一分鐘算一次就好（畫面開著才會問）
    r = _info(win); win.__dict__['_olddel_i'] = (time.time(), r); return r


def _info(win):
    d = load(win); C = {k: cand(win, k) for k in KIND}
    o = O(win); W = o._jl(win, o.WHO, {}); SP = o._sp(win); now = time.time(); qo = [x for x in d['q'] if x['k'] == 'out']
    return {'ao': int(d.get('ao') or 0), 'aw': sum(1 for r in C['out'].values() if now - float((W.get(o._k(r, SP)) or {}).get('t') or now) < WAIT), 'aq': len(qo), 'day': DAY, 'td': today(win), 'k': {k: {'n': len(c), 'h': round(sum(r['d'] for r in c.values()) / 3600)} for k, c in C.items()}, 'q': len(d['q']), 'gone': len(d['gone']), 'no': len(d['no']), 'why': d.get('why') or '',
            'NO': [{'f': x.get('f'), 'why': x.get('why')} for x in list(d['no'].values())[-10:]]}


def table(win, kind, p=0):
    if kind not in KIND: return {'ok': False, 'message': '不認得'}
    NM = dict(getattr(win, 'streamer_names', {}) or {}); L = sorted(cand(win, kind).values(), key=lambda r: (r['w'] or 0, r['v'])); p = max(0, int(p))
    return {'ok': True, 'n': len(L), 'p': p, 'h': round(sum(r['d'] for r in L) / 3600), 'L': [{'v': r['v'], 'f': r['f'] or r['t'], 'nm': NM.get(r['u'], r['u'] or r['g']), 'd': r['d'], 'w': r['w'], 'h': r['h'], 'lb': win._sid_label(r['sid']) if r['sid'] else ''} for r in L[p * 50:p * 50 + 50]], 'all': [[r['v'], r['d']] for r in L]}


def do(win, op, d):
    c = load(win)
    if op == 'delgo':
        k = str(d.get('kind') or ''); V = list(dict.fromkeys(str(v) for v in (d.get('vs') if isinstance(d.get('vs'), list) else [])[:20000])); A = cand(win, k, True) if k in KIND else {}
        if not V or len(V) != int(d.get('n') or 0) or not set(V) <= set(A): return {'ok': False, 'message': '清單變了，重新打開核對一次'}
        with _LK: c['q'] += [{'v': v, 'k': k, 'sid': A[v]['sid'], 'd': A[v]['d'], 'f': (A[v]['f'] or A[v]['t'])[:120]} for v in V]; c['why'] = ''; c['nt'] = 0; save(win)
        win._wd_log(f'🗑 舊 YouTube 帳號：使用者核對後按了刪除 {len(V)} 部（{KIND[k]}）'); kick(win); return {'ok': True, 'message': f'開始慢慢刪 {len(V)} 部（一天最多 {DAY} 部）'}
    if op == 'delauto1':                                                        # 畫面上先給他看總數、按了確定才會到這裡
        n = len(cand(win, 'out')); c['ao'] = 1; c['why'] = ''; win.__dict__.pop('_olddel_at', None); save(win); win._wd_log(f'🗑 舊 YouTube 帳號：使用者打開「排除的自動刪」（現在 {n} 部）'); auto(win); kick(win)
        return {'ok': True, 'message': f'打開了：排除滿一天的會慢慢刪（一天最多 {DAY} 部）'}
    if op == 'delauto0':
        with _LK: n = sum(1 for x in c['q'] if x.get('a')); c['ao'] = 0; c['q'] = [x for x in c['q'] if not x.get('a')]; save(win)
        return {'ok': True, 'message': '關掉了，排除的不會再自己刪'}
    if op == 'delstop':
        with _LK: n = len(c['q']); c['q'] = []; c['ao'] = 0; c['why'] = ''; save(win)
        return {'ok': True, 'message': f'停了，剩下的 {n} 部不刪'}
    if op == 'delretry': c['no'] = {}; save(win); return {'ok': True, 'message': '下次再檢查一次'}
    return {'ok': False, 'message': '不認得'}


def _gone(win): return G(win)['_app_closing']() or getattr(win, '_handoff', False) or M(win, 'olddel').__dict__ is not globals()


def kick(win):
    if not win._hlp_role() and load(win).get('ao') and not win.__dict__.get('_olddel_au'):
        win.__dict__['_olddel_au'] = True
        def go():
            try: auto(win)
            except Exception: pass
            finally: win.__dict__['_olddel_au'] = False
        threading.Thread(target=go, name='TikLiveOldDelAuto', daemon=True).start()
    if win.__dict__.get('_olddel_on') or win._hlp_role() or not load(win)['q']: return
    win.__dict__['_olddel_on'] = True; threading.Thread(target=_work, args=(win,), name='TikLiveOldDel', daemon=True).start()


def _work(win):
    try:
        while not _gone(win):
            d = load(win)
            if not d['q']: return
            if time.time() >= float(d.get('nt') or 0): _one(win)
            time.sleep(2)
    finally: win.__dict__['_olddel_on'] = False


def _mine(win, vs):
    """現在上傳用的帳號：這幾部實際多長、處理完沒 → {編號: 秒}（沒處理完、不見了的不在裡面）."""
    acc = win._yt_access()
    if not acc: raise RuntimeError('現在的 YouTube 帳號連不上')
    _, Ap = win._yt_urls(); c, _h, b = win._yt_http('GET', Ap + '/youtube/v3/videos?part=status,contentDetails&id=' + ','.join(vs[:50]), headers={'Authorization': 'Bearer ' + acc})
    if c != 200: raise RuntimeError(f'YouTube 回 {c}')
    return {x['id']: O(win)._dur((x.get('contentDetails') or {}).get('duration')) for x in json.loads(b.decode('utf-8')).get('items') or [] if (x.get('status') or {}).get('uploadStatus') == 'processed'}


def _segs(win, x):
    y = next((y for y in M(win, 'oldrun').load(win)['items'] if int(y.get('sid') or 0) == int(x['sid'])), None); return M(win, 'oldrun').vids(y) if y else [x['v']]


def check(win, x):
    """刪之前最後一次比：新的加起來至少要跟舊的一樣長（差 2% 或 1 分鐘以內）. 回不能刪的原因，''＝可以."""
    if x['k'] == 'out': return ''
    I = [i for i in win._yt_q().get('items') or [] if int(i.get('sid') or 0) == int(x['sid'])]; N = [str(i['vid']) for i in I if i.get('vid') and i.get('state') == 'ready']
    if not N or len(N) != len(I): return '新的還沒全部傳好'
    new = _mine(win, N)
    if len(new) != len(N): return '新的那幾部有的不在或還沒處理完'
    R = {r['v']: r for r in O(win).rows(win)}; r = R.get(x['v']) or {}; seg = {x['v']} if x['k'] == 'dup' else set()
    if x['k'] == 'done': y = next((y for y in M(win, 'oldrun').load(win)['items'] if int(y.get('sid') or 0) == int(x['sid'])), None); seg = set(M(win, 'oldrun').vids(y)) if y else {x['v']}
    if x['k'] == 'dup': seg |= {v for v, sid, *_ in O(win).S(win).get('hv') or [] if int(sid) == int(x['sid'])}
    if x['k'] == 'sc': s = sum(new.values()); old = sum(R[v]['d'] for v in _segs(win, x) if v in R); return '' if old and s + max(60, old * .02) >= old else f'新的比較短（{s / 3600:.2f}／{old / 3600:.2f} 小時），留著'
    seg = {v for v in seg if not M(win, 'oldsc').is_sc(v)}; A = [v for v in seg if v not in load(win)['gone']][:50] or [x['v']]; j = O(win).api(win, 'GET', 'videos', {'part': 'contentDetails', 'id': ','.join(A)}); old = sum(O(win)._dur((z.get('contentDetails') or {}).get('duration')) for z in j.get('items') or [])
    s = sum(new.values()); return '' if s + max(60, old * .02) >= old else f'新的比較短（{s / 3600:.2f}／{old / 3600:.2f} 小時），留著'


def today(win): return sum(1 for x in load(win)['gone'].values() if x.get('k') != 'sc' and time.time() - float(x.get('t') or 0) < 86400) + M(win, 'oldlife')._day(win, 'dt')


def _one(win):
    d = load(win); o = O(win); x = next((y for y in d['q'] if y['k'] != 'out'), d['q'][0]); v = x['v']      # 他自己按的先刪，排除的在後面慢慢刪
    def out(why=''):
        with _LK:
            if x in d['q']: d['q'].remove(x)
            if why: d['no'][v] = {'f': x.get('f'), 'why': why}
            save(win)
    if x['k'] != 'sc' and today(win) >= DAY: d['why'] = f'今天刪了 {DAY} 部，明天接著（不搶上傳的額度）'; d['nt'] = time.time() + 1800; save(win); return
    try:
        if x['k'] != 'sc' and o._jl(win, o.TOK, {}).get('channel_id') != o._jl(win, o.LIST, {}).get('ch'): d['q'] = []; d['why'] = '連結的帳號跟清單不一樣，都沒刪'; save(win); return
        d['q'].remove(x); still = v in cand(win, x['k']) or (x['k'] == 'done' and not M(win, 'oldsc').is_sc(v) and any(int(z['sid']) == int(x['sid']) for z in M(win, 'oldrun').ready_del(win)['ok'])); d['q'].insert(0, x)      # 分類、上傳的狀況有沒有變
        if not still and x['k'] == 'out': return out()                          # 改回來了、不排除了：拿掉就好
        if not still: return out('狀況變了（分類改過，或新的那部不見、被擋）')
        w = check(win, x)
        if w: return out(w)
        if x not in d['q']: return                                              # 剛剛按了停
        if x['k'] == 'sc':                                                      # 3060 上的原檔（使用者按過；新的 YouTube 剛確認過一樣長）
            r = win._hlp_http('helper/oldget', data={'op': 'scdel', 'vid': v, 'size': int(next(z['z'] for z in o.rows(win) if z['v'] == v))}, timeout=30)
            if not r.get('ok'): return out(str(r.get('message') or '3060 沒刪成'))
        elif M(win, 'oldsc').is_sc(v): return out('編號不對')
        elif o._state(win, v): o.api(win, 'DELETE', 'videos', {'id': v})
    except Exception as ex:
        m = str(ex)[:120] if isinstance(ex, RuntimeError) else '網路不穩'; d['why'] = m + '（等一下再試）'; d['nt'] = time.time() + (6 * 3600 if '額度' in m else 600); save(win); return
    d['gone'][v] = {'t': round(time.time()), 'd': x['d'], 'sid': x['sid'], 'k': x['k']}; d['why'] = ''; d['nt'] = time.time() + (10 if x['k'] == 'sc' else GAP); out()
    if x['k'] == 'sc': SC = M(win, 'oldsc'); c = SC.load(win); SC.put(win, dict(c, rows=[r for r in c['rows'] if r['v'] != v])); return
    s = o.S(win); L = [r for r in o.rows(win) if r['v'] != v and r.get('src') != 'sc']; z = o._jl(win, o.LIST, {}); z['rows'] = L; mt = o._p(win, o.LIST).stat().st_mtime; o._js(win, o.LIST, z)
    try: import os; os.utime(o._p(win, o.LIST), (mt, mt))                       # 「上次讀清單」的時間不要變
    except OSError: pass
    s['rows'] = L; [s.pop(k, None) for k in ('all', 'sum', 'plan')]
