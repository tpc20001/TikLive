# V1.6.37 輸出：這一場比較快的那一段，畫面照快慢對齊（亮度＝影片的第幾秒，量出來看）
import numpy as np
exec(open('/home/claude/hx2/load.py').read())
import importlib.util as iu, os, shutil, subprocess, tempfile
from pathlib import Path
sp = iu.spec_from_file_location('core_x', APP + '/singlab_core.py'); C = iu.module_from_spec(sp); sp.loader.exec_module(C); T = Path(tempfile.mkdtemp()); ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600], flush=True)
def mk(n): p = T / f'{n}.mp4'; subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', "nullsrc=s=180x320:r=30:d=30,geq=lum='30+T*6':cb=128:cr=128", '-f', 'lavfi', '-i', 'sine=f=300:d=30', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(p)], check=True); return p
F = {'a' * 12: mk('a'), 'b' * 12: mk('b')}; C.sg_full = lambda hub, ff, data, k, cb, stop: str(F[k]); O = []; C.sg_send = lambda hub, w, k, p, *a, **kw: (shutil.copy(p, T / 'out.mp4'), O.append(1)); C.dl_why = lambda: ''
def run(lay, r):
    A, B = 'a' * 12, 'b' * 12; K = [{'k': A, 'o': 0.0, 'r': 1.0, 'vol': 100, 'gain': 0, 'c': [0, 0, 1, 1]}, {'k': B, 'o': 2.0, 'r': r, 'vol': 50, 'gain': 0, 'c': [0, 0, 1, 1]}]; s = {'lay': lay, 't0': 4.0, 't1': 24.0, 'K': K, 'main': A, 'stem': 0, 'bk': 100, 'fl': 0}
    s.update({'cells': [[A, 0, 0, 540, 1920], [B, 540, 0, 540, 1920]]} if lay == 'grid' else {'seq': [[4.0, A, [0, 0, 1, 1]], [9.0, B, [0, 0, 1, 1]], [18.0, A, [0, 0, 1, 1]]]}); C.sg_render({'pid': '0123456789', 'rv': 1, 'spec': s}, None, 'ffmpeg', lambda *a: None, lambda: False, lambda *a: None, str(T))
    b = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', str(T / 'out.mp4'), '-vf', 'scale=2:1:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout; return np.frombuffer(b, np.uint8).reshape(-1, 2).astype(float) * 219 / 255 + 16
X0 = run('grid', 1.0); CAL = sorted({}.items()) or None; V_ = np.maximum.accumulate(X0[:, 0]); TT = lambda v: float(np.mean(np.where(np.abs(V_ - v) == np.abs(V_ - v).min())[0])) / 30 + 4      # 主角那一欄本來就知道是第幾秒：拿來當尺
for r in (1.0, 1.04, .97):
    X = run('grid', r); L = lambda f, c: TT(X[f, c]); e = max(abs(L(f, 1) - (4 + f / 30 - 2) * r) for f in (100, 200, 400, 560)); m = max(abs(L(f, 0) - (4 + f / 30)) for f in (15, 300, 580)); chk(f'幾格一起，快慢 {r}：差 {e:.2f} 秒以內（量得到 0.2 秒）', e < .35 and m < .25 and abs(len(X) - 600) <= 2, [e, m, len(X)])
    X = run('cut', r); e = max(abs(TT(X[f, 0]) - (4 + f / 30 - 2) * r) for f in (155, 250, 400)); chk(f'瞬間換裝，快慢 {r}：差 {e:.2f} 秒以內', e < .35 and abs(TT(X[450, 0]) - 19) < .25 and abs(len(X) - 600) <= 2, [e, len(X)])
print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
