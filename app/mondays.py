"""🗓 每位主播監控了幾天（V1.6.13）.

使用者 12/26 17:2x：「大頭照中間下面寫他加入幾天…中途被我踢掉、之後又加進來的，算總共的…只算有在監控的天數」.
記法：每一位記「以前累積了幾秒」＋「這一段從什麼時候開始」；在監控名單裡、沒有封存＝正在算；被移出名單或封存＝停，加回來接著算.
以前沒有記加入的時間 → 第一次用估的：從第一次錄到場次那天算；移除過的算到移除那天，再從移除以後第一場接著算（標 est）. 之後每一分鐘對一次，是準的.
只記數字和帳號，放在 _DB_SSD\\roster_days.json.
V1.6.28：停一次就把那一段的頭尾記下來（H），長按主播看得到哪幾段時間在監控；以前估的那一段只知道一共幾天.
"""
import json, os, sys, threading, time
from datetime import datetime
from pathlib import Path

FN = 'roster_days.json'
_LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def _p(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / FN


def load(win):
    c = win.__dict__.get('_md_d')
    if c is None:
        try: c = json.loads(_p(win).read_text(encoding='utf-8'))
        except FileNotFoundError: c = {'v': 1, 'm': {}, 'new': 1}                # 第一次：還沒估過
        except Exception: c = {'v': 1, 'm': {}}                                 # 檔案壞了：從現在開始記，不亂估
        if not isinstance(c.get('m'), dict): c['m'] = {}
        win.__dict__['_md_d'] = c
    return c


def _save(win):
    with _LK:
        d = load(win); p = _p(win); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
        tp.write_text(json.dumps({k: v for k, v in d.items() if k != 'new'}, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)


def _ts(x):
    try: return datetime.fromisoformat(str(x)).timestamp()
    except Exception: return 0.0


def _est(win, on_now, off_now, now):
    """第一次：照場次紀錄估. on_now＝現在在監控的；off_now＝{帳號: 什麼時候停的}（封存、移除過）."""
    F = {}; A = {}; R = win._web_db('SELECT LOWER(username), live_start_epoch, started_at FROM sessions WHERE id < 9000000')
    if not R: return None                                                       # 資料庫剛好在忙、讀不到：這次不估（不然大家都變 0 天，而且之後不會再估）
    for u, e, sa in R:
        t = float(e or 0) or _ts(sa)
        if t > 1e9: k = str(u or ''); F[k] = min(F.get(k, t), t); A.setdefault(k, []).append(t)
    try: RM = {str(k).casefold(): float((x or {}).get('t') or 0) for k, x in (win._roster_removed() or {}).items()}
    except Exception: RM = {}
    m = {}
    for u in on_now:
        f = F.get(u, 0.0); rm = RM.get(u, 0.0)
        if rm and f and rm > f:                                                 # 移除過又加回來：前面那段算到移除那天，後面從移除以後第一場算
            back = min([t for t in A.get(u, ()) if t > rm] or [now]); m[u] = {'a': round(rm - f), 'on': round(back), 'est': 1}
        else: m[u] = {'a': 0, 'on': round(f or now), 'est': 1 if f else 0}
    for u, t in off_now.items():
        f = F.get(u, 0.0)
        if u not in m and f and t > f: m[u] = {'a': round(t - f), 'on': 0, 'est': 1}
    return m


def sync(win, roster, now=None):
    """背景執行緒叫（主播清單那一頁）：第一次估一遍；之後對一次名單. roster＝監控名單（畫面執行緒先取好）."""
    now = now or time.time(); d = load(win)
    try: PZ = {str(u).casefold(): float(t or 0) or now for u, t in dict(win._paused()).items()}
    except Exception: PZ = {}
    on = {str(u).casefold() for u in roster if u} - set(PZ)
    if d.get('new'):
        if not on: return d['m']
        try: RM = {str(k).casefold(): float((x or {}).get('t') or 0) for k, x in (win._roster_removed() or {}).items()}
        except Exception: RM = {}
        off = {u: t for u, t in RM.items() if u not in on and t}; off.update(PZ)
        m = _est(win, on, off, now)
        if m is None: win.__dict__['_md_bg'] = 0; return d['m']                  # 下一分鐘再試
        with _LK: d['m'] = m; d.pop('new', None); d['t0'] = round(now)
        _save(win); win._wd_log(f"🗓 主播監控天數：第一次估好了（{len(d['m'])} 位，之後每天照實記）")
    tick(win, roster, now, True); return d['m']


def tick(win, roster, now=None, sure=False):
    """每分鐘對一次名單（很輕，畫面執行緒叫也可以）：新加的開始算、移出或封存的停. 名單要連續兩次一樣才動（剛開程式名單還沒載完，不能當成全部被移除）."""
    now = now or time.time(); d = load(win)
    if d.get('new') and roster and not win.__dict__.get('_md_bg'):               # 第一次：背景估一遍（要讀場次紀錄，不在畫面執行緒做）
        win.__dict__['_md_bg'] = 1; ro = list(roster); threading.Thread(target=lambda: sync(win, ro), name='TikLiveMonDays', daemon=True).start()
    if d.get('new') or not roster: return
    try: PZ = {str(u).casefold() for u in dict(win._paused())}
    except Exception: return
    on = frozenset(str(u).casefold() for u in roster if u) - PZ; last = win.__dict__.get('_md_ro'); win.__dict__['_md_ro'] = on
    if not sure and last != on: return
    ch = 0
    with _LK:
        m = d['m']
        for u in on:
            x = m.get(u)
            if x is None: m[u] = {'a': 0, 'on': round(now)}; ch = 1
            elif not x.get('on'): x['on'] = round(now); ch = 1
        for u, x in m.items():
            if x.get('on') and u not in on: x['a'] = round(float(x.get('a') or 0) + max(0.0, now - float(x['on']))); x['H'] = (x.get('H') or [])[-39:] + [[round(float(x['on'])), round(now), int(bool(x.get('est')) and not x.get('H'))]]; x['on'] = 0; ch = 1
    if ch: threading.Thread(target=_save, args=(win,), name='TikLiveMonDays', daemon=True).start()


def detail(win, u, now=None):
    """一位：監控幾天、哪幾段時間在監控. → {d, on 現在這一段從哪時候開始（0＝現在沒有在監控）, H:[[頭, 尾, 估的嗎]], old 更早以前一共幾秒（不知道是哪幾天）, est}."""
    now = now or time.time(); x = load(win)['m'].get(str(u or '').casefold())
    if not x: return None
    H = [[int(a), int(b), int(e)] for a, b, e in x.get('H') or []]; a = float(x.get('a') or 0); on = int(x.get('on') or 0)
    return {'d': int((a + (max(0.0, now - on) if on else 0)) // 86400), 'on': on, 'H': H, 'old': max(0, round(a - sum(b - s for s, b, _e in H))), 'est': int(bool(x.get('est')) and not H)}


def days(win, now=None):
    """{帳號（小寫）: 監控了幾天（整數）}."""
    now = now or time.time(); m = load(win)['m']
    return {u: int((float(x.get('a') or 0) + (max(0.0, now - float(x['on'])) if x.get('on') else 0.0)) // 86400) for u, x in list(m.items())}
