"""⏸ 封存的主播有沒有在開播（V1.5.73，使用者 12/25：「我想要知道這些被封存的，有沒有在開播」）.

只看、不錄、不收留言、不佔簽章：每次問一位、每 3 分鐘最多一位，同一位至少隔 30 分鐘。TikTok 大幅限制這台的時候先不問，不搶監控的名額。
問不到就寫問不到，不當成沒開播。
"""
import json, os, sys, threading, time
from pathlib import Path

GAP = 180; EACH = 1800


def G(win): return sys.modules[type(win).__module__].__dict__
def _p(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'paused_live.json'


def data(win):
    d = win.__dict__.get('_pzl')
    if d is None:
        try: d = json.loads(_p(win).read_text(encoding='utf-8'))
        except Exception: d = {}
        d = win.__dict__['_pzl'] = d if isinstance(d, dict) else {}
    return d


def get(win, u):
    """給畫面：{s: on 開播中／off 沒開播／gone 帳號不存在或改名／unk 問不到, t: 什麼時候問的, lt: 最後一次看到開播}；還沒問過＝None."""
    x = data(win).get(str(u)); return dict(x) if isinstance(x, dict) else None


def last_db(win, u):
    """以前監控時最後一次開播（場次紀錄；背景執行緒查）."""
    try:
        r = win._web_db('SELECT MAX(started_at) FROM sessions WHERE username=? COLLATE NOCASE', (str(u),)); v = r and r[0][0]
        return round(G(win)['datetime'].fromisoformat(str(v)[:19].replace(' ', 'T')).timestamp()) if v else 0
    except Exception: return 0


def state(r):
    c = str(r.get('code') or '')
    if c == 'OK' or r.get('live') is True: return 'on'
    if c == 'NOT_FOUND': return 'gone'
    if c == 'OFFLINE' or r.get('live') is False: return 'off'
    return 'unk'


def note(win, u, r):
    D = data(win); x = dict(D.get(u) or {}); s = state(r); now = round(time.time())
    x['nf'] = int(x.get('nf') or 0) + 1 if s == 'gone' else 0
    if s == 'gone' and x['nf'] < 3: s = 'unk'                                   # 連續 3 次都說沒有這個帳號才算
    x.update(s=s, t=now)
    if not x.get('b'): x['b'] = last_db(win, u)
    if s == 'on': x['lt'] = now
    D[u] = x
    p = _p(win); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(D, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
    return s


def tick(win):
    """每分鐘叫一次（畫面執行緒，只看時間）."""
    now = time.time(); S = win.__dict__.setdefault('_pzl_st', {'t': 0, 'run': False})
    if S['run'] or now - S['t'] < GAP or win._hlp_role(): return False
    PZ = list(win._paused() or {}); D = data(win)
    for k in [k for k in D if k not in PZ]: D.pop(k, None)                      # 解封了：不留
    if not PZ or int((G(win).get('_cg', dict)() or {}).get('level') or 0) >= 2: return False
    u = min(PZ, key=lambda x: float((D.get(x) or {}).get('t') or 0))
    if now - float((D.get(u) or {}).get('t') or 0) < EACH: return False
    S.update(run=True, t=now)
    def work():
        try:
            try: r = G(win)['quick_live_probe_tl'](u, '')
            except Exception: r = {}
            if u in (win._paused() or {}): note(win, u, r or {})
        except Exception: pass
        finally: S['run'] = False
    threading.Thread(target=work, name='TikLivePzLive', daemon=True).start(); return True
