# V1.6.72 重新壓縮的影片接近原檔大小、不比原檔小（1060 自己壓、3060 幫忙壓，兩條都真的跑）
SRC = open('/home/claude/hx2/t_v164.py', encoding='utf-8').read(); exec(SRC[:SRC.index('# 1 什麼時候開始')].replace("'dur', 'mild')", "'dur', 'mild', 'br')"))
import types
chk('網頁那邊有收大小', "'mild', 'br')" in open('/home/claude/TikLive/app/webpc_api.py', encoding='utf-8').read())
def noisy(p, wh, sec=40): subprocess.run([real, '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc2=s={wh}:r=30:d={sec},noise=alls=14:allf=t', '-f', 'lavfi', '-i', f'sine=d={sec}', '-c:a', 'aac', '-b:a', '64k', '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '1000k', '-maxrate', '1500k', '-bufsize', '2000k', '-g', '60', str(p)], check=True)
def sess2(n, mk):
    d = T / 'rec' / 'u' / f'session_{n}_u_20270102'; d.mkdir(parents=True)
    for i, z in enumerate(('432x864', '720x1280')): mk(d / (d.name + ('' if not i else f'_p{i + 1}') + '.flv'), z)
    app._mq_cls_set(d, 'encode'); return d, sum(f.stat().st_size for f in d.glob('*.flv'))
def go(d, t=400): A._video_finalize(d); m = d / (d.name + '.mp4'); return (m.stat().st_size if m.exists() else 0), (app.ffmpeg_info(FF, m) if m.exists() else 0)
q = app._merge_queue(); fit0 = HC.fit
HC.fit = lambda *a: 0; d, s = sess2(1, noisy); n, i = go(d); print('舊的做法：', round(n / s, 2), '倍'); old = n / s
HC.fit = fit0; d, s = sess2(2, noisy); n, i = go(d); print('新的做法：', round(n / s, 2), '倍'); chk('1060 自己壓：接近原檔、不比原檔小', 1 <= n / s < 1.45 and n / s < old, (n, s)); chk('大小、長度都對', i and i[:2] == (720, 1280) and 78 < i[3] < 83, i)
chk('紀錄有寫大小', any('重新壓縮大小' in str(l) for l in LG))
def still(p, wh): flv(p, wh, 45)
C['n'] = 0; cl = HC.small
def sm(*a): r = cl(*a); C['n'] += r; return r
HC.small = sm
# 3060 幫忙
C['free'] = 99 * HC.GB; d, s = sess2(3, noisy); q['waiting'].append(str(d)); HC.check(A); q['waiting'].clear(); xl = app._merge_lock_for('X'); xl.acquire(); q['active3'] = 'other'; q['cur3'] = {'folder': 'other', 'mode': 'encode'}
n, i = go(d); r = [str(l) for l in LG if '幫忙轉好' in str(l)]; print('3060：', round(n / s, 2), '倍'); chk('3060 幫忙壓：接近原檔、不比原檔小', r and 1 <= n / s < 1.45, (n, s, LG[-5:]))
# 壓出來比原檔小 → 重壓
x = T / 'j' ; x.mkdir(); f = x / 'a.flv'; noisy(f, '432x864', 30); a = {'dur': 30, 'gb': 0}; HC.fit = lambda *z: 100; C['n'] = 0; J = T / 'jobs'; W = B
src = J / 'aaaaaaaaaaaaaaaa.flv'; J.mkdir(exist_ok=True); shutil.copy(f, src); s = src.stat().st_size; HC.h_run(B, 'a' * 16, a, src, 720, 1280, 1, 100); chk('壓太小 → 照原本的畫質重壓一次就好', a.get('st') == 'done' and C['n'] == 1 and a['size'] > s, (a, C['n'], s))
xl.release(); q['active3'] = None; q['cur3'] = None; HC._st(app.__dict__)['on'] = False; C['free'] = 300 * HC.GB; C['n'] = 0; d, s = sess2(4, noisy); n, i = go(d); chk('1060 壓太小也會重壓', n > s and C['n'] >= 1, (n, s, C['n'], LG[-4:]))
HC.fit = fit0; h = {'vh': [{'data': bytes([0x1c, 0, 0])}]}; z = HC.fit(1e9, 8000); chk('算法：1 GB、8000 秒 → 1150 kbps；省空間的格式多給', z == 1150 and HC.fit(1e9, 8000, h) == 1700 and HC.fit(1e9, 8000, {'vh': [{'data': bytes([0x17])}]}) == 1150, z); chk('太短、沒長度 → 照舊', HC.fit(5e5, 30) == 0 and HC.fit(1e9, 0) == 0)
v = HC.vbr(app.MainWindow._video_encoder_args('h264_nvenc'), 1150); chk('顯示卡的參數', '-cq' not in v and v[-6:] == ['-b:v', '1150k', '-maxrate', '3450k', '-bufsize', '6900k'] and '-rc' in v and v.count('-b:v') == 1, v); chk('沒有大小 → 一個字都不變', HC.vbr(['-cq', '23'], 0) == ['-cq', '23'])
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
