# V1.6.68 🧪 統一大小：CPU 算和顯示卡算比快慢（真的 FLV、中途畫面大小有變；顯示卡的濾鏡用 CPU 的假裝）
exec(open('/home/claude/hx2/load.py').read())
import json, os, shutil, subprocess, tempfile, threading, time
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = str(T / 'p'); app.LOG_DIR = T; real = shutil.which('ffmpeg'); SM = app._side_module; HC = SM('hconv'); GB = SM('gpubench'); S_ = SM('sched'); LG = []
fk = T / 'ffmpeg'; fk.write_text('''#!/usr/bin/env python3
import os,sys,re
a=sys.argv[1:]; S=" ".join(a)
if "-filters" in a: print(open("%s/filters").read()); sys.exit(0)
if os.path.exists("%s/bad") and "overlay_cuda" in S: sys.stderr.write("[x @ 0x1] Error reinitializing filters!\\n"); sys.exit(1)
for k in ("-init_hw_device","-filter_hw_device","-hwaccel","-hwaccel_device","-hwaccel_output_format"):
    while k in a: i=a.index(k); del a[i:i+2]
a=[re.sub("(scale|overlay|pad)_cuda",r"\\1",x).replace("hwdownload,format=nv12,","").replace(",hwupload_cuda","") if "cuda" in x or "hwdownload" in x else x for x in a]
if "h264_nvenc" in a:
    i=a.index("h264_nvenc"); a[i:i+1]=["libx264"]
    if "-preset" in a: k=a.index("-preset"); a[k+1]="ultrafast"; k=a.index("-rc"); del a[k:k+6]
    if "-pix_fmt" not in a: a[-1:-1]=["-pix_fmt","yuv420p"]
if os.path.exists("%s/slow"): import time; time.sleep(1.5)
os.execv("%s",["ffmpeg"]+a)
''' % (T, T, T, real)); fk.chmod(0o755); FF = str(fk); (T / 'filters').write_text(' overlay_cuda \n')
def flv(p, wh, sec, ts0=0): subprocess.run([real, '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc2=s={wh}:r=15:d={sec}', '-f', 'lavfi', '-i', f'sine=d={sec}', '-c:v', 'libx264', '-preset', 'ultrafast', '-g', '30', '-bf', '0', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-f', 'flv', str(p)], check=True)
def join(out, L):
    o = b''; base = 0
    for i, (wh, sec) in enumerate(L):
        flv(T / 'z.flv', wh, sec); b = (T / 'z.flv').read_bytes(); p = 13; o += b[:13] if not i else b''
        while p + 15 <= len(b):
            n = int.from_bytes(b[p + 1:p + 4], 'big'); ts = int.from_bytes(b[p + 4:p + 7], 'big') + base
            if b[p] in (8, 9): o += b[p:p + 4] + (ts & 0xffffff).to_bytes(3, 'big') + bytes([ts >> 24]) + b[p + 8:p + 15 + n]
            p += 15 + n
        base += int(sec * 1000)
    Path(out).write_bytes(o)
src = T / 'src.flv'; join(src, [('320x640', 40), ('360x480', 20), ('360x640', 20)])
GB.HALF = 10.0; k = GB.cut(app.__dict__, real, src, T / 'cut.flv'); st = app.flv_scan(T / 'cut.flv')
chk('切出「大小剛好變」的前後各 10 秒，兩種大小都在', k and k['wh'] == ['320x640', '360x480'] and len(st['vh']) == 2 and 18 < (st['last'] - st['first']) / 1000 < 23, (k, st['first'], st['last'], len(st['vh'])))
flv(T / 'same.flv', '360x640', 20); chk('大小沒變過的不比', GB.cut(app.__dict__, real, T / 'same.flv', T / 'c2.flv') is None)
c = GB.cmds(HC, 'ff', 'a.flv', 'b.mp4', 720, 1280, 1); chk('顯示卡那兩種：畫面留在顯示卡、不指定一般格式', all('-hwaccel_output_format' in c[w] and '-pix_fmt' not in c[w] and c[w][-1] == 'b.mp4' for w in ('mid', 'gpu')) and '-pix_fmt' in c['old'] and '-hwaccel_output_format' not in c['old'], c)
chk('有 pad_cuda 就用它', 'pad_cuda=720:1280' in ' '.join(GB.cmds(HC, 'ff', 'a', 'b', 720, 1280, 1, True)['gpu']))
class W3(app.MainWindow): __module__ = 'app'
B = object.__new__(W3); B._hlp_role = lambda: True; B._hlp_nm = lambda: '3060'; B._experiment_ffmpeg = lambda: FF; B._ff_gpu = lambda: None; JD = T / 'jobs'; JD.mkdir(); B._hlp_jdir = lambda: JD; B._wd_log = LG.append; B._hlp_joblog = lambda x: None
H = {'w': ''}; S_.job_hold = lambda w, x, drop=True: H['w']; S_.over = lambda *a: 0; S_.box = lambda *a: None
def job(n):
    f = JD / f'{n}.flv'; shutil.copy(src, f); x = {'st': 'wait', 'dur': 80, 'kind': 'conv'}; HC.h_run(B, n, x, f, 360, 640, 1); t = time.time()
    while B.__dict__.get('_gbn_on') and time.time() - t < 200: time.sleep(.3)
    return x
x = job('j1'); d = GB.load(B); r = d['R'][0]['r'] if d['R'] else {}
chk('幫 1060 轉的照常交回去', x['st'] == 'done' and (JD / 'old' / 'j1.mp4').exists(), x); chk('三種都比了，畫面、張數、長度都對', r and r['mid'].get('good') and r['gpu'].get('good'), (r, LG)); chk('比完不留檔', not (JD / 'bench').exists() and not (JD / 'j1.flv').exists() and 'gbench' not in B.__dict__['_hlp_j']); chk('紀錄只有數字', '倍快' in LG[-1] and 'src' not in LG[-1] and str(T) not in LG[-1], LG[-1]); print('   ', LG[-1])
(T / 'bad').write_text(''); job('j2'); r = d['R'][1]['r']; chk('顯示卡做不成：寫原因，不影響轉檔', not r['gpu']['ok'] and 'reinitializing' in r['gpu']['err'] and r['mid']['good'], (r, LG[-2:])); (T / 'bad').unlink()
(T / 'filters').write_text(' pad_cuda \n'); job('j3'); chk('滿 3 部：寫總結', len(d['R']) == 3 and '比完了' in LG[-1] and '3／3' in GB.text(B), LG[-1]); print('   ', LG[-1]); n = len(d['R']); job('j4'); chk('之後不再比', len(d['R']) == n and not (JD / 'j4.flv').exists())
B.__dict__['_gbn'] = {'R': [], 'n': 0}; H['w'] = 'x'; GB.MAX = 4; f = JD / 'k.flv'; shutil.copy(src, f); GB.start(B, f, 360, 640); time.sleep(9); chk('一直輪不到：時間到就放掉、不佔位子', not B.__dict__['_gbn_on'] and B.__dict__['_hlp_cvl'].acquire(False), B.__dict__.get('_gbn_on'))
B._hlp_nm = lambda: '4080'; chk('只在 3060 比', not GB.want(B))
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
