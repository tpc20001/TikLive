# 輕量更新檢查（重建版）：比較 git 某版和現在的 app.py——模組最上層（函式／類別以外）不能改；類別裡只能改函式、加函式、改常數
import ast, subprocess, sys
ref = sys.argv[1] if len(sys.argv) > 1 else 'HEAD'
old = subprocess.run(['git', '-C', '/home/claude/tiklive', 'show', f'{ref}:app/app.py'], capture_output=True, text=True).stdout
new = open('/home/claude/tiklive/app/app.py', encoding='utf-8').read()
def parts(src):
    T = ast.parse(src); top = []; fn = {}; cls = {}
    for n in T.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): fn[n.name] = ast.dump(n)
        elif isinstance(n, ast.ClassDef):
            body = {}
            for m in n.body:
                k = m.name if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) else ('=' + ast.dump(m.targets[0]) if isinstance(m, ast.Assign) else 'x' + ast.dump(m)[:80])
                body[k] = ast.dump(m)
            cls[n.name] = (ast.dump(ast.ClassDef(n.name, n.bases, n.keywords, [], n.decorator_list, [])), body)
        elif isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'APP_VERSION' for t in n.targets): pass   # 版本號本來就會換
        else: top.append(ast.dump(n))
    return top, fn, cls
o, n_ = parts(old), parts(new); bad = []
if o[0] != n_[0]: bad.append(f'模組最上層變了（{len(set(n_[0]) - set(o[0]))} 句）')
chg = [k for k in n_[1] if o[1].get(k) != n_[1][k]]
for c, (hd, body) in n_[2].items():
    oc = o[2].get(c)
    if not oc: bad.append(f'新類別 {c}'); continue
    if oc[0] != hd: bad.append(f'類別 {c} 的宣告變了')
    for k, v in body.items():
        if oc[1].get(k) != v:
            if k.startswith('x'): bad.append(f'{c} 裡非函式非常數的東西變了')
            else: chg.append(f'{c}.{k}')
import collections
for n in ast.parse(new).body:                                                   # 同一個類別裡同名的方法（後面蓋掉前面，V1.3.07 _pf_tick 的教訓）
    if isinstance(n, ast.ClassDef):
        cnt = collections.Counter(m.name for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)))
        dup = [k for k, v in cnt.items() if v > 1]
        if dup: bad.append(f'{n.name} 有同名方法 {dup}')
print(('HEAVY：' + '；'.join(bad)) if bad else 'LIGHT', '｜改：', len(chg), chg[:12])
