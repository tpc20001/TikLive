# V1.6.37 💃 照動作對齊：假的關節（有雜訊、有人慢半拍、有一場音樂比較快、鏡像、看不到人）
exec(open('/home/claude/hx2/load.py').read())
import math, random, os, time, types, tempfile
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:700], flush=True)
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; SG = app._side_module('songcut'); C = app._side_module('cutplan')
def dancer(seed=0, per=.5):
    """編一支舞：每拍換一個目標姿勢，手、手肘、身體左右搖."""
    r = random.Random(seed); K = [[r.uniform(-1, 1) for _ in range(9)] for _ in range(400)]
    def pose(t):
        x = t / per / 2; i = int(math.floor(x)); u = x - i; e = u * u * (3 - 2 * u); a, b = K[i % 400], K[(i + 1) % 400]; return [p + (q - p) * e for p, q in zip(a, b)]
    return pose
def look(pose, f, d, fps=12.0, noise=6, seed=1, drop=.04, size=1.0, dx=0, mirror=False):
    """f(檔案第 w 秒)＝編舞的第幾秒 → 工人回來的樣子（0～1000）."""
    r = random.Random(seed); P = []
    for i in range(int(d * fps)):
        if r.random() < drop: P.append(None); continue
        m = pose(f(i / fps)); s = 300 * size; cx = 500 + dx + 40 * m[8]; sy = 380; J = {0: (cx, sy - .16 * s), 1: (cx + 8, sy - .18 * s), 2: (cx - 8, sy - .18 * s), 3: (cx + 16, sy - .17 * s), 4: (cx - 16, sy - .17 * s), 5: (cx + .22 * s, sy), 6: (cx - .22 * s, sy), 11: (cx + .15 * s + 20 * m[4], sy + .3 * s), 12: (cx - .15 * s + 20 * m[4], sy + .3 * s)}
        J[7] = (cx + .3 * s + 40 * m[0], sy + 60 * m[1]); J[8] = (cx - .3 * s + 40 * m[2], sy + 60 * m[3]); J[9] = (J[7][0] + 50 * m[5], J[7][1] + 80 * m[1]); J[10] = (J[8][0] + 50 * m[6], J[8][1] + 80 * m[3]); J[13] = (cx + .15 * s, sy + .5 * s + 20 * m[7]); J[14] = (cx - .15 * s, sy + .5 * s - 20 * m[7]); J[15] = (cx + .15 * s, sy + .7 * s); J[16] = (cx - .15 * s, sy + .7 * s)
        P.append([int(round(v)) for q in range(17) for v in (J[q][0] + r.gauss(0, noise), J[q][1] + r.gauss(0, noise), 90)])
    L = {'fps': fps, 'w': 1080, 'h': 1920, 'P': P, 'v': 1, 'sk': None}; return C.mirror(L) if mirror else L
po = dancer(3); D = 40.0; A = C.Clip('a', 0, D, look(po, lambda w: w, D))
def one(off, sp=1.0, base=0.0, **k):
    """檔案第 w 秒跳的是編舞第 (w*sp + base - off) 秒；聲音對的是 o=base（所以動作慢了 off 秒，要往前移）."""
    t0 = time.time(); r = C.motion(A, C.Clip('b', base, 34.0, look(po, lambda w: w * sp + base - off, 34.0, seed=9, **k))); return r, time.time() - t0
for o in (.3, -.3, .08, -.55, 0.0): r, t = one(o, base=3.0, size=.8, dx=60); chk(f'動作差 {o:+.2f} 秒：量得到（{r and r["d"]}，{r and r["n"]} 個動作，{t * 1000:.0f} 毫秒）', r and abs(r['d'] + o) < .035 and r['n'] >= 5, r)
r, t = one(.3, base=3.0, noise=16, drop=.2); chk('關節抖、常常看不到，還是對得到', r and abs(r['d'] + .3) < .06, r)
chk('不是同一支舞：說看不準', C.motion(A, C.Clip('x', 0, 34, look(dancer(77), lambda w: w, 34.0))) is None); chk('站著不動：說看不準', C.motion(A, C.Clip('x', 0, 34, look(lambda t: [0] * 9, lambda w: w, 34.0))) is None); chk('以前一秒 4 格的不拿來量', C.motion(A, C.Clip('x', 0, 34, look(po, lambda w: w, 34.0, fps=4.0))) is None)
w = object.__new__(app.MainWindow); w._wd_log = print; LK = {}; SG.look = lambda _w, k: LK.get(k) or {}; SG.save = lambda *a: None
def proj(sp, off, mirror=0, dr=0.0, aj=None):
    LK['a'] = look(po, lambda t: t, D); LK['b'] = look(po, lambda t: t * sp + 2.0 - off, 34.0, seed=5, mirror=bool(mirror)); return {'id': 'p', 'kd': 'dance', 'K': ['a', 'b'], 'main': 'a', 'ref': 'a', 'al': {'a': {'o': 0.0, 'q': 100, 'dr': 0}, 'b': {'o': 2.0 + 17 * sp - 17, 'q': 90, 'dr': dr}}, 'px': {k: {'ok': 1, 'd': d, 'pre': 0, 'w': 1080, 'h': 1920} for k, d in (('a', D), ('b', 34.0))}, 'T': {'a': {'d': D}, 'b': {'d': 34.0}}, 'aj': aj or {}, 'mr': {}, 'R': [], 'lay': 'grid'}
def worst(p, sp, off): return max(abs((SG.off(p, 'b') + x / SG.spd(p, 'b')) - (x * sp + 2.0 - off)) for x in (2, 10, 17, 25, 32))      # 檔案第 x 秒放在歌的哪裡，跟編舞差幾秒
for sp, of in ((1.0, .3), (1.012, .25), (.985, -.2)): p = proj(sp, of); SG.motion(w, p); e = worst(p, sp, of); chk(f'這一場快 {100 * (sp - 1):+.1f}%、又差 {of} 秒：從頭到尾都差不到兩格（{e:.3f}）', e < .066 and p['mo']['b']['h'] == 'mov', p['mo'])
p = proj(1.012, 0.0, dr=120.0); LK['b'] = {}; SG.motion(w, p); chk('看不到人：照聲音量到的快慢', worst(p, 1.012, 0) < .03 and p['mo']['b']['h'] == 'snd', p['mo'])
p = proj(1.0, .3, aj={'b': -.28}); o = SG.off(p, 'b'); SG.motion(w, p); chk('你用眼睛調過的：不動它', SG.off(p, 'b') == o and p['mo']['b']['h'] == 'you'); SG.P = lambda *_a: p; r = SG.do(w, {'op': 'mo', 'id': 'p', 'k': 'b'}) if not setattr(w, '_hlp_role', lambda: False) else 0; chk('按重新對：換成自動的', r['ok'] and not p['aj'] and worst(p, 1.0, .3) < .05, r)
SG.do(w, {'op': 'mo', 'id': 'p', 'on': 0}); chk('關掉：只照聲音', abs(SG.off(p, 'b') - 2.0) < 1e-9 and SG.spd(p, 'b') == 1); SG.do(w, {'op': 'mo', 'id': 'p', 'on': 1})
p = proj(1.0, .3, mirror=1); p['px']['a']['pre'] = p['px']['b']['pre'] = 0; SG.automir(w, p); SG.motion(w, p); chk('左右相反的：先翻再對', (p['mr'].get('b') and worst(p, 1.0, .3) < .05), [p['mr'], p['mo'], p.get('am')])
p['xt'] = {'lk': {k: {'ok': 1} for k in 'ab'}}; chk('以前看過的跳舞：再看細一點', len(SG._extra(p, 'lk', time.time())) == 2); p['xt']['lk']['a']['v'] = 2; chk('看過細的不重看', SG._extra(p, 'lk', time.time()) == ['b'])
print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
