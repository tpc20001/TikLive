# V1.6.40 輸出：混合排列、動態歌詞（真的 FFmpeg）
src = open('/home/claude/hx2/t_v133s.py').read().split("def out(")[0]; exec(src)
import json
KN = app._side_module('kinetic'); D3 = {}
for i, (n, bg, fg, w) in enumerate((('c', '0x208030', 'white', 1.7), ('d', '0x806020', 'magenta', .9), ('e', '0x602080', 'orange', 1.2), ('f', '0x208080', 'red', 2.4))): F[n * 12] = mk(n, bg, fg, w); CL.append(CP.Clip(n * 12, 0, 30, lk(face(w))))
KS = [c.k for c in CL]; S = [[2.0 + 2 * i, KS[i % 6], [0, 0, 1, 1], 90] for i in range(8)]; e = 18.0
MX = CP.mixes(S, e, CL, 'all', {}, A); print([len(m) if m else 1 for m in MX]); chk('全部混：一二三四六都有、第一格一支', {len(m) if m else 1 for m in MX} >= {1, 2, 3, 4, 6} and MX[0] is None, MX); chk('同一格不會放兩次同一支、原本那支在第一格', all(len({z[0] for z in m}) == len(m) and m[0][0] == s[1] for m, s in zip(MX, S) if m)); chk('單獨改幾支', [len(m) if m else 1 for m in CP.mixes(S, e, CL, 'off', {'4.0': 4}, A)] == [1, 4, 1, 1, 1, 1, 1, 1])
W = {}
for m in MX:
    for k, x, y, w, h in m or []: W.setdefault((w, h), set()).add(k)
TPS = CP.cell_tracks(CL, A, W, .7); CP.frame(CL, A); TP = CP.track(CL, .7, CP.home(CL, A)); TR = CP.trans(S, e, 'mix', .5, {})
L = [[3.0, 6.5, list('窗外的天氣就像是'), [3 + .4 * i for i in range(8)], 0], [7, 11, list('你多變的表情') + ['Love'], [7 + .5 * i for i in range(7)], 1], [11.5, 17, list('真希望雨能下不停'), [11.5 + .6 * i for i in range(8)], 2]]
def run(st):
    K = [{'k': k, 'o': 0.0, 'r': 1.0, 'vol': 100 * (k == A), 'gain': 0, 'c': [0, 0, 1, 1], 'tp': TP[k]} for k in KS]
    s = {'lay': 'cut', 't0': 2.0, 't1': e, 'K': K, 'main': A, 'stem': 0, 'bk': 100, 'fl': 0, 'seq': [z[:3] for z in S], 'tr': TR, 'mx': MX, 'tps': TPS, 'ty': .36, 'kit': {'f': 'Noto Sans CJK TC', 'L': KN.lay(L, st)}}; t0 = time.time()
    C.sg_render({'pid': '0123456789', 'rv': 1, 'spec': s}, None, 'ffmpeg', lambda *a: None, lambda: False, lambda *a: None, str(T)); return time.time() - t0
t = run(9); I = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(T / 'out.mp4')], capture_output=True, text=True).stderr; d = re.search(r'Duration: 00:00:([\d.]+)', I) if (re := __import__('re')) else 0; chk(f'混合排列＋過場＋字幕輸出得來、長度對（{t:.0f} 秒）', d and abs(float(d.group(1)) - 16) < .1, I[-300:]); subprocess.run(f"ffmpeg -loglevel error -y -i {T}/out.mp4 -vf fps=2,scale=135:-2,tile=16x2 -frames:v 1 {T}/mix.png", shell=True)
if '--sty' in sys.argv:
    for st in range(4, 16):
        s_ = C.sg_kass({'f': 'Noto Sans CJK TC', 'L': KN.lay(L, st)}, 2.0, 18.0, (1.448, .0)); (T / 's.ass').write_text(s_, encoding='utf-8-sig'); subprocess.run(f"cd {T} && ffmpeg -loglevel error -y -f lavfi -i color=0x6a7a8a:s=1080x1920:r=10:d=16 -vf \"ass=s.ass,select='eq(n,18)+eq(n,40)+eq(n,75)+eq(n,120)',scale=162:-2,tile=4x1\" -frames:v 1 -vsync 0 st{st:02d}.png", shell=True)
    subprocess.run(f"cd {T} && ffmpeg -loglevel error -y -start_number 4 -i st%02d.png -vf tile=3x4 -frames:v 1 sty.png", shell=True)
print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
