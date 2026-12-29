"""🎨 剪輯的造型版面（V1.6.61）：斜切、左右錯開、瀑布、雙眼、半張臉、拼一張臉、大小、卡片、圓的…；每一段放誰、怎麼換場. 只有數學，不碰檔案、不碰網路.

使用者 12/30：「不會這麼畫直線…斜的、有點交叉、瀑布流…每個人的雙眼，十二部影片就有十二對眼睛…第一個靠左、第二個靠右，斜斜的排下來…第一排三個、第二排兩個…你可以列出兩百種」
「不一定每一次都大家一起換，四支可以保留兩支，另外兩支歌詞唱到一半再換」「有丟禮物的留久一點，特別好的直接單獨秀」「身體出去的、沒在唱的先藏起來」
一格＝[哪一段, x, y, 寬, 高, 怎麼取景, 形狀, 白邊, 路線的名字]（1080×1920；直的方的那種只有前五個）. 形狀＝[x,y,x,y…]（從這一格的左上角算）.
取景：0 平常、1 雙眼、2 畫面左邊那半張臉、3 右邊那半張、4 一隻眼、5 大家對成同一張臉（每一格露一塊）.
編號 V001…一直往後加，舊的號碼不可以改（使用者會講號碼）.
"""
import copy, math, random

W, H = 1080, 1920
FAM = (('long', '長短排'), ('slant', '斜切'), ('col', '斜直條'), ('mesh', '斜格子'), ('fall', '瀑布'), ('zig', '左右錯開'), ('eye', '雙眼'), ('half', '半張臉'), ('mix1', '拼一張臉'), ('hero', '一大幾小'), ('card', '卡片'), ('shape', '圓、菱形、放射'))
FAN = dict(FAM)


def _on(b, x): return b[0] + (b[1] - b[0]) * x / W                              # 斜線在 x 的地方多高


def mesh(cols, hs=None, sl=0, v=0, alt=0, valt=0):
    """一排一排：cols＝每一排幾格；hs＝每一排多高（比例）；sl＝橫線斜多少（右邊低幾點）；v＝直線斜多少；alt／valt＝一條往左一條往右."""
    n = len(cols); hs = hs or [1] * n; s = sum(hs); y = 0; B = [(0, 0)]
    for i in range(n - 1): y += H * hs[i] / s; q = sl * (-1 if alt and i % 2 else 1); B.append((y - q / 2, y + q / 2))
    B.append((H, H)); O = []
    for r, m in enumerate(cols):
        t, b = B[r], B[r + 1]; X = [(0, 0)]
        for i in range(1, m): q = v * (-1 if valt and (i + r) % 2 else 1); X.append((W * i / m + q / 2, W * i / m - q / 2))
        X.append((W, W)); O += [[(X[i][0], _on(t, X[i][0])), (X[i + 1][0], _on(t, X[i + 1][0])), (X[i + 1][1], _on(b, X[i + 1][1])), (X[i][1], _on(b, X[i][1]))] for i in range(m)]
    return O


def turn(P): return [[(y * W / H, x * H / W) for x, y in reversed(q)] for q in P]      # 排 ↔ 直條


def strips(n, w, how, h=None, sk=0, gap=14, y0=0, y1=H, drop=0):
    """一條一條：how＝alt 靠左靠右、step 一路往右、wave 來回、c 置中；sk＝兩邊斜多少；drop＝整條往右下斜多少."""
    th = (y1 - y0 - gap * (n - 1)) / n; O = []
    if h and th > h: gap = (y1 - y0 - h * n) / (n + 1); th = h; y0 += gap
    for i in range(n):
        u = i / max(1, n - 1); k = {'alt': i % 2, 'step': u, 'wave': .5 - .5 * math.cos(u * math.pi * 2), 'c': .5}[how]; x = (W - w) * k; y = y0 + i * (th + gap); d = drop * (1 if how != 'alt' or i % 2 == 0 else -1); O.append([(x + max(0, sk), y - d / 2), (x + w + min(0, sk), y + d / 2), (x + w - max(0, sk), y + th + d / 2), (x - min(0, sk), y + th - d / 2)])
    return O


def box(x, y, w, h): return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
def rot(P, a): cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in P]
def disc(x, y, r, n=48, q=1.0): return [(x + r * math.cos(2 * math.pi * i / n), y + q * r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def ngon(x, y, r, n, a=0): return [(x + r * math.cos(math.radians(a) + 2 * math.pi * i / n), y + r * math.sin(math.radians(a) + 2 * math.pi * i / n)) for i in range(n)]


def round_(x, y, w, h, r=40):
    O = []
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)): O += [(cx + r * math.cos(math.radians(a + 15 * i)), cy + r * math.sin(math.radians(a + 15 * i))) for i in range(7)]
    return O


def fan(cx, cy, n, a0=0, a1=360):
    """從一點放射出去切 n 塊."""
    O = []; R = 4000
    for i in range(n): p, q = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n; m = max(2, int((q - p) / 30) + 1); O.append(clip([(cx, cy)] + [(cx + R * math.cos(math.radians(p + (q - p) * j / m)), cy + R * math.sin(math.radians(p + (q - p) * j / m))) for j in range(m + 1)]))
    return O


def clip(P):
    """超出畫面的切掉（凸的形狀）."""
    for ax, v, s in ((0, 0, 1), (0, W, -1), (1, 0, 1), (1, H, -1)):
        O = []
        for i, q in enumerate(P):
            p = P[i - 1]; a, b = s * (p[ax] - v), s * (q[ax] - v)
            if (a < 0) != (b < 0): u = a / (a - b); O.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u))
            if b >= 0: O.append(q)
        P = O
        if not P: break
    return P


def area(P): return abs(sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P)))) / 2


def inset(P, g):
    """往內縮 g（留線的寬度）；貼著畫面邊邊的不縮."""
    if g <= 0: return P
    sg = 1 if sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))) > 0 else -1; O = P
    for i in range(len(P)):
        (x0, y0), (x1, y1) = P[i - 1], P[i]; L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-6 or any(abs(x0 - v) < 1.5 and abs(x1 - v) < 1.5 for v in (0, W)) or any(abs(y0 - v) < 1.5 and abs(y1 - v) < 1.5 for v in (0, H)): continue
        nx, ny = -(y1 - y0) / L * sg, (x1 - x0) / L * sg; d = lambda p: (p[0] - x0) * nx + (p[1] - y0) * ny - g; R = []
        for j, q in enumerate(O):
            p = O[j - 1]; a, b = d(p), d(q)
            if (a < 0) != (b < 0): u = a / (a - b); R.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u))
            if b >= 0: R.append(q)
        if len(R) >= 3: O = R
    return O


def _build():
    L = []
    def add(fam, nm, P, f=0, ring=0, hero=0):
        P = [clip(q) for q in P]; f = f if isinstance(f, (list, tuple)) else [f] * len(P); L.append({'v': len(L) + 1, 'f': fam, 'nm': nm, 'n': len(P), 'P': P, 'F': list(f), 'r': ring, 'h': hero})
    J = lambda c: '-'.join(map(str, c))
    # 長短排：每一排格數不一樣
    for c in ([1, 2], [2, 1], [1, 2, 1], [2, 1, 2], [1, 3, 1], [3, 1, 2], [2, 3, 1], [1, 2, 3], [3, 2, 1], [2, 3, 2], [3, 2, 3], [1, 3, 2, 3], [3, 2, 3, 1], [2, 3, 2, 3], [3, 2, 3, 2], [1, 2, 3, 2, 1], [2, 1, 2, 1, 2], [3, 1, 3, 1, 3], [2, 3, 2, 3, 2], [3, 3, 1, 3, 2]): add('long', J(c), mesh(c))
    # 斜切：一條一條斜的
    for n in range(2, 9):
        a = min(300, 1500 / n)
        for nm, k in (('往右下', dict(sl=a)), ('往左下', dict(sl=-a)), ('一左一右', dict(sl=a, alt=1)))[:2 if n == 2 else 3]: add('slant', f'{n} 條{nm}', mesh([1] * n, **k))
    add('slant', '2 塊大斜切', mesh([1, 1], sl=900)); add('slant', '3 塊大斜切', mesh([1, 1, 1], sl=560)); add('slant', '3 塊中間窄', mesh([1, 1, 1], [5, 3, 5], sl=360)); add('slant', '4 塊有寬有窄', mesh([1] * 4, [3, 2, 2, 3], sl=-320))
    # 斜直條
    for n in range(2, 7):
        a = {2: 420, 3: 300, 4: 210, 5: 170, 6: 140}[n]
        for nm, v, va in (('往左倒', a, 0), ('往右倒', -a, 0), ('一左一右', a * .8, 1)): add('col', f'{n} 直條{nm}', mesh([n], v=v, valt=va))
    add('col', '3 直條中間寬', turn(mesh([1, 1, 1], [3, 5, 3], sl=420)))
    # 斜格子
    for c, sl, v, a, va in (([2, 2], 180, 160, 0, 0), ([2, 2], -180, 160, 0, 1), ([2, 2], 220, 0, 1, 0), ([1, 2, 1], 220, 180, 1, 0), ([2, 1, 2], 200, 200, 0, 1), ([2, 1, 2], -240, 160, 1, 0), ([2, 2, 2], 160, 180, 0, 0), ([2, 2, 2], 160, 180, 1, 1), ([2, 2, 2], 0, 260, 0, 1), ([1, 2, 2, 1], 180, 160, 1, 1), ([2, 3, 2], 180, 130, 0, 0), ([2, 3, 2], 180, 130, 1, 1), ([3, 2, 3], 170, 130, 0, 0), ([3, 2, 3], -170, 130, 1, 1), ([2, 2, 2, 2], 150, 170, 1, 0), ([2, 2, 2, 2], 150, 170, 0, 1), ([3, 3, 3], 150, 120, 0, 0), ([3, 3, 3], 150, 120, 1, 1), ([3, 2, 3, 1], 150, 120, 0, 0), ([3, 2, 3, 1], 150, 130, 1, 1), ([2, 3, 2, 3], 140, 130, 0, 0), ([2, 3, 2, 3], -140, 120, 1, 1), ([3, 2, 3, 3], 130, 120, 0, 1), ([3, 3, 3, 3], 120, 110, 0, 0), ([3, 3, 3, 3], 120, 110, 1, 1)): add('mesh', J(c) + ('　交叉' if a or va else '　斜的'), mesh(c, sl=sl, v=v, alt=a, valt=va))
    # 瀑布：直的幾欄，每欄高高低低
    def fall(C, v=0, sl=0, alt=0):
        m = len(C); O = []
        for i, hs in enumerate(C):
            s = sum(hs); y = 0; x0, x1 = W * i / m, W * (i + 1) / m; q0, q1 = (v / 2 if i else 0), (v / 2 if i < m - 1 else 0)
            fx = lambda x, y, q: x + q - 2 * q * y / H
            for j, h in enumerate(hs):
                t, b = y, y + H * h / s; y = b; k = sl * (-1 if alt and i % 2 else 1); a0, a1 = (0 if j == 0 else k / 2), (0 if j == len(hs) - 1 else k / 2); O.append([(fx(x0, t - a0, q0), t - a0), (fx(x1, t + a0, q1), t + a0), (fx(x1, b + a1, q1), b + a1), (fx(x0, b - a1, q0), b - a1)])
        return O
    for C in ([[1], [3, 4]], [[3, 4], [1]], [[3, 5], [5, 3]], [[5, 3], [3, 5]], [[2, 3], [2, 2, 2]], [[2, 2, 2], [3, 2]], [[2, 3, 2], [3, 2, 3]], [[3, 2, 3], [2, 3, 2, 2]], [[2, 3, 3, 2], [3, 2, 2, 3]], [[2, 3], [1], [3, 2]], [[3, 4], [4, 3], [3, 4]], [[2, 3, 2], [3, 3], [2, 2, 3]], [[3, 2, 3], [2, 3, 2], [3, 2, 3]], [[2, 3, 3], [3, 2, 2, 3], [3, 3, 2]], [[2, 3, 2, 3], [3, 2, 3, 2], [2, 3, 3, 2]]):
        add('fall', J([len(c) for c in C]) + ' 欄', fall(C)); add('fall', J([len(c) for c in C]) + ' 欄　斜的', fall(C, 90 if len(C) == 2 else 60, 90, 1))
    # 左右錯開
    for n in range(3, 13):
        w = 860 if n < 8 else 800; add('zig', f'{n} 條靠左靠右', strips(n, w, 'alt', sk=70, gap=16))
        if n <= 10: add('zig', f'{n} 條一路往右下', strips(n, 700, 'step', sk=60, gap=16, drop=40))
        if n >= 5 and n % 2 or n in (6, 8, 12): add('zig', f'{n} 條來回彎', strips(n, 740, 'wave', gap=12))
    # 雙眼
    for n in range(5, 13): add('eye', f'{n} 對眼睛　整條', mesh([1] * n), 1)
    for n in range(3, 13): add('eye', f'{n} 對眼睛　靠左靠右', strips(n, 820, 'alt', h=300, sk=60, gap=14), 1)
    for n in range(4, 13, 2): add('eye', f'{n} 對眼睛　一路往右下', strips(n, 720, 'step', h=280, sk=50, gap=14, drop=30), 1)
    for n in range(5, 11): add('eye', f'{n} 對眼睛　斜的', mesh([1] * n, sl=130), 1)
    for r in (3, 4, 5, 6): add('eye', f'{2 * r} 對眼睛　兩排', mesh([2] * r, v=80), 1)
    for n in (2, 3, 4): add('eye', f'一個人＋{n} 對眼睛', [box(0, 0, W, H)] + strips(n, 860, 'alt', h=200, sk=60, gap=30, y0=1920 - 330 * n, y1=1880), [0] + [1] * n)
    for c in ([3, 3, 3], [2, 3, 2, 3], [3, 3, 3, 3]): add('eye', f'{sum(c)} 隻眼睛', mesh(c), 4)
    # 半張臉
    for n in range(2, 9):
        add('half', f'{n} 個右半臉', mesh([n]), 3); add('half', f'{n} 個左半臉', mesh([n]), 2)
        if n > 2: add('half', f'{n} 個半臉　斜的', mesh([n], v=540 / n), [2 if i % 2 else 3 for i in range(n)])
    for c in ([2, 2], [3, 3], [4, 4], [2, 2, 2], [4, 4, 4]): add('half', J(c) + ' 半臉對半臉', mesh(c), [2 + (i % 2) for r in c for i in range(r)])
    # 拼一張臉：大家的臉對在同一個地方，一格露一塊
    for nm, P in (('左右各半', mesh([2])), ('斜的各半', mesh([2], v=500)), ('上下各半', mesh([1, 1], [43, 57])), ('斜切三塊', mesh([1] * 3, sl=360)), ('直的三塊', mesh([3])), ('四塊', mesh([2, 2], [43, 57])), ('直的四條', mesh([4])), ('斜的四條', mesh([1] * 4, sl=420)), ('五條', mesh([1] * 5)), ('斜直五條', mesh([5], v=160)), ('六塊', mesh([2] * 3)), ('六條斜的', mesh([1] * 6, sl=300)), ('八條', mesh([1] * 8)), ('九塊', mesh([3] * 3)), ('十二塊', mesh([3] * 4))): add('mix1', nm, P, 5)
    # 一大幾小（第一格是主角）
    for k in (2, 3, 4, 5):
        hs = 1920 - (560 if k < 4 else 460); Y = lambda y0, y1, q=0: [[(W * i / k, y0 + q * (1 - 2 * i / k) / 2), (W * (i + 1) / k, y0 + q * (1 - 2 * (i + 1) / k) / 2), (W * (i + 1) / k, y1), (W * i / k, y1)] for i in range(k)]
        add('hero', f'上面大＋下面 {k} 個', [box(0, 0, W, hs)] + Y(hs, H)); add('hero', f'下面大＋上面 {k} 個', [box(0, H - hs, W, hs)] + Y(0, H - hs)); add('hero', f'上面大＋下面 {k} 個　斜的', [[(0, 0), (W, 0), (W, hs - 130), (0, hs + 130)]] + Y(hs, H, 260))
        add('hero', f'左邊大＋右邊 {k} 個', [box(0, 0, 700, H)] + [box(700, H * i / k, 380, H / k) for i in range(k)]); add('hero', f'右邊大＋左邊 {k} 個　斜的', [[(460, 0), (W, 0), (W, H), (300, H)]] + [[(0, H * i / k), (460 - 160 * i / k, H * i / k), (460 - 160 * (i + 1) / k, H * (i + 1) / k), (0, H * (i + 1) / k)] for i in range(k)])
        if k > 2: add('hero', f'滿版＋旁邊 {k} 張小的', [box(0, 0, W, H)] + [round_(W - 290, 220 + i * (1180 / k), 250, 1180 / k - 24, 26) for i in range(k)], 0, 0)
        add('hero', f'滿版＋{k} 個圓', [box(0, 0, W, H)] + [disc((W / k) * (i + .5), 1500 + (60 if i % 2 else 0), min(210, 480 / k)) for i in range(k)])
    add('hero', '中間大＋上下各 2', [box(0, 440, W, 1040)] + mesh([2])[:0] + [box(0, 0, 540, 440), box(540, 0, 540, 440), box(0, 1480, 540, 440), box(540, 1480, 540, 440)]); add('hero', '中間大＋上下各 3', [box(0, 420, W, 1080)] + [box(360 * i, y, 360, 420) for y in (0, 1500) for i in range(3)]); add('hero', '中間大　斜的＋上下各 2', [[(0, 520), (W, 360), (W, 1400), (0, 1560)], [(0, 0), (590, 0), (490, 520 - 160 * 490 / W), (0, 520)], [(590, 0), (W, 0), (W, 360), (490, 520 - 160 * 490 / W)], [(0, 1560), (590, 1560 - 160 * 590 / W), (490, H), (0, H)], [(590, 1560 - 160 * 590 / W), (W, 1400), (W, H), (490, H)]])
    # 卡片：一張一張歪歪的，疊在模糊的背景上
    A = (-7, 5, -4, 8, -6, 4, -8, 6, -3); S = {2: [(300, 560), (780, 1340)], 3: [(330, 420), (750, 960), (350, 1490)], 4: [(300, 470), (780, 560), (310, 1350), (790, 1440)], 5: [(290, 380), (790, 450), (540, 960), (290, 1480), (790, 1530)], 6: [(290, 370), (790, 430), (290, 950), (790, 1010), (290, 1530), (790, 1580)], 7: [(280, 330), (800, 370), (540, 760), (270, 1120), (810, 1170), (290, 1600), (790, 1630)], 8: [(280, 280), (800, 330), (290, 730), (790, 780), (280, 1180), (800, 1230), (290, 1630), (790, 1670)], 9: [(200, 340), (540, 300), (880, 340), (200, 960), (540, 920), (880, 960), (200, 1580), (540, 1540), (880, 1580)]}; Z = {2: (640, 860), 3: (600, 720), 4: (500, 760), 5: (480, 620), 6: (460, 560), 7: (430, 500), 8: (460, 440), 9: (330, 560)}
    for n, Q in S.items():
        w, h = Z[n]; add('card', f'{n} 張歪歪的', [rot(box(x - w / 2, y - h / 2, w, h), A[i]) for i, (x, y) in enumerate(Q)], 0, 14); add('card', f'{n} 張圓角', [round_(x - w / 2 + 8, y - h / 2 + 8, w - 16, h - 16, 46) for x, y in Q], 0, 0)
    for n in (3, 4, 5, 6): add('card', f'{n} 張扇子攤開', [rot(box(170 + i * 430 / (n - 1) - 40, 330 + 60 * abs(i - (n - 1) / 2) + i * 700 / (n - 1), 520, 640), -14 + 28 * i / (n - 1)) for i in range(n)], 0, 12)
    # 圓、菱形、放射、人字
    X4 = [[(0, 0), (W, 0), (540, 960)], [(W, 0), (W, H), (540, 960)], [(W, H), (0, H), (540, 960)], [(0, H), (0, 0), (540, 960)]]; add('shape', '交叉 X 四塊', X4)
    for n in (3, 4, 5, 6, 8): add('shape', f'中間放射 {n} 塊', fan(540, 960, n, -90 - 180 / n, 270 - 180 / n))
    for n in (3, 4, 5, 6): add('shape', f'左下角放射 {n} 塊', fan(0, H, n, -90, 0)); add('shape', f'右上角放射 {n} 塊', fan(W, 0, n, 90, 180))
    add('shape', '四格＋中間一個圓', mesh([2, 2]) + [disc(540, 960, 330)], 0, 10, 4); add('shape', '六格＋中間一個圓', mesh([2, 2, 2]) + [disc(540, 960, 330)], 0, 10, 6); add('shape', '四格＋中間菱形', mesh([2, 2]) + [ngon(540, 960, 470, 4)], 0, 10, 4); add('shape', '四格＋中間六角', mesh([2, 2]) + [ngon(540, 960, 400, 6)], 0, 10, 4); add('shape', '交叉 X＋中間圓', X4 + [disc(540, 960, 320)], 0, 10, 4)
    for n, Q, r in ((3, [(380, 400), (700, 970), (380, 1530)], 330), (4, [(330, 380), (760, 760), (330, 1160), (760, 1540)], 290), (5, [(300, 330), (780, 560), (400, 960), (780, 1360), (300, 1590)], 265), (6, [(290, 330), (790, 480), (290, 900), (790, 1050), (290, 1470), (790, 1620)], 250), (7, [(540, 960), (540, 360), (880, 640), (880, 1280), (540, 1560), (200, 1280), (200, 640)], 210), (8, [(280, 270), (800, 370), (280, 730), (800, 830), (280, 1190), (800, 1290), (280, 1650), (800, 1690)], 220)): add('shape', f'{n} 個圓', [disc(x, y, r) for x, y in Q], 0, 10); add('shape', f'{n} 個六角', [ngon(x, y, r * 1.04, 6, 30) for x, y in Q], 0, 0); n in (4, 5) and add('shape', f'{n} 個菱形', [ngon(x, y, r * 1.18, 4) for x, y in Q], 0, 0)
    return L


_C = {}
def cat():
    """全部的版面（算一次）."""
    if 'L' not in _C: _C['L'] = _build(); _C['D'] = {z['v']: z for z in _C['L']}
    return _C['L']


def get(v): cat(); return _C['D'].get(int(v or 0))


def pub():
    """給頁面畫小圖：[編號, 家族, 名字, 幾格, [[形狀, 取景]…], 白邊]."""
    return {'ok': True, 'F': [list(f) for f in FAM], 'L': [[z['v'], z['f'], z['nm'], z['n'], [[[int(round(v)) for q in p for v in q], f] for p, f in zip(z['P'], z['F'])], z['r']] for z in cat()]}


def geom(v, gap=0):
    """這個版面的每一格（還沒放人）：[x, y, 寬, 高, 取景, 形狀, 白邊, 路線的名字]；單純的方格只有前四個. gap＝線多寬."""
    q = (int(v), int(gap)); c = _C.setdefault('g', {})
    if q in c: return c[q]
    z = get(v); O = []
    for i, (P, f) in enumerate(zip(z['P'], z['F'])):
        ring = z['r'] if z['f'] == 'card' or z['f'] == 'shape' and (z['n'] == i + 1 or z['h'] == 0) and z['r'] else 0; Q = P if ring or z['f'] == 'card' else inset(P, gap / 2); xs, ys = [p[0] for p in Q], [p[1] for p in Q]
        x, y = int(min(xs) + .01) // 2 * 2, int(min(ys) + .01) // 2 * 2; w, h = min(W - x, -(-int(math.ceil(max(xs) - .01) - x) // 2) * 2), min(H - y, -(-int(math.ceil(max(ys) - .01) - y) // 2) * 2); w, h = max(16, w), max(16, h)
        fl = abs(area(Q) - w * h) < 5 * (w + h) and len(Q) == 4; po = None if fl else [int(round(v_)) for p in Q for v_ in (max(0, min(w, p[0] - x)), max(0, min(h, p[1] - y)))]; mx, my = cen(Q)
        key = f'{w}x{h}' if not f and po is None else f'{w}x{h}~{int(round((mx - x) / w * 20)) * 5},{int(round((my - y) / h * 20)) * 5}' if not f else f'{w}x{h}|{f}' + (f',{x},{y}' if f == 5 else '')
        O.append([x, y, w, h] if not f and po is None and not ring else [x, y, w, h, f, po, ring, key])
    c[q] = O; return O


def cen(P):
    a = sx = sy = 0.0
    for i in range(len(P)): (x0, y0), (x1, y1) = P[i - 1], P[i]; k = x0 * y1 - x1 * y0; a += k; sx += (x0 + x1) * k; sy += (y0 + y1) * k
    return (sx / a / 3, sy / a / 3) if abs(a) > 1 else (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))


def tkey(c): return c[8] if len(c) > 8 else f'{c[3]}x{c[4]}'


def full(M):
    """這幾格有沒有把整個畫面蓋滿（沒有＝要墊背景）. 有白邊、疊在一起的不算蓋滿——除非有一格就是滿版."""
    if not M: return True
    if any(c[3] >= W - 2 and c[4] >= H - 2 and not (len(c) > 6 and c[6]) for c in M): return True
    a = 0.0
    for c in M: a += area([(c[6][i], c[6][i + 1]) for i in range(0, len(c[6]), 2)]) if len(c) > 6 and c[6] else c[3] * c[4]
    return a > .93 * W * H


def inbox(c):
    """這一格裡面，字放得下、不會超出形狀的那一塊 → (x, y, 寬, 高)."""
    if len(c) < 7 or not c[6]: return tuple(c[1:5])
    P = [(c[6][i], c[6][i + 1]) for i in range(0, len(c[6]), 2)]; mx, my = cen(P); lo, hi = 0.0, 1.0; sg = 1 if sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))) > 0 else -1; inn = lambda x, y: all(((P[i][0] - P[i - 1][0]) * (y - P[i - 1][1]) - (P[i][1] - P[i - 1][1]) * (x - P[i - 1][0])) * sg >= -1 for i in range(len(P)))
    for _ in range(9):
        m = (lo + hi) / 2
        if all(inn(mx + sx * m * c[3] / 2, my + sy * m * c[4] / 2) for sx in (-1, 1) for sy in (-1, 1)): lo = m
        else: hi = m
    lo = max(.2, lo); return round(c[1] + mx - lo * c[3] / 2, 1), round(c[2] + my - lo * c[4] / 2, 1), round(lo * c[3], 1), round(lo * c[4], 1)


# ---------------- 取景 ----------------
def eyes(c):
    """這一段的眼睛：兩眼距離是身高的幾倍（正面的時候）；眼睛中間離「臉的位置」多遠. 看不到 → None."""
    if hasattr(c, '_ey'): return c._ey
    D = []; M = []
    for b in c.B or []:
        if b and 1 in b['j'] and 2 in b['j'] and 0 in b['j']: j = b['j']; D.append(math.hypot(j[1][0] - j[2][0], j[1][1] - j[2][1])); M.append(((j[1][0] + j[2][0]) / 6 - j[0][0] / 3, (j[1][1] + j[2][1]) / 6 - j[0][1] / 3, (j[1][0] - j[2][0]) / 2))
    if len(D) < 4 or not c.ok: c._ey = None; return None
    D.sort(); m = lambda i: sorted(q[i] for q in M)[len(M) // 2]; c._ey = (max(.02, D[int(len(D) * .7)]), m(0), m(1), m(2)); return c._ey


def focus(C, c, f, w, h, x=0, y=0, hz=10):
    """雙眼、半張臉、拼臉：跟著眼睛走的路線（格式跟 cutplan.track 一樣）. 看不到臉 → None（照平常的）."""
    e = eyes(c)
    if not e: return None
    tw, th = (W, H) if f == 5 else (w, h); d = C.fit(c, tw, th)
    if not d.ok: return None
    ar = tw / th; ed = e[0] * d.S / ar                                           # 兩眼距離（框的寬＝1）
    if f == 1: v = max(3.0, .95 * w / h) * ed; T = (.5, .5)
    elif f in (2, 3): v = max(1.45, .8 * w / h) * ed; T = ((.97, .03)[f - 2], .30 if h > 1.6 * w else .44)
    elif f == 4: v = max(1.25, .8 * w / h) * ed; T = (.5, .5)
    else: v = ed * W / 250; T = (.5, .42)
    sw = float(getattr(c, 'sw', 0) or 720); z = max(1.0, min(1 / max(1e-3, v), 3.6 * sw / (2 * d.E[0]) / tw)); n = int((d.b - d.a) * hz) + 2; P = [d.at(d.a + i / hz, .8) for i in range(n)]; g = [i for i, q in enumerate(P) if q]
    if len(g) < 3: return None
    F = []
    for i in range(n):
        q = P[i] or P[min(g, key=lambda j: abs(j - i))]; F.append((q['f'][0] + (e[1] + (e[3] if f == 4 else 0)) * q['s'] / ar, q['f'][1] + e[2] * q['s']))
    r = 4; K = [math.exp(-.5 * (j / 2.6) ** 2) for j in range(-r, r + 1)]; sk = sum(K); O = []
    for i in range(n):
        a = b = 0.0
        for j, k in zip(range(i - r, i + r + 1), K): q = F[max(0, min(n - 1, j))]; a += q[0] * k; b += q[1] * k
        O.append(C.crop(d, (a / sk, b / sk), T, z)[0])
    if f == 5: O = [[q[0] + q[2] * x / W, q[1] + q[3] * y / H, q[2] * w / W, q[3] * h / H] for q in O]
    return {'t': round(d.a, 3), 'hz': hz, 'w': round(O[0][2], 5), 'h': round(O[0][3], 5), 'P': [int(round(v_ * 10000)) for q in O for v_ in q[:2]]}


def tracks(C, A, main, MX, S, b, s, mid=0):
    """混合排列用到的每一種格子：每一段切哪一塊 → {'哪一段|路線的名字': 路線}. 直的方格照以前那一套（cutplan.cell_tracks）. 只算用到的那幾秒（前後多 1.3 秒給過場）."""
    Q = {}; O = {}; R = {}; WN = {}
    for i, M in enumerate(MX):
        t0, t1 = S[i][0] - 1.3, (S[i + 1][0] if i + 1 < len(S) else b) + 1.3
        for c in M or []:
            key = tkey(c); Q.setdefault(key, (c, set()))[1].add(c[0]); g = key if '~' in key or '|' in key else f'{c[3]}x{c[4]}'; z = WN.setdefault((g, c[0]), [t0, t1]); z[0] = min(z[0], t0); z[1] = max(z[1], t1)
    def cutw(g, a):
        z = WN.get((g, a.k)); d = copy.copy(a); u, v = z or (a.a, a.a + 1); d.a, d.b = max(a.a, min(u, a.b - .5)), min(a.b, max(v, a.a + .5)); return d
    for key, (c, K) in Q.items():
        x, y, w, h = c[1:5]; f = c[5] if len(c) > 5 else 0; K = set(K)
        if f:
            for a in A:
                if a.k in K:
                    q = focus(C, cutw(key, a), f, w, h, x, y)
                    if q: O[f'{a.k}|{key}'] = q; K.discard(a.k)
        if K and f and '|' in key:                                               # 看不到眼睛的：平常的放法
            for k in K: z = WN.get((key, k)); q = WN.setdefault((f'{w}x{h}', k), list(z)); q[0] = min(q[0], z[0]); q[1] = max(q[1], z[1])
        if K and '~' not in key: R.setdefault((w, h), {}).setdefault(key, set()).update(K)
        elif K:                                                                  # 斜的、圓的：臉放在那個形狀的中間
            B = []
            for a in A:
                if a.k in K or a.k == main: B.append(C.fit(cutw(key, a), w, h))
            wide = w / h > .8; C.frame(B, main, 1.35 if not wide else 1.2, .4); tx, ty = [int(v) / 100 for v in key.split('~')[1].split(',')]; T = (max(.2, min(.8, tx)), max(.22, min(.7, ty - (.12 if h > w * 1.2 else .02)))); Z = C.track(B, s, T, w, h) if s else {}
            for d in B:
                if d.k in K:
                    q = Z.get(d.k)
                    if not q: r = C.crop(d, *((d.F, T) if d.ok else ((.5, .5 if d.E[1] <= .8 else .38), (.5, .5))), d.z)[0]; q = {'t': round(d.a, 3), 'hz': 1, 'w': r[2], 'h': r[3], 'P': [int(round(v * 10000)) for v in r[:2]]}
                    O[f'{d.k}|{key}'] = q
    for (w, h), D in R.items():
        Z = C.cell_tracks([cutw(f'{w}x{h}', a) for a in A], main, {(w, h): set().union(*D.values())}, s, mid)
        for key, K in D.items():
            for k in K:
                if f'{k}|{w}x{h}' in Z: O[f'{k}|{key}'] = Z[f'{k}|{w}x{h}']
    return O


# ---------------- 每一段放誰、用哪一個版面 ----------------
WT = {'eye': .45, 'half': .4, 'mix1': .35, 'long': .8, 'card': .9}               # 「全部混」的時候：眼睛、半臉那種偶爾出現就好
CODE = lambda n, v: f'c{n}.{v}'                                                 # 以前那幾種方格的代號


def cells(C, code, K, gap=0):
    """代號＋放誰 → 每一格. 0＝一支滿版."""
    if not code or len(K) < 2: return None
    if str(code)[:1] == 'c': n, v = str(code)[1:].split('.'); return [[k, *z] for k, z in zip(K, C.cells(int(n), int(v)))] if len(K) == int(n) else None
    z = get(code)
    if not z or z['n'] != len(K): return None
    G = geom(code, gap); L = list(K); h = z['h']
    if h: L = L[1:h + 1] + [L[0]] + L[h + 1:]                                    # 主角那一格疊在最上面、最後才畫
    return [[k, *q] for k, q in zip(L, G)]


def order(code, M):
    """現在這幾格 → 放誰（主角排第一）."""
    z = get(code) if str(code)[:1] != 'c' else None; K = [c[0] for c in M]; h = z['h'] if z else 0; return [K[h]] + K[:h] + K[h + 1:] if h else K


def find(C, M):
    """以前那幾種方格 → 代號."""
    if not M: return 0
    n = len(M); G = [tuple(c[1:5]) for c in M]
    for v in range(len(C.ALT.get(n) or [0])):
        if [tuple(z) for z in C.cells(n, v)] == G: return CODE(n, v)
    return next((z['v'] for z in cat() if z['n'] == n and [tuple(q[:4]) for q in geom(z['v'])] == G), 0)


def pool(C, n, style, fav=(), hid=(), face=True):
    """n 格可以用哪些版面 → [(代號, 份量)]."""
    if n < 2: return []
    old = [(CODE(n, v), 1.0) for v in range(len(C.ALT.get(n) or []))] if n not in (5, 7, 8) or style != 'old' else []
    if style in ('old', '', None): return old
    L = [z for z in cat() if z['n'] == n and z['v'] not in hid and (face or not any(z['F']))]
    if style == 'fav': L = [z for z in L if z['v'] in fav]
    elif style != 'all': S = set(str(style).split(',')); L = [z for z in L if z['f'] in S]
    return [(z['v'], WT.get(z['f'], 1.0) * (2.0 if z['v'] in fav else 1.0)) for z in L]


def choose(C, n, style, key, last=(), fav=(), hid=(), face=True):
    """挑一個版面：同一個 key 一定挑到同一個；最近用過的先不要. 這個格數沒有喜歡的款 → 全部裡面挑."""
    r = random.Random(key); P = pool(C, n, style, fav, hid, face) or pool(C, n, 'all', (), hid, face) or pool(C, n, 'old'); Q = [z for z in P if z[0] not in last] or P
    if not Q: return 0
    x = r.random() * sum(z[1] for z in Q)
    for v, w in Q:
        x -= w
        if x <= 0: return v
    return Q[-1][0]


def mixes(C, S, b, A, main, o):
    """每一段放哪幾支、用哪個版面 → [[代號, [放誰]]…]（跟 S 一樣長；代號 0＝一支滿版）.
    o：pat 一次放幾支輪流、st 造型、stg 0 一起換 1 一半一半 2 一次換一支、seed、own {'第幾秒': [代號, [誰]]} 你定案的、wt {誰: 份量}、sc(誰, 起, 迄) 0～1 這時候好不好看、pin [[誰, 起, 迄, 單獨秀]]、hv 半句換場的時間、fav／hid 版面."""
    M = {c.k: c for c in A}; own = o.get('own') or {}; hv = {round(t, 2) for t in o.get('hv') or ()}; wt = o.get('wt') or {}; sc = o.get('sc') or (lambda k, p, q: 1.0); sd = o.get('seed') or 0; pat = [int(n) for n in o.get('pat') or (1,)]; use = {k: 0.0 for k in M}; O = []; cur = None; j = 0; last = []; stg = int(o.get('stg') or 0); st = o.get('st') or 'old'
    for i, s in enumerate(S):
        t0 = s[0]; t1 = S[i + 1][0] if i + 1 < len(S) else b; ld = s[1]; key = f'{t0:.1f}'; half = round(t0, 2) in hv; rn = random.Random(f'{sd}:{key}'); cov = lambda k: M[k].a <= t0 + .05 and M[k].b >= t1 - .05; dur = t1 - t0
        if key in own and own[key] and all(k in M for k in own[key][1]):         # 你定案的：照你的
            v, K = own[key][0], list(own[key][1]); O.append([v, K]); cur = None
            for k in K: use[k] += dur
            continue
        ov = lambda p: min(t1, p[2]) - max(t0, p[1]); PN = [p for p in o.get('pin') or () if p[0] in M and ov(p) > min(.5, .3 * dur) and cov(p[0])]
        if any(p[3] and p[0] == ld and ov(p) > .5 * dur for p in PN): O.append([0, [ld]]); cur = None; use[ld] += dur; continue      # 單獨秀
        pn = list(dict.fromkeys(p[0] for p in PN)); G = {k: sc(k, t0, t1) for k in M if cov(k)}
        def rank(out, foc=0):
            L = [k for k in G if k not in out and (not foc or eyes(M[k]))]; ok = [k for k in L if G[k] >= .4]; bad = sorted((k for k in L if G[k] < .4), key=lambda k: -G[k]); r = random.Random(f'{sd}:{key}:p'); J = {k: r.random() for k in sorted(L)}
            ok.sort(key=lambda k: use[k] / max(.2, wt.get(k, 1.0)) / 4.0 + 1.2 * (1 - G[k]) + .5 * J[k]); return ok, bad
        z = None
        if cur and (half or stg and cur['left'] > 0 or any(k in cur['K'] for k in pn)):      # 版面留著，只換一部分
            v, K = cur['v'], list(cur['K']); foc = any(get(v)['F']) if str(v)[:1] != 'c' else 0; n = len(K); keep = set(pn) | {ld}; m = 1 if stg == 2 else max(1, n // 2)
            if not half and ld not in K:                                         # 新的主角：放進最久沒換的那一格
                q = min((x for x in range(n) if K[x] not in pn), key=lambda x: cur['age'][x], default=None)
                if q is not None: K[q] = ld; cur['age'][q] = i; m -= 1
            for k in pn:
                if k not in K: q = min((x for x in range(n) if K[x] not in keep), key=lambda x: cur['age'][x], default=None); q is not None and (K.__setitem__(q, k), cur['age'].__setitem__(q, i))
            ok, bad = rank(set(K), foc); Q = sorted((x for x in range(n) if K[x] not in keep), key=lambda x: (K[x] in G and G[K[x]] >= .4, cur['age'][x])); c_ = 0
            for x in Q:                                                          # 不好看的先換掉，再來是最久沒換的
                must = K[x] not in G
                if not must and c_ >= m and G[K[x]] >= .4: continue
                if ok: K[x] = ok.pop(0)
                elif must and bad: K[x] = bad.pop(0)
                else: continue
                cur['age'][x] = i; c_ += 1
            if ld in K and all(k in G for k in K) and len(set(K)) == n: z = [v, K]; cur['K'] = K; cur['left'] -= 0 if half else 1
        if z is None:
            if half and O and O[-1][0] == 0: O.append([0, [ld]]); use[ld] += dur; continue
            n = pat[j % len(pat)]; j += 1
            if i == 0 and min(pat) == 1: n = 1
            if pn and n < 2 and any(k != ld for k in pn): n = 2
            if n > 1 and len(rank({ld})[0]) + 1 < n: n = max(1, len(rank({ld})[0]) + 1)
            if n < 2: O.append([0, [ld]]); use[ld] += dur; cur = None; continue
            v = choose(C, n, st, f'{sd}:{key}:v', last[-6:], o.get('fav') or (), o.get('hid') or ()); foc = any(get(v)['F']) if v and str(v)[:1] != 'c' else 0
            if foc and (not eyes(M[ld]) or len(rank({ld}, 1)[0]) + 1 < n or any(not eyes(M[k]) for k in pn)): v = choose(C, n, st, f'{sd}:{key}:v', last[-6:], o.get('fav') or (), o.get('hid') or (), False); foc = 0
            ok, bad = rank({ld} | set(pn), foc); K = ([ld] + [k for k in pn if k != ld] + ok)[:n]
            if not v or len(K) < n: O.append([0, [ld]]); use[ld] += dur; cur = None; continue
            z = [v, K]; last.append(v); cur = {'v': v, 'K': list(K), 'age': {x: i - 1 for x in range(n)}, 'left': (2 if stg == 1 else 3) - 1 if stg else 0}
        O.append([z[0], list(z[1])])
        for k in z[1]: use[k] += dur * (1.0 if k == ld else .7)
    return O


# ---------------- 這時候好不好看、禮物、一定要用 ----------------
def score(c, ft, p, q, o):
    """這一段在歌的 p～q 秒適不適合放出來（0～1）. 只用以前算好的：人有沒有在畫面裡、每 5 秒唱歌／講話、嘴巴有沒有在動、人聲大小.
    ft＝{sg:[[檔案第幾秒, 唱, 講, 音樂]], mo:[[秒, 嘴巴張多開]], ve:[每 0.25 秒人聲 0～100]}；o＝檔案第 0 秒是歌的第幾秒."""
    v = 1.0
    if c.ok:
        n = max(2, min(12, int((q - p) * 2) + 1)); L = [c.at(p + (q - p) * (i + .5) / n, .6) for i in range(n)]; E = c.E; inn = sum(1 for x in L if x and abs(x['f'][0] - .5) < E[0] - .03 and -E[1] + .53 < x['f'][1]) / n; v *= max(.05, min(1.0, inn * 1.25))
    if not ft: return v * .85
    s = None; W_ = [(max(0.0, min(q - o, t + 10.24) - max(p - o, t)), a, b) for t, a, b, _m in ft.get('sg') or []]; w = sum(x[0] for x in W_)
    if w > .2: a = sum(x[0] * x[1] for x in W_) / w; b = sum(x[0] * x[2] for x in W_) / w; s = max(0.0, min(1.0, (a - .5 * b) / .25))
    M = [m for t, m in ft.get('mo') or [] if p - o - .6 <= t <= q - o + .6 and m >= 0]
    if len(M) >= 4: a = sum(M) / len(M); d = (sum((x - a) ** 2 for x in M) / len(M)) ** .5; k = 1.0 if d >= .012 or a >= .08 else .3; s = k if s is None else min(s, k)
    V = (ft.get('ve') or [])[int(max(0, p - o) * 4):int(max(0, q - o) * 4) + 1]
    if len(V) >= 3: k = 1.0 if sum(1 for x in V if x >= 14) >= .25 * len(V) else .25; s = k if s is None else min(s, k)
    return v * (.85 if s is None else .15 + .85 * s)


def gifts(G, mn=99):
    """這一段收到的禮物 [[檔案第幾秒, 一個多少金幣]] → 特效出現的時間 [[起, 迄, 最大那個多少]]. 金幣越多留越久；接在一起的併起來."""
    O = []
    for t, d in sorted(G):
        if d < mn: continue
        n = 5.0 if d < 200 else 6.0 if d < 500 else 7.5 if d < 1000 else 9.0 if d < 5000 else 12.0; x = [t + .3, t + .3 + n, d]
        if O and x[0] <= O[-1][1] + .8: O[-1] = [O[-1][0], min(max(O[-1][1], x[1]), O[-1][0] + 15), max(O[-1][2], d)]
        else: O.append(x)
    return O


def force(S, b, items, cov, others, keep=()):
    """某一段時間一定是誰：在那裡切一刀進來、時間到再切回去. S＝[(第幾秒, 誰)]；items＝[(誰, 起, 迄)]（重要的先）；cov(誰, 起, 迄) 有沒有畫面；others＝可以接手的；keep＝前後同一支也不要併起來的那幾刀."""
    S = [tuple(s[:2]) for s in S]; done = []; a = S[0][0]
    for k, p, q in items:
        p, q = max(a, p), min(b, q); T = [s[0] for s in S]
        for x in T:
            if abs(x - p) < .5: p = x
        for x in T + [b]:
            if -.7 < x - q < 1.4 and x > p + 1: q = x; break
        if q - p < 1.2 or not cov(k, p, q) or any(p < y - .05 and q > x + .05 for x, y in done): continue
        r = [s for s in S if s[0] <= q + .02][-1]; nx = next((s for s in S if s[0] > q + .02), None); S = [s for s in S if s[0] < p - .02] + [(p, k)] + [s for s in S if s[0] > q + .02]
        if q < b - .3:
            e = nx[0] if nx else b; w = r[1]
            if w == k or not cov(w, q, e): w = next((x for x in others if x != k and cov(x, q, e) and not (nx and nx[1] == x)), next((x for x in others if x != k and cov(x, q, e)), None))
            if w is not None: S = sorted(S + [(q, w)])
        done.append((p, q))
    O = []
    for s in sorted(S):
        if O and O[-1][1] == s[1] and not any(abs(s[0] - x) < .02 or abs(s[0] - y) < .02 for x, y in done) and not any(abs(s[0] - x) < .02 for x in keep): continue
        O.append((round(s[0], 3), s[1]))
    return O
