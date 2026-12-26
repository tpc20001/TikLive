"""🖼 D15 的小圖（V1.6.17，使用者 12/26 20:58：「上面的預覽是灰階的，預覽只要給我一個圖就好」）.

以前直接用 YouTube 公開的縮圖網址：私人影片、草稿會給一張灰的，SortCut 那批（S 開頭，檔案在 3060）根本沒有.
現在一律跟 1060 要：S 開頭的 → 3060 從原檔抓一格；YouTube 的 → 用舊帳號問 YouTube 這部的縮圖網址（一次問 50 部，花 1 點額度），抓得到才給. 抓過的存起來，不會一直問.
"""
import base64, hashlib, os, sys, threading, time
from pathlib import Path

KEEP = 4000                                                                     # 最多留幾張（一張大約 10 KB）


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def S(win): return win.__dict__.setdefault('_oldth', {'cv': threading.Condition(), 'w': set(), 'u': {}, 'on': False, 'no': {}, 'sm': threading.BoundedSemaphore(2), 'n': 0})
def _jpg(b): return bool(b) and 800 < len(b) < 2_000_000 and b[:3] == b'\xff\xd8\xff'


def note(win, v):
    """V1.6.29 這張排隊了（畫面執行緒叫，只記一下）：圖片一次只有幾條在找，問 YouTube 的時候順便把後面排隊的一起問，還是 50 部 1 點額度."""
    p = S(win).setdefault('pend', set())
    if len(p) > 2000: p.clear()
    p.add(v)


def get(win, v):
    """→ 圖檔的位置；拿不到 → None（一小時內不再試）."""
    v = str(v); s = S(win); d = Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'oldyt_th'; p = d / (hashlib.sha1(v.encode()).hexdigest()[:16] + '.jpg'); s.setdefault('pend', set()).discard(v)
    if p.is_file(): return p
    if time.time() < s['no'].get(v, 0): return None
    try: b = _sc(win, v, s) if M(win, 'oldsc').is_sc(v) else _yt(win, v, s)
    except Exception: b = None
    if not _jpg(b):
        s['no'][v] = time.time() + 3600
        if len(s['no']) > 20000: s['no'].clear()
        return None
    d.mkdir(parents=True, exist_ok=True); tp = p.with_name(f'{p.stem}.{threading.get_ident()}.part'); tp.write_bytes(b); os.replace(tp, p); s['n'] += 1
    if s['n'] % 200 == 0:
        for q in sorted(d.glob('*.jpg'), key=lambda q: q.stat().st_mtime, reverse=True)[KEEP:]: q.unlink(missing_ok=True)
    return p


def _sc(win, v, s):
    with s['sm']: r = win._hlp_http('helper/oldget', data={'op': 'scth', 'vid': v}, timeout=60)
    return base64.b64decode(r['b']) if r.get('ok') and r.get('b') else None


def _yt(win, v, s):
    u = _url(win, v, s)
    if not u: return None
    c, _h, b = win._yt_http('GET', u, None, {}, 20); return b if c == 200 else None      # 灰色那張 YouTube 是用 404 給的


def _url(win, v, s):
    """很多張一起要的時候，等 0.3 秒湊成一批再問."""
    ok = lambda: v in s['u'] and time.time() - s['u'][v][0] < 3 * 3600
    with s['cv']:
        if ok(): return s['u'][v][1]
        s['w'].add(v); lead = not s['on']; s['on'] = s['on'] or lead
        if not lead: s['cv'].wait_for(ok, 60); return s['u'][v][1] if ok() else ''
    time.sleep(0.3)
    while True:
        with s['cv']:
            B = sorted(s['w'])[:50]; s['w'] -= set(B)
            if not B: s['on'] = False; break
            if len(B) < 50: sc = M(win, 'oldsc'); B += [q for q in list(s.get('pend') or ()) if q not in B and not (q in s['u'] and time.time() - s['u'][q][0] < 3 * 3600) and q not in s['no'] and not sc.is_sc(q)][:50 - len(B)]
        R = {}
        try:
            for x in M(win, 'oldyt').api(win, 'GET', 'videos', {'part': 'snippet', 'id': ','.join(B)}).get('items') or []:
                t = (x.get('snippet') or {}).get('thumbnails') or {}; R[x.get('id')] = next((str(t[k]['url']) for k in ('medium', 'high', 'default') if (t.get(k) or {}).get('url')), '')
        except Exception: pass
        with s['cv']:
            if len(s['u']) > 20000: s['u'].clear()
            for q in B: u = R.get(q, ''); s['u'][q] = (time.time(), u if u.startswith('https://') and u.split('/')[2].endswith(('.ytimg.com', '.googleusercontent.com', '.ggpht.com')) else '')
            s['cv'].notify_all()
    return s['u'].get(v, (0, ''))[1]


def frame(win, f, d):
    """3060：從原檔抓一格（影片三成的地方；太前面常常是黑的）→ base64."""
    import subprocess
    ff = win._experiment_ffmpeg()
    for t in (d * 0.3, 1.0):
        r = subprocess.run([str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', f'{t:.1f}', '-i', str(f), '-an', '-sn', '-frames:v', '1', '-vf', 'scale=-2:320', '-q:v', '5', '-f', 'mjpeg', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=40, **G(win)['_no_window_kwargs'](idle=True))
        if _jpg(r.stdout): return {'ok': True, 'b': base64.b64encode(r.stdout).decode('ascii')}
    return {'ok': False, 'message': '抓不到畫面'}
