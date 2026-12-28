"""V1.6.42 一台電腦裝兩張顯示卡（使用者 12/28：1080 裝在 3060 那台，「兩張顯卡做一樣的工作，分階段做」）.
第一段：電腦還是同一台（3060），兩張卡各自看用量. 第二段：看跳舞的 AI，兩張卡各做一支.
一張卡、讀不到卡 → 全部回 None／原本的做法，跟以前一模一樣. 哪張卡做到一半出錯就先不用它，工作換另一張做，不會掉."""
import os, re, sys, time, ctypes, threading

HOST = {'DESKTOP-797CHJD': '1060', 'THE_TOWER_3060': '3060', 'THE-TOWER-3060': '3060', 'LAPTOP-ACTDRP6N': '4080'}      # 換卡、加卡，電腦還是同一台
BADT = 6 * 3600


class _GUID(ctypes.Structure): _fields_ = [('a', ctypes.c_uint32), ('b', ctypes.c_uint16), ('c', ctypes.c_uint16), ('d', ctypes.c_ubyte * 8)]


class _DESC(ctypes.Structure):
    _fields_ = [('nm', ctypes.c_uint16 * 128), ('ven', ctypes.c_uint32), ('dev', ctypes.c_uint32), ('sub', ctypes.c_uint32), ('rev', ctypes.c_uint32), ('mem', ctypes.c_size_t), ('sm', ctypes.c_size_t), ('sh', ctypes.c_size_t),
                ('lo', ctypes.c_uint32), ('hi', ctypes.c_int32), ('fl', ctypes.c_uint32)]


def host():
    import socket
    try: return HOST.get(socket.gethostname().upper(), '')
    except Exception: return ''


def num(s):
    """顯示卡名字 → 3060／1080；看不出來 ''."""
    m = re.search(r'(?:RTX|GTX)\s*(\d{4})', str(s), re.I); return m.group(1) if m else ''


def _enum():
    """Windows 列的顯示卡，順序就是 AI（DirectML）用的卡號：[{i, name, nm}]，只要 NVIDIA."""
    if os.name != 'nt': return []
    out = []; seen = set(); fac = ctypes.c_void_p(); iid = _GUID(0x770aae78, 0xf26f, 0x4dba, (ctypes.c_ubyte * 8)(0xa8, 0x29, 0x25, 0x3c, 0x83, 0xd1, 0xb3, 0x87))
    if ctypes.windll.dxgi.CreateDXGIFactory1(ctypes.byref(iid), ctypes.byref(fac)) != 0: return out
    vf = lambda o, k, *a: ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *a)(ctypes.cast(o, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0][k])
    try:
        for i in range(12):
            ad = ctypes.c_void_p()
            if vf(fac, 12, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p))(fac, i, ctypes.byref(ad)) != 0: break
            try:
                d = _DESC()
                if vf(ad, 10, ctypes.POINTER(_DESC))(ad, ctypes.byref(d)) == 0 and d.ven == 0x10DE and not d.fl & 2 and (d.hi, d.lo) not in seen:
                    seen.add((d.hi, d.lo)); n = ''.join(chr(c) for c in d.nm).split('\0')[0].strip(); out.append({'i': i, 'name': n, 'nm': num(n)})
            finally: vf(ad, 2)(ad)
    finally: vf(fac, 2)(fac)
    return out


def st(win): return win.__dict__.setdefault('_gpus', {'c': None, 't': 0.0, 'bad': {}, 'why': {}, 'n': {}, 'lk': threading.Lock()})


def cards(win):
    """這台的 NVIDIA 顯示卡（10 分鐘問一次）；同型號兩張分不出來 → 當一張."""
    s = st(win)
    if s['c'] is None or time.time() - s['t'] > 600:
        try: c = _enum()
        except Exception: c = []
        s['c'] = c if len({x['nm'] for x in c}) == len(c) and all(x['nm'] for x in c) else []; s['t'] = time.time()
    return s['c']


def two(win):
    """真的有兩張以上（不管好壞）."""
    return len(cards(win)) > 1


def good(win):
    s = st(win); n = time.time(); return [c for c in cards(win) if n >= s['bad'].get(c['nm'], 0)]


def take(win, me='', no=()):
    """要跑一支 AI：挑手上最少的那張，一樣多就先用原本那張 → 卡；只有一張卡 → None（照原本的）. 用完一定要 give."""
    if not two(win): return None
    s = st(win); L = [c for c in good(win) if c['nm'] not in no]
    if not L: return None
    with s['lk']: c = min(L, key=lambda c: (s['n'].get(c['nm'], 0), c['nm'] != me)); s['n'][c['nm']] = s['n'].get(c['nm'], 0) + 1
    return c


def give(win, c, ok=None, why=''):
    """用完. ok=False＝這張卡跑不起來：六小時內先不用（重開程式會再試）."""
    s = st(win)
    with s['lk']: s['n'][c['nm']] = max(0, s['n'].get(c['nm'], 0) - 1)
    if ok: s['why'].pop(c['nm'], None); s['bad'].pop(c['nm'], None)
    elif ok is False: s['bad'][c['nm']] = time.time() + BADT; s['why'][c['nm']] = str(why)[:80]


def use(win, nm=''):
    """{3060: 用量 %, 1080: 用量 %}；給了名字就回那一張（讀不到 None）."""
    try: G = ((getattr(win, 'sysmon', None).data or {}).get('gpus') or []) if getattr(win, 'sysmon', None) else []
    except Exception: G = []
    U = {num(g.get('name')): float(g.get('use') or 0) for g in G if num(g.get('name'))}; return U.get(nm) if nm else U


def room(win):
    """有兩張好的卡，而且有一張手上沒有 AI → 可以同時看第二支."""
    if not two(win): return False
    s = st(win); L = good(win); return len(L) > 1 and any(not s['n'].get(c['nm']) for c in L)


def load(win, u):
    """這台顯示卡忙不忙（決定要不要同時看第二支）：有一張空著就看那一張，不然跟以前一樣看 TikLive 自己用多少."""
    if not room(win): return float((u or {}).get('gpu') or 0)
    U = use(win); s = st(win); L = [U[c['nm']] for c in good(win) if not s['n'].get(c['nm']) and c['nm'] in U]; return min(L) if L else 0.0


def rep(win, vr):
    """回報給調度：每張卡一格 [{n, use, vram, ai, bad}]；一張卡 → None. vr＝{名字: [用掉, 總共]}."""
    if not two(win): return None
    U = use(win); s = st(win); n = time.time()
    return [{'n': c['nm'], 'use': U.get(c['nm']), 'vram': vr.get(c['nm']), 'ai': s['n'].get(c['nm'], 0), 'bad': int(n < s['bad'].get(c['nm'], 0))} for c in cards(win)][:4]


def clean(L):
    """中央收到的：只留數字和四個字的名字."""
    o = []
    for x in (L if isinstance(L, list) else [])[:4]:
        if not isinstance(x, dict) or not re.fullmatch(r'\d{4}', str(x.get('n') or '')): continue
        f = lambda v, hi: round(float(v), 1) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= hi else None
        v = x.get('vram'); v = [f(v[0], 512), f(v[1], 512)] if isinstance(v, (list, tuple)) and len(v) == 2 else None
        o.append({'n': str(x['n']), 'use': f(x.get('use'), 100), 'vram': v if v and None not in v and v[1] else None, 'ai': int(f(x.get('ai'), 9) or 0), 'bad': int(bool(x.get('bad')))})
    return o if len(o) > 1 else None


def text(win):
    """LOG 一行."""
    s = st(win); C = cards(win)
    return '、'.join(f"{c['nm']}（卡號 {c['i']}，手上 {s['n'].get(c['nm'], 0)} 支{'，先不用：' + s['why'].get(c['nm'], '') if time.time() < s['bad'].get(c['nm'], 0) else ''}）" for c in C) or '讀不到'
