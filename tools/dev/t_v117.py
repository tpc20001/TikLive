# V1.6.30 🎙 畫面換到誰就誰唱（真的用 FFmpeg 輸出、量每一段的聲音）；⊞ 幾格的排法
import numpy as np, numpy.random, numpy.fft
import sys, os, json, subprocess, tempfile, importlib.util as iu, shutil, types
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:1200], flush=True)
T = Path(tempfile.mkdtemp()); os.environ['ProgramData'] = str(T)
def L_(n): sp = iu.spec_from_file_location(n, f'/home/claude/tiklive/app/{n}.py'); m = iu.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m
C = L_('singlab_core'); P = L_('cutplan'); FF = 'ffmpeg'
F0 = {'aa': 440, 'bb': 660, 'cc': 880}; OF = {'aa': 0.0, 'bb': -1.5, 'cc': 2.0}; D = {'aa': 24, 'bb': 24, 'cc': 20}; COL = {'aa': 'red', 'bb': 'green', 'cc': 'blue'}; data = str(T / 'data')
for k, f in F0.items():
    d = C.sg_dir(data, k); run = lambda a: subprocess.run([FF, '-v', 'error', '-y'] + a, check=True)
    run(['-f', 'lavfi', '-i', f'color={COL[k]}:s=360x640:r=30:d={D[k]}', '-f', 'lavfi', '-i', f'sine=f={f}:d={D[k]}:r=44100', '-f', 'lavfi', '-i', f'sine=f=220:d={D[k]}:r=44100', '-filter_complex', '[1:a][2:a]amix=2:normalize=0[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac', '-shortest', os.path.join(d, 'full.mp4')])
    run(['-f', 'lavfi', '-i', f'sine=f={f}:d={D[k]}:r=44100', '-ac', '2', os.path.join(d, 'voc.flac')]); run(['-f', 'lavfi', '-i', f'sine=f=220:d={D[k]}:r=44100', '-ac', '2', os.path.join(d, 'ins.flac')])
C.sg_full = lambda hub, ff, dt, k, cb, stop: os.path.join(C.sg_dir(dt, k), 'full.mp4'); C.dl_why = lambda: ''; OUT = {}
C.sg_send = lambda hub, w, k, path, say, stop, v='': OUT.update(f=shutil.copy(path, str(T / f'out_{v}.mp4')))
def pw(x, f, sr=48000): n = len(x); t = np.arange(n) / sr; return float(abs(np.sum(x * np.exp(-2j * np.pi * f * t) * np.hanning(n))) / n)
def render(rv, **s):
    OUT.clear(); K = [dict(k=k, o=OF[k], vol=v, gain=0, on=max(100, v), of=o) for k, v, o in s.pop('K')]; sp = dict(lay='cut', t0=2.0, t1=18.0, K=K, main='aa', bk=60, seq=[[2.0, 'aa', [0, 0, 1, 1]], [6.0, 'bb', [0, 0, 1, 1]], [10.0, 'cc', [0, 0, 1, 1]], [14.0, 'aa', [0, 0, 1, 1]]], **s)
    r = C.sg_render({'spec': sp, 'pid': 'ab12', 'rv': rv}, None, FF, lambda *a: None, lambda: False, lambda *a: None, data); x = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', OUT['f'], '-vn', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], stdout=subprocess.PIPE).stdout, np.float32)
    return r, {q: {f: pw(x[int((q + .6) * 48000):int((q + 3.4) * 48000)], f) for f in (220, 440, 660, 880)} for q in (0, 4, 8, 12)}, x
r, W, x = render(1, vf=1, stem=1, K=[('aa', 100, 0), ('bb', 0, 0), ('cc', 0, 0)]); top = {q: max((440, 660, 880), key=lambda f: W[q][f]) for q in W}
chk('畫面換到誰就誰唱：四段各是紅、綠、藍、紅的聲音', top == {0: 440, 4: 660, 8: 880, 12: 440}, W); chk('沒在畫面上的沒有聲音', all(sorted(W[q][f] for f in (440, 660, 880))[1] < .02 * max(W[q][f] for f in (440, 660, 880)) for q in W), W)
chk('伴奏從頭到尾一樣大（不跟著換）', max(W[q][220] for q in W) / min(W[q][220] for q in W) < 1.15 and min(W[q][220] for q in W) > .1 * W[0][440], {q: W[q][220] for q in W}); chk('長度對、頭尾有聲音', abs(len(x) / 48000 - 16) < .1 and abs(r['dur'] - 16) < .01, len(x) / 48000)
# 換人的那一下沒有斷掉、沒有爆音：每 10 毫秒的大小不會突然掉到零，也沒有一格跳很大
E = np.sqrt(np.mean(x[:len(x) // 480 * 480].reshape(-1, 480) ** 2, axis=1)); chk('換人那一下：聲音沒有斷', all(E[int(q * 100) - 8:int(q * 100) + 8].min() > .3 * np.median(E) for q in (4, 8, 12)), [E[int(q * 100) - 8:int(q * 100) + 8].round(3).tolist() for q in (4, 8, 12)]); chk('沒有爆音', all(np.abs(np.diff(x[int((q - .06) * 48000):int((q + .06) * 48000)])).max() < 2.2 * np.abs(np.diff(x[int((q + 1) * 48000):int((q + 2) * 48000)])).max() for q in (4, 8, 12)))
r, W, x = render(2, vf=1, stem=1, K=[('aa', 100, 30), ('bb', 30, 30), ('cc', 30, 30)]); chk('有開和聲：沒在畫面上的小聲跟著唱，在畫面上的最大', all(.2 < sorted(W[q][f] for f in (440, 660, 880))[1] / max(W[q][f] for f in (440, 660, 880)) < .42 for q in W) and {q: max((440, 660, 880), key=lambda f: W[q][f]) for q in W} == {0: 440, 4: 660, 8: 880, 12: 440}, W)
r, W, x = render(3, vf=1, stem=0, K=[('aa', 100, 0), ('bb', 0, 0), ('cc', 0, 0)]); chk('還沒拆人聲也可以：整段聲音跟著換', {q: max((440, 660, 880), key=lambda f: W[q][f]) for q in W} == {0: 440, 4: 660, 8: 880, 12: 440}, W)
r, W, x = render(4, stem=1, K=[('aa', 100, 0), ('bb', 0, 0), ('cc', 0, 0)]); chk('沒勾的：從頭到尾都是主唱', all(max((440, 660, 880), key=lambda f: W[q][f]) == 440 for q in W), W)
chk('暫存檔有清掉', not [f for f in os.listdir(os.path.join(data, 'songcut', '_out'))], os.listdir(os.path.join(data, 'songcut', '_out')))
# ---- 排法 ----
for n, A in P.ALT.items():
    for v in range(len(A)):
        Z = P.cells(n, v); g = np.zeros((192, 108), int)
        for x_, y_, w_, h_ in Z: g[y_ // 10:(y_ + h_) // 10, x_ // 10:(x_ + w_) // 10] += 1
        if len(Z) != n or sum(A[v]) != n or g.max() > 1 or (g == 0).mean() > .02: chk(f'{n} 格第 {v + 1} 種排法', False, (Z, (g == 0).mean()))
chk('每一種排法：格數對、不重疊、沒有空的', True); chk('第一種跟以前一樣；超過就繞回第一種', P.cells(3) == [(0, 0, 1080, 960), (0, 960, 540, 960), (540, 960, 540, 960)] and P.cells(3, 3) == P.cells(3) and P.cells(2, 1) == [(0, 0, 540, 1920), (540, 0, 540, 1920)] and len(P.cells(9, 2)) == 9 and P.cells(1, 5) == [(0, 0, 1080, 1920)])
def lk(sc, cx, cy, n=40):
    J = [(0, -.16), (-.03, -.18), (.03, -.18), (-.06, -.16), (.06, -.16), (-.13, 0), (.13, 0), (-.16, .15), (.16, .15), (-.15, .28), (.15, .28), (-.08, .30), (.08, .30), (-.08, .55), (.08, .55), (-.08, .78), (.08, .78)]
    return {'w': 1080, 'h': 1920, 'fps': 2, 'P': [[v for x, y in J for v in (int((cx + x * sc * 1920 / 1080) * 1000), int((cy + .16 * sc + y * sc) * 1000), 90)] for _ in range(n)]}
CL = [P.Clip(k, 0.0, 20.0, lk(s, x, y)) for k, s, x, y in (('aa', .62, .5, .30), ('bb', .5, .6, .36), ('cc', .55, .42, .33))]
for v in range(3):
    G = P.grid(CL, 'aa', v); Z = P.cells(3, v); bad = []
    for c, z in zip(CL, Z):
        r = G[c.k]; ar = (r[2] * 1080) / (r[3] * 1920) / (z[2] / z[3]); fx = (dict(aa=.5, bb=.6, cc=.42)[c.k] - r[0]) / r[2]
        if not (.97 < ar < 1.03 and .3 < fx < .7 and 0 <= r[0] and r[0] + r[2] <= 1.001 and 0 <= r[1] and r[1] + r[3] <= 1.001): bad.append((c.k, r, ar, fx))
    chk(f'三格第 {v + 1} 種：每一格比例對、人在中間', not bad, bad)
print('全部通過' if ok else '★ 有錯')
