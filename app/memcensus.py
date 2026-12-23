"""V1.5.33 主程式記憶體是誰在用：每次出 LOG（6 小時一次）在背景抽樣估一次，寫進 mem_census.json.
只讀、只抽樣（每個容器最多看 40 個再乘回去），每看完一項就讓 5 毫秒，整個最多 20 秒；不用 gc.get_objects（1500 萬個物件會卡畫面）."""
import itertools, sys, time, types
from collections import deque

SKIP = (types.ModuleType, types.FunctionType, types.BuiltinFunctionType, types.MethodType, type, types.CodeType, types.FrameType)
SIMPLE = (int, float, bool, type(None), complex)
N = 40


def est(o, seen, dep=0, lim=9):
    """大約幾 bytes（含裡面的東西）."""
    if isinstance(o, SIMPLE): return 28
    try: z = sys.getsizeof(o)
    except Exception: return 0
    if isinstance(o, (str, bytes, bytearray)): return z
    if isinstance(o, SKIP) or id(o) in seen or dep > lim: return 0
    seen.add(id(o))
    try:
        if isinstance(o, dict):
            n = len(o)
            if not n: return z
            L = list(itertools.islice(o.items(), N))
            return z + int(sum(est(k, seen, dep + 1, lim) + est(v, seen, dep + 1, lim) for k, v in L) * n / len(L))
        if isinstance(o, (list, tuple, set, frozenset, deque)):
            n = len(o)
            if not n: return z
            if isinstance(o, (list, tuple)) and n > N: L = [o[i * n // N] for i in range(N)]
            else: L = list(itertools.islice(o, N))
            return z + int(sum(est(x, seen, dep + 1, lim) for x in L) * n / len(L))
        nb = getattr(o, 'nbytes', None)
        if isinstance(nb, int): return z + nb
        if type(o).__module__.startswith(('PySide', 'PyQt', 'shiboken', 'threading', '_thread', 'asyncio', 'logging')): return z
        d = getattr(o, '__dict__', None)
        if isinstance(d, dict): z += est(d, seen, dep + 1, lim)
        for c in type(o).__mro__:
            s = c.__dict__.get('__slots__')
            for k in ((s,) if isinstance(s, str) else s or ()):
                if k in ('__dict__', '__weakref__'): continue
                try: z += est(getattr(o, k), seen, dep + 1, lim)
                except AttributeError: pass
    except RuntimeError: pass                                                   # 看的時候剛好被改 → 這個就算到這裡
    except Exception: pass
    return z


def _n(o):
    try: return len(o)
    except Exception: return None


def proc():
    """Windows 自己算的：實際用的、只有我用的."""
    try:
        import psutil
        m = psutil.Process().memory_info(); return {'rss': m.rss, 'private': getattr(m, 'private', None) or getattr(m, 'vms', None), 'peak': getattr(m, 'peak_wset', None)}
    except Exception: return {}


def run(win, app_globals, sides=None, budget=20.0):
    t0 = time.time(); seen = {id(win), id(app_globals)}; rows = []

    def add(where, k, o):
        if time.time() - t0 > budget: return
        b = est(o, seen)
        if b > 200_000: rows.append((b, where, k, type(o).__name__, _n(o)))
        time.sleep(0.005)
    E = list((win.__dict__.get('engines') or {}).values()); seen.update(id(e) for e in E)
    for k, v in list(win.__dict__.items()):
        if k != 'engines': add('主程式', k, v)
    for k, v in list(app_globals.items()):
        if not k.startswith('__'): add('程式最外層', k, v)
    for name, m in list((sides or {}).items()):
        for k, v in list((m if isinstance(m, dict) else vars(m)).items()):
            if not k.startswith('__') and v is not app_globals: add(name, k, v)
    for c in {type(win)} | {type(e) for e in E}:
        for k, v in list(vars(c).items()): add('類別 ' + c.__name__, k, v)
    A = {}
    for e in E:                                                                 # 每一位監控：同一個欄位加在一起
        if time.time() - t0 > budget: break
        for k, v in list(getattr(e, '__dict__', {}).items()):
            b = est(v, seen); a = A.setdefault(k, [0, 0]); a[0] += b; a[1] = max(a[1], b)
        time.sleep(0.002)
    for k, (b, mx) in A.items():
        if b > 200_000: rows.append((b, f'每位監控（{len(E)} 位加起來）', k, f'最大一位 {mx / 1e6:.1f} MB', None))
    rows.sort(key=lambda r: -r[0]); tot = sum(r[0] for r in rows); p = proc()
    return {'proc_mb': {k: round(v / 1e6) for k, v in p.items() if v}, 'py_blocks': sys.getallocatedblocks(), 'found_mb': round(tot / 1e6), 'took_s': round(time.time() - t0, 1),
            'top': [{'mb': round(b / 1e6, 1), 'where': w, 'name': k, 'type': t, 'n': n} for b, w, k, t, n in rows[:60]]}


def brief(r):
    p = r.get('proc_mb') or {}
    return (f"🧮 記憶體是誰在用（抽樣估計）：整個 {p.get('rss', 0) / 1000:.1f} GB（自己的 {p.get('private', 0) / 1000:.1f}）；Python 有 {r.get('py_blocks', 0) / 1e4:,.0f} 萬塊；找得到的 {r.get('found_mb', 0) / 1000:.1f} GB；最大："
            + '、'.join(f"{x['name']} {x['mb']:,.0f} MB" for x in (r.get('top') or [])[:8]))
