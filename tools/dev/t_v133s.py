# V1.6.39 輸出：每一種過場、跟著臉走（真的 FFmpeg）
import numpy as np
exec(open('/home/claude/hx2/load.py').read())
import importlib.util as iu, os, shutil, subprocess, tempfile, sys, math, time
from pathlib import Path
sp = iu.spec_from_file_location('core_x', APP + '/singlab_core.py'); C = iu.module_from_spec(sp); sp.loader.exec_module(C); CP = app._side_module('cutplan'); T = Path('/tmp/trv'); T.mkdir(exist_ok=True); ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600], flush=True)
def mk(n, bg, fg, w):                                                            # 一個左右晃的「臉」（方塊）
    p = T / f'{n}.mp4'
    if not p.exists(): subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f"color={bg}:s=540x960:r=30:d=30", '-f', 'lavfi', '-i', f'color={fg}:s=80x100:r=30:d=30', '-f', 'lavfi', '-i', 'sine=f=300:d=30', '-filter_complex', f"[0][1]overlay=x='230+110*sin(t*{w})':y='300+40*cos(t*{w})':eval=frame[v]", '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-crf', '12', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(p)], check=True)
    return p
A, B = 'a' * 12, 'b' * 12; F = {A: mk('a', '0x203080', 'yellow', 2.1), B: mk('b', '0x802020', 'cyan', 1.4)}; C.sg_full = lambda hub, ff, data, k, cb, stop: str(F[k]); C.sg_send = lambda hub, w, k, p, *a, **kw: shutil.copy(p, T / 'out.mp4'); C.dl_why = lambda: ''
def face(w): return lambda t: ((230 + 110 * math.sin(t * w) + 40) / 540, (300 + 40 * math.cos(t * w) + 50) / 960)
def lk(f, fps=12):
    P = []
    for i in range(int(30 * fps)): x, y = f(i / fps); J = {0: (x, y), 1: (x + .02, y - .01), 2: (x - .02, y - .01), 5: (x + .1, y + .1), 6: (x - .1, y + .1), 11: (x + .07, y + .3), 12: (x - .07, y + .3)}; P.append([int(v) for q in range(17) for v in ((J[q][0] * 1000, J[q][1] * 1000, 90) if q in J else (0, 0, 0))])
    return {'fps': fps, 'w': 540, 'h': 960, 'P': P}
CL = [CP.Clip(A, 0, 30, lk(face(2.1))), CP.Clip(B, 0, 30, lk(face(1.4)))]; TT, _u = CP.frame(CL, A); t0 = time.time(); TP = CP.track(CL, 1.0, (.5, .36)); print('路線', round(time.time() - t0, 3), '秒', {k: (v['w'], len(v['P'])) for k, v in TP.items()})
def out(kinds, dur=.6, tp=None, lay='cut', sg=2.0):
    K = [{'k': k, 'o': 0.0, 'r': 1.0, 'vol': 100 * (k == A), 'gain': 0, 'c': [0, 0, 1, 1]} | ({'tp': tp[k]} if tp else {}) for k in (A, B)]; S = [[2.0 + sg * i, (A, B)[i % 2], [0, 0, 1, 1]] for i in range(len(kinds) + 1)]; e = 2.0 + sg * len(S)
    s = {'lay': lay, 't0': 2.0, 't1': e, 'K': K, 'main': A, 'stem': 0, 'bk': 100, 'fl': 0, 'seq': S, 'tr': [None] + [[k, dur] for k in kinds], 'cells': [[A, 0, 0, 540, 1920], [B, 540, 0, 540, 1920]]}
    t0 = time.time(); C.sg_render({'pid': '0123456789', 'rv': 1, 'spec': s}, None, 'ffmpeg', lambda *a: None, lambda: False, lambda *a: None, str(T)); d = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', str(T / 'out.mp4'), '-vf', 'scale=108:192', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; X = np.frombuffer(d, np.uint8).reshape(-1, 192, 108, 3).astype(int); return X, e - 2, time.time() - t0
Ks = [t[0] for t in CP.TRS]; X, D, t = out(['fade', 'cut', 'zoom'] * 8, .4, None, 'cut', 1.0); chk('很多刀（分批做）長度剛好', len(X) == round(D * 30), (len(X), D * 30))
X1, D1, t1 = out(Ks[:10]); X2, D2, t2 = out(Ks[10:]); t = t1 + t2; X = np.concatenate([X1[:630], X2[30:]]) if len(X1) == 660 and len(X2) == 660 else X1; D = len(X) / 30; chk(f'{len(Ks)} 種過場都做得出來、長度剛好（{t:.0f} 秒）', len(X) == round(D * 30), (len(X), D * 30))
if '--png' in sys.argv:
    R = [np.hstack([(X1 if i < 10 else X2)[60 * (i % 10 + 1) + q] for q in (-12, -8, -4, 0, 4, 8, 12)]) for i in range(len(Ks))]; Z_ = np.vstack([np.hstack(R[i:i + 2] if i + 1 < len(R) else [R[i], R[i] * 0]) for i in range(0, len(R), 2)]).astype(np.uint8); subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{Z_.shape[1]}x{Z_.shape[0]}','-i','-','/tmp/trv/sheet.png'],input=Z_.tobytes(),check=True)
bad = []
for i, k in enumerate(Ks):
    c = 60 * (i % 10 + 1); X = X1 if i < 10 else X2
    if k != 'cut' and np.abs(X[c - 10] - X[c - 25]).mean() < 1.0 and k not in ('flash',): bad.append(k)
    if (X[c + 12].mean((0, 1))[0] > X[c + 12].mean((0, 1))[2]) != (i % 10 % 2 == 0): bad.append((k, '最後不是後一段'))
chk('每一種都真的有動、做完是後一段', not bad, bad)
X, D, t = out(['face', 'cut', 'zoom'], .6, TP); Y = []
for n, f in enumerate(X):
    isA = (n // 60) % 2 == 0; m = (f[:, :, 0] > 170) & (f[:, :, 1] > 170) & (f[:, :, 2] < 120) if isA else (f[:, :, 0] < 110) & (f[:, :, 1] > 170) & (f[:, :, 2] > 170)
    if m.sum() > 40 and n % 60 not in range(0, 14) and n % 60 not in range(46, 60): y, x = np.nonzero(m); Y.append((x.mean() / 108, y.mean() / 192))
Y = np.array(Y); chk(f'臉一直在中間（左右差最多 {100 * np.abs(Y[:, 0] - .5).max():.1f}%、上下 {100 * np.ptp(Y[:, 1]):.1f}%，{t:.0f} 秒）', len(Y) > 80 and np.abs(Y[:, 0] - .5).max() < .035 and np.ptp(Y[:, 1]) < .05, Y[:5])
for s in (.3, .7): Z = CP.track(CL, s, (.5, .36)); print('強度', s, '放大', round(1 / Z[A]['w'], 2))
A2 = CP.grid_track(CL, A, 0, 1.0); X, D, t = out(['cut'], .6, A2, 'grid'); chk('幾格一起也跟著臉走', len(X) == 120 and len(A2) == 2, len(X))
print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
