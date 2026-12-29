"""🎤 動態歌詞（V1.6.40）：一句歌詞 → 每一個字放哪裡、多大、什麼時候出來、怎麼出來. 只有數學；頁面預覽（canvas）和輸出（ASS）吃同一份，看到的就是輸出的.

使用者 12/28 01:52：「直的歌詞先下來，大大的字，然後橫的歌詞小小的字，重點字會變很大…跳動字幕、炫炮的那種」「柔邊、虛化、羽化、動感歌詞」「你給我一大堆也沒關係，編號，我再挑」.
畫面 1080×1920. 一個字＝[開始秒, 結束秒, 字, 中心 x, 中心 y, 字多大(px), 顏色, 怎麼進, 怎麼出, 轉幾度, 邊(0 黑邊 1 柔邊 2 霓虹 3 沒有), 幾秒變色(0＝不變), 變成什麼色].
"""
import random, re

STY = (('不要字幕', 0), ('彩色掃過', 0), ('粗體大字', 0), ('小字一行', 0), ('跳字', 1), ('一字一字打', 1), ('柔邊白字', 1), ('虛化浮現', 1), ('重點字放大', 1), ('直橫混排', 1), ('兩邊直排', 1), ('一次一個大字', 1), ('霓虹', 1), ('波浪', 1), ('散開貼紙', 1), ('左右飛入', 1), ('每句不同', 1), ('整句淡入、重點字變色', 1), ('重點字大一點點', 1), ('輕輕浮上來', 1))      # 前四種是原本的
COL = (('白＋粉', '#ffffff', '#ff7ac6'), ('白＋黃', '#ffffff', '#ffd833'), ('白＋藍', '#ffffff', '#4dc9ff'), ('奶油＋橘', '#fff3dc', '#ff8a3d'), ('全白', '#ffffff', '#ffffff'), ('紫＋綠', '#d9c8ff', '#7bf0a8'))
FONT = (('正黑', 'Microsoft JhengHei'), ('楷體', 'DFKai-SB'), ('明體', 'PMingLiU'), ('雅黑', 'Microsoft YaHei'))
IN = {'pop': .20, 'fade': .25, 'up': .26, 'drop': .30, 'blur': .38, 'left': .30, 'right': .30, 'zoom': .22, 'type': 0.0}
OUT = {'fade': .18, 'blur': .28, 'none': 0.0}
MIX = (8, 9, 10, 4, 14, 7, 11)
LATN = re.compile(r"[A-Za-z']")


def wid(u):
    """這個字多寬（字的大小＝1）."""
    return max(.5, sum(.56 if ord(c) < 0x2e80 else 1.0 for c in u))


def rows(U, mx):
    """一句分成幾行：每行不超過 mx 個字寬. → [[第幾個字…]…]."""
    W = [wid(u) + (.28 if LATN.match(u) else 0) for u in U]; n = sum(W); k = max(1, int(-(-n // mx))); aim = n / k; O = [[]]; s = 0.0
    for i, w in enumerate(W):
        if O[-1] and s + w > mx + .01 or O[-1] and len(O) < k and s + w / 2 > aim: O.append([]); s = 0.0
        O[-1].append(i); s += w
    return O


def keyw(U, T, b):
    """重點字是哪一個：唱最久的那個字（英文字看整個）."""
    D = [(T[i + 1] if i + 1 < len(T) else b) - T[i] for i in range(len(U))]; return max(range(len(U)), key=lambda i: min(2.5, D[i]) + .02 * i) if U else 0


def lay(L, st, col=0, size=1.0, ypos=None, face=(.4, .36), seed=0, amt=1.0, key=1):
    """L＝[[開始, 結束, [字], [每個字開始], 第幾句]] → 全部的字. face＝臉在畫面的哪裡（字不要擋到臉，直的放臉的另一邊）.
    amt＝動得多大（1＝原本的、0＝幾乎不動；使用者 12/30：「有點太誇張了，能不能有一些選項可以收斂」）；key＝重點字、唱過的字要不要變色."""
    O = []; c1, c2 = COL[int(col) % len(COL)][1:]; c2 = c2 if key else c1; am = max(0.0, min(1.0, float(amt))); tame = lambda big, sm: sm + (big - sm) * (.25 + .75 * am) if am < 1 else big; Y = 1920 * (ypos if ypos is not None else .76); side = 1 if face[0] <= .5 else -1
    for n, (a, b, U, T, i_) in enumerate(L):
        if not U: continue
        pv = L[n - 1][1] if n else -9e9; nx = L[n + 1][3][0] if n + 1 < len(L) else 9e9; a0 = max(pv + .02, a - .12); e = max(b, min(b + .9, nx - .12)); r = random.Random(f'{seed}:{i_}'); s = st if st != 16 else MIX[(n + seed) % len(MIX)]; em = 102 * size; T = [min(t, e - .15) for t in T]
        def line(R, y, em, f, x0=None):
            """一行橫的，置中. f(第幾個字, x, y, 大小)."""
            w = [wid(U[i]) + (.28 if LATN.match(U[i]) else 0) for i in R]; k = min(1.0, 980 / max(1.0, sum(w) * em)); em *= k; x = (540 if x0 is None else x0) - sum(w) * em / 2
            for i, q in zip(R, w): f(i, x + q * em / 2, y, em); x += q * em
        def block(em, mx, f, lh=1.22, y=None):
            G = rows(U, mx); y0 = (Y if y is None else y) - (len(G) - 1) * em * lh / 2; y0 = max(120, min(1800 - (len(G) - 1) * em * lh, y0))
            for j, R in enumerate(G): line(R, y0 + j * em * lh, em, f)
        add = lambda t, u, x, y, em, c, i, o='fade', rot=0, ed=1, th=0, cc='': O.append([round(t, 3), round(e, 3), u, round(x, 1), round(y, 1), round(em, 1), c, i, o, round(rot, 1), ed, round(th, 3), cc])
        if s == 4: block(em * 1.12, 8, lambda i, x, y, z: add(T[i] - .05, U[i], x, y, z, c2 if i % 4 == 3 else c1, 'pop', 'fade', 0, 0))
        elif s == 5: block(em, 9, lambda i, x, y, z: add(T[i], U[i], x, y, z, c1, 'type', 'fade'))
        elif s == 6: block(em, 9, lambda i, x, y, z: add(a0, U[i], x, y, z, c1, 'fade', 'fade', 0, 1, T[i], c2))
        elif s == 7: block(em * 1.05, 8, lambda i, x, y, z: add(T[i] - .16, U[i], x, y, z, c1, 'blur', 'blur'))
        elif s == 8:                                                             # 重點字放大：前面小、中間很大、後面小
            k = keyw(U, T, b); P_ = [list(range(0, k)), [k], list(range(k + 1, len(U)))]; big = tame(min(330.0, 940 / wid(U[k])) * min(1.15, size), em * 1.05); sm = em * 1.0; H = [(sm * 1.25) * len(rows([U[i] for i in P], 9)) if P else 0 for P in P_]; y = max(150 + H[0], min(1780 - H[2] - big * .5, Y - 60 + (H[0] - H[2]) / 2))
            for P, dy in ((P_[0], -1), (P_[2], 1)):
                if not P: continue
                G = rows([U[i] for i in P], 9)
                for j, R in enumerate(G): q = y + dy * big * .58 + (dy * (j + .5) if dy > 0 else -(len(G) - j - .5)) * sm * 1.2; line([P[i] for i in R], q, sm, lambda i, x, y_, z: add(T[i] - .08, U[i], x, y_, z, c1, 'up'))
            add(T[k] - .06, U[k], 540, y, big, c2, 'zoom', 'fade', r.choice((-4, 0, 3)) * am, 0)
        elif s == 9:                                                             # 直橫混排：前半句直的大字一個一個掉下來，後半句橫的小字
            m = max(1, min(6, (len(U) + 1) // 2)); m = next((i + 1 for i in range(min(m, len(U)) - 1, -1, -1) if not LATN.match(U[i])), 0); V = list(range(m)); H_ = list(range(m, len(U))); z = tame(min(210.0, 1150 / max(1, len(V))) * min(1.15, size), em * 1.05); sd = side if n % 2 == 0 else -side; x = 540 + sd * (540 - z * .72); y0 = max(150 + z / 2, min(1780 - z * 1.04 * len(V), 960 - z * 1.04 * (len(V) - 1) / 2 + 180))
            for q, i in enumerate(V): add(T[i] - .08, U[i], x, y0 + q * z * 1.04, z, c2 if q == 0 else c1, 'drop', 'fade', 0, 0)
            if H_:
                G = rows([U[i] for i in H_], max(3, 6 if z < 170 else 5)); s2 = em * 1.02; w = 1080 - z * 1.45 - 60; cx = 540 - sd * (z * 1.45) / 2; yb = y0 + z * 1.04 * (len(V) - 1) - (len(G) - 1) * s2 * 1.25
                for j, R in enumerate(G):
                    Q = [H_[i] for i in R]; ww = sum(wid(U[i]) + (.28 if LATN.match(U[i]) else 0) for i in Q); line(Q, yb + j * s2 * 1.25, min(s2, w / max(1.0, ww)), lambda i, x, y_, z_: add(T[i] - .06, U[i], x, y_, z_, c1, 'left' if sd < 0 else 'right'), cx)
        elif s == 10:                                                            # 兩邊直排
            K = max(1, -(-len(U) // 8)); z = min(118.0, 1250 / max(1, -(-len(U) // K))) * size; sd = side if n % 2 == 0 else -side; per = -(-len(U) // K)
            for i, u in enumerate(U): q, w = i // per, i % per; x = 540 + sd * (540 - z * .85 - (q if sd < 0 else (K - 1 - q)) * z * 1.15) if K > 1 else 540 + sd * (540 - z * .85); k = min(1.0, 1.0 / wid(u)) if wid(u) > 1.2 else 1; add(T[i] - .1, u, x, 330 + w * z * 1.1, z * k, c1, 'fade', 'fade', 0, 1, T[i] + .02, c2)
        elif s == 11:                                                            # 一次一個大字
            for i, u in enumerate(U): O.append([round(T[i] - .04, 3), round(T[i + 1] - .04 if i + 1 < len(U) else e, 3), u, 540, round(Y - 40, 1), round(tame(min(430.0, 960 / wid(u)) * min(1.2, size), em * 1.3), 1), (c1, c2)[i % 2], 'zoom', 'none', 0, 0, 0, ''])
        elif s == 12: block(em * 1.06, 8, lambda i, x, y, z: add(a0, U[i], x, y, z, c1, 'fade', 'fade', 0, 2, T[i], c2))
        elif s == 13: block(em * 1.05, 8, lambda i, x, y, z: add(a0 + .05 * i, U[i], x, y + (14 if i % 2 else -14) * am, z, c1, 'up', 'fade', 0, 1, T[i], c2))
        elif s == 14: block(em * 1.22, 6, lambda i, x, y, z: add(T[i] - .08, U[i], x + r.uniform(-14, 14) * am, y + r.uniform(-34, 34) * am, z * (1 + (r.uniform(.78, 1.5) - 1) * am), r.choice((c1, c1, c2)), r.choice(('pop', 'zoom', 'drop')), 'fade', r.uniform(-16, 16) * am, 0), 1.22 + .28 * am)
        elif s == 15: block(em * 1.05, 8, lambda i, x, y, z: add(T[i] - .1, U[i], x, y, z, c2 if i == keyw(U, T, b) else c1, 'left' if i % 2 else 'right', 'fade', 0, 1))
        elif s == 17: k = keyw(U, T, b); block(em, 9, lambda i, x, y, z: add(a0, U[i], x, y, z, c1, 'fade', 'fade', 0, 1, T[i] if i == k else 0, c2 if i == k else ''))
        elif s == 18: k = keyw(U, T, b); block(em, 8.4, lambda i, x, y, z: add(T[i] - .08, U[i], x, y, z * (1.22 if i == k and wid(U[i]) <= 1.2 else 1), c2 if i == k else c1, 'fade', 'fade', 0, 1))
        elif s == 19: block(em, 9, lambda i, x, y, z: add(T[i] - .12, U[i], x, y, z, c1, 'up', 'fade', 0, 1, T[i] + .05, c2))
    return [q for q in O if q[1] - q[0] > .04]
