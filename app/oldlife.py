"""🏠 舊 YouTube 帳號裡的生活影片（行車記錄…）（V1.6.05，使用者 12/26 04:07：「存在 3060 的其他硬碟、單純下載、不用分析；下載完先統計可以刪多少，我目視核對，刪除鈕讓我按」）.

核對那一頁把一堆歸成「生活」→ 3060 從 YouTube 抓最高畫質 → 檢查（長度、結尾讀得到）→ 慢慢搬到使用者選的 3060 資料夾\\分類\\檔名.mp4.
不建場次、不看動作、不看 AI、不上傳. 刪舊帳號上的影片：只刪使用者在清單裡勾、按下去的那幾部；每一部刪之前再看一次 3060 的檔還在、大小一樣；一部一部慢慢刪.
"""
import base64, json, os, re, subprocess, sys, threading, time
from datetime import datetime
from pathlib import Path

FN, HF = 'yt_old_life.json', 'yt_old_life_files.json'                            # 1060 記做到哪；3060 記存在哪
GAP, DAYDEL, DAYGET = 90, 40, 20                                                 # 隔幾秒刪一部、一天最多刪幾部、抓幾部（改不公開、刪除各 50 點額度，不搶現在的上傳）
FREE = 20e9
DQ_MIN, DQ_MAX, DQ_UP = 10, 60, 10                                               # V1.6.13 一天抓幾部自己調：從 20 開始，順利抓滿就 +10（最多 60），被 YouTube 擋就少三成（最少 10），額度不夠就砍半
_LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def O(win): return G(win)['_side_module']('oldyt')
def OR(win): return G(win)['_side_module']('oldrun')


def load(win):
    c = win.__dict__.get('_oldlife_d')
    if c is None: c = win.__dict__['_oldlife_d'] = O(win)._jl(win, FN, {}) or {}
    c.setdefault('items', {}); c.setdefault('del', []); return c


def save(win):
    with _LK: O(win)._js(win, FN, load(win))


def clean(x, n=80):
    """可以當資料夾、檔名的字."""
    x = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', ' ', str(x or '')); x = re.sub(r'\s+', ' ', x).strip(' .')[:n].strip(' .')
    return '_' + x if re.match(r'(?i)(con|prn|aux|nul|com\d|lpt\d)(\.|$)', x) else x


def rows(win):
    """現在歸成「生活」的每一部 {編號: 那一筆（多一個 cat）}."""
    o = O(win); o.plan(win); return {r['v']: r for r in o.S(win).get('life') or []}


def ready(win):
    """抓好、檢查過、還沒刪、也還沒按刪除的（改回別的分類就不算）."""
    R = rows(win); d = load(win); D = set(d['del']); return [v for v, x in d['items'].items() if x.get('st') == 'done' and v in R and v not in D]


def quota(win, now=None):
    """今天抓幾部（自己調）：{'day', 'n' 今天的量, 'got' 今天開始抓了幾部, 'blk' 今天被擋幾次, 'qe' 額度不夠幾次, 'note' 上次為什麼調}. 換日的時候照昨天的情況調."""
    d = load(win); now = now or time.time(); day = datetime.fromtimestamp(now).strftime('%Y-%m-%d'); q = d.get('dq'); ts = lambda x: datetime.strptime(x, '%Y-%m-%d').timestamp()
    if not isinstance(q, dict) or 'n' not in q: q = d['dq'] = {'day': day, 'n': DAYGET, 'blk': 0, 'qe': 0, 'note': ''}
    t0 = ts(day); cnt = lambda a, b: sum(1 for x in list(d['items'].values()) if a <= float(x.get('g') or 0) < b)
    if q.get('day') != day:
        n = int(q['n']); y0 = ts(q['day']) if q.get('day') else t0; got = cnt(y0, y0 + 86400)
        if q.get('qe'): n2 = max(5, n // 2); why = f'YouTube 額度不夠，{n} → {n2}'
        elif q.get('blk'): n2 = max(DQ_MIN, int(n * .7)); why = f"被 YouTube 擋了 {q['blk']} 次，{n} → {n2}"
        elif got >= n: n2 = min(DQ_MAX, n + DQ_UP); why = f'昨天 {got} 部都順利，{n} → {n2}' if n2 != n else f'昨天 {got} 部都順利，已經是最多'
        else: n2 = n; why = q.get('note') or ''
        if n2 != n: win._wd_log(f'🏠 生活影片：一天抓幾部自己調了（{why}）')
        q.update(day=day, n=n2, blk=0, qe=0, note=why); save(win)
    q['got'] = cnt(t0, t0 + 86400); return q


def _day(win, k): return sum(1 for x in load(win)['items'].values() if time.time() - float(x.get(k) or 0) < 86400)


# ---------- 給畫面 ----------
def info(win):
    R = rows(win); d = load(win); I = d['items']; T = ready(win); n = lambda s: sum(1 for v in R if (I.get(v) or {}).get('st') == s); c = next((I[v] for v in R if (I.get(v) or {}).get('st') == 'run'), None)
    if not R and not I and not d.get('dir'): return None
    s = lambda V, k: sum(float(I[v].get(k) or 0) for v in V)
    q = quota(win)
    return {'dir': d.get('dir') or '', 'dq': {k: q.get(k) for k in ('n', 'got', 'blk', 'note')}, 'on': int(d.get('on') or 0), 'why': d.get('why') or '', 'all': len(R), 'h': round(sum(r['d'] for r in R.values()) / 3600, 1), 'b': sum(r['z'] for r in R.values()), 'done': n('done') + n('gone'), 'err': n('err'), 'left': sum(1 for v in R if (I.get(v) or {}).get('st') not in ('done', 'gone', 'err')),
            'now': {'msg': c.get('msg'), 'pct': c.get('pct'), 'f': c.get('f')} if c and d.get('on') else None, 'ready': len(T), 'rh': round(s(T, 'nd') / 3600, 1), 'rb': s(T, 'size'), 'del': len(d['del']), 'gone': sum(1 for x in I.values() if x.get('st') == 'gone'), 'dwhy': d.get('dwhy') or '',
            'E': [{'f': I[v].get('f'), 'msg': I[v].get('msg')} for v in R if (I.get(v) or {}).get('st') == 'err'][:20]}


def table(win, p=0):
    """核對清單，一頁 20 部（附 3060 上那個檔的 3 張圖）；all＝全部的編號和大小（算總數用）."""
    T = sorted(ready(win), key=lambda v: str(load(win)['items'][v].get('f'))); I = load(win)['items']; R = rows(win); L = []; p = max(0, int(p))
    for v in T[p * 20:p * 20 + 20]:
        x = I[v]
        try: pic = base64.b64encode((_pic(win, v)).read_bytes()).decode()
        except Exception: pic = ''
        L.append({'v': v, 'f': x.get('f'), 'cat': x.get('cat'), 'path': x.get('path'), 'd': R[v]['d'], 'nd': x.get('nd'), 'size': x.get('size'), 'z': R[v]['z'], 'res': x.get('res'), 'pic': pic})
    return {'ok': True, 'n': len(T), 'p': p, 'L': L, 'all': [[v, I[v].get('size') or 0, I[v].get('nd') or 0] for v in T]}


def _pic(win, v): return O(win)._p(win, 'oldlife') / f'{v}.jpg'


# ---------- 按鈕 ----------
def _hl(win, d, timeout=30):
    r = win._hlp_http('helper/oldget', data=d, timeout=timeout)
    if '編號不對' in str(r.get('message') or ''): raise RuntimeError('3060 要先更新到 V1.6.05 以上')
    return r


def do(win, op, d):
    c = load(win)
    if op == 'lifels':
        try: return _hl(win, {'op': 'lls', 'p': str(d.get('p') or '')[:240]})
        except Exception as ex: return {'ok': False, 'message': str(ex)[:120] if isinstance(ex, RuntimeError) else '連不到 3060'}
    if op == 'lifedir':
        try: r = _hl(win, {'op': 'lls', 'p': str(d.get('p') or '')[:240], 'chk': 1})
        except Exception as ex: return {'ok': False, 'message': str(ex)[:120] if isinstance(ex, RuntimeError) else '連不到 3060'}
        if not r.get('ok') or not r.get('p'): return {'ok': False, 'message': r.get('message') or '這個資料夾不能用'}
        c['dir'] = r['p']; save(win); kick(win); return {'ok': True, 'message': '之後都存在這裡'}
    if op == 'lifeon':
        if not c.get('dir'): return {'ok': False, 'message': '先選要存在 3060 的哪個資料夾'}
        if not rows(win): return {'ok': False, 'message': '還沒有歸成「生活」的'}
        for v, x in list(c['items'].items()):
            if x.get('st') == 'err': c['items'].pop(v)
        c['on'] = 1; c['off'] = 0; c['why'] = ''; c['nt'] = 0; save(win); kick(win); return {'ok': True, 'message': '開始抓'}
    if op == 'lifeoff': c['on'] = 0; c['off'] = 1; c['why'] = '停著，手上這部下次從頭抓'; save(win); return {'ok': True, 'message': '停了'}
    if op == 'lifedel':
        V = list(dict.fromkeys(str(v) for v in (d.get('vs') if isinstance(d.get('vs'), list) else [])[:5000])); T = set(ready(win))
        if not V or len(V) != int(d.get('n') or 0) or not set(V) <= T: return {'ok': False, 'message': '清單變了，重新打開核對一次'}
        with _LK: c['del'] += V; c['dwhy'] = ''; c['dt'] = 0; save(win)
        win._wd_log(f'🏠 舊 YouTube 帳號：使用者核對後按了刪除 {len(V)} 部（生活類，3060 都有檔）'); kick(win); return {'ok': True, 'message': f'開始慢慢刪 {len(V)} 部'}
    if op == 'lifestop':
        with _LK: n = len(c['del']); c['del'] = []; c['dwhy'] = ''; save(win)
        return {'ok': True, 'message': f'停了，剩下的 {n} 部不刪'}
    return {'ok': False, 'message': '不認得'}


# ---------- 1060：一部一部做 ----------
def _gone(win): return G(win)['_app_closing']() or getattr(win, '_handoff', False) or G(win)['_side_module']('oldlife').__dict__ is not globals()


def kick(win):
    if win.__dict__.get('_oldlife_on') or win._hlp_role(): return
    d = load(win)
    if d.get('off') and str(d.get('why') or '').startswith('連續 3 部沒成功，先停'): d['off'] = 0; d['er'] = 0; d['why'] = ''      # V1.6.46 程式自己停的
    if d.get('dir') and not d.get('on') and not d.get('off'):                   # V1.6.06 預設就是做：選過資料夾、有還沒抓的 → 自己開始
        try: d['on'] = int(any(r['v'] not in d['items'] or d['items'][r['v']].get('st') == 'run' for r in (O(win).S(win).get('life') or []))) if O(win).plan_now(win) else 0      # V1.6.13 這裡是畫面執行緒：核對表還沒算好就下一分鐘再看
        except Exception: pass
    if not (d.get('on') or d['del']): return
    win.__dict__['_oldlife_on'] = True; threading.Thread(target=_work, args=(win,), name='TikLiveOldLife', daemon=True).start()


def _work(win):
    try:
        while not _gone(win):
            d = load(win); now = time.time()
            if d['del'] and now >= float(d.get('dt') or 0): _del1(win); continue
            if d.get('on') and now >= float(d.get('nt') or 0):
                w = _get1(win)
                if w: d['nt'] = time.time() + w; save(win)
                continue
            if not d.get('on') and not d['del']: return
            time.sleep(3)
    finally: win.__dict__['_oldlife_on'] = False


class Stop(Exception): pass


def _get1(win):
    """抓一部. 回要等幾秒再抓下一部（0＝馬上）."""
    d = load(win); R = rows(win); I = d['items']; o = O(win)
    r = next((R[v] for v in I if v in R and I[v].get('st') == 'run'), None) or next((r for v, r in R.items() if v not in I), None)
    if r is None: d['on'] = 0; d['why'] = '都抓完了，按「核對、刪除」看一次'; save(win); win._wd_log(f"🏠 舊 YouTube 帳號：生活類抓完了，{len(ready(win))} 部可以核對"); return 0
    v = r['v']; x = I.get(v)
    try: w = G(win)['_side_module']('sched').off(win, 'old_life')                # V1.6.13 效能調度裡自己一格「生活影片下載」（預設在跑；跟「舊 YouTube 帳號」分開）
    except Exception: w = ''
    if w: d['why'] = w + '，放行以後自己接著做'; return 20
    q = quota(win)
    if not (x or {}).get('g') and q['got'] >= q['n']: d['why'] = f"今天抓了 {q['got']} 部（今天的量是 {q['n']} 部），明天接著"; return 1800
    try: ys = win._yt_state() or {}
    except Exception: ys = {}
    if float(ys.get('pause_until') or 0) > time.time() and '額度' in str(ys.get('pause_why') or ''): d['why'] = '現在這支帳號的上傳額度用完了，生活影片先不抓（不跟上傳搶）'; return 1800
    if x is None: x = I[v] = {'st': 'run', 'f': (r['f'] or r['t'])[:160]}
    def chk():
        if _gone(win) or not d.get('on'): raise Stop()
        if v not in rows(win): raise Stop()
    def wait(jid, lab):
        bad = 0
        while True:
            chk(); time.sleep(4)
            try: s = win._hlp_http('helper/oldget', data={'op': 'stat', 'id': jid}, timeout=20); bad = 0
            except Exception:
                bad += 1
                if bad > 30: raise RuntimeError('連不到 3060')
                continue
            if s.get('st') in ('done', 'gone', 'err'): return s
            x['msg'] = lab + str(s.get('step') or '')[:80]; x['pct'] = s.get('pct')
    try:
        x['cat'] = r.get('cat') or '生活'; x['msg'] = '準備'; q = {'op': 'lhas', 'vid': v}; h = _hl(win, q)                # 3060 已經存好的（中間斷線、重開過）→ 直接用
        if not h.get('has'):
            if not x.get('un'):
                st = o._state(win, v)
                if not st: raise RuntimeError('YouTube 上找不到這一部')
                if st.get('privacyStatus') == 'private':
                    e = o._priv(win, v, 'unlisted')
                    if e: raise RuntimeError('改不公開沒成功：' + e)
                    x['pv'] = 1
                x['un'] = 1; x['g'] = round(time.time()); save(win)
            if not x.get('jid'):
                a = _hl(win, {'op': 'start', 'vid': v, 'label': '🏠 生活', 'who': '', 'life': 1})
                if not a.get('id'): raise RuntimeError(a.get('message') or '3060 沒有開始')
                x['jid'] = a['id']; save(win)
            s = wait(x['jid'], '')
            if s['st'] != 'done':
                x.pop('jid', None); m = str(s.get('msg') or '3060 重開過'); H = G(win)['_side_module']('hlp2')
                if any(b in m for b in H.YT_BLK): x['blk'] = int(x.get('blk') or 0) + 1; x['msg'] = m[:80] + ' → 休息一下再抓'; quota(win)['blk'] += 1; save(win); return H.YT_REST[min(x['blk'], 4) - 1]
                raise RuntimeError(m)
            a = _hl(win, {'op': 'lkeep', 'id': x['jid'], 'vid': v, 'dir': d['dir'], 'cat': x['cat'], 'name': x['f'], 'd': r['d']})
            if not a.get('id'): raise RuntimeError(a.get('message') or '3060 沒有開始搬')
            wait(a['id'], ''); h = _hl(win, q)
            if not h.get('has'): x.pop('jid', None); raise RuntimeError(h.get('message') or '沒有存成功')
        f = h['has']
        if f.get('pic'): p = _pic(win, v); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(base64.b64decode(f['pic']))
        x.update(st='done', path=f['path'], size=f['size'], nd=f['nd'], res=f['res'], t=round(time.time()), msg=''); d['why'] = ''; d['er'] = 0; pv = x.pop('pv', 0); [x.pop(k, None) for k in ('jid', 'pct', 'bad', 'blk')]; save(win)
        if pv:                                                                   # 私人的東西：抓完改回私人
            try: o._priv(win, v, 'private')
            except Exception: pass
        return 0
    except Stop:
        if v not in rows(win): I.pop(v, None)
        save(win); return 1
    except Exception as ex:
        m = str(ex)[:150]
        if '額度' in m: quota(win)['qe'] += 1
        if '授權過期' in m or '額度' in m or '連不到 3060' in m or '更新到' in m or '效能調度' in m or '重開過' in m or not isinstance(ex, RuntimeError): d['why'] = m if isinstance(ex, RuntimeError) else '3060 沒開或連不到，開機以後自己接著做'; x['msg'] = d['why']; save(win); return 6 * 3600 if '額度' in m else 900 if '授權過期' in m or '更新到' in m else 60
        x['bad'] = int(x.get('bad') or 0) + 1; x['msg'] = m
        if x['bad'] < 3: save(win); return 60
        x['st'] = 'err'; d['er'] = int(d.get('er') or 0) + 1
        if d['er'] >= 3: d['er'] = 0; d['why'] = '連續 3 部沒成功，休息半小時再接著做：' + m; save(win); return 1800      # V1.6.46 不整條停掉
        save(win); return 0


def _del1(win):
    """刪一部：使用者按過的、3060 的檔還在而且大小一樣、YouTube 上也還是那一部，才刪."""
    d = load(win); o = O(win); v = d['del'][0]; x = d['items'].get(v) or {}
    def out(m=''):
        with _LK:
            if v in d['del']: d['del'].remove(v)
            if m: x['nodel'] = m; d['dwhy'] = '有的沒刪：' + m
            save(win)
    if _day(win, 'dt') >= DAYDEL: d['dwhy'] = f'今天刪了 {DAYDEL} 部，明天接著（不搶上傳的額度）'; d['dt'] = time.time() + 1800; save(win); return
    if x.get('st') != 'done' or v not in rows(win) or any(v in OR(win).vids(y) for y in OR(win).load(win)['items']): return out('分類改過了')
    try:
        if O(win)._jl(win, o.TOK, {}).get('channel_id') != O(win)._jl(win, o.LIST, {}).get('ch'): d['del'] = []; d['dwhy'] = '連結的帳號跟清單不一樣，都沒刪'; save(win); return
        h = (_hl(win, {'op': 'lhas', 'vid': v}).get('has') or {})
        if not h or int(h['size']) != int(x['size']): return out('3060 上的檔案不在原本的位置了')
        if o._state(win, v) and v in d['del']: o.api(win, 'DELETE', 'videos', {'id': v})
        elif v not in d['del']: return                                           # 剛剛按了停
    except Exception as ex:
        m = str(ex)[:120] if isinstance(ex, RuntimeError) else '連不到 3060 或網路不穩'; d['dwhy'] = m + '（等一下再試）'; d['dt'] = time.time() + (6 * 3600 if '額度' in m else 600); save(win); return
    x.update(st='gone', dt=round(time.time())); d['dwhy'] = ''; d['dt'] = time.time() + GAP; out()
    try: _pic(win, v).unlink()
    except OSError: pass


# ---------- 3060 ----------
def _roots():
    if os.name != 'nt': return []
    return [f'{c}:\\' for c in 'DEFGHIJKLMNOPQRSTUVWXYZ' if os.path.exists(f'{c}:\\')]


def _ok(p):
    """只准 C 槽以外、真的有的資料夾."""
    try: q = Path(str(p)); return q if str(p) and '..' not in q.parts and any(str(q).upper().startswith(r.upper()) for r in _roots()) and q.is_dir() else None
    except Exception: return None


def h_do(win, d):
    import shutil
    op = d.get('op'); vid = str(d.get('vid') or ''); J = win.__dict__.setdefault('_hlp_j', {})
    if op == 'lls':
        if not d.get('p'):
            L = []
            for r in _roots():
                try: u = shutil.disk_usage(r); L.append({'p': r, 'n': r, 'free': u.free})
                except OSError: pass
            return {'ok': True, 'p': '', 'L': L}
        q = _ok(d['p'])
        if q is None: return {'ok': False, 'message': '3060 上沒有這個資料夾（C 槽不給選）'}
        if d.get('chk'):
            t = q / f'.tlm_{os.urandom(4).hex()}'
            try: t.write_bytes(b'1'); t.unlink()
            except OSError: return {'ok': False, 'message': '這個資料夾不能寫入'}
            return {'ok': True, 'p': str(q)}
        L = []
        try:
            for e in os.scandir(q):
                try:
                    if e.is_dir(follow_symlinks=False) and not e.name.startswith(('$', '.')) and e.name != 'System Volume Information': L.append({'p': e.path, 'n': e.name})
                except OSError: pass
        except OSError: return {'ok': False, 'message': '這個資料夾打不開'}
        return {'ok': True, 'p': str(q), 'up': '' if q.parent == q or str(q) in _roots() else str(q.parent), 'L': sorted(L, key=lambda x: x['n'].casefold())[:500]}
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', vid): return {'ok': False, 'message': '影片編號不對'}
    if op == 'lhas':
        x = (O(win)._jl(win, HF, {}) or {}).get(vid)
        try: good = bool(x) and Path(x['path']).stat().st_size == int(x['size'])
        except OSError: good = False
        return {'ok': True, 'has': x if good else None, 'message': str(win.__dict__.get('_oldlife_e', {}).get(vid) or '')}
    if op == 'lkeep':
        f = OR(win).h_file(win, str(d.get('id') or '')); q = _ok(d.get('dir'))
        if f is None: return {'ok': False, 'message': '抓好的檔不見了，重新下載'}
        if q is None: return {'ok': False, 'message': '選的資料夾不見了（硬碟拔掉？）'}
        if shutil.disk_usage(str(q)).free < f.stat().st_size + FREE: return {'ok': False, 'message': '3060 那顆硬碟剩不到 20 GB'}
        jid = os.urandom(8).hex(); x = J[jid] = {'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'oldlife', 'label': '🏠 生活', 'who': '', 'fn': '存到選的資料夾', 'step': '檢查、存到選的資料夾'}
        threading.Thread(target=_h_keep, args=(win, jid, x, f, q, vid, d), name='TikLiveHelperLife', daemon=True).start(); return {'ok': True, 'id': jid}
    return {'ok': False, 'message': '不認得'}


def _h_keep(win, jid, x, f, q, vid, d):
    g = G(win); ff = win._experiment_ffmpeg(); E = win.__dict__.setdefault('_oldlife_e', {}); E.pop(vid, None); kw = g['_no_window_kwargs'](low_priority=True); to = None
    try:
        x['st'] = 'run'; x['t1'] = time.time(); w, h, _c, nd = g['ffmpeg_info'](ff, f); want = float(d.get('d') or 0)
        if not w or not nd or abs(nd - want) > max(3, want * .01): raise RuntimeError(f'抓下來的長度不對（{nd:.0f}／{want:.0f} 秒）')
        r = subprocess.run([str(ff), '-hide_banner', '-v', 'error', '-nostdin', '-ss', f'{max(0, nd - 6):.2f}', '-i', str(f), '-map', '0:v:0', '-f', 'null', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=300, **kw)
        if r.returncode: raise RuntimeError('抓下來的檔結尾讀不到')
        P = []
        for k in (.05, .5, .95): P += ['-ss', f'{nd * k:.2f}', '-i', str(f)]
        fl = ''.join(f'[{i}:v:0]scale=240:136:force_original_aspect_ratio=decrease,pad=240:136:(ow-iw)/2:(oh-ih)/2,setsar=1[a{i}];' for i in range(3)) + '[a0][a1][a2]hstack=3[o]'
        r = subprocess.run([str(ff), '-hide_banner', '-v', 'error', '-nostdin', *P, '-filter_complex', fl, '-map', '[o]', '-frames:v', '1', '-q:v', '6', '-f', 'mjpeg', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=300, **kw); pic = base64.b64encode(r.stdout).decode() if r.returncode == 0 else ''
        D = q / (clean(d.get('cat'), 40) or '生活'); D.mkdir(exist_ok=True); b = clean(re.sub(r'\.\w{2,4}$', '', str(d.get('name') or '')), 120) or vid; to = D / f'{b}.mp4'; n = 2; size = f.stat().st_size
        while to.exists(): to = D / f'{b} ({n}).mp4'; n += 1                      # 同名的不蓋掉
        g['_calm_move'](win, f, to)
        if to.stat().st_size != size: raise RuntimeError('搬過去以後大小不對')
        with _LK: o = O(win); A = o._jl(win, HF, {}) or {}; A[vid] = {'path': str(to), 'size': size, 'nd': round(nd, 1), 'res': f'{w}×{h}', 'pic': pic}; o._js(win, HF, A)
        x['kept'] = 1; x['st'] = 'taken'; x['pct'] = 100; x['step'] = '存好了'
    except Exception as ex: x['st'] = 'err'; x['msg'] = E[vid] = str(ex)[:160] if isinstance(ex, RuntimeError) else f'沒存成功（{type(ex).__name__}）'
    finally: x['end'] = time.time(); win._hlp_joblog(x)
