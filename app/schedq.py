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
    def ai():
        try: have = {f.split('.')[0].lstrip('#') for f in os.listdir(win._jh_ai_p(1).parent)}
        except OSError: have = set()
        old = set(M(win, 'oldrun').olds(win)); sg = win._jh_sgu(); no = {str(s) for s in (win._jh_S() or {}).get('nohlp') or ()}; noai = win._noai()
        return _sess(win, [k for k, v in done.items() if isinstance(v, dict) and str(k).isdigit() and v.get('st') in ('done', 'none') and k not in no and str(int(k)) not in have and str(v.get('u') or '') not in noai and (v.get('g') in ('S', 'A', 'AD') or str(v.get('u') or '') in sg or int(k) in old) and any(str(p).lower().endswith('.mp4') for p in vb.get(int(k)) or ())], vb, sz)
    t('ai_dance', ai)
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
    return o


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
