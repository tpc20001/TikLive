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


def SC(win): return sys.modules[type(win).__module__].__dict__['_side_module']('sched')


def lab(win):
    """這台現在有沒有在跑實驗室（唱歌實驗室、✂ 剪輯、B03）：有 → 原本那張整張讓給它，背景的 AI 換到另一張."""
    try:
        if time.time() < float((win.__dict__.get('_slab_a') or {}).get('g2') or 0): return True
        r = SC(win).resp(win) or {}; return SC(win)._dl_busy(win) and r.get('lab') != 0      # V1.6.69 中央說這一步只用 CPU（0）：顯示卡照常給 AI
    except Exception: return False


def raw(win, nm):
    """你在效能調度給這張卡的 %（0＝不要用、沒調過＝100）."""
    try: v = ((SC(win).resp(win) or {}).get('cards') or {}).get(nm); return 100 if v is None else max(0, min(100, int(v)))
    except Exception: return 100


def pct(win, nm):
    """背景的 AI 現在可以用這張卡多少 %."""
    return 0 if nm == win._hlp_nm() and lab(win) else raw(win, nm)


def want(win, kind):
    """你在效能調度指定這個功能用哪張（自動＝''）. kind＝工作種類."""
    try: S_ = SC(win); v = str((((S_.resp(win) or {}).get('actions') or {}).get(S_.KIND.get(kind, '')) or {}).get('card') or ''); return v if any(c['nm'] == v for c in cards(win)) else ''
    except Exception: return ''


def can(win): return [c for c in good(win) if pct(win, c['nm']) > 0]


def why(win):
    """兩張卡的電腦：現在一張都不能用 → 原因；'' ＝可以."""
    if not two(win) or can(win): return ''
    return '實驗室在用，做完接著做' if lab(win) else '兩張顯示卡都調成 0%' if all(not raw(win, c['nm']) for c in cards(win)) else '能用的那張顯示卡調成 0%'


def move(win, c):
    """正在這張卡上跑的 AI 該怎麼辦：'' 照跑、'go' 換到另一張重做、其他＝停在原地的原因."""
    if pct(win, c['nm']) > 0: return ''
    return 'go' if any(x['nm'] != c['nm'] for x in can(win)) else '實驗室在用這張卡' if lab(win) else f"{c['nm']} 調成 0%"


def nm(win, i):
    return next((c['nm'] for c in cards(win) if c['i'] == i), '')


def dev(win, main_first=False):
    """聽唱歌、實驗室的工人用哪張：(卡號, 不能用的卡號)；一張卡 → (None, [])."""
    if not two(win): return None, []
    m = win._hlp_nm(); w = want(win, 'sing') or m; G = sorted(good(win) or cards(win), key=lambda c: c['nm'] != w); L = [c for c in G if raw(win, c['nm']) > 0] or G
    if main_first: return next((c['i'] for c in cards(win) if c['nm'] == m), L[0]['i']), []
    if lab(win) and len(L) > 1: L = [c for c in L if c['nm'] != m]
    return L[0]['i'], [c['i'] for c in cards(win) if raw(win, c['nm']) <= 0]


def cuda(win):
    """轉字幕（CUDA）用哪張：你指定的 → 原本那張；那張不能用（調成 0%、實驗室要用）就換另一張. 回 (要加的環境變數, 哪張)，不用指定就 ({}, None)."""
    try:
        R = sys.modules[type(win).__module__].__dict__['_nvml_rows']() or []; C = {c['nm']: c for c in cards(win)}; ok = [c['nm'] for c in can(win)]; m = next((x for x in (want(win, 'stt'), win._hlp_nm(), *ok) if x in ok), win._hlp_nm()); k = [i for i, r in enumerate(R) if num(r[0]) == m]
        return ({'CUDA_DEVICE_ORDER': 'PCI_BUS_ID', 'CUDA_VISIBLE_DEVICES': str(k[0])}, C[m]) if two(win) and len(R) == len(C) and len(k) == 1 else ({}, None)
    except Exception: return {}, None


def take(win, me='', no=(), pin=''):
    """要跑一支 AI：挑手上最少的那張，一樣多就先用原本那張 → 卡；只有一張卡 → None（照原本的）. 用完一定要 give."""
    if not two(win): return None
    s = st(win); L = [c for c in can(win) if c['nm'] not in no] or [c for c in good(win) if c['nm'] not in no]
    L = [c for c in L if c['nm'] == pin] or L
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


def room(win, pin=''):
    """有兩張好的卡，而且有一張手上沒有 AI → 可以同時看第二支."""
    if not two(win): return False
    s = st(win); L = can(win); L = [c for c in L if c['nm'] == pin] or L; return len(good(win)) > 1 and any(not s['n'].get(c['nm']) for c in L)


def load(win, u, pin=''):
    """這台顯示卡忙不忙（決定要不要同時看第二支）：有一張空著就看那一張，不然跟以前一樣看 TikLive 自己用多少."""
    if not room(win, pin): return float((u or {}).get('gpu') or 0)
    U = use(win); s = st(win); L = [U[c['nm']] for c in can(win) if not s['n'].get(c['nm']) and c['nm'] in U and (not pin or c['nm'] == pin or pct(win, pin) <= 0)]; return min(L) if L else 0.0


def rep(win, vr):
    """回報給調度：每張卡一格 [{n, use, vram, ai, bad}]；一張卡 → None. vr＝{名字: [用掉, 總共]}."""
    if not two(win): return None
    U = use(win); s = st(win); n = time.time()
    try: JB = jobs(win, dict(win.__dict__.get('_hlp_j') or {}))
    except Exception: JB = {}
    return [{'n': c['nm'], 'jobs': JB.get(c['nm'], [])[:6], 'lab': int(c['nm'] == win._hlp_nm() and lab(win)), 'use': U.get(c['nm']), 'vram': vr.get(c['nm']), 'ai': s['n'].get(c['nm'], 0), 'bad': int(n < s['bad'].get(c['nm'], 0))} for c in cards(win)][:4]


def clean(L):
    """中央收到的：只留數字和四個字的名字."""
    o = []
    for x in (L if isinstance(L, list) else [])[:4]:
        if not isinstance(x, dict) or not re.fullmatch(r'\d{4}', str(x.get('n') or '')): continue
        f = lambda v, hi: round(float(v), 1) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= hi else None
        v = x.get('vram'); v = [f(v[0], 512), f(v[1], 512)] if isinstance(v, (list, tuple)) and len(v) == 2 else None
        o.append({'n': str(x['n']), 'use': f(x.get('use'), 100), 'vram': v if v and None not in v and v[1] else None, 'ai': int(f(x.get('ai'), 9) or 0), 'bad': int(bool(x.get('bad'))), 'lab': int(bool(x.get('lab')))})
        o[-1]['jobs'] = [{'i': re.sub(r'[^a-z_]', '', str(q.get('i')))[:20], 'p': f(q.get('p'), 100), 'gb': f(q.get('gb'), 1e5), 'h': f(q.get('h'), 1e4), 'lb': re.sub(r'[^0-9SYD]', '', str(q.get('lb') or ''))[:9], 'pz': int(bool(q.get('pz')))} for q in (x.get('jobs') if isinstance(x.get('jobs'), list) else [])[:6] if isinstance(q, dict)]
    return o if len(o) > 1 else None


def jobs(win, J):
    """每張卡手上正在跑的：{3060: [{i 功能, p 幾 %, gb, h, lb 場次編號, pz}]}（使用者：「一零八零就是纯粹让我去看它的分支到底在做什么」）."""
    o = {}; K = SC(win).KIND
    for x in list(J.values()):
        if x.get('st') != 'run': continue
        k = str(x.get('kind') or 'stt'); g = str((x.get('ctx') or {}).get('gc') or '') if k == 'stt' else str(x.get('gc') or '')
        if not g: continue
        m = re.search(r'#?([SYD]?\d{3,8})\b', str(x.get('label') or '')); f = lambda v: round(float(v), 1) if isinstance(v, (int, float)) else None
        o.setdefault(g, []).append({'i': K['ai'] if k == 'jh' else K.get(k, k), 'p': f(x.get('ai_p') if k == 'jh' and x.get('ai_p') is not None else x.get('pct')), 'gb': f(x.get('gb')), 'h': round(float(x.get('dur') or 0) / 3600 or float(x.get('min') or 0) / 60, 1), 'lb': m.group(1) if m else '', 'pz': int(bool(x.get('pz')))})
    if SC(win)._sing_busy(win):
        g = nm(win, dev(win)[0])
        if g: o.setdefault(g, []).append({'i': 'sing', 'p': None, 'gb': None, 'h': 0, 'lb': '', 'pz': 0})
    return o


def text(win):
    """LOG 一行."""
    s = st(win); C = cards(win)
    return '、'.join(f"{c['nm']}（卡號 {c['i']}，手上 {s['n'].get(c['nm'], 0)} 支{'，先不用：' + s['why'].get(c['nm'], '') if time.time() < s['bad'].get(c['nm'], 0) else ''}）" for c in C) or '讀不到'
