# 測試用：沒有 PySide6／TikTokLive 也能載入 app.py（缺的模組都換成什麼都接受的假物件）
import sys, types, importlib.abc, importlib.machinery
class _D:
    def __init__(s, *a, **k): pass
    def __call__(s, *a, **k): return _D()
    def __getattr__(s, n):
        if n.startswith('__') and n.endswith('__'): raise AttributeError(n)
        return _D()
    def __iter__(s): return iter(())
    def __bool__(s): return False
    def __int__(s): return 0
    def __float__(s): return 0.0
    def __or__(s, o): return s
    __ror__ = __and__ = __add__ = __radd__ = __sub__ = __mul__ = __or__
    def __mro_entries__(s, b): return (object,)
    def __getitem__(s, k): return _D()
    def __len__(s): return 0
    def __eq__(s, o): return False
    __hash__ = object.__hash__
class _Meta(type):
    def __getattr__(c, n):
        if n.startswith('__') and n.endswith('__'): raise AttributeError(n)
        return _D()
class _Base(metaclass=_Meta):
    def __init__(s, *a, **k): pass
    def __getattr__(s, n):
        if n.startswith('__') and n.endswith('__'): raise AttributeError(n)
        return _D()
def _mk(name):
    m = types.ModuleType(name); m.__path__ = []
    def ga(n):
        if n.startswith('__'): raise AttributeError(n)
        return type(n, (_Base,), {}) if n[:1].isupper() else _D()
    m.__getattr__ = ga; return m
STUB = ('PySide6', 'TikTokLive', 'shiboken6', 'httpx', 'betterproto', 'psutil', 'pynvml', 'win32api', 'win32con', 'win32gui', 'win32process', 'winreg', 'telethon', 'websockets', 'aiohttp', 'cv2', 'numpy')
class _F(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(s, name, path, target=None):
        if name.split('.')[0] in STUB: return importlib.machinery.ModuleSpec(name, s, is_package=True)
    def create_module(s, spec): return _mk(spec.name)
    def exec_module(s, m): pass
sys.meta_path.insert(0, _F())
