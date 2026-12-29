# 真的混音（真的 numpy）＋只抓需要的那幾塊
import subprocess, tempfile, sys, os, numpy as np, http.server, threading, re, time
sys.path.insert(0, '/home/claude/tiklive/app'); import singlab_core as C
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
d = tempfile.mkdtemp(); [subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'sine={h}:d=12:r=48000', f'{d}/{h}.wav'], check=True) for h in (300, 1000)]
C.sg_follow('ffmpeg', [(f'{d}/300.wav', 0, [[0, 1], [4.7, 1], [5.2, .3], [10, .3]], 1.0, 'a'), (f'{d}/1000.wav', 0, [[0, 0], [4.7, 0], [5.2, 1], [10, 1]], 1.0, 'b')], [], 0.0, 10.0, f'{d}/o', lambda x: 0, lambda: False)
x = np.fromfile(f'{d}/o', '<f4').reshape(-1, 2)[:, 0]; pw = lambda s, h: abs(np.fft.rfft(x[int(s * 48000):int(s * 48000) + 48000])[h]); A = pw(1, 300); chk('混出來真的照曲線', pw(1, 1000) < .01 * A and abs(pw(7, 300) / A - .3) < .02 and abs(pw(7, 1000) / A - 1) < .1, (A, pw(1, 1000), pw(7, 300), pw(7, 1000)))
# 假的 YouTube：10 分鐘、只能一塊一塊拿
[subprocess.run(c.split() + [f'{d}/{n}'], check=True) for c, n in (('ffmpeg -loglevel error -y -f lavfi -i testsrc2=s=360x640:r=30:d=600 -c:v libx264 -preset ultrafast -g 60 -b:v 2500k -bf 2 -movflags +dash+global_sidx -frag_duration 4000000 -f mp4', 'v.mp4'), ('ffmpeg -loglevel error -y -f lavfi -i aevalsrc=sin(2*PI*(300+t)*t):d=600:s=48000 -c:a aac -movflags +dash+global_sidx -frag_duration 4000000 -f mp4', 'a.mp4'), ('ffmpeg -loglevel error -y -f lavfi -i testsrc2=s=64x64:r=5:d=20 -f mp4', 'n.mp4'))]
RQ = []; BAD = [0]
class HD(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        b = open(d + s.path, 'rb').read(); m = re.match(r'bytes=(\d+)-(\d+)', s.headers.get('Range') or ''); a, e = int(m.group(1)), min(len(b) - 1, int(m.group(2))); RQ.append((s.path, a, e))
        if BAD[0] and a: BAD[0] -= 1; s.connection.close(); return
        s.send_response(206); s.send_header('Content-Length', str(e - a + 1)); s.end_headers(); s.wfile.write(b[a:e + 1])
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), HD); threading.Thread(target=sv.serve_forever, daemon=True).start(); U = [f'http://127.0.0.1:{sv.server_port}/{n}' for n in ('v.mp4', 'a.mp4')]; LG = []; BAD[0] = 2
A, FS = C.sg_ytpart('ffmpeg', U, {'off': 401.37, 'dur': 62.5}, d, lambda x, m: None, lambda: False, lambda *a: LG.append(a)); tot = os.path.getsize(d + '/v.mp4') + os.path.getsize(d + '/a.mp4'); got = sum(os.path.getsize(f) for f in FS); chk('只拿要的那幾塊（斷線會再試）', A and got < .16 * tot, (got, tot, LG)); print('  ', LG[-1])
dec = lambda i, o, ex=(): subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *i, *ex, '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '36x64', '-r', '30', o], check=True)
dec(A[:6], d + '/x.raw'); dec(['-ss', '401.37', '-t', '62.5', '-i', d + '/v.mp4'], d + '/y.raw'); X, Y = [np.fromfile(d + f, np.uint8).reshape(-1, 64 * 36).astype(int) for f in ('/x.raw', '/y.raw')]; chk('畫面跟整支切出來的一格不差', abs(len(X) - len(Y)) <= 1 and max(abs(X[i] - Y[i]).mean() for i in (0, 1, 500, 1500, 1800)) < 1, (len(X), len(Y), [abs(X[i] - Y[i]).mean() for i in (0, 1, 500, 1500)]))
[subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *i, '-f', 'f32le', '-ac', '1', o], check=True) for i, o in ((A[6:], d + '/x.f'), (['-ss', '401.37', '-t', '62.5', '-i', d + '/a.mp4'], d + '/y.f'))]; X, Y = np.fromfile(d + '/x.f', '<f4'), np.fromfile(d + '/y.f', '<f4'); n = 40000; X, Y = X[48000:48000 + n], Y[48000 - 3000:48000 + n + 3000]; q = np.correlate(Y, X, 'valid').argmax() - 3000; chk('聲音差不到一毫秒', abs(q) < 48, q)
z = C.sg_ytpart('ffmpeg', [U[0].replace('v.mp4', 'n.mp4')], {'off': 3, 'dur': 5}, d, lambda x, m: None, lambda: False, lambda *a: LG.append(a)); chk('沒有目錄的：照以前的拿法', z[0] is None)
print('全部通過' if ok else '★ 有錯')
