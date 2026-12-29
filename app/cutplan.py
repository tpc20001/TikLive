"""✂ 剪輯怎麼切、每一格怎麼擺（V1.6.27，唱歌剪輯和跳舞實驗室共用）. 只有數學：吃工人看好的「臉在哪、關節在哪」，算出切的時間和放大移動多少. 不碰檔案、不碰網路.

使用者 12/26：「過五秒切換，像突然換裝…不要以前威力導演那種」→ 直接切，切的那一下：臉在同一個位置、姿勢最像、落在拍子上，只有衣服和背景換掉.
座標：輸出畫面寬高都當 1；look＝工人回的（fps、w、h、P＝每一格 17 個關節 [x,y,信心]×17，0～1000／0～100）；crop＝原片的 [左, 上, 寬, 高]（0～1）.
"""
import copy, math, random

NOSE, EL, ER, SL, SR, HL, HR = 0, 1, 2, 5, 6, 11, 12
JW = {0: .8, 1: .4, 2: .4, 5: 1., 6: 1., 7: 1., 8: 1., 9: .8, 10: .8, 11: .7, 12: .7, 13: .5, 14: .5, 15: .3, 16: .3}      # 比姿勢的時候哪個關節比較重要
ZMAX, ZTOP = 1.6, 1.9                                                            # 兩段的人差到要放大 1.6 倍以上：不互相切；留移動空間以後最多放大到 1.9


def geo(lk, tw, th):
    """原片補滿輸出框以後，左右、上下各多出多少 → (Ex, Ey)：半寬、半高（輸出框＝0.5）."""
    s = max(tw / lk['w'], th / lk['h']); return lk['w'] * s / tw / 2, lk['h'] * s / th / 2


FLIP = (0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15)


def mirror(lk):
    """左右翻過來（鏡像的影片、或你按了「左右翻」）：位置翻、左右手也對調."""
    return dict(lk, P=[r and [v for i in FLIP for v in (1000 - r[3 * i], r[3 * i + 1], r[3 * i + 2])] for r in lk.get('P') or []])


_BC = {}


def body(lk, tw=1080, th=1920):
    """（記住算過的：同一份「關節在哪」不重算，按一下就不用等）."""
    P = lk.get('P') or []; q = (id(P), len(P), tw, th); z = _BC.get(q)
    if z and z[0] is P: return z[1]
    if len(_BC) > 60: _BC.clear()
    _BC[q] = (P, _body(lk, tw, th)); return _BC[q][1]


def _body(lk, tw=1080, th=1920):
    """每一格 → {f 臉, s 這個人大概多高（輸出框的高＝1）, j 關節（以肩膀中間為 0、除以身高）} 或 None."""
    Ex, Ey = geo(lk, tw, th); ar = tw / th; O = []
    for r in lk.get('P') or []:
        if not r: O.append(None); continue
        P = {i: ((r[3 * i] / 1000 - .5) * 2 * Ex + .5, (r[3 * i + 1] / 1000 - .5) * 2 * Ey + .5) for i in range(17) if r[3 * i + 2] >= 30}; d = lambda a, b: math.hypot((a[0] - b[0]) * ar, a[1] - b[1])
        F = [P[i] for i in (NOSE, EL, ER) if i in P]
        if not F or SL not in P or SR not in P: O.append(None); continue
        f = (sum(p[0] for p in F) / len(F), sum(p[1] for p in F) / len(F)); m = ((P[SL][0] + P[SR][0]) / 2, (P[SL][1] + P[SR][1]) / 2); E = [d(P[SL], P[SR]) / .26]
        if NOSE in P: E.append(d(P[NOSE], m) / .16)
        if HL in P and HR in P: E.append(d(m, ((P[HL][0] + P[HR][0]) / 2, (P[HL][1] + P[HR][1]) / 2)) / .30)
        E.sort(); s = E[len(E) // 2] if len(E) % 2 else (E[len(E) // 2 - 1] + E[len(E) // 2]) / 2
        if s < .05: O.append(None); continue
        O.append({'f': f, 's': s, 'j': {i: ((p[0] - m[0]) * ar / s, (p[1] - m[1]) / s) for i, p in P.items()}})
    return O


def med(L): L = sorted(L); return L[len(L) // 2] if L else 0.0


class Clip:
    """一段：在歌的第幾秒到第幾秒有畫面、那時候臉在哪、姿勢是什麼."""
    def __init__(s, k, o, d, lk, tw=1080, th=1920):
        s.d = d; s.k, s.o, s.a, s.b, s.lk = k, o, o, o + d, lk if lk and lk.get('w') else None; s.B = body(s.lk, tw, th) if s.lk and s.lk.get('P') else []      # V1.6.56 臉還沒找好也要記得影片多寬多高：不然換一種格子的時候整個畫面硬塞進去，人會被壓扁
        g = [b for b in s.B if b]
        s.ok = len(g) >= max(4, .25 * len(s.B)); s.fps = float((lk or {}).get('fps') or 1); s.E = geo(lk, tw, th) if lk and lk.get('w') else (.5, .5); s.S = med([b['s'] for b in g]) if s.ok else 0; s.F = (med([b['f'][0] for b in g]), med([b['f'][1] for b in g])) if s.ok else (.5, .35); s.z = 1.0; s.near = 0; s.far = 0; s.c = {}
        s.m0 = tuple(med([abs(b['f'][i] - s.F[i]) for b in g]) * 1.8 for i in (0, 1)) if s.ok else (0, 0); s.m = tuple(min(.09, q) for q in s.m0)      # 臉平常左右、上下晃多少

    def at(s, t, w=.45):
        """歌的第 t 秒：那一刻的人（前後各找一格，中間照比例）. 沒看到人 → None."""
        i = round(t, 2)
        if i in s.c: return s.c[i]
        x = (t - s.o) * s.fps; n = len(s.B); lo = next((q for q in range(int(math.floor(x)), int(math.floor(x - w * s.fps)) - 1, -1) if 0 <= q < n and s.B[q]), None); hi = next((q for q in range(int(math.floor(x)) + 1, int(math.ceil(x + w * s.fps)) + 1) if 0 <= q < n and s.B[q]), None); r = None
        if lo is not None and hi is not None:
            a, b, u = s.B[lo], s.B[hi], (x - lo) / (hi - lo); m = lambda p, q: (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u); r = {'f': m(a['f'], b['f']), 's': a['s'] + (b['s'] - a['s']) * u, 'j': {i_: m(a['j'][i_], b['j'][i_]) for i_ in a['j'] if i_ in b['j']}}
        elif lo is not None or hi is not None: r = s.B[lo if lo is not None else hi]
        s.c[i] = r; return r


def fit(c, w, h):
    """V1.6.61 同一段放進別種大小的格子：用算好的換算（以前每一種大小都把整首重算一次，又慢又吃記憶體）. 數字跟重新算一樣."""
    d = copy.copy(c); d.z = 1.0; d.near = d.far = 0
    if not c.lk: return d
    d.E = E = geo(c.lk, w, h); rx, ry = E[0] / c.E[0], E[1] / c.E[1]; f = lambda p: ((p[0] - .5) * rx + .5, (p[1] - .5) * ry + .5)
    if c.ok: d.S = c.S * ry; d.F = f(c.F); d.m = tuple(min(.09, m_ * r) for m_, r in zip(c.m0, (rx, ry)))
    def at(t, w_=.45): b = c.at(t, w_); return b and {'f': f(b['f']), 's': b['s'] * ry, 'j': b['j']}
    d.at = at; return d


def zneed(F, T, E):
    """臉在 F、想放到 T，不露出黑邊至少要放大多少."""
    z = 1.0
    for i in (0, 1): z = max(z, T[i] / max(.02, F[i] - .5 + E[i]), (1 - T[i]) / max(.02, .5 + E[i] - F[i]))
    return z


def frame(C, main, zmax=ZMAX, cy=.33, room=0, use=()):
    """這幾段要放大多少，人才會一樣大；臉放在畫面的哪裡大家都做得到. 直接寫在 Clip 上，回 (臉的位置, 能互相切的那幾段)."""
    L = [c for c in C if c.ok]
    if not L: return (.5, cy), [c.k for c in C]
    best = None
    for g in {c.S for c in L}:
        inn = [c for c in L if g / c.S <= zmax and c.S / g <= 1.15 or c.k in use]; v = (len(inn), int(any(c.k == main for c in inn)), -g)
        if best is None or v > best[0]: best = (v, g, inn)
    _v, G, inn = best
    for c in L: c.z = max(1.0, min(zmax, G / c.S)); c.near = int(c.S / G > 1.15); c.far = int(G / c.S > zmax)
    P = [(.5 + .02 * i, .20 + .02 * j) for i in range(-8, 9) for j in range(0, 16)]
    def cost(T): return sum(max(0.0, zneed(c.F, T, c.E) / c.z - 1) for c in inn) * 4 + abs(T[0] - .5) * .8 + abs(T[1] - cy) * .8
    T = min(P, key=cost); mv = [max(x) for x in zip(*[tuple(q * c.z for q in c.m) for c in inn])] if room else (0, 0); R = [(T[0] + i * mv[0], T[1] + j * mv[1]) for i in (-1, 1) for j in (-1, 1)]      # room＝留一點空間：她左右晃的時候，下一段的臉也移得到那裡
    m = min(1.3, max([1.0] + [zneed(c.F, t, c.E) / c.z for c in inn for t in R]))  # 有一段移過去會露黑邊 → 大家一起再放大一點點
    for c in L: c.z = max(1.0, min(ZTOP if room else zmax, c.z * m))
    return T, [c.k for c in inn] + [c.k for c in C if not c.ok]


def crop(c, F, T, z):
    """臉在 F、要放到 T、放大 z → 原片要切的那一塊 [x, y, w, h]（0～1），和臉實際會在哪."""
    q = [];
    for i in (0, 1): lo, hi = .5 - c.E[i] + .5 / z, .5 + c.E[i] - .5 / z; q.append(max(lo, min(hi, F[i] - (T[i] - .5) / z)))
    return [round((q[0] - .5 / z - .5 + c.E[0]) / (2 * c.E[0]), 4), round((q[1] - .5 / z - .5 + c.E[1]) / (2 * c.E[1]), 4), round(1 / z / (2 * c.E[0]), 4), round(1 / z / (2 * c.E[1]), 4)], ((F[0] - q[0]) * z + .5, (F[1] - q[1]) * z + .5)


def pos(c, F, r):
    """用切好的那一塊看：臉在輸出畫面的哪裡."""
    x = (F[0] - .5 + c.E[0]) / (2 * c.E[0]); y = (F[1] - .5 + c.E[1]) / (2 * c.E[1]); return (x - r[0]) / r[2], (y - r[1]) / r[3]


def unlike(a, b, za=1.0, zb=1.0):
    """兩個人的姿勢差多少：0 一模一樣、1 完全不像. 看不到人的當成不像."""
    if not a or not b: return 1.0
    n = w = 0.0
    for i, q in JW.items():
        if i in a['j'] and i in b['j']: n += q * math.hypot(a['j'][i][0] - b['j'][i][0], a['j'][i][1] - b['j'][i][1]); w += q
    if w < 2.0: return .8
    return min(1.0, .8 * min(1.0, n / w / .16) + .2 * min(1.0, abs(math.log(max(1e-3, a['s'] * za / (b['s'] * zb)))) / .3))


def lean(c, d, t):
    """這一刻兩個人是不是晃到同一邊：各自離自己平常的位置多遠，差多少（0～1）. 搖到同一邊的時候切最順."""
    p, q = c.at(t), d.at(t + .08)
    if not p or not q: return .5
    return min(1.0, math.hypot((p['f'][0] - c.F[0]) * c.z - (q['f'][0] - d.F[0]) * d.z, (p['f'][1] - c.F[1]) * c.z - (q['f'][1] - d.F[1]) * d.z) / .15)


def points(a, b, bt, cut, ly=()):
    """可以切的時間，和兩刀之間可以隔多久：[(時間們, 最短, 最長, 想要多長)]（一組＝一種拍子的起點，都試試看）."""
    B = [t for t in bt if a + 1.0 < t < b - 1.2]
    if cut[:4] == 'line' and len(ly) >= 3: T = [t for t in ly if a + 1.5 < t < b - 1.5]; return [(T, 1.6, 14.0, 4.0)]
    if len(B) < 8: T = [a + .5 * i for i in range(2, int((b - a - 1.2) / .5) + 1)]; return [(T, 3.4, 7.6, 5.0)] if cut not in ('beat4', 'beat16') else [(T, 1.6, 3.4, 2.4)] if cut == 'beat4' else [(T, 6.0, 12.0, 8.0)]
    iv = med([q - p for p, q in zip(B, B[1:])])
    if cut in ('beat4', 'beat8', 'beat16'): n = int(cut[4:]); return [(B[p::n], n * iv * .8, n * iv * 2.3, n * iv) for p in range(n)] if len(B) > n * 2 else [(B, n * iv * .6, n * iv * 2.3, n * iv)]
    return [(B, 3.4, 7.6, 5.0)]


def plan(C, main, a, b, bt=(), cut='s5', seed=0, ly=(), first=5.0, lock=(), use=(), order=()):
    """→ {S:[[開始秒, 哪一段, 切的那一塊, 這一刀多像 0～100]], T 臉的位置, use 能切的}. lock＝[(開始, 結束, 哪一段)]：你鎖住的，照你的. order＝照這個順序輪流（例如照日期）；沒給＝挑最像的，最後盡量回到第一段（重複播的時候接得起來）."""
    T0, pool = frame(C, main, room=1, use=use); M = {c.k: c for c in C}; K = [k for k in pool if k in M]; K = K if len(K) >= 2 else [c.k for c in C]; ld = next((k for k in order if k in K and M[k].a <= a + .03), None) if order else main; main = ld if ld else main; main = next((k for k in sorted(K, key=lambda k: M[k].a) if M[k].a <= a + .03), main) if main in M and M[main].a > a + .03 else main; K = [main] + [k for k in K if k != main] if main in M else K; O_ = [k for k in order if k in K]; ix = {k: i for i, k in enumerate(O_)}; sq = lambda i, k: 0.0 if len(O_) < 2 or i not in ix or k not in ix else 1.1 * ((ix[k] - ix[i]) % len(O_) - 1); bg = {}
    un = lambda t, i, j: bg[(t, i, j)] if (t, i, j) in bg else bg.setdefault((t, i, j), .7 * unlike(M[i].at(t), M[j].at(t), M[i].z, M[j].z) + .3 * lean(M[i], M[j], t) if M[i].ok and M[j].ok else .55); best = None; rn = random.Random(seed); nz = {}
    def noise(t, k): return 0.0 if not seed else nz.setdefault((t, k), rn.random() * .55)
    cov = lambda k, p, q: M[k].a <= p + .03 and M[k].b >= q - .03
    def forced(k, p, q): return any(l[2] != k and min(q, l[1]) - max(p, l[0]) > .25 for l in lock)      # 這段時間你鎖成別段了
    edge = [t for l in lock for t in l[:2] if a + .3 < t < b - .3]; brk = lambda p, q: any(p + .05 < t < q - .05 for t in edge)      # 鎖住的那一格，頭尾一定是一刀
    for T, mn, mx, want in points(a, b, bt, cut, ly):
        for l in lock: T = sorted(set([t for t in T if not l[0] + .25 < t < l[1] - .25] + [t for t in (l[0], l[1]) if a + .3 < t < b - .3]))      # 鎖住的那一格中間不切、頭尾一定切
        bias = {k: 0.0 for k in K}; keep = None; pn = .35 if cut.startswith('beat') else .5; rw = .35      # rw：每切一刀先加分，不然算出來會越切越少
        for it in range(7):                                                      # 跑幾次：出現太多次的扣一點，大家輪得到
            D = [{} for _ in T]; end = (1e9, None)
            for n, t in enumerate(T):
                L = t - a; lk0 = any(abs(l[0] - a) < .3 or l[0] < t < l[1] + .1 for l in lock)
                for k in K:                                                       # 第一刀
                    if k == main or not cov(main, a, t) or forced(main, a, t) or brk(a, t): continue
                    if (first * .75 <= L <= first * 1.7 or lk0) and L >= .3: v = .25 * abs(L - first) / first + un(t, main, k) - rw + bias[k] + noise(t, k); (D[n].get(k) or (1e9,))[0] > v and D[n].__setitem__(k, (v, None, main))
                for m in range(n - 1, -1, -1):
                    L = t - T[m]
                    if L > mx + .05: break
                    if L < mn - .05 and not any(abs(l[0] - T[m]) < .05 or abs(l[1] - t) < .05 or abs(l[0] - t) < .05 or abs(l[1] - T[m]) < .05 for l in lock): continue
                    if brk(T[m], t): break
                    pl = pn * abs(L - want) / want - rw
                    for i, (vi, _p, _q) in D[m].items():
                        if not cov(i, T[m], t) or forced(i, T[m], t): continue
                        q2 = q3 = None
                        if len(K) >= 3:                                           # 剛剛才出現過的先不要（不然兩段一直換來換去，別的都沒上場）
                            q2 = _q
                            if len(K) >= 4 and _p is not None and _q in D[_p]: q3 = D[_p][_q][2]
                        for k in K:
                            if k == i: continue
                            v = vi + pl + un(t, i, k) + bias[k] + noise(t, k) + (sq(i, k) if O_ else .34 if k == q2 else .17 if k == q3 else 0.0)
                            if (D[n].get(k) or (1e9,))[0] > v: D[n][k] = (v, m, i)
            for n, t in enumerate(T):
                L = b - t
                if L > mx * 1.35 or L < min(1.2, mn * .6) or brk(t, b): continue
                for k, (v, _m, _i) in D[n].items():
                    v2 = v + pn * abs(L - want) / want + (.12 if k != main and not O_ else 0.0)
                    if cov(k, t, b) and not forced(k, t, b) and v2 < end[0]: end = (v2, (n, k))
            if end[1] is None: break
            S = []; n, k = end[1]
            while n is not None: v, m, i = D[n][k]; S.append((T[n], k)); n, k = m, i
            S.append((a, main)); S.reverse(); U = {k: 0.0 for k in K}
            for n, (t, k) in enumerate(S): U[k] += (S[n + 1][0] if n + 1 < len(S) else b) - t
            raw = sum(un(S[n][0], S[n - 1][1], S[n][1]) for n in range(1, len(S))) / max(1, len(S) - 1); av = [max(.1, sum(max(0.0, min(M[k].b, b) - max(M[k].a, a)) for _ in (0,))) for k in K]; tg = share(K, av, b - a) if any(getattr(M[k], 'eq', 0) for k in K) else {k: (b - a) * q / sum(av) for k, q in zip(K, av)}; W_ = {k: tg[k] * float(getattr(M[k], 'wt', 1) or 1) for k in K}; q_ = sum(tg.values()) / max(1e-6, sum(W_.values())); tg = {k: v * q_ for k, v in W_.items()} if any(getattr(M[k], 'wt', 1) != 1 for k in K) else tg; miss = sum(1 for k in K if U[k] <= 0 and tg[k] > want * .5); sp = sum(abs(U[k] - tg[k]) for k in K) / max(1.0, b - a)
            sc = raw + .6 * miss + .5 * sp
            if keep is None or sc < keep[0]: keep = (sc, S)
            for k in K: bias[k] += .28 * (U[k] - tg[k]) / max(want, tg[k])
        if keep and (best is None or keep[0] < best[0]): best = keep
    if not best: best = (9, simple(C, main, a, b, bt, cut))
    return {'S': place(M, best[1], T0, b, un), 'T': [round(v, 3) for v in T0], 'use': K, 'sc': round(best[0], 3)}


def share(K, av, D):
    """V1.6.51 有設出場區間的（使用者 12/29：「後半段的分配也儘量讓他在整支影片多一點，平均分配」）：每一支在整支影片裡一樣多；只出來一小截的，最多佔那一截的七成，剩的給別人."""
    O = {}; L = sorted(zip(av, K)); left = D
    for i, (q, k) in enumerate(L): O[k] = min(.7 * q if len(L) > 1 else q, left / (len(L) - i)); left -= O[k]
    if left > .01: s = sum(av); O = {k: O[k] + left * q / s for q, k in L}
    return O


def place(M, S, T0, b, un=None):
    """排好的每一段：算切哪一塊. 每一刀都讓新的臉落在舊的臉那裡（往正中間慢慢拉回來，才不會越切越偏）."""
    O = []; pv = None
    for n, (t, k) in enumerate(S):
        if n and S[n - 1][1] == k and O: O.append([round(t, 3), k, O[-1][2], 100]); continue      # V1.6.61 半句換場：這一支沒換，畫面不要跳
        c = M[k]; e = S[n + 1][0] if n + 1 < len(S) else b; F = (c.at(min(t + .08, e)) or {}).get('f') or c.F if c.ok else c.F; T = T0; z = c.z
        if pv is not None and c.ok:
            q, r = pv; G = q.at(t)
            if G and q.ok:
                T = pos(q, G['f'], r); w = .12 + .6 * max(0.0, max(abs(T[0] - T0[0]), abs(T[1] - T0[1])) - .12); w = min(.6, w); T = (T[0] + w * (T0[0] - T[0]), T[1] + w * (T0[1] - T[1])); T = (max(.18, min(.82, T[0])), max(.12, min(.6, T[1]))); H = c.at(t + .08)
                if H: zq = 1 / r[2] / (2 * q.E[0]); z = max(1.0, min(ZTOP, z * max(.88, min(1.14, math.sqrt(G['s'] * zq / max(1e-3, H['s'] * z))))))
        elif c.ok and n == 0: m = [x['f'] for x in (c.at(t + .5 * i) for i in range(int(max(1, (e - t) / .5)))) if x]; F = (med([p[0] for p in m]), med([p[1] for p in m])) if m else c.F
        r, _t = crop(c, F, T, z) if c.ok else ([round(.5 - .25 / c.E[0], 4), round(.5 - .25 / c.E[1], 4), round(.5 / c.E[0], 4), round(.5 / c.E[1], 4)], None); O.append([round(t, 3), k, r, 100 if not n else int(round(100 * (1 - (un(t, S[n - 1][1], k) if un else .5))))]); pv = (c, r)
    return O


def simple(C, main, a, b, bt, cut):
    """排不出來（重疊太少）的時候：照時間一段換一段，有畫面就好."""
    M = {c.k: c for c in C}; K = list(M); w = {'beat4': 2.4, 'beat16': 8.0}.get(cut, 5.0); T = [a + w * i for i in range(1, int((b - a) / w) + 1) if a + w * i < b - 1.0]; T = sorted({min(bt, key=lambda t: abs(t - x)) for x in T} if len(bt) >= 8 else T); T = [t for t in T if a + 1 < t < b - 1]; m = main if main in M and M[main].a <= a + .03 else next((k for k in K if M[k].a <= a + .03), K[0]); O = [(a, m)]; use = {k: 0 for k in K}; use[m] = 1
    for i, t in enumerate(T):
        e = T[i + 1] if i + 1 < len(T) else b; c = [k for k in K if k != O[-1][1] and M[k].a <= t + .03 and M[k].b >= e - .03]
        if c: k = min(c, key=lambda k: (use[k], K.index(k))); use[k] += 1; O.append((t, k))
    return O


# ---------------- 照動作對齊（V1.6.37 跳舞）----------------
# 使用者 12/27 23:31：「有時候是那個場次的聲音會比較快…左右搖擺，搖到最左邊要回來的那一剎那…舉手舉到最高的那個點，去抓…通常不會差到一秒，大概差了 0.3 秒」
MHZ = 15.0                                                                       # 每秒看幾點（不到一格的部分用弧線估）
MCH = [(9, 1, 1.0), (10, 1, 1.0), (9, 0, .9), (10, 0, .9), (7, 1, .8), (8, 1, .8), (7, 0, .7), (8, 0, .7), (13, 1, .7), (14, 1, .7), (13, 0, .5), (14, 0, .5), (11, 0, .6), (12, 0, .6)]      # 手腕、手肘、膝蓋、屁股：左右 0、上下 1


def curves(c, a, b):
    """歌的第 a～b 秒，每個關節怎麼動：[[值或 None]]，已經拿掉「平常在哪」（前後各 1 秒的平均），只剩動的部分. 最後兩條是整個人左右搖、上下動."""
    n = int((b - a) * MHZ) + 1; ar = 1080 / 1920; Q = [c.at(a + i / MHZ, .2) for i in range(n)]; O = []
    for i, x, w in MCH + [(-1, 0, 1.0), (-1, 1, .8)]:
        V = [None if q is None or i >= 0 and i not in q['j'] else (q['j'][i][x] if i >= 0 else q['f'][x] * (ar if x == 0 else 1) / max(.05, q['s'])) for q in Q]
        S = [0.0]; N = [0]
        for v in V: S.append(S[-1] + (v or 0.0)); N.append(N[-1] + (v is not None))
        r = int(MHZ); L = []
        for t, v in enumerate(V):
            lo, hi = max(0, t - r), min(n, t + r + 1); m = N[hi] - N[lo]; L.append(None if v is None or m < r else max(-.6, min(.6, (v - (S[hi] - S[lo]) / m))) * w)
        O.append([None if L[t] is None else sum(q for q in L[max(0, t - 1):t + 2] if q is not None) / sum(1 for q in L[max(0, t - 1):t + 2] if q is not None) for t in range(n)])
    return O


def _corr(X, Y, mx):
    """Y 往後移幾點的時候跟 X 最像 → {移幾點: 像不像 -1～1}."""
    R = {}
    for g in range(-mx, mx + 1):
        p = q = r = 0.0; m = 0
        for x, y in zip(X, Y):
            for t in range(max(0, g), min(len(x), len(y) + g)):
                u, v = x[t], y[t - g]
                if u is not None and v is not None: p += u * v; q += u * u; r += v * v; m += 1
        R[g] = p / math.sqrt(q * r) if m > 40 and q > 1e-6 and r > 1e-6 else 0.0
    return R


def peaks(X):
    """每一條的「最高點」：舉到最高、放到最低、搖到最邊要回來的那一刻 → {(哪一條, 高或低): [(第幾秒, 多大動作)]}."""
    O = {}
    for i, L in enumerate(X):
        V = [v for v in L if v is not None]
        if len(V) < 30: continue
        sd = math.sqrt(sum(v * v for v in V) / len(V)); mn = max(.05, .8 * sd)
        for s in (1, -1):
            P = []; w = int(.27 * MHZ)
            for t in range(1, len(L) - 1):
                if L[t] is None or L[t - 1] is None or L[t + 1] is None or s * L[t] < mn: continue
                if any(L[q] is not None and s * L[q] > s * L[t] for q in range(max(0, t - w), min(len(L), t + w + 1))) or L[t - 1] == L[t]: continue
                d = L[t - 1] - 2 * L[t] + L[t + 1]; P.append(((t + (.5 * (L[t - 1] - L[t + 1]) / d if abs(d) > 1e-9 else 0.0)) / MHZ, abs(L[t])))
            if P: O[(i, s)] = P
    return O


def _pairs(P, Q, lag, tol):
    """兩邊的最高點配成對（互相都是最近的那一個）→ [(A 的第幾秒, B 要往後移幾秒才剛好, 多大動作)]."""
    O = []
    for k, L in P.items():
        M = Q.get(k) or []
        for t, z in L:
            m = min(M, key=lambda x: abs(x[0] + lag - t), default=None)
            if m and abs(m[0] + lag - t) <= tol and min(L, key=lambda x: abs(x[0] - lag - m[0]))[0] == t: O.append((t, t - m[0], min(z, m[1])))
    return O


def _wmed(L):
    """[(值, 份量)] 的中間值."""
    L = sorted(L); h = sum(w for _v, w in L) / 2; s = 0.0
    for v, w in L:
        s += w
        if s >= h: return v
    return 0.0


def motion(A, B, mx=.9):
    """A 標準、B 要對的（都用聲音對好了，Clip）→ {d: B 還要往後移幾秒（負的＝往前）, sl: 每一秒再多差幾秒, t0: d 是在歌的第幾秒量的, c: 多像 0～100, n: 對到幾個動作, P: 對到的動作在第幾秒}；看不準 → None.
    整段的動作一起比（舉到最高、搖到最邊的那一刻動作最大，最算數），再分成幾小段各量一次：前面後面差得不一樣＝那一場比較快或比較慢. P＝兩邊都看得到的最高點，手動對的時候一個一個跳."""
    a, b = max(A.a, B.a), min(A.b, B.b)
    if not (A.ok and B.ok) or b - a < 5 or min(A.fps, B.fps) < 6: return None
    b = min(b, a + 75); X, Y = curves(A, a, b), curves(B, a, b); R = _corr(X, Y, int(mx * MHZ)); sc = {g: r - .12 * abs(g) / MHZ for g, r in R.items()}; g = max(sc, key=sc.get); r = R[g]      # 聲音已經對過：差越多的越要像才算
    o2 = max([sc[h] for h in sc if abs(h - g) >= .27 * MHZ and sc[h] >= sc.get(h - 1, -1) and sc[h] >= sc.get(h + 1, -1)] or [0.0])
    if r < .30 or sc[g] - o2 < .04 or abs(g) >= int(mx * MHZ): return None
    u, v, w = R.get(g - 1, r), r, R.get(g + 1, r); q = u - 2 * v + w; d = (g + (.5 * (u - w) / q if q < -1e-9 else 0.0)) / MHZ; P, Q = peaks(X), peaks(Y); sl = 0.0; t0 = (a + b) / 2
    n = min(6, int((b - a) / 6)); W = []                                         # 分成幾小段各量一次：前面後面差得不一樣＝這一場的音樂快一點／慢一點
    if n >= 3:
        h = len(X[0]) / n; w0 = max(4, int(.36 * MHZ))
        for i in range(n):
            lo, hi = int(i * h), int((i + 1) * h); g0 = int(round(d * MHZ)); Z = _corr([x[lo:hi] for x in X], [([None] * max(0, g0 - lo) + y[max(0, lo - g0):max(0, hi - g0 + w0)]) for y in Y], w0) if hi - lo > 45 else {}
            if not Z: continue
            k = max(Z, key=Z.get); r1 = Z[k]
            if r1 < .4 or abs(k) >= w0: continue
            u, w_ = Z[k - 1], Z[k + 1]; q = u - 2 * r1 + w_; W.append((((lo + hi) / 2) / MHZ, (g0 + k + (.5 * (u - w_) / q if q < -1e-9 else 0.0)) / MHZ, r1))
    if len(W) >= 3:
        S = [((y[1] - x[1]) / (y[0] - x[0]), min(x[2], y[2]) * (y[0] - x[0])) for i, x in enumerate(W) for y in W[i + 1:]]; s = _wmed(S); m = _wmed([(x[1] - s * (x[0] - (t0 - a)), x[2]) for x in W]); f = lambda s_, m_: sum(abs(x[1] - m_ - s_ * (x[0] - (t0 - a))) for x in W) / len(W)
        if .001 <= abs(s) <= .06 and abs(s) * (b - a) >= .06 and f(s, m) < .6 * f(0.0, d) and f(s, m) < .05:
            ck = [x for x in W if abs(x[1] - m - s * (x[0] - (t0 - a))) < .06]; mx_, my = sum(x[0] for x in ck) / len(ck), sum(x[1] for x in ck) / len(ck); vv = sum((x[0] - mx_) ** 2 for x in ck)
            if len(ck) >= 3 and vv > 0: sl = sum((x[0] - mx_) * (x[1] - my) for x in ck) / vv; d = my + sl * (t0 - a - mx_)
    L = _pairs(P, Q, d, .3 if not sl else .5)
    ln = [x for x in L if abs(x[1] - d - sl * (x[0] - (t0 - a))) <= .1]; T = []
    for x in sorted(ln, key=lambda x: -x[2]):
        if all(abs(x[0] - t) > .5 for t in T): T.append(x[0])
    return {'d': round(d, 4), 'sl': round(sl, 5), 't0': round(t0, 3), 'c': int(round(100 * min(1.0, r))), 'n': len(T), 'P': [round(a + t, 2) for t in sorted(T[:24])]}


# ---------------- 臉一直在中間（V1.6.39）----------------
# 使用者 12/28 01:49：「把人臉置中，每一支都是人臉置中，一直去 tracking…畫面跟著擺盪…切到下一支的時候，臉跟臉是對在一起的…會犧牲旁邊的裁切，可以接受…讓我選強度」
THZ = 10                                                                         # 每秒記幾個位置（中間照比例）


def track(C, s, T, tw=1080, th=1920):
    """每一段：畫面跟著臉走的路線. s＝強度 0～1（越強跟得越緊、放得越大）. T＝臉要在畫面的哪裡（大家同一個地方，切的時候臉就對在一起）.
    → {哪一段: {t: 歌的第幾秒開始, hz, w, h, P: [x, y, x, y…]（0～10000）}}. 先叫過 frame()：放大多少才會一樣大."""
    O = {}; L = [c for c in C if c.ok]; cap = 1.15 + .95 * s; fo = min(1.0, .25 + s); sg = max(.10, .95 - .85 * s); W = {}
    for c in L:
        n = int((c.b - c.a) * THZ) + 2; F = [c.at(c.a + i / THZ, .8) for i in range(n)]; F = [f['f'] if f else None for f in F]; g = [i for i, f in enumerate(F) if f]
        if len(g) < 3: continue
        for i in range(n):                                                       # 看不到臉的那幾格：前後連起來
            if F[i] is None:
                lo = max((q for q in g if q < i), default=None); hi = min((q for q in g if q > i), default=None)
                if lo is None or hi is None: F[i] = F[hi if lo is None else lo]
                else: u = (i - lo) / (hi - lo); F[i] = tuple(F[lo][x] + (F[hi][x] - F[lo][x]) * u for x in (0, 1))
        r = max(1, int(round(2.2 * sg * THZ))); K = [math.exp(-.5 * (q / THZ / sg) ** 2) for q in range(-r, r + 1)]; m = (med([f[0] for f in F]), med([f[1] for f in F])); G = []
        for i in range(n):                                                       # 抹平：不會跟著小抖動一直晃
            a = b = w = 0.0
            for q, k in zip(range(i - r, i + r + 1), K):
                j = min(n - 1, max(0, q)); a += F[j][0] * k; b += F[j][1] * k; w += k
            G.append((m[0] + fo * (a / w - m[0]), m[1] + fo * (b / w - m[1])))
        Z = sorted(zneed(f, T, c.E) for f in G); W[c.k] = (c, G, Z[min(n - 1, int(.96 * n))])
    if not W: return O
    mul = max(1.0, max(min(z, cap) / c.z for c, _g, z in W.values() if not c.far) if any(not c.far for c, _g, _z in W.values()) else 1.0)      # 大家一起放大一樣多：臉還是一樣大
    for k, (c, G, _z) in W.items():
        z = max(1.0, min(cap, c.z * mul)); R = [crop(c, f, T, z)[0] for f in G]; O[k] = {'t': round(c.a, 3), 'hz': THZ, 'w': R[0][2], 'h': R[0][3], 'P': [int(round(v * 10000)) for r in R for v in r[:2]]}
    return O


def home(C, main, mid=0, top=.14):
    """臉要對在哪裡：照她原本的構圖（使用者 12/28 01:54：「主播唱歌通常在左邊偏上，右邊有麥…不用一定在正中間，稍微彌補他們的位置差」）＝大家平常臉的位置的中間值；mid＝正中間."""
    L = [c for c in C if c.ok and not c.far] or [c for c in C if c.ok]
    if not L: return .5, .36
    x, y = med([c.F[0] for c in L]), med([c.F[1] for c in L]); return (.5 if mid else max(.15, min(.85, x))), max(top, min(.62, y))


def tat(q, t):
    """路線上歌的第 t 秒：切哪一塊 [x, y, w, h]."""
    P = q['P']; n = len(P) // 2; x = max(0.0, min(n - 1.0, (t - q['t']) * q['hz'])); i = min(n - 2, int(x)) if n > 1 else 0; u = x - i; j = min(n - 1, i + 1); return [round((P[2 * i + d] + (P[2 * j + d] - P[2 * i + d]) * u) / 10000, 5) for d in (0, 1)] + [q['w'], q['h']]


def grid_track(C, main, v, s, mid=0):
    """幾格一起的時候：每一格的臉也一直在中間."""
    L = sorted(C, key=lambda c: c.k != main); Z = cells(len(L), v); O = {}
    for g in {(z[2], z[3]) for z in Z}:
        A = []
        for c, z in zip(L, Z):
            if (z[2], z[3]) == g: d = Clip(c.k, c.o, c.d, c.lk, *g); d.a, d.b = c.a, c.b; A.append(d)
        wide = g[0] / g[1] > .8; T, _u = frame(A, main, 1.35 if not wide else 1.2, .36 if not wide else .34); O.update(track(A, s, home(A, main, mid, .36 if wide else .16), *g))
    return O


# 過場：(代號, 名字, 兩段要不要疊在一起)
TRS = (('cut', '直接切', 0), ('fade', '淡出淡入', 1), ('face', '臉接臉', 1), ('black', '黑一下', 0), ('white', '白一下', 0), ('flash', '閃光', 0), ('zoom', '衝進去', 1), ('spin', '轉過去', 1), ('blur', '模糊', 1), ('left', '往左推', 1), ('right', '往右推', 1), ('up', '往上推', 1), ('down', '往下推', 1), ('wipe', '擦過去', 1), ('soft', '柔邊擦', 1), ('circle', '圓圈打開', 1), ('open', '開門', 1), ('clock', '時鐘', 1), ('squeeze', '壓扁', 1), ('shake', '震動', 1))
TRK = {t[0]: t for t in TRS}
MIX = ('fade', 'face', 'zoom', 'blur', 'left', 'up', 'circle', 'soft', 'spin', 'open')


def trans(S, b, kind, dur, own, seed=0):
    """每一刀用哪一種過場、多久 → [None, [種類, 秒], …]（跟 S 一樣長）. own＝{'第幾秒': 種類} 你單獨改的；mix＝每一刀不一樣. 太短的那一格自動縮短，前後兩個過場不會疊到."""
    O = [None]; pv = None
    for i in range(1, len(S)):
        k = own.get(f'{S[i][0]:.1f}') or kind
        if k == 'mix': r = random.Random(f'{seed}:{S[i][0]:.1f}'); k = r.choice([x for x in MIX if x != pv]); pv = k
        e = S[i + 1][0] if i + 1 < len(S) else b; d = min(float(dur), .8 * (S[i][0] - S[i - 1][0]), .8 * (e - S[i][0])); O.append([k, round(d, 3)] if k in TRK and k != 'cut' and d >= .1 else ['cut', 0])
    return O


ALT = {2: [[1, 1], [2]], 3: [[1, 2], [1, 1, 1], [3]], 4: [[2, 2], [1, 3], [1, 1, 1, 1]], 5: [[1, 2, 2], [2, 3]], 6: [[2, 2, 2], [3, 3], [1, 2, 3]], 7: [[1, 3, 3], [2, 2, 3]], 8: [[2, 3, 3], [2, 2, 2, 2]], 9: [[3, 3, 3]], 10: [[2, 3, 3, 2]], 11: [[3, 3, 3, 2]], 12: [[3, 3, 3, 3]]}      # V1.6.30 每一種格數有哪幾種排法（第一種是平常的）


# 混合排列（V1.6.40）：平常一次一支，有時候變兩支並排、田字、2×3 再切回來（使用者 12/28 02:09）
MXS = (('off', '一次一支（原本的）', (1,)), ('two', '偶爾變兩支', (1, 1, 2)), ('four', '一支、田字輪流', (1, 4)), ('124', '一、二、四輪流', (1, 2, 1, 4)), ('all', '全部混', (1, 2, 1, 4, 1, 3, 1, 6)), ('up', '越來越多', (1, 2, 3, 4, 6)), ('many', '幾乎都是多支', (2, 4, 3, 6, 4, 2, 9)), ('big', '很多支（最多 12 支）', (4, 6, 9, 5, 8, 12, 3, 7, 10)))
MXD = {m[0]: m for m in MXS}


def mixes(S, b, C, mode, own, main, seed=0):
    """每一格放幾支、放哪幾支、怎麼排 → [None 或 [[哪一段, x, y, 寬, 高]…]…]（跟 S 一樣長）. own＝{'第幾秒': 幾支} 你單獨改的. 原本那一支一定在第一格."""
    if mode not in MXD or mode == 'off' and not own: return [None] * len(S)
    M = {c.k: c for c in C}; O = []; use = {c.k: 0 for c in C}; P = MXD[mode][2]; j = 0
    for i, s in enumerate(S):
        e = S[i + 1][0] if i + 1 < len(S) else b; ok = [k for k in M if k != s[1] and M[k].a <= s[0] + .03 and M[k].b >= e - .03]; key = f'{s[0]:.1f}'; n = int(own[key]) if key in own else P[j % len(P)]
        if key not in own: j += 1
        if i == 0 and key not in own and mode != 'many': n = 1
        while n > 1 and n > len(ok) + 1: n -= 1
        if n == 5 or n in (7, 8): n = 4 if n == 5 else 6                       # 排起來不整齊的不用
        if n < 2: O.append(None); use[s[1]] = use.get(s[1], 0) + 1; continue
        ok.sort(key=lambda k: (use[k], random.Random(f'{seed}:{i}:{k}').random())); K = [s[1]] + ok[:n - 1]; r = random.Random(f'{seed}:{key}'); v = {2: r.choice((0, 1)), 3: r.choice((0, 1)), 4: 0, 6: r.choice((0, 0, 1)), 9: 0}.get(n, 0)
        for k in K: use[k] += 1
        O.append([[k, *z] for k, z in zip(K, cells(n, v))])
    return O


def cell_tracks(C, main, W, s, mid=0):
    """混合排列用的：每一種格子大小，每一段切哪一塊（跟著臉走；s＝0 就固定不動）. W＝{(寬, 高): {哪幾段}} → {'哪一段|寬x高': 路線}."""
    O = {}
    for (w, h), K in W.items():
        A = []
        for c in C:
            if c.k in K or c.k == main: A.append(fit(c, w, h))
        wide = w / h > .8; frame(A, main, 1.35 if not wide else 1.2, .36 if not wide else .34); tp_ = .36 if wide else .16; R = track(A, s, home(A, main, mid, tp_), w, h) if s else {}      # 橫的格子：頭頂不要切掉
        for c in A:
            if c.k not in K: continue
            q = R.get(c.k)
            if not q: F, T = (c.F, home(A, main, mid, tp_)) if c.ok else ((.5, .5 if c.E[1] <= .8 else .38), (.5, .5)); r = crop(c, F, T, c.z)[0]; q = {'t': round(c.a, 3), 'hz': 1, 'w': r[2], 'h': r[3], 'P': [int(round(v * 10000)) for v in r[:2]]}
            O[f'{c.k}|{w}x{h}'] = q
    return O


def cells(n, v=0):
    """一起看怎麼排：每一列放幾格 → [(x, y, 寬, 高)]（1080×1920）. 第一格是主唱（主角）. v＝第幾種排法."""
    A = ALT.get(n) or [[1] if n < 2 else [3, 3, 3]]; R = A[int(v or 0) % len(A)]; h = 1920 // len(R); return [(1080 // m * i, h * j, 1080 // m, h) for j, m in enumerate(R) for i in range(m)][:n]


def grid(C, main, v=0):
    """幾格一起：每一格把人放中間、大小差不多. → {哪一段: [x, y, w, h]}."""
    L = sorted(C, key=lambda c: c.k != main); Z = cells(len(L), v); O = {}
    for g in {(z[2], z[3]) for z in Z}:
        A = [Clip(c.k, c.o, c.b - c.o, c.lk, *g) for c, z in zip(L, Z) if (z[2], z[3]) == g]; wide = g[0] / g[1] > .8; T, _u = frame(A, main, 1.35 if not wide else 1.2, .36 if not wide else .34)
        for c in A: O[c.k] = crop(c, c.F, T, c.z)[0] if c.ok else [round(.5 - .25 / c.E[0], 4), round(max(0.0, .5 - .25 / c.E[1] - (.12 if c.E[1] > .8 else 0)), 4), round(.5 / c.E[0], 4), round(.5 / c.E[1], 4)]
    return O


def tone(L, main, amt=.85):
    """膚色調到跟主唱差不多：{哪一段: [紅, 綠, 藍 各乘多少]}. L＝{k: {'sk':[r,g,b],'lu':}}；差太多的只調一部分，不會調到怪."""
    m = (L.get(main) or {}).get('sk'); O = {}
    if not m: return O
    for k, v in L.items():
        s = (v or {}).get('sk')
        if k == main or not s: continue
        g = [1 + (max(.72, min(1.38, m[i] / max(20.0, s[i]))) - 1) * amt for i in (0, 1, 2)]
        if max(abs(x - 1) for x in g) > .025: O[k] = [round(x, 3) for x in g]
    return O
