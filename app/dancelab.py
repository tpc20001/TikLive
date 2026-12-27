"""💃 B03 跳舞實驗室（使用者 12/26 17:2x）：1060 這邊的主機——選一位主播、列出她跳舞的片段、派工作給 3060、收結果、給頁面看.

想法：她跳舞放的都是同一份短音樂 → 不用知道歌名，比「是不是同一段聲音」就好 → 同一段音樂的歸成一組（之後對到同一拍、做瞬間換裝）.
分工：1060 只列片段、給聲音（一段幾十秒，解開而已）、收結果；算指紋和分組都在 3060 的工人（singlab_core.py 的 dfp_／dgroup，只用 CPU，不碰顯示卡）.
資料：_DB_SSD/dancelab/（cfg.json 選了誰、鬆緊；一位一個資料夾：fp.jsonl 指紋、meta.json 每一段算得怎樣、grp.json 分組、edit.json 你按過的、log.json 紀錄）. 只有編號和數字，沒有檔名、路徑.
規則：只看選的那一位；原本的影片、精彩清單一律不動；按停就停、算過的不重算.
"""
import base64, hashlib, json, os, re, subprocess, sys, threading, time
from pathlib import Path

FPV, GRV, ALV = 1, 1, 1                                                         # 要跟 singlab_core.py 的 DFP_VER／DGR_VER／DAL_VER 一樣：不一樣的會重算
SR, PAD, BATCH, MINS = 11025, 3.0, 20, 5.0                                       # 取樣、前後多拿幾秒、一批幾段、太短的不收
LVN = {1: '嚴', 2: '普通', 3: '鬆'}
_LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def SL(win): return M(win, 'singlab')


def _jl(p, d):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def js(p, o):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_name(f'{p.stem}.{threading.get_ident()}.tmp'); tp.write_text(json.dumps(o, ensure_ascii=False), encoding='utf-8')      # V1.6.29 每條執行緒用自己的暫存檔
    for i in range(4):
        try: os.replace(tp, p); return
        except PermissionError:                                                 # 剛好有人在讀：等一下再換
            if i == 3: raise
            time.sleep(0.05)


def root(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'dancelab'
def uh(u): return hashlib.sha1(('dl:' + str(u).lower()).encode('utf-8')).hexdigest()[:12]
def udir(win, u): return root(win) / uh(u)
def S(win): return win.__dict__.setdefault('_dlab', {'aud': {}, 'c': {}, 'd': {}})      # 記憶體裡的（熱更新也留著）


def cfg(win):
    s = S(win)
    if 'cfg' not in s: c = _jl(root(win) / 'cfg.json', {}); s.setdefault('cfg', c if isinstance(c, dict) else {})
    return s['cfg']


def cfg_save(win): js(root(win) / 'cfg.json', cfg(win))


def dat(win, u, k):
    """這一位的一份資料（meta／grp／edit／log），讀一次放記憶體."""
    s = S(win)['d'].setdefault(uh(u), {})
    if k not in s:
        v = _jl(udir(win, u) / f'{k}.json', None); s.setdefault(k, v if isinstance(v, list if k == 'log' else dict) else [] if k == 'log' else {})
    return s[k]


def dsave(win, u, k):
    with _LK: js(udir(win, u) / f'{k}.json', dat(win, u, k))


def note(win, u, m):
    """紀錄：只寫數字和編號，留最近 200 筆."""
    L = dat(win, u, 'log'); L.append({'t': round(time.time()), 'm': str(m)[:160]}); del L[:-200]
    try: dsave(win, u, 'log'); win._wd_log('💃 跳舞實驗室：' + str(m)[:160])
    except Exception: pass


# ---------------- 主播、片段 ----------------
def _ok(x): return x.get('k') == 'dance' and not x.get('del') and not x.get('hid') and int(x.get('fb') or 0) >= 0 and int(x.get('sid') or 0) > 0


def hosts(win):
    """有跳舞片段的主播（封存、Others 也可以選）."""
    C = {}; NM = getattr(win, 'streamer_names', {}) or {}; oth = {}
    try: oth = {v.get('u'): v.get('name') for v in win._others().values() if v.get('u')}
    except Exception: pass
    for x in list(win._jh_load('items', {}).values()):
        if not _ok(x) or float(x.get('d') or 0) < MINS: continue
        c = C.setdefault(str(x.get('u') or ''), [0, set(), 0.0]); c[0] += 1; c[1].add(int(x['sid'])); c[2] += float(x.get('d') or 0)
    W = {}; A = sorted({z for c in C.values() for z in c[1]})                    # V1.6.32 最近一段是哪天
    try:
        for i in range(0, len(A), 400): W.update(G(win)['_side_module']('songcut')._when(win, A[i:i + 400]))
    except Exception: pass
    L = [{'u': u, 'nm': NM.get(u) or oth.get(u) or u, 'n': c[0], 'm': len(c[1]), 'h': round(c[2] / 3600, 1), 'w': round(max(W.get(z, 0) for z in c[1])), 'did': int((udir(win, u) / 'grp.json').exists())} for u, c in C.items() if u]
    L.sort(key=lambda x: (-x['did'], -x['n'], x['nm'])); return {'ok': True, 'L': L, 'u': cfg(win).get('u') or ''}


def clips(win, u, fresh=False):
    """這一位的跳舞片段（一分鐘算一次）：同一場連在一起的（中間不到 2 秒）當一段、重疊的只留長的. 編號 k＝場次_開始秒數，固定不變."""
    s = S(win)['c']; c = s.get(u); now = time.time()
    if c and not fresh and now - c['t'] < 60: return c
    from datetime import datetime
    I = [x for x in list(win._jh_load('items', {}).values()) if x.get('u') == u and _ok(x)]; sh = 0; per = {}; L = []; ed = dat(win, u, 'edit'); drop = set(ed.get('drop') or [])
    for x in I:
        if float(x.get('d') or 0) < MINS: sh += 1; continue
        per.setdefault(int(x['sid']), []).append({'t': float(x['t']), 'd': float(x['d']), 'id': str(x.get('id') or ''), 'sc': round(float(x.get('sc') or 0), 2), 'ai': round(100 * float(x['ai'].get('p') or 0)) if isinstance(x.get('ai'), dict) else 0, 'fav': int(bool(x.get('fav'))), 'f': str(x.get('f') or '')})
    T0 = {}
    for sid, sa, ep in win._web_db('SELECT id, started_at, live_start_epoch FROM sessions WHERE username=? COLLATE NOCASE', (u,)) or []:
        try: T0[int(sid)] = float(ep) if ep else datetime.fromisoformat(str(sa)).timestamp()
        except Exception: pass
    vi = win._vb_index() or {}; ytm = win._yt_linkmap() or {}; dup = jn = two = 0
    for sid, X in per.items():
        X.sort(key=lambda z: (z['t'], -z['d'])); o = []
        for z in X:
            p = o[-1] if o else None; e = p['t'] + p['d'] if p else 0
            if p and z['t'] < e and min(e, z['t'] + z['d']) - z['t'] >= 0.5 * min(z['d'], p['d']):      # 疊在一起一半以上：同一段剪了兩次（重找、手動剪的）
                dup += 1; p['fav'] |= z['fav']
                if z['d'] > p['d'] * 1.5: z['fav'] |= p['fav']; o[-1] = z
                continue
            if p and -1.0 <= z['t'] - e < 2.0: p.update(d=round(z['t'] + z['d'] - p['t'], 1), fav=p['fav'] | z['fav'], ai=max(p['ai'], z['ai']), j=int(p.get('j') or 1) + 1); jn += 1; continue
            o.append(z)
        lo = bool(vi.get(sid)); y = sid in ytm
        for z in o:
            k = f"{sid}_{int(round(z['t']))}"; fy = z['f'].startswith('yt:')
            L.append({'k': k, 'sid': sid, 't': round(z['t'], 1), 'd': round(z['d'], 1), 'id': z['id'], 'sc': z['sc'], 'ai': z['ai'], 'fav': z['fav'], 'w': round(T0[sid] + z['t']) if sid in T0 else 0, 'src': 'lo' if lo or not fy else 'yt' if fy or y else '', 'yt': z['f'][3:] if fy else '', 'x': int(k in drop), 'j': int(z.get('j') or 0)})
    L.sort(key=lambda z: (-z['w'], z['k'])); K = {}
    L = [K.setdefault(z['k'], z) for z in L if z['k'] not in K]; W = sorted((z for z in L if z['w']), key=lambda z: z['w']); bad = set()      # V1.6.28 同一段時間錄了兩份（兩個場次疊在一起）：只留一份，留這台有檔的、標 ⭐ 的、長的
    for i, z in enumerate(W):
        for q in W[i + 1:]:
            if q['w'] >= z['w'] + z['d']: break
            if q['sid'] == z['sid'] or z['k'] in bad or q['k'] in bad or min(z['w'] + z['d'], q['w'] + q['d']) - q['w'] < .6 * min(z['d'], q['d']): continue
            o_ = min((z, q), key=lambda x: (x['src'] == 'lo', x['fav'], x['d'])); bad.add(o_['k']); (q if o_ is z else z)['fav'] |= o_['fav']; two += 1
    if bad: L = [z for z in L if z['k'] not in bad]; K = {z['k']: z for z in L}
    c = s[u] = {'t': now, 'L': L, 'K': K, 'short': sh, 'dup': dup, 'raw': len(I), 'jn': jn, 'two': two}
    for q in [q for q in s if q != u]: s.pop(q, None)
    return c


def good(z, m):
    """這一段的指紋還能用嗎（同一版算法、長度沒變）."""
    return bool(m and int(m.get('v') or 0) == FPV and not m.get('err') and abs(float(m.get('cd') or 0) - z['d']) <= 1.5)


def dead(z, m): return bool(m and m.get('err') and int(m.get('try') or 0) >= 3 and abs(float(m.get('cd') or 0) - z['d']) <= 1.5)


def todo(win, u, now=None):
    """還沒算指紋的，照先後：標 ⭐ 的 → 這台有檔的 → YouTube 的，各自新的先."""
    now = now or time.time(); Me = dat(win, u, 'meta'); c = cfg(win); yb = now < float(c.get('ytnx') or 0)
    L = [z for z in clips(win, u)['L'] if not z['x'] and z['src'] and not good(z, Me.get(z['k'])) and not dead(z, Me.get(z['k']))]
    W = [z for z in L if now >= float((Me.get(z['k']) or {}).get('nx') or 0) and not (yb and z['src'] == 'yt')]
    W.sort(key=lambda z: (-z['fav'], z['src'] != 'lo', -z['w'])); return W, L


def usable(win, u):
    """可以拿去分組的片段：指紋好好的、點夠多、你沒有拿掉."""
    Me = dat(win, u, 'meta'); return [z['k'] for z in clips(win, u)['L'] if not z['x'] and good(z, Me.get(z['k'])) and int(Me[z['k']].get('n') or 0) >= 30]


def gsig(win, u, K=None): return hashlib.sha1((f"{GRV}|{int(cfg(win).get('lv') or 2)}|" + ','.join(sorted(K if K is not None else usable(win, u)))).encode()).hexdigest()[:16]


# ---------------- 派工作（singlab.poll 會來問；在它的鎖裡，要快）----------------
def want(win): c = cfg(win); return bool(c.get('on') and c.get('u'))


def hold(win):
    """現在為什麼不派（空＝可以）."""
    try: return M(win, 'sched').off(win, 'dance_lab')
    except Exception: return ''


def _est(win, u, n):
    V = sorted(float(m.get('sec') or 0) for m in list(dat(win, u, 'meta').values()) if m.get('sec') and not m.get('err'))[-400:]; return round(n * (V[len(V) // 2] if V else 2.5) + 3, 1)


def nxt(win, who='3060', fly=()):
    c = cfg(win); u = c.get('u'); now = time.time(); fly = [j for j in fly or () if str(j.get('kind')) in ('dfp', 'dgrp', 'dal')]; kd = {j['kind'] for j in fly}
    if not want(win) or now < float(c.get('nx') or 0) or hold(win): return None
    W, _L = todo(win, u, now); bz = {z['k'] for j in fly for z in j.get('clips') or []}      # V1.6.25 另一台正在算的那幾段不要重複派
    if bz: W = [z for z in W if z['k'] not in bz]
    if who == '4080':
        try: far = M(win, 'hlp2').P(win).far()
        except Exception: far = True
        if far and W: W = [z for z in W if z['src'] == 'lo']                    # 4080 帶出門：YouTube 的網址只有家裡的網路能用
        if far and not W: return None
    base = {'run': time.strftime('%m%d%H%M%S') + os.urandom(2).hex(), 'sid': 0, 'u': u, 'uh': uh(u), 'wf': {'id': 'dl', 'nm': '💃 跳舞實驗室'}, 'parts': [], 'rg': None, 't': round(now), 'auto': 1}
    if W: B = W[:BATCH]; return dict(base, kind='dfp', clips=[{'k': z['k']} for z in B], cd={z['k']: z['d'] for z in B}, dur=round(sum(z['d'] for z in B)), est=[['dfp', '', _est(win, u, len(B)), 0]])
    K = usable(win, u); g = dat(win, u, 'grp')
    if len(K) < 2 or kd & {'dfp', 'dgrp'}: return None                          # 另一台還在算指紋、分組：等它
    if g.get('sig') == gsig(win, u, K): return _aln_job(win, u, base, {x['g'] for j in fly for x in j.get('G') or []})
    return dict(base, kind='dgrp', keys=sorted(K), lv=int(c.get('lv') or 2), sig=gsig(win, u, K), dur=len(K), est=[['dgrp', '', round(5 + len(K) * 0.05), 0]])


def need(win):
    """現在有沒有要 3060 做的（1060 每一輪問一次：有的話、工人又沒開，就把它開起來）."""
    try:
        u = cfg(win).get('u')
        if not want(win) or hold(win) or time.time() < float(cfg(win).get('nx') or 0): return False
        if todo(win, u)[0]: return True
        K = usable(win, u); return len(K) >= 2 and (dat(win, u, 'grp').get('sig') != gsig(win, u, K) or bool(al_todo(win, u)))
    except Exception: return False


def al_todo(win, u, F=None):
    """要對到同一拍的：[(哪一組, 標準版, [[片段, 大概差幾秒]])]. 一組最多最近的 60 段；標準版換了才整組重對，新加的只對新的."""
    AL = dat(win, u, 'aln'); AL = AL.get('G') or {} if AL.get('v') == ALV else {}; K = clips(win, u)['K']; out = []
    for z in F if F is not None else final(win, u):
        if z['lk'] < 0 or z['ref'] not in {m[0] for m in z['M']}: continue
        a = AL.get(str(z['id'])) or {}; hv = a.get('M') or {} if a.get('ref') == z['ref'] else {}; o = {}
        for m in z['M']: o.setdefault(m[0], m[1])
        L = [[k, o[k]] for k in sorted((k for k in o if k != z['ref'] and k in K), key=lambda k: -K[k]['w'])[:60] if k not in hv]
        if L or a.get('ref') != z['ref']: out.append((z['id'], z['ref'], L))
    return out


def _aln_job(win, u, base, skip=()):
    T = [x for x in al_todo(win, u) if x[0] not in skip]; G_ = []; n = 0
    for g, r, L in T:
        if n >= 40: break
        G_.append({'g': g, 'ref': r, 'M': L[:40]}); n += len(L[:40]) + 1
    return dict(base, kind='dal', G=G_, dur=n, est=[['dal', '', round(3 + n * 0.4), 0]]) if G_ else None


def _fin_aln(win, u, j, res):
    """對好拍子的：每一段差幾秒（準到幾毫秒）、多有把握、有沒有越差越多；這首的拍子在哪."""
    d = dat(win, u, 'aln'); AL = dict(d.get('G') or {}) if d.get('v') == ALV else {}; jg = {int(x['g']): x for x in j.get('G') or []}; n = ok_ = 0; f = lambda v: round(float(v), 4)
    for g in res.get('G') or []:
        q = jg.get(int(g.get('g') or 0))
        if not q or g.get('ref') != q['ref']: continue
        o = AL.get(str(g['g'])) or {}; ks = {m[0] for m in q['M']}
        o = {'ref': q['ref'], 'M': dict(o.get('M') or {})} | {k: o[k] for k in ('bpm', 'bc', 'bt') if k in o} if o.get('ref') == q['ref'] else {'ref': q['ref'], 'M': {}}
        if g.get('err'): o.update(bpm=0, bc=0, bt=[]); o['M'].update({k: [None, -1, 0] for k in ks})
        else:
            o.update(bpm=round(float(g.get('bpm') or 0), 1), bc=int(g.get('bc') or 0), bt=[round(float(t), 3) for t in (g.get('bt') or [])[:3000]])
            for k, off, c, dr in g.get('M') or []:
                if k in ks: o['M'][k] = [None if off is None else f(off), int(c), round(float(dr), 1)]; n += 1; ok_ += int(c) >= 20
        AL[str(g['g'])] = o
    S(win)['d'][uh(u)]['aln'] = {'v': ALV, 't': round(time.time()), 'G': AL}; dsave(win, u, 'aln'); note(win, u, f"對拍子 {n} 段，{ok_} 段很準，花 {float(res.get('sec') or 0):.0f} 秒")


def _fps(win, u): return udir(win, u) / 'fp.jsonl'


def finish(win, j, d):
    """3060 做完一批. 手上做到一半被停的，做好的那些也收."""
    u = str(j.get('u') or ''); c = cfg(win); now = time.time(); res = d.get('res') if isinstance(d.get('res'), dict) else {}; er = str(d.get('err') or '')[:120]
    if not u: return
    if not d.get('ok'):
        if not d.get('stopped'): c['nx'] = now + 600; c['err'] = er or '3060 沒做成'; cfg_save(win); note(win, u, f"這一批沒做成：{c['err']}（10 分鐘後再試）")
        return
    wy = str(res.get('why') or '')
    if wy and wy != 'stop' and j.get('who') != '4080': c['nx'] = now + 60; c['wy'] = wy[:40]; c.pop('err', None); cfg_save(win)      # 3060 被叫先停（玩遊戲、調度）：一分鐘後再問，不要一直派
    if j.get('kind') == 'dgrp': return _fin_grp(win, u, j, res)
    if j.get('kind') == 'dal': return _fin_aln(win, u, j, res)
    Me = dat(win, u, 'meta'); ks = {str(z.get('k')) for z in j.get('clips') or []}; cd = j.get('cd') or {}; n = b = yb = 0; ln = []; yk = clips(win, u)['K']
    for r in res.get('clips') or []:
        k = str(r.get('k') or '') if isinstance(r, dict) else ''
        if k not in ks: continue
        o = Me.get(k) or {}
        if not r.get('err'):
            try:
                raw = base64.b64decode(str(r.get('fp') or ''), validate=True)
                if len(raw) != 6 * int(r['n']) or int(r['v']) != FPV: raise ValueError
                m = {'v': FPV, 'n': int(r['n']), 'dur': round(float(r['dur']), 2), 'db': round(float(r['db']), 1), 'q': max(0, min(100, int(r.get('q') or 0))), 'fl': str(r.get('fl') or '')[:8], 'pre': round(float(r.get('pre') or 0), 3), 'src': str(r.get('src') or '')[:4], 'sec': round(float(r.get('sec') or 0), 2), 'cd': cd.get(k), 't': round(now)}
                want_ = float(cd.get(k) or 0)
                if want_ and m['dur'] < want_ - 1.5 and not o.get('re'): Me[k] = {'err': '聲音比片段短，重抽一次', 'try': 1, 're': 1, 'nx': 0, 'cd': cd.get(k)}; b += 1; continue      # 長度差太多：重抽一次，再不對就照拿到的算、標出來
                if want_ and m['dur'] < want_ - 1.5: m['sh'] = 1
                Me[k] = m; ln.append(json.dumps({'k': k, 'v': FPV, 'pre': m['pre'], 'dur': m['dur'], 'q': m['q'], 'fp': r['fp']})); n += 1; continue
            except Exception: r = {'err': '3060 傳回來的指紋怪怪的'}
        t = int(o.get('try') or 0) + int(not str(r.get('err')).startswith('等 1060')); b += 1; Me[k] = {'err': str(r.get('err'))[:80], 'try': t, 'nx': round(now + 900 * max(1, t)), 'cd': cd.get(k)}; yb += int((yk.get(k) or {}).get('src') == 'yt')
    if ln:
        p = _fps(win, u); p.parent.mkdir(parents=True, exist_ok=True)
        with _LK, open(p, 'a', encoding='utf-8') as f: f.write('\n'.join(ln) + '\n')
    dsave(win, u, 'meta'); c.pop('err', None)
    if yb >= 3 and not any((yk.get(k) or {}).get('src') == 'yt' and not (Me.get(k) or {}).get('err') for k in ks): c['ytnx'] = now + 6 * 3600; note(win, u, 'YouTube 連續拿不到聲音 → 只剩 YouTube 的那些 6 小時後再試')
    cfg_save(win); note(win, u, f"算好 {n} 段的指紋，{float(res.get('sec') or 0):.0f} 秒" + (f'；{b} 段沒拿到' if b else ''))


def fin(win, j, d):
    """收結果；這邊自己出錯 → 停 10 分鐘寫原因，不要一直重派同一批."""
    try: finish(win, j, d)
    except Exception as e:
        c = cfg(win); c['nx'] = time.time() + 600; c['err'] = f'收結果出錯 {type(e).__name__}'
        try: cfg_save(win); note(win, str(j.get('u') or '-'), c['err'])
        except Exception: pass


def _fin_grp(win, u, j, res):
    """分好組：每一組給一個固定編號（跟上次的組重疊最多的沿用舊編號，你取的名字才不會亂）."""
    g0 = dat(win, u, 'grp'); KS = set(j.get('keys') or []); R = []
    if int(res.get('miss') or 0) > 0: _lost(win, u, KS)
    for g in res.get('groups') or []:
        try: Mx = [[str(k), round(float(o), 3), round(float(a), 2), round(float(b), 2), int(v)] for k, o, a, b, v in g['M'] if str(k) in KS]
        except Exception: continue
        if len({m[0] for m in Mx}) >= 2: R.append({'ref': str(g['ref']), 'len': round(float(g.get('len') or 0), 1), 'M': Mx})
    old = [(z['id'], {m[0] for m in z['M']}) for z in g0.get('G') or []]; pr = sorted(((len(s & {m[0] for m in g['M']}), -i, n) for i, (gid, s) in enumerate(old) for n, g in enumerate(R)), reverse=True); used = set(); top = max([int(g0.get('top') or 0)] + [z[0] for z in old])
    for v, i, n in pr:
        gid = old[-i][0]
        if v and gid not in used and 'id' not in R[n]: R[n]['id'] = gid; used.add(gid)
    for g in R:
        if 'id' not in g: top += 1; g['id'] = top
    mb = []
    for z in res.get('maybe') or []:
        try: mb.append([R[int(z[0])]['id'], R[int(z[1])]['id'], int(z[2])])
        except Exception: pass
    g0 = S(win)['d'][uh(u)]['grp'] = dict(v=GRV, t=round(time.time()), lv=int(j.get('lv') or 2), sig=j.get('sig') if not int(res.get('miss') or 0) else '', n=len(KS), sec=round(float((res.get('stat') or {}).get('sec') or 0), 1), top=top, G=R, maybe=mb[:200]); dsave(win, u, 'grp')      # 整份換掉：頁面不會讀到一半
    note(win, u, f"{len(KS)} 段分成 {len(R)} 組（{LVN.get(g0['lv'])}），最大的一組 {max([len({m[0] for m in g['M']}) for g in R] or [0])} 段，花 {g0['sec']:.0f} 秒")


def _lost(win, u, KS):
    """3060 說少了幾份指紋（檔案壞掉、被刪）→ 那幾段重算，不整批重來."""
    have = set()
    try:
        with open(_fps(win, u), encoding='utf-8') as f:
            for ln in f:
                try: z = json.loads(ln); z.get('fp') and int(z.get('v') or 0) == FPV and have.add(z['k'])
                except Exception: pass
    except OSError: pass
    Me = dat(win, u, 'meta'); n = 0
    for k in KS - have: n += int(Me.pop(k, None) is not None)
    if n: dsave(win, u, 'meta'); note(win, u, f'{n} 段的指紋不見了，重算')


# ---------------- 給 3060 聲音 ----------------
def audio(win, k):
    """3060 要這一段的聲音 → 有本機影片的：切那幾十秒、解成小小的單聲道（前後各多 3 秒）；只剩 YouTube 的：給網址，3060 自己拿那幾秒."""
    s = S(win)['aud']; k = str(k); u = cfg(win).get('u') or ''; z = clips(win, u)['K'].get(k) if u else None
    if not z: return {'err': '沒有這一段了'}
    p = root(win) / 'aud' / f'{k}.wav'; x = s.get(k)
    if x and x.get('ok') and (x['ok'].get('url') or p.exists()) and time.time() - x['t'] < 1800: return x['ok']
    if x and x.get('err') and time.time() - x['t'] < 30: return {'err': x['err']}
    if x and x.get('th') and x['th'].is_alive(): return {'wait': 1, 'msg': '1060 在抽聲音'}
    x = s[k] = {'t': time.time()}
    for q in [q for q, v in list(s.items()) if time.time() - v['t'] > 7200]: s.pop(q, None)
    def run():
        try: x['ok'] = _aud(win, z, p)
        except Exception as e: x['err'] = str(e)[:100] if isinstance(e, RuntimeError) else type(e).__name__
        x['t'] = time.time()
    x['th'] = threading.Thread(target=run, name='TikLiveDLab', daemon=True); x['th'].start(); x['th'].join(0.4)
    return x.get('ok') or ({'err': x['err']} if x.get('err') else {'wait': 1, 'msg': '1060 在抽聲音'})


def _src(win, z):
    """這一段的聲音在哪 → ('file', 路徑, 檔案裡第幾秒) 或 ('yt', 影片代號, 第幾秒)；都沒有 → None."""
    sid, t, d = z['sid'], z['t'], z['d']; P = []; kind = ''
    try: P, kind = SL(win).parts_of(win, sid)
    except Exception: pass
    if kind == 'lo':
        F = win._web_replay_files(int(sid))[1]
        for q in P:
            if q['kind'] == 'video' and q['a'] - 0.5 <= t and (not q['dur'] or t + d <= q['a'] + q['dur'] + 2.0): return 'file', str(F[q['f']]['path']), t - q['fa']
    f = win._jh_path(z['id'])
    if f is not None: return 'file', str(f), float(z.get('so') or 0)              # 整場的檔不在了，剪好的那一段還在（so＝要的是那一段裡的第幾秒）
    if z.get('yt'):
        m = re.fullmatch(r'([\w-]{11})@(\d+)', z['yt'])
        if m: return 'yt', m.group(1), float(m.group(2)) + float(z.get('so') or 0)
    for q in reversed(P if kind == 'yt' else []):
        m = re.search(r'(?:v=|youtu\.be/)([\w-]{11})', str(q.get('yt') or ''))
        if m and q['a'] <= t + 1: return 'yt', m.group(1), t - q['a']
    return None


def _aud(win, z, p):
    g = G(win); r = _src(win, z)
    if not r: raise RuntimeError('這一段的影片不在了')
    kind, f, s = r; a = max(0.0, s - PAD); pre = round(s - a, 3); du = round(pre + z['d'] + PAD, 2)
    if kind == 'yt': return {'ok': True, 'url': _yturl(win, f), 'off': round(a, 3), 'dur': du, 'pre': pre, 'src': 'yt'}
    ff = SL(win).ff_of(win)
    if not ff: raise RuntimeError('1060 沒有 FFmpeg')
    p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.part')
    c = g['_run_low_io']([str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f'{a:.3f}', '-t', f'{du:.3f}', '-i', f, '-map', '0:a:0', '-vn', '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', '-f', 'wav', str(tp)], timeout=180, governed=not win._is_ssd_path(f), **g['_no_window_kwargs'](idle=True))
    if c.returncode or not tp.exists() or tp.stat().st_size < 4000: tp.unlink(missing_ok=True); raise RuntimeError('這一段抽不出聲音')
    os.replace(tp, p); L = sorted(p.parent.glob('*.wav'), key=lambda q: q.stat().st_mtime, reverse=True)
    for q in L[60:]: q.unlink(missing_ok=True)                                  # 小檔，留最近 60 段就好（算完會自己清）
    return {'ok': True, 'pre': pre, 'src': 'lo'}


def _yturl(win, vid):
    """YouTube 的聲音網址：同一支影片一小時內只問一次（一場裡很多段）."""
    Y = S(win).setdefault('yt', {}); y = Y.get(vid)
    if y and time.time() - y[0] < 3600: return y[1]
    a, dn = win._ytdlp_paths()
    if not (a and dn): return 'yt:' + vid                                       # V1.6.36 1060 沒裝：3060、4080 自己問
    r = subprocess.run([str(a), '--no-playlist', '--js-runtimes', f'deno:{dn}', '-f', 'ba[ext=m4a]/18/b', '-j', f'https://www.youtube.com/watch?v={vid}'], capture_output=True, text=True, errors='replace', timeout=180, **G(win)['_no_window_kwargs'](idle=True))
    try: url = json.loads((r.stdout or '').strip().splitlines()[-1])['url']
    except Exception: raise RuntimeError('YouTube 沒有給聲音')
    for q in [q for q, v in Y.items() if time.time() - v[0] > 3600]: Y.pop(q, None)
    Y[vid] = (time.time(), url); return url


# ---------------- 你按過的（併起來、拿出去、名字、喜歡）套在分組上 ----------------
def final(win, u):
    """→ [{id, nm, ref, len, M, lk, mg}]，照幾段排. 併進來的那組，差幾秒不知道（off＝None，之後對齊再算）."""
    g = dat(win, u, 'grp'); ed = dat(win, u, 'edit'); out = {int(k): set(v) for k, v in (ed.get('out') or {}).items()}; mg = {int(k): int(v) for k, v in (ed.get('mg') or {}).items()}; nm = ed.get('nm') or {}; lk = ed.get('lk') or {}; K = clips(win, u)['K']; R = {}
    def top(i):
        n = 0
        while i in mg and n < 50: i = mg[i]; n += 1
        return i
    Gs = {z['id']: z for z in g.get('G') or []}
    for i, z in sorted(Gs.items(), key=lambda q: top(q[0]) != q[0]):
        t = top(i); t = t if t in Gs else i; o = R.get(t)
        L = [m for m in z['M'] if m[0] not in out.get(i, ()) and m[0] not in out.get(t, ()) and m[0] in K and not K[m[0]]['x']]
        if o is None: R[t] = {'id': t, 'nm': str(nm.get(str(t)) or ''), 'ref': z['ref'], 'len': z['len'], 'M': L, 'lk': int(lk.get(str(t)) or 0), 'mg': []}
        else: hv = {m[0] for m in o['M']}; o['M'] = o['M'] + [[m[0], None] + m[2:] for m in L if m[0] not in hv]; o['mg'].append(i)
    A = [z for z in R.values() if len({m[0] for m in z['M']}) >= 2]; A.sort(key=lambda z: (-(z['lk'] > 0), -len({m[0] for m in z['M']}), -z['len'], z['id'])); return A


def gname(z): return z['nm'] or f"第 {z['id']} 號音樂"


def pieces(win, u, F=None):
    """一段影片裡連跳好幾首 → 照每一首對到的時間切成一小段一小段（只是記數字，不會真的去切檔）：{片段: [[開始秒, 結束秒, 哪一組, 差幾秒]]}. 只跳一首的不在裡面.
    兩首中間有空檔：各留半秒；沒有空檔：從音樂換的那一下切."""
    K = clips(win, u)['K']; T = {}
    for z in F if F is not None else final(win, u):
        for m in z['M']:
            if m[0] in K and float(m[3]) - float(m[2]) >= 4: T.setdefault(m[0], []).append([float(m[2]), float(m[3]), z['id'], m[1]])
    O = {}
    for k, L in T.items():
        L.sort(); o = []
        for x in L:                                                              # 疊在一起一半以上的＝同一小段（兩組其實是同一首、還沒併）：只算一段
            if o and min(o[-1][1], x[1]) - x[0] >= .5 * min(o[-1][1] - o[-1][0], x[1] - x[0]):
                if x[1] - x[0] > o[-1][1] - o[-1][0]: o[-1] = x
                continue
            o.append(x)
        if len(o) < 2: continue
        d = K[k]['d']; R = []
        for i, (a, b, g, off) in enumerate(o):
            if i: q = o[i - 1][1]; a = a - .5 if a - q > 1.5 else (a + q) / 2
            else: a = 0.0 if a < 8 else a - .5
            if i + 1 < len(o): q = o[i + 1][0]; b = b + .5 if q - b > 1.5 else (b + q) / 2
            else: b = d if d - b < 8 else b + .5
            R.append([round(max(0.0, a), 2), round(min(d, b), 2), g, off])
        O[k] = R
    return O


def wh(win, u, Z):
    """這幾段影片多寬多高（讀 MP4 檔頭幾十個位元組，讀過就記住）. 只剩 YouTube 的、檔不在的：不知道."""
    c = dat(win, u, 'wh'); n = 0
    for z in Z:
        if z['k'] in c or z.get('yt'): continue
        try: f = win._jh_path(z['id']); c[z['k']] = list(mp4wh(f)) if f is not None else [0, 0]; n += 1
        except Exception: c[z['k']] = [0, 0]
    if n:
        try: dsave(win, u, 'wh')
        except Exception: pass
    return c


def mp4wh(f):
    """MP4 裡寫的畫面大小（有轉九十度的換過來）. 只跳著讀檔頭，不解影片."""
    import struct
    with open(f, 'rb') as h:
        h.seek(0, 2); end = h.tell()
        def walk(a, b, want):
            while a + 8 <= b:
                h.seek(a); q = h.read(16); n = struct.unpack('>I', q[:4])[0]; t = q[4:8]; hd = 8
                if n == 1: n = struct.unpack('>Q', q[8:16])[0]; hd = 16
                elif n == 0: n = b - a
                if n < hd: return
                if t == want: yield a + hd, a + n
                a += n
        for a, b in walk(0, end, b'moov'):
            for a1, b1 in walk(a, b, b'trak'):
                for a2, b2 in walk(a1, b1, b'tkhd'):
                    h.seek(a2); q = h.read(min(104, b2 - a2)); i = 40 if q[0] == 0 else 52; m = struct.unpack('>9i', q[i:i + 36]); w, x = struct.unpack('>II', q[i + 36:i + 44]); w >>= 16; x >>= 16
                    if w and x: return (x, w) if m[0] == 0 and m[1] else (w, x)
    return 0, 0


def info(win):
    """頁面最上面、數字、每一組的卡片."""
    if win._hlp_role(): return {'ok': True, 'helper': 1}
    c = cfg(win); u = c.get('u') or ''; o = {'ok': True, 'u': u, 'on': int(bool(c.get('on'))), 'lv': int(c.get('lv') or 2), 'err': c.get('err') or '', 'lvn': LVN}
    if not u: return o
    now = time.time(); SL(win).L(win)['seen'] = now; C = clips(win, u); Me = dat(win, u, 'meta'); W, L = todo(win, u, now); A = [z for z in C['L'] if not z['x']]; Gd = [z for z in A if good(z, Me.get(z['k']))]; g = dat(win, u, 'grp'); F = final(win, u); ing = {m[0] for z in F for m in z['M']}; K = C['K']; fl = lambda *a: sum(1 for z in Gd if Me[z['k']].get('fl') in a)
    s = SL(win).L(win); cur = next((z for _w, z in SL(win).lab_runs(win) if z['job'].get('kind') in ('dfp', 'dgrp', 'dal')), None) or s.get('cur'); a_on = now - float(s.get('agt') or 0) < 25 or bool(SL(win).lab_on(win)); J = (cur or {}).get('job') or {}; mine = J.get('kind') in ('dfp', 'dgrp', 'dal')
    need = len(usable(win, u)) >= 2 and g.get('sig') != gsig(win, u); left = [z for z in L]; at = al_todo(win, u, F); an = sum(len(x[2]) + 1 for x in at); AL = dat(win, u, 'aln').get('G') or {}; aq = [v[1] for z in F for k, v in ((AL.get(str(z['id'])) or {}).get('M') or {}).items() if k in K]
    o.update(nm=(getattr(win, 'streamer_names', {}) or {}).get(u, u), n=len(A), m=len({z['sid'] for z in A}), h=round(sum(z['d'] for z in A) / 3600, 1), lo=sum(1 for z in A if z['src'] == 'lo'), yt=sum(1 for z in A if z['src'] == 'yt'), no=sum(1 for z in A if not z['src']), x=len(C['L']) - len(A), short=C['short'], dup=C['dup'],
             raw=C.get('raw') or 0, jn=C.get('jn') or 0, two=C.get('two') or 0, fp=len(Gd), mu=fl('', 'low'), low=fl('low'), nomu=fl('few', 'silent', 'short'), bad=sum(1 for z in A if (Me.get(z['k']) or {}).get('err')), left=len(left), gone=sum(1 for z in A if dead(z, Me.get(z['k']))), gt=g.get('t') or 0, glv=g.get('lv') or 0, ng=len(F), ing=len(ing), one=sum(1 for z in Gd if z['k'] not in ing and int(Me[z['k']].get('n') or 0) >= 30))
    o['eta'] = round(_est(win, u, len(left)) + (10 if need else 0) + 0.4 * an) if left or need or an else 0
    o['al'] = {'left': an, 'ok': sum(1 for v in aq if v >= 20), 'mid': sum(1 for v in aq if 0 < v < 20), 'no': sum(1 for v in aq if v <= 0)}; need = need or bool(an)
    if mine: o['run'] = {'k': J['kind'], 'f': round(100 * float(cur.get('f') or 0)), 'msg': str(cur.get('msg') or ''), 'nn': len(J.get('clips') or J.get('keys') or J.get('G') or []), 'stop': int(bool(cur.get('stop')))}
    h = hold(win); o['why'] = '' if mine or not c.get('on') else h if h else '3060 的工人還沒連上（3060 要開著、TikLive 小幫手要開著），連上就自己開始' if not a_on and (left or need) else SL(win).lab_wait(win) if cur and (left or need) else (f"剛剛沒做成（{c['err']}），{max(1, round((float(c.get('nx') or 0) - now) / 60))} 分鐘後再試" if c.get('err') else f"3060 先停著：{c.get('wy') or '等一下'}") if now < float(c.get('nx') or 0) else '只剩 YouTube 的片段：YouTube 在擋，晚一點自己再試' if left and not W and now < float(c.get('ytnx') or 0) else '有幾段沒拿到，等一下自己再試' if left and not W else '馬上開始' if left or need else ''
    o['done'] = int(not left and not need and bool(g.get('t')))
    nx = {tuple(sorted(q)) for q in dat(win, u, 'edit').get('nx') or []}; ids = {z['id']: z for z in F}; o['mb'] = [{'a': a, 'b': b, 'v': v, 'na': gname(ids[a]), 'nb': gname(ids[b]), 'ta': ids[a]['ref'], 'tb': ids[b]['ref'], 'ia': _tid(K, ids[a]), 'ib': _tid(K, ids[b])} for a, b, v in g.get('maybe') or [] if a in ids and b in ids and tuple(sorted((a, b))) not in nx][:20]
    SE = dat(win, u, 'edit').get('see') or {}; o['G'] = [_card(K, z, int((SE.get(str(z['id'])) or [0])[0])) for z in F]; return o


def _tid(K, z):
    x = K.get(z['ref']) or next((K[m[0]] for m in z['M'] if m[0] in K), None); return x['id'] if x and not x['yt'] else ''


def _card(K, z, see=0):
    X = [K[k] for k in dict.fromkeys(m[0] for m in z['M']) if k in K]; W = [x['w'] for x in X if x['w']]; r = K.get(z['ref']); P = ([r] if r in X else []) + [x for x in X if x is not r]
    return {'id': z['id'], 'nm': z['nm'], 'see': see, 'n': len(X), 'm': len({x['sid'] for x in X}), 'a': min(W or [0]), 'b': max(W or [0]), 'len': z['len'], 'lk': z['lk'], 'mg': len(z['mg']), 'th': [x['id'] for x in P if not x['yt']][:4]}


def _row(win, z, m, **k):
    return {'k': z['k'], 'id': z['id'], 'lb': win._sid_label(z['sid']), 'sid': z['sid'], 't': z['t'], 'd': z['d'], 'w': z['w'], 'yt': z['yt'], 'src': z['src'], 'fav': z['fav'], 'j': z.get('j') or 0, 'q': (m or {}).get('q'), 'fl': (m or {}).get('fl') or '', 'err': (m or {}).get('err') or '', 'x': z['x'], 'ai': z.get('ai') or 0, 'sec': (m or {}).get('sec') or 0, **k}


def group(win, gid):
    u = cfg(win).get('u') or ''; z = next((z for z in final(win, u) if z['id'] == gid), None) if u else None
    if not z: return {'ok': False, 'message': '沒有這一組了'}
    K = clips(win, u)['K']; Me = dat(win, u, 'meta'); B = {}; PS = pieces(win, u); WH = wh(win, u, [K[m[0]] for m in z['M'] if m[0] in K][:200])
    for m in z['M']:                                                            # 同一段影片裡同一首跳兩次：留長的那一次
        if m[0] in K and (m[0] not in B or m[3] - m[2] > B[m[0]][3] - B[m[0]][2]): B[m[0]] = m
    L = [_row(win, K[k], Me.get(k), off=m[1], a=m[2], b=m[3], v=m[4], ref=int(k == z['ref'])) for k, m in B.items()]
    for x in L:                                                                  # s0～s1＝這段影片裡屬於這首的那一截（只跳一首的＝整段）
        q = PS.get(x['k']) or []; i = next((i for i, y in enumerate(q) if y[2] == gid and min(y[1], x['b']) - max(y[0], x['a']) > .5 * (x['b'] - x['a'])), -1); x['s0'], x['s1'] = (q[i][0], q[i][1]) if i >= 0 else (0.0, x['d']); x['pn'], x['pm'] = (i + 1, len(q)) if i >= 0 else (0, 0); x['wh'] = WH.get(x['k']) or [0, 0]
    a = (dat(win, u, 'aln').get('G') or {}).get(str(gid)) or {}; a = a if a.get('ref') == z['ref'] else {}; AM = a.get('M') or {}; AJ = (dat(win, u, 'edit').get('adj') or {}).get(str(gid)) or {}
    for x in L:                                                                 # o＝這一段的第 0 秒是音樂的第幾秒（對準過的＋你手動調的）；沒對準過先用大概的
        v = AM.get(x['k']) or [None, None, 0]; x['aq'] = 100 if x['ref'] else v[1]; x['dr'] = v[2]; x['aj'] = float(AJ.get(x['k']) or 0); o_ = 0.0 if x['ref'] else v[0] if v[0] is not None else x['off']; x['o'] = None if o_ is None else round(o_ + x['aj'], 4)
    L.sort(key=lambda x: (-x['ref'], -x['w']))
    return {'ok': True, 'id': gid, 'nm': z['nm'], 'len': z['len'], 'lk': z['lk'], 'mg': z['mg'], 'L': L[:200], 'n': len(L), 'see': int(((dat(win, u, 'edit').get('see') or {}).get(str(gid)) or [0])[0]), 'busy': busy(win), 'bpm': a.get('bpm') or 0, 'bc': a.get('bc') or 0, 'bt': a.get('bt') or []}


def busy(win):
    """1060 現在是不是很忙（好幾格一起看會一直從硬碟讀影片）."""
    try: s = M(win, 'sched').my_sys(win); d = max([int(x.get('busy') or 0) for x in s.get('disk') or []] or [0]); return '1060 的硬碟現在很忙' if d >= 80 else '1060 的 CPU 現在很忙' if float(s.get('cpu') or 0) >= 85 else ''
    except Exception: return ''


def _hz(h): return round((h >> 15) * 1000 / 383)                               # 指紋的前九個位元＝第一個音的高低


def fpoints(win, k):
    """一段的指紋長什麼樣：[[第幾秒, 音高 0～1000]]（畫一張小圖）."""
    u = cfg(win).get('u') or ''; m = dat(win, u, 'meta').get(k) if u else None
    if not m or m.get('err'): return {'ok': False, 'message': '這一段還沒有指紋'}
    raw = None
    try:
        with open(_fps(win, u), encoding='utf-8') as f:
            for ln in f:
                if f'"{k}"' in ln[:60]:
                    try: raw = base64.b64decode(json.loads(ln)['fp'])
                    except Exception: pass
    except OSError: pass
    if not raw: return {'ok': False, 'message': '這一段的指紋不見了'}
    n = len(raw) // 6; h = memoryview(raw[:4 * n]).cast('I'); t = memoryview(raw[4 * n:6 * n]).cast('H'); st = max(1, n // 1500); FR = 256 / SR; return {'ok': True, 'n': n, 'd': m.get('dur') or 0, 'pre': m.get('pre') or 0, 'P': [[round(t[i] * FR, 2), _hz(h[i])] for i in range(0, n, st)]}


def table(win, tab, p, sort='', mon='', q=''):
    """片段清單（一次 60 段）. all 全部／one 只跳過一次／no 沒有音樂、不確定、拿不到／x 你拿掉的. 可以照日期、長度、AI 分數排，只看某個月、某一場."""
    u = cfg(win).get('u') or ''
    if not u: return {'ok': False, 'message': '先選一位主播'}
    C = clips(win, u); Me = dat(win, u, 'meta'); ing = {m[0] for z in final(win, u) for m in z['M']} if tab == 'one' else set(); A = []
    for z in C['L']:
        m = Me.get(z['k']); gd = good(z, m)
        if tab == 'x' and z['x'] or tab != 'x' and not z['x'] and (tab == 'all' or tab == 'one' and gd and z['k'] not in ing and int(m.get('n') or 0) >= 30 or tab == 'no' and (not z['src'] or m and (m.get('err') or m.get('fl')))): A.append(z)
    mo = {}; ym = lambda z: time.strftime('%Y-%m', time.localtime(z['w'])) if z['w'] else ''
    for z in A: mo[ym(z)] = mo.get(ym(z), 0) + 1
    if mon: A = [z for z in A if ym(z) == mon]
    if q: A = [z for z in A if str(z['sid']) == q]
    key = {'old': lambda z: (z['w'] or 9e12, z['k']), 'len': lambda z: -z['d'], 'ai': lambda z: (-z['ai'], -z['w'])}.get(sort)
    if key: A.sort(key=key)
    if p < 0:                                                                    # 整份匯出（只有編號和數字）
        gi = {}
        for z in final(win, u):
            for m in z['M']: gi.setdefault(m[0], z['id'])
        return {'ok': True, 'n': len(A), 'R': [[z['k'], z['sid'], time.strftime('%Y-%m-%d %H:%M', time.localtime(z['w'])) if z['w'] else '', round(z['t'] / 60, 1), z['d'], z['ai'], gi.get(z['k']) or '', (Me.get(z['k']) or {}).get('n') or '', (Me.get(z['k']) or {}).get('q') if good(z, Me.get(z['k'])) else '', int(bool(z['fav']))] for z in A[:5000]]}
    B = A[p * 60:p * 60 + 60]; W = wh(win, u, B); return {'ok': True, 'n': len(A), 'p': p, 'mo': sorted(((a, b) for a, b in mo.items() if a), reverse=True)[:60], 'L': [_row(win, z, Me.get(z['k']), wh=W.get(z['k']) or [0, 0]) for z in B]}


def media(win, sock, q):
    """抽好的那一段聲音，給頁面聽（確認沒抽錯段）. 只有這台有影片的；YouTube 的直接點圖看."""
    k = str(q.get('k') or '')
    def work():
        r = {}
        for _ in range(60 if re.fullmatch(r'\d{1,10}_\d{1,6}', k) else 0):
            r = audio(win, k)
            if not r.get('wait'): break
            time.sleep(.5)
        p = root(win) / 'aud' / f'{k}.wav'
        if r.get('ok') and not r.get('url') and p.exists(): win._web_send_file(sock, p, 'audio/wav', touch=False)
        else: win._ui_call.emit(lambda: win._phone_send(sock, '404 Not Found', 'x'))
    threading.Thread(target=work, name='TikLiveDLabWav', daemon=True).start()


# ---------------- 按鈕（要密碼）----------------
def do(win, d):
    op = str(d.get('op') or ''); c = cfg(win); u = c.get('u') or ''; s = S(win)
    if win._hlp_role(): return {'ok': False, 'message': '要在 1060 上按'}
    def kick():
        sl = SL(win); L = sl.L(win)
        if time.time() - float(L.get('agt') or 0) < 25: L['seen'] = time.time(); return ''
        L['as_t'] = 0; L['quit_t'] = 0
        threading.Thread(target=lambda: sl.auto_start(win), name='TikLiveDLabGo', daemon=True).start(); return '。3060 的工人還沒連上，正在叫它'
    def halt():
        L = SL(win).L(win)
        with L['lk']:
            for _w, z in SL(win).lab_runs(win):
                if z['job'].get('kind') in ('dfp', 'dgrp', 'dal'): z['stop'] = 1
    if op == 'pick':
        v = str(d.get('u') or ''); H = {x['u']: x for x in hosts(win)['L']}
        if v and v not in H: return {'ok': False, 'message': '這位還沒有跳舞片段'}
        if v != u: halt(); c.update(u=v, on=0, nx=0); c.pop('err', None); cfg_save(win); s['c'].clear()
        return {'ok': True, 'message': f"現在只看「{H[v]['nm']}」" if v else '換一位'}
    if not u: return {'ok': False, 'message': '先選一位主播'}
    ed = dat(win, u, 'edit')
    def save(m): dsave(win, u, 'edit'); s['c'].pop(u, None); return {'ok': True, 'message': m}
    if op == 'start':
        c.update(on=1, nx=0, ytnx=0); c.pop('err', None); cfg_save(win); s['c'].pop(u, None); Me = dat(win, u, 'meta')
        for k in [k for k, m in list(Me.items()) if m.get('err')]: Me.pop(k, None)  # 你按的：之前拿不到的再試一次
        dsave(win, u, 'meta')
        for z in (dat(win, u, 'aln').get('G') or {}).values():                  # 之前對不到、拿不到聲音的也再試一次
            for k in [k for k, v in list((z.get('M') or {}).items()) if v[1] < 0]: z['M'].pop(k, None)
        h = hold(win); return {'ok': True, 'message': h or '開始了' + kick()}
    if op == 'stop': c['on'] = 0; cfg_save(win); halt(); return {'ok': True, 'message': '手上這一段做完就停。算好的都留著'}
    if op == 'lv':
        v = int(d.get('v') or 2)
        if v not in LVN: return {'ok': False, 'message': '不認得'}
        c['lv'] = v; cfg_save(win); return {'ok': True, 'message': f'改成「{LVN[v]}」，重新分組（你併的、拿出去的會留著）' if c.get('on') else f'改成「{LVN[v]}」，按「開始」就重新分組'}
    if op == 'drop':
        k = str(d.get('k') or ''); L = [q for q in ed.get('drop') or [] if q != k]
        if k not in clips(win, u)['K']: return {'ok': False, 'message': '沒有這一段了'}
        if d.get('on'): L.append(k)
        ed['drop'] = L; return save('這段不要了，之後都不算' if d.get('on') else '放回來了')
    F = {z['id']: z for z in final(win, u)}; g = int(d.get('g') or 0)
    if g not in F: return {'ok': False, 'message': '沒有這一組了'}
    if op == 'name': N = ed.setdefault('nm', {}); v = str(d.get('v') or '').strip()[:30]; N.pop(str(g), None); v and N.update({str(g): v}); return save('名字存好了' if v else '名字拿掉了')
    if op == 'like': v = int(d.get('v') or 0); N = ed.setdefault('lk', {}); N.pop(str(g), None); v and N.update({str(g): 1 if v > 0 else -1}); return save('標成喜歡，排最前面' if v > 0 else '這一組不要，收起來了' if v < 0 else '取消了')
    if op == 'out':
        k = str(d.get('k') or '')
        if k not in {m[0] for m in F[g]['M']}: return {'ok': False, 'message': '這一段不在這一組'}
        for i in [g] + F[g]['mg']: L = ed.setdefault('out', {}).setdefault(str(i), []); k in L or L.append(k)
        note(win, u, f'第 {g} 組拿出去一段（你說不是同一首）'); return save('拿出去了，之後重新分組也不會放回來')
    if op == 'realn':                                                           # 這一組重新對拍（你手動調的留著）
        A_ = dat(win, u, 'aln').get('G') or {}; A_.pop(str(g), None); dsave(win, u, 'aln'); c.update(on=1, nx=0); cfg_save(win); return {'ok': True, 'message': '這一組重新對拍' + kick()}
    if op == 'see':                                                             # 一起看過幾次（之後知道哪一組你最常看）
        v = ed.setdefault('see', {}).setdefault(str(g), [0, 0]); now = time.time()
        if now - float(v[1]) > 600: v[0] += 1
        v[1] = round(now); dsave(win, u, 'edit'); return {'ok': True, 'message': ''}
    if op == 'adj':                                                             # 手動微調：往前往後一格一格移
        k = str(d.get('k') or ''); v = max(-3.0, min(3.0, float(d.get('v') or 0)))
        if k not in {m[0] for m in F[g]['M']}: return {'ok': False, 'message': '這一段不在這一組'}
        A_ = ed.setdefault('adj', {}).setdefault(str(g), {}); A_.pop(k, None)
        if abs(v) >= 0.001: A_[k] = round(v, 3)
        dsave(win, u, 'edit'); return {'ok': True, 'message': '記住了'}
    if op in ('join', 'nojoin'):
        b = int(d.get('b') or 0)
        if b not in F or b == g: return {'ok': False, 'message': '沒有那一組了'}
        if op == 'nojoin': ed.setdefault('nx', []).append(sorted((g, b))); return save('記住了，不會再問')
        a = g; a, b = (a, b) if len(F[a]['M']) >= len(F[b]['M']) else (b, a); ed.setdefault('mg', {})[str(b)] = a; N = ed.setdefault('nm', {})
        if str(a) not in N and str(b) in N: N[str(a)] = N[str(b)]
        return save(f'併成一組了：{gname(F[a])}')
    if op == 'unjoin': n = len(F[g]['mg']); ed['mg'] = {k: v for k, v in (ed.get('mg') or {}).items() if int(k) not in F[g]['mg']}; return save(f'拆回原本的 {n + 1} 組')
    return {'ok': False, 'message': '不認得'}


# ---------------- 網址 ----------------
def w_route(win, sock, n, q, A):
    """3060 工人來拿的（鑰匙在 singlab.route 已經比對過）：dl/aud 問一段聲音、dl/audf 拿檔、dl/fps 拿這一位全部的指紋."""
    k = str(q.get('k') or '')
    if n in ('dl/aud', 'dl/audf') and not re.fullmatch(r'\d{1,10}_\d{1,6}', k): A._send(win, sock, {'err': '編號不對'}); return True
    if n == 'dl/aud': A._bg(win, sock, lambda: audio(win, k)); return True
    if n == 'dl/audf':
        p = root(win) / 'aud' / f'{k}.wav'
        if not p.exists(): win._phone_send(sock, '404 Not Found', 'x'); return True
        win._web_send_file(sock, p, 'audio/wav', touch=False); return True
    if n == 'dl/fps':
        h = str(q.get('uh') or ''); p = root(win) / h / 'fp.jsonl' if re.fullmatch(r'[0-9a-f]{12}', h) else None
        if not p or not p.exists(): win._phone_send(sock, '404 Not Found', 'x'); return True
        win._web_send_file(sock, p, 'application/octet-stream', touch=False); return True
    A._send(win, sock, {'ok': False}); return True


def get(win, name, q):
    n = lambda k: int(re.sub(r'\D', '', str(q.get(k) or ''))[:9] or 0)
    return {'info': lambda: info(win), 'hosts': lambda: hosts(win), 'group': lambda: group(win, n('g')), 'clips': lambda: table(win, str(q.get('t') or 'all'), -1 if q.get('p') == 'all' else n('p'), str(q.get('s') or '')[:4], str(q.get('m') or '')[:7], re.sub(r'\D', '', str(q.get('q') or ''))[:9]), 'fp': lambda: fpoints(win, str(q.get('k') or '')[:20]), 'log': lambda: {'ok': True, 'L': dat(win, cfg(win).get('u') or '-', 'log')[-60:][::-1] if cfg(win).get('u') else []}}.get(name, lambda: {'ok': False, 'message': '不認得'})()
