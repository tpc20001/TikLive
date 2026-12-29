r"""發版前檢查：app\*.py 裡用到的標準庫模組（包含寫在函式裡面的 import），EXE 裡有沒有。
EXE 只包了 build\_deps.py 列的模組和它們自己會用到的；EXE 不換（LAUNCHER_VERSION 2），所以沒列到的一律不能用。
V1.5.52～56 的教訓：調度中心用了 http.server，測試的電腦有、EXE 裡沒有 → 真機上伺服器開不起來。"""
import ast, sys, os, re, tempfile, modulefinder, glob
R = '/home/claude/tiklive'; deps = open(R + '/build/_deps.py', encoding='utf-8').read()
STD = set(sys.stdlib_module_names)
names = []
for n in ast.walk(ast.parse(deps)):
    if isinstance(n, ast.Import): names += [a.name for a in n.names]
    elif isinstance(n, ast.ImportFrom): names.append(n.module)
std = sorted({x for x in names if x.split('.')[0] in STD})
tp = tempfile.mktemp('.py'); open(tp, 'w').write('\n'.join('import ' + x for x in std) + '\n')
# PyInstaller 不會跟著「只有測試／除錯才用到」的 import 走（它自己的 hook 把 heapq、difflib、pickle 裡的 doctest 排除掉），
# 所以 doctest → pdb → pydoc → http.server 這條鏈在 EXE 裡是斷的。這裡保守算：這幾個一律當作沒有。
CUT = {'doctest', 'pdb', 'pydoc', 'unittest', 'test', 'tkinter', 'idlelib', 'lib2to3', 'distutils', 'ensurepip', 'venv', 'turtle', 'turtledemo', 'pydoc_data'}
class MF(modulefinder.ModuleFinder):
    def import_hook(self, name, caller=None, fromlist=None, level=-1):
        if name.split('.')[0] in CUT: return None
        return super().import_hook(name, caller, fromlist, level)
mf = MF(); mf.run_script(tp); HAVE = (set(mf.modules) | set(sys.builtin_module_names)) - {m for m in mf.modules if m.split('.')[0] in CUT}
SKIP = {'sched_client.py': '給其他軟體抄的，TikLive 自己不跑', 'singlab_core.py': '唱歌工人：另一套 Python', 'aicore.py': 'AI 元件：另一個 EXE'}
OK_OLD = {('mw_file.py', 'http.server'), ('mw_file.py', 'socketserver')}      # 圖片快速通道（V1.1.49）：真機上很可能從來沒開成，先記著，之後另外處理
bad = []; old = []
for f in sorted(glob.glob(R + '/app/*.py')):
    b = os.path.basename(f)
    if b in SKIP: continue
    T = ast.parse(open(f, encoding='utf-8').read())
    for n in ast.walk(T):
        mods = []
        if isinstance(n, ast.Import): mods = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            mods = [n.module] + [f'{n.module}.{a.name}' for a in n.names if f'{n.module}.{a.name}' in STD or n.module in ('http', 'xml', 'email', 'urllib', 'concurrent', 'importlib', 'logging', 'json', 'multiprocessing', 'asyncio', 'ctypes', 'html', 'os', 'collections', 'unittest', 'wsgiref', 'xmlrpc', 'dbm', 'encodings', 'sqlite3', 'zoneinfo', 'curses', 'tkinter', 'lib2to3', 'distutils', 'ensurepip', 'idlelib', 'pydoc_data', 'venv', 're', 'tomllib')]
        for m in mods:
            if m.split('.')[0] not in STD: continue
            if m in HAVE: continue
            if isinstance(n, ast.ImportFrom) and m != n.module:
                # from X import 名字：名字可能只是 X 裡的函式／類別，不是子模組 → 真的是子模組（檔案存在）才算
                try:
                    import importlib.util
                    if importlib.util.find_spec(m) is None: continue
                except Exception: continue
            (old if (b, m) in OK_OLD else bad).append(f'{b}:{n.lineno} {m}')
print('EXE 裡有的標準庫模組（含它們自己用到的）：', len(HAVE), '個；_deps 列了', len(std))
for x in old: print('（舊的，先記著）', x)
for x in bad: print('✖ EXE 裡沒有這個模組：', x)
print('模組檢查：', f'{len(bad)} 個問題' if bad else '都正常'); sys.exit(1 if bad else 0)
