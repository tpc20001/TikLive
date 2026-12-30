"""📋 效能調度：1060 這邊還有多少在等（V1.6.22，使用者 12/27 03:24：「排隊二是幾 GB、時長多久…這是我的總覽，我可以很明白的知道這些員工在做什麼」）.

幫手只知道自己手上那幾件；真正的排隊在 1060. 這裡每 5 分鐘在背景數一次：幾場、幾 GB、幾小時. 只看記憶體裡的索引和資料庫，不去碰影片硬碟.
給中央（sched.state）放進幫手那幾張卡的「全部還有」.
"""
import os, sys, threading, time
from datetime import datetime

EVERY = 300
BOTH = ('yt_old', 'old_acct')                                                   # 3060、4080 一起做的（排隊是同一份）


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)


def _secs(win, sids):
    """場次 → 多長（秒）."""
    o = {}; L = sorted({int(s) for s in sids})
    for i in range(0, len(L), 400):
        ch = L[i:i + 400]
        for sid, a, b in win._web_db(f"SELECT id, started_at, ended_at FROM sessions WHERE id IN ({','.join('?' * len(ch))}) AND ended_at IS NOT NULL", tuple(ch)) or []:
            try: d = (datetime.fromisoformat(str(b)) - datetime.fromisoformat(str(a))).total_seconds()
            except ValueError: continue
            if 0 < d < 2 * 86400: o[int(sid)] = d
        time.sleep(0.02)
    return o


def _row(what, n, gb=None, h=None): return {'what': what, 'n': int(n), **({'gb': round(gb, 1)} if gb else {}), **({'h': round(h, 1)} if h else {})}


def _sess(win, sids, vb, sz, what='場次'):
    """一串場次 → 幾場、幾 GB、幾小時."""
    S = list(dict.fromkeys(int(s) for s in sids))
    if not S: return []
    D = _secs(win, S); b = sum(float(sz.get(str(p)) or 0) for s in S for p in (vb.get(s) or []) if str(p).lower().endswith('.mp4')); t = [D[s] for s in S if s in D]
    return [_row(what, len(S), b / 1e9, sum(t) / 3600 * (len(S) / len(t)) if t else None)]


def _ais(win, vb, done):
    """影片還在這台、還沒給 AI 看的場次（只看索引，不去問影片硬碟）."""
    try: have = {f.split('.')[0].lstrip('#') for f in os.listdir(win._jh_ai_p(1).parent)}
    except OSError: have = set()
    old = set(M(win, 'oldrun').olds(win)); sg = win._jh_sgu(); no = {str(s) for s in (win._jh_S() or {}).get('nohlp') or ()}; noai = win._noai()
    return [k for k, v in done.items() if isinstance(v, dict) and str(k).isdigit() and v.get('st') in ('done', 'none') and k not in no and str(int(k)) not in have and str(v.get('u') or '') not in noai and (v.get('g') in ('S', 'A', 'AD') or str(v.get('u') or '') in sg or int(k) in old) and any(str(p).lower().endswith('.mp4') for p in vb.get(int(k)) or ())]


def calc(win):
    """→ {功能: [一行一種]}. 一種算不出來就跳過，不影響別的."""
    o = {}; vb = win._vb_index() or {}; sz = (win.__dict__.get('_vb_idx') or {}).get('sz') or {}; done = win._jh_load('done', {}) or {}
    def t(k, fn):
        try:
            v = fn()
            if v is not None: o[k] = [x for x in v if x and x['n'] > 0]
        except Exception as ex: o.setdefault('_err', []).append(f'{k}:{type(ex).__name__}')
        time.sleep(0.05)
    t('motion', lambda: _sess(win, [c[0] for c in win._jh_cands() or []], vb, sz))
    t('ai_dance', lambda: _sess(win, _ais(win, vb, done), vb, sz))
    def yt():
        c = (win.__dict__.get('_hlp_s') or {}).get('ai_ytc'); c2 = (win.__dict__.get('_hlp2_st') or {}).get('_hlp_s', {}).get('ai_ytc'); c = c2 if c2 and (not c or c2[0] > c[0]) else c
        if not c: return None
        no = win._noai() | win._jh_pz(); return _sess(win, [r[1] for r in c[1] if r[2] not in no and not win._jh_ai_p(r[1]).exists()], {}, {}, 'YouTube 舊場次')
    t('yt_old', yt)
    t('sing', lambda: _sess(win, [x[0] for x in M(win, 'singlab').auto_cands(win)], {}, {}))
    def old():
        PR = M(win, 'oldpre'); OR = M(win, 'oldrun'); O = M(win, 'oldyt'); L, n = PR.cands(win)
        if n is None: return None
        r = [_row('先看好', len(L), sum(float(u.get('size') or 0) for u in L) / 1e9, sum(float(u['d']) for u in L) / 3600)] if L else []
        P = O.plan_now(win); Q = O.S(win).get('Q') or {}; ds = {v for x in OR.load(win)['items'] if x.get('st') != 'err' for v in OR.vids(x)}
        R = [q for z in (P or {}).get('P', ()) if z['st'] in ('join', 'new') for q in Q.get(z['k'], ()) if q.get('src') != 'sc' and q['v'] not in ds]
        if R: r.append(_row('還沒抓的', len(R), sum(float(q.get('z') or 0) for q in R) / 1e9, sum(float(q.get('d') or 0) for q in R) / 3600))
        return r
    t('old_acct', old)
    try: o['_parts'] = parts(win)
    except Exception as ex: o.setdefault('_err', []).append(f'parts:{type(ex).__name__}')
    return o


def _line(nm, tot, left, h, st, note=''): return {'nm': nm, 'tot': int(max(tot, left)), 'left': int(left), 'h': round(h) if h else 0, 'st': [[k, int(n)] for k, n in st if n], 'note': note}


def _rate(win):
    """最近 24 小時每個來源真的看了幾小時的影片（不管哪一台做的）、一天傳好幾支."""
    now = time.time(); r = {'sc': 0.0, 'y': 0.0, 'new': 0.0, 'old': 0.0, 'usc': 0.0, 'uy': 0.0, 'un': 0.0}
    try:
        for z in M(win, 'oldpre').load(win)['R'].values():
            if z.get('st') in ('ok', 'used') and now - float(z.get('t') or 0) < 86400: r['sc' if z.get('s') == 'sc' else 'y'] += float(z.get('d') or 0) / 3600
    except Exception: pass
    try:
        for k, v in list((M(win, 'sched').st(win).get('spl') or {}).items()):
            if k[0] == 'TikLive' and now - v[0] < 86400 and k[1] in ('motion', 'yt_old'): r['new' if k[1] == 'motion' else 'old'] += float(v[1].get('h') or 0)
    except Exception: pass
    try: r['un'] = float((win._yt_inflow() or {}).get('a7') or 0)
    except Exception: pass
    return r


def _updays(n, wait, new, cap):
    """舊的還有 n 支要傳：YouTube 一天只能傳 cap 支，新錄的先用掉 new 支；還積著 wait 支的時候舊的一天只排 20 支，清到 60 以下才放到剩下的名額（最多 60）. 回幾天."""
    if n <= 0: return 0.0
    q = max(20.0, min(60.0, cap - new - 5)); sp = cap - new - 20; t1 = 0.0 if wait <= 60 else (wait - 60) / sp if sp > 0 else 1e9
    return n / 20.0 if n <= 20 * t1 else t1 + (n - 20 * t1) / q


def _eta(p, h24, hw):
    """加上現在幾倍速、AI 還要看幾天. h24＝一天看幾小時、hw＝還有幾小時沒看."""
    p['x'] = round(h24 / 24, 1); p['hw'] = round(hw); p['d'] = round(hw / h24, 2) if h24 > 0.2 and hw > 0 else None; p['slow'] = '' if hw <= 0 or h24 > 0.2 else '最近一天沒有在看這一種'; return p


def parts(win):
    """V1.6.44 使用者 12/28 21:48：「分四個 part，還有幾支沒處理；五、六個步驟只要沒有全部走完就算一支」. 回 [{nm, tot 總共, left 還沒走完, h 小時, st [[卡在哪一步, 幾支]]}]."""
    OR = M(win, 'oldrun'); O = M(win, 'oldyt'); out = []; vb = win._vb_index() or {}; OL = {int(k): x for k, x in OR.olds(win, False).items()}; OLs = set(OL)
    loc = {int(s) for s, L in vb.items() if any(str(p).lower().endswith('.mp4') for p in L or ())}; sing = {int(x[0]) for x in M(win, 'singlab').auto_cands(win)}
    # ①② SortCut 收過來的、舊頻道：一部影片算一支
    RT = _rate(win); P = O.plan_now(win); Q = O.S(win).get('Q') or {}; items = OR.load(win)['items']; PR = M(win, 'oldpre').load(win)['R']
    for sc, nm in ((1, 'SortCut 收過來的'), (0, '舊頻道搬過來的')):
        if P is None: out.append(_line(nm, 0, 0, 0, [], '還在算')); continue
        s = {k: 0 for k in ('wait', 'who', 'pre', 'see', 'run', 'up', 'sing', 'err')}; h = hw = 0.0; seen = set(); done = 0; ran = {v for x in items for v in OR.vids(x)}
        for x in items:
            if bool(x.get('sc')) != bool(sc): continue
            v = OR.vids(x); n = len(v); seen |= set(v); d = sum(float(p.get('d') or 0) for p in x.get('src') or x['ps']) / 3600; k = int(x.get('k') or 0)
            if x.get('st') == 'err': s['err'] += n
            elif x.get('st') == 'run' and k < 4: s['run'] += n
            elif x.get('st') == 'run' and k == 4: s['see'] += n
            elif x.get('up') != 'ready': s['up'] += n
            elif int(x.get('sid') or 0) in sing: s['sing'] += n
            else: done += n; d = 0
            h += d
            if x.get('st') == 'run' and k <= 4 and not x.get('aip') and not all((PR.get(q) or {}).get('st') in ('ok', 'used') for q in v): hw += d
        for z in P['P']:
            if z['st'] not in ('join', 'new', ''): continue
            for r in Q.get(z['k'], ()):
                if (r.get('src') == 'sc') != bool(sc) or r['v'] in seen: continue
                seen.add(r['v']); h += float(r.get('d') or 0) / 3600; see = (PR.get(r['v']) or {}).get('st') in ('ok', 'used') or bool(sc and not r.get('na')); hw += 0 if see else float(r.get('d') or 0) / 3600
                s['who' if not z['st'] else 'pre' if see else 'wait'] += 1
        left = sum(s.values()); out.append(_line(nm, left + done, left, h, [('等你核對主播', s['who']), ('還沒看' if sc else '還沒抓、還沒看', s['wait']), ('看好了，等收進來', s['pre']), ('正在抓、傳、整理', s['run']), ('等看動作、看跳舞', s['see']), ('等聽唱歌', s['sing']), ('等上傳', s['up']), ('有問題，先跳過', s['err'])]))
        _eta(out[-1], RT['sc' if sc else 'y'], hw); Z = {z['k']: z for z in P['P']}; g = 0.0      # 要傳幾支：一場接成一支才傳，不是一部傳一支
        for k_, L_ in Q.items():
            z = Z.get(k_)
            if z and z['st'] in ('join', 'new', '') and L_: g += float(z.get('m') or len(L_)) * sum(1 for q in L_ if (q.get('src') == 'sc') == bool(sc) and q['v'] not in ran) / len(L_)
        out[-1]['nu'] = round(g + sum(1 for x in items if bool(x.get('sc')) == bool(sc) and x.get('st') in ('run', 'done') and x.get('up') != 'ready'))
        time.sleep(0.05)
    # ③ 每天監控錄的：還在這台的
    mo = {int(c[0]) for c in win._jh_cands() or []} - OLs; ai = {int(k) for k in _ais(win, vb, win._jh_load('done', {}) or {})} - OLs; si = (sing & loc) - OLs; up = {int(i.get('sid') or 0) for i in win._yt_q().get('items') or [] if i.get('state') in ('wait', 'up')} - OLs - {0}
    try: q = G(win)['_merge_queue'](); cv = sum(1 for k in ('active', 'active2', 'active3', 'active4', 'active5') if q.get(k)) + len(q.get('waiting') or [])
    except Exception: cv = 0
    U = mo | ai | si | up; D = _secs(win, U); mc = {s for s in mo if s not in loc}; cv = max(0, cv); ex = max(0, cv - len(mc))      # 還在轉檔的，有的已經排在「看動作」裡，不要算兩次
    out.append(_line('每天監控錄的', len(loc - OLs) + len(U - loc) + ex, len(U) + ex, sum(D.values()) / 3600, [('等轉檔', cv), ('等看動作', len(mo - mc) if cv else len(mo)), ('等看跳舞', len(ai)), ('等聽唱歌', len(si)), ('等上傳', len(up))]))
    _eta(out[-1], RT['new'], sum(D.get(q, 0) for q in mo | ai) / 3600); out[-1]['nu'] = nw = len([i for i in win._yt_q().get('items') or [] if i.get('state') in ('wait', 'up') and int(i.get('sid') or 0) not in OLs])
    cap = float((win._yt_w24() or {}).get('cap') or 100); nold = sum(p.get('nu') or 0 for p in out[:2]); du = _updays(nold, nw, RT['un'], cap)
    for p in out[:2]:
        if p.get('nu'): p['du'] = round(du, 1)                                  # 兩種舊的共用同一份名額
    if nw and cap > RT['un']: out[-1]['du'] = round(nw / (cap - RT['un']), 1)
    out[-1]['cap'] = int(cap)
    # ④ 現在頻道以前傳的（這台沒有檔案了）
    c = (win.__dict__.get('_hlp_s') or {}).get('ai_ytc'); c2 = (win.__dict__.get('_hlp2_st') or {}).get('_hlp_s', {}).get('ai_ytc'); c = c2 if c2 and (not c or c2[0] > c[0]) else c
    no = win._noai() | win._jh_pz(); al = {int(s) for s in win._yt_linkmap() or {}} - loc - OLs; si = (sing & al)
    yt = {int(r[1]) for r in c[1] if r[2] not in no and not win._jh_ai_p(r[1]).exists()} - OLs - loc if c else set(); U = yt | si
    out.append(_line('以前已經上傳的', len(al | U), len(U), sum(_secs(win, U).values()) / 3600, [('等看跳舞', len(yt)), ('等聽唱歌', len(si))], '' if c else '還在算')); _eta(out[-1], RT['old'], sum(_secs(win, yt).values()) / 3600)
    return out


def get(win):
    """中央問：上次數好的（沒有就空的）；太舊就叫背景再數一次. 不會等."""
    S = win.__dict__.setdefault('_schedq', {'t': 0, 'v': {}, 'on': False})
    if not S['on'] and time.time() - S['t'] > EVERY:
        S['on'] = True
        def go():
            try: S['v'] = calc(win)
            except Exception: pass
            finally: S['t'] = time.time(); S['on'] = False
        threading.Thread(target=go, name='TikLiveSchedQ', daemon=True).start()
    return S['v']
