# 做一份假的剪輯專案（/tmp/lk/state）：12 個畫出來的人，會晃、會走出畫面，有歌詞、禮物、唱歌分數. 不用真的影片、不用 AI 模型. 剪輯的測試（t_v146、153、155、163、sc/srv_sg.py）都吃這一份.
# 用法：python3 mkstate.py [幾個人，預設 4]
import sys, os, json, math, subprocess, shutil, random
from pathlib import Path
from PIL import Image, ImageDraw
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4; O = Path('/tmp/lk/state'); shutil.rmtree(O, ignore_errors=True); G = O / 'songcut'; [(G / d).mkdir(parents=True) for d in ('p', 'px', 'lk', 'ly', 'ft')]; (O / 'web').mkdir()
ID = [c * 12 for c in 'abcd'] + [f'{i:02x}' * 6 for i in range(0x10, 0x10 + max(0, N - 4))]; ID = ID[:N]; D = 48.0; FPS = 15; W, H = 360, 640; R = random.Random(3)
BG = [(200, 70, 60), (60, 160, 80), (70, 100, 210), (210, 180, 60), (150, 80, 200), (60, 180, 190), (220, 120, 60), (120, 160, 60), (110, 110, 200), (210, 110, 160), (120, 120, 120), (60, 120, 110)]
PS = [dict(cx=.5 + R.uniform(-.08, .08), cy=.32 + R.uniform(-.04, .05), s=R.uniform(.85, 1.1), ph=R.uniform(0, 6)) for _ in ID]
def body(i, t):
    q = PS[i]; x = q['cx'] * W + 16 * math.sin(t * 1.6 + q['ph']); y = q['cy'] * H + 6 * math.sin(t * 3.1 + q['ph'])
    if i == 1 and 20 <= t < 28: return None                                      # 第二個人：20～28 秒走出畫面
    r = 46 * q['s']; return x, y, r
def kp(i, t):
    b = body(i, t)
    if not b: return None
    x, y, r = b; a = math.sin(t * 2 + i); K = [(x, y + .15 * r), (x + .36 * r, y - .1 * r), (x - .36 * r, y - .1 * r), (x + .9 * r, y), (x - .9 * r, y), (x + 1.35 * r, y + 2.1 * r), (x - 1.35 * r, y + 2.1 * r), (x + 1.8 * r, y + 3.6 * r), (x - 1.8 * r, y + 3.6 * r), (x + (1.2 + a) * r, y + 4.4 * r), (x - (1.2 - a) * r, y + 4.4 * r), (x + .9 * r, y + 5 * r), (x - .9 * r, y + 5 * r), (x + .9 * r, y + 7 * r), (x - .9 * r, y + 7 * r), (x + .9 * r, y + 9 * r), (x - .9 * r, y + 9 * r)]
    return [int(round(v)) for px, py in K for v in (1000 * px / W, 1000 * py / H, 90 if py < H else 10)]
def draw(i, t):
    im = Image.new('RGB', (W, H), BG[i % 12]); d = ImageDraw.Draw(im)
    for n in range(0, H, 80): d.line((0, n, W, n + 40), fill=tuple(int(c * .8) for c in BG[i % 12]), width=6)
    b = body(i, t)
    if b:
        x, y, r = b; C = tuple(int(255 - c * .6) for c in BG[i % 12]); d.ellipse((x - 1.6 * r, y + 1.4 * r, x + 1.6 * r, y + 12 * r), fill=C); d.ellipse((x - r, y - 1.25 * r, x + r, y + 1.25 * r), fill=(245, 205, 180)); d.pieslice((x - 1.08 * r, y - 1.45 * r, x + 1.08 * r, y + .7 * r), 180, 360, fill=(40, 25, 20)) if i % 2 else d.chord((x - 1.05 * r, y - 1.4 * r, x + 1.05 * r, y + r), 200, 340, fill=(90, 50, 30))
        for s in (-1, 1): ex, ey = x + s * .36 * r, y - .1 * r; d.ellipse((ex - .2 * r, ey - .13 * r, ex + .2 * r, ey + .13 * r), fill=(255, 255, 255)); d.ellipse((ex - .1 * r, ey - .1 * r, ex + .1 * r, ey + .1 * r), fill=(30, 60, 120) if s < 0 else (30, 30, 30)); d.line((ex - .24 * r, ey - .28 * r, ex + .24 * r, ey - .3 * r), fill=(50, 30, 20), width=3)
        m = .1 + .16 * abs(math.sin(t * 5)); d.ellipse((x - .3 * r, y + .7 * r - m * r, x + .3 * r, y + .7 * r + m * r), fill=(170, 40, 60))
        for g0 in ([(12, 200)] if i == 2 else [(30, 999)] if i == 3 % N else []):
            if g0[0] + .3 <= t < g0[0] + 7: d.regular_polygon((x, y - 1.9 * r, 34), 5, rotation=int(t * 90), fill=(255, 220, 40))
    d.rectangle((0, H - 26, 60, H), fill=(0, 0, 0)); d.text((6, H - 20), f'{i} {t:5.1f}', fill=(255, 255, 255)); return im
I = {}
for i, k in enumerate(ID):
    f = G / 'px' / f'{k}.mp4'; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-f', 'lavfi', '-i', f'sine=f={220 + 40 * i}:d={D}:r=48000', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-g', '15', '-r', '30', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', '-t', str(D), str(f)], stdin=subprocess.PIPE)
    for n in range(int(D * FPS)): p.stdin.write(draw(i, n / FPS).tobytes())
    p.stdin.close(); p.wait(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-vn', '-c:a', 'copy', str(G / 'px' / f'{k}.mix.m4a')]); (G / 'px' / f'{k}.pcm').write_bytes(b'\0' * 8000)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-an', '-c:v', 'libvpx', '-b:v', '900k', '-g', '15', '-deadline', 'realtime', '-cpu-used', '8', str(O / 'web' / f'{k}.webm')])
    for w in ('mix', 'voc', 'ins'): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-vn', '-c:a', 'libopus', '-b:a', '32k', str(O / 'web' / f'{k}.{w}.ogg')])
    json.dump({'v': 3, 'fps': 5.0, 'w': W, 'h': H, 'P': [kp(i, n / 5) for n in range(int(D * 5))], 'sk': [200, 160, 140], 'lu': 90, 'n': 200}, open(G / 'lk' / f'{k}.json', 'w'))
    I[k] = {'id': k, 'k': 'sing', 'sg2': 1, 'u': 'amy', 'sid': 101 + i, 't': 100.0, 'd': D, 'f': str(f), 'song': '起風了', 'art': '買辣椒也用券'}
    talk = i == 0 and N > 2                                                      # 第一個人：32～42 秒在聊天，沒有在唱
    json.dump({'v': 1, 'sg': [[t - 0.0, .02 if talk and 30 <= t < 38 else .6, .8 if talk and 30 <= t < 38 else .1, .5] for t in range(0, 45, 5)], 'mo': [], 'gf': [[12.0, 200]] if i == 2 else [[30.0, 999], [31.0, 5]] if i == 3 % N else []}, open(G / 'ft' / f'{k}.json', 'w'))
L = []
for n, x in enumerate(('這一路上走走停停', '順著少年漂流的痕跡', '邁出車站的前一刻', '竟有些猶豫', '不禁笑這近鄉情怯', '仍無可避免', '而長野的天', '依舊那麼暖', '風吹起了從前', '從前初識這世間', '萬般流連')): a = 3 + n * 4.0; L.append([a, a + 3.4, list(x), [round(a + q * 3.0 / len(x), 2) for q in range(len(x))]])
json.dump({'lib': 1, 'L': L}, open(G / 'ly' / f'{ID[0]}.json', 'w')); pid = '0a1b2c3d4e'; z = lambda k: {'ok': 1, 'v': 3, 'n': 200, 'lv': -20}
json.dump({'v': 2, 'id': pid, 'kd': 'sing', 'u': 'amy', 'sk': '起風了', 'g': 0, 'song': '起風了', 'art': '買辣椒也用券', 't': 1.7982e9, 'K': ID, 'T': {k: {'sid': 101 + i, 'lb': f'#{101 + i}', 'w': 1.7612e9 + i * 86400, 'd': 48, 'yt': 0, 'th': k} for i, k in enumerate(ID)}, 'px': {k: {'ok': 1, 'd': D, 'w': 720, 'h': 1280, 'pre': 0, 'lv': -20, 'z': 1} for k in ID}, 'al': {k: {'o': 0.0 if i == 0 else round(-.4 * (i % 3), 2), 'q': 90, 'dr': 0, 'key': 0, 'how': 'same'} for i, k in enumerate(ID)}, 'ref': ID[0], 'main': ID[0], 'vol': {k: 100 if i == 0 else 0 for i, k in enumerate(ID)}, 'aj': {}, 'lay': 'cut', 'cut': 'lineh', 'sep': 1, 'tn': 0, 'sub': 0, 'R': [], 'bpm': 120, 'bt': [round(.5 * n, 3) for n in range(96)], 'lyk': ID[0], 'xt': {w: {k: z(k) for k in ID} for w in ('lk', 'ly', 'sv')}}, open(G / 'p' / f'{pid}.json', 'w'), ensure_ascii=False)
json.dump(I, open(O / 'items.json', 'w')); print('做好了', N, '個人', O)
