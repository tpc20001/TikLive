"""V1.6.60 ❤ 每個人按了幾下讚（估）. 使用者 12/29 23:48～23:50：「總數二十一萬是對的，下面每個人加起來不到六萬」「你就去模擬一下，大概乘以四倍，幫他估上去」.
TikTok 給的總數是對的，但只把一部分的按讚送過來（寫得出是誰的那些）. 不是整場同一個倍數：每十分鐘看總數多了幾下，照那十分鐘每個人收到的比例分. 斷線那幾段最後照全場的比例補.
資料庫照舊只存真的收到的，估的只在顯示的時候算.
使用者 12/30 21:00：「總數留個五趴給那些不記名的人，其他有記名的把倍數追到九十五趴」→ 有名字的加起來＝總數的 95%；真的收到的就超過 95% 的，照收到的，不往下砍."""
import threading

UN = .05                                                                        # 留給沒有名字的
W = 600                                                                         # 使用者 23:51：「不用即時，可能十分鐘調一次，照著那個總數去調整」
_LK = threading.RLock()


class Est:
    """十分鐘一格：這一格總數多了幾下 ÷ 收到幾下＝這一格的倍數；裡面照每分鐘、每個人記."""
    def __init__(self): self.b = None; self.B = {}; self.d = 0; self.mt = None; self.pre = 0; self.lt = 0.0; self.H = []; self.E = {}; self.act = 0

    def feed(self, ts, c, k, total=None):
        ts = float(ts or 0); c = max(1, int(c or 1)); q = int(ts // W); total = int(total or 0)
        if self.b is None: self.b = q
        elif q > self.b: self._close(); self.b = q
        if total and self.mt is None: self.mt = total; self.pre = max(0, total - c - self.act); self.d += c      # 開始監看以前的不算
        elif total:
            x = max(0, total - self.mt); self.mt = max(self.mt, total); self.d += c if ts - self.lt > 90 else x      # 斷線很久：那段的不要全算給剛好第一個出現的人，最後照全場比例補
        else: self.d += c
        self.lt = max(self.lt, ts); e = self.B.setdefault((k, int(ts // 60)), [0, ts]); e[0] += c; e[1] = ts; self.act += c

    def _part(self):
        s = sum(e[0] for e in self.B.values()); f = max(1.0, self.d / s) if s else 1.0; return [(e[1], k, e[0], e[0] * f) for (k, _m), e in self.B.items()]

    def _close(self):
        P = self._part(); self.H.append(P); self.B = {}; self.d = 0
        for _t, k, a, x in P: z = self.E.setdefault(k, [0, 0.0]); z[0] += a; z[1] += x

    def room(self): return max(self.mt or 0, self.act)

    def mul(self, a, x):
        """收到 a 下、照十分鐘算是 x 下 → (α, β)：每個人估＝α×收到＋β×照十分鐘算的. 加起來＝總數的 95%，而且誰都不會比收到的少."""
        t = (1 - UN) * ((self.mt or 0) - self.pre)
        if not a or t <= a: return 1.0, 0.0
        if x <= t: return 0.0, t / x
        g = (t - a) / (x - a); return 1 - g, g

    def out(self, now=None, sec=300):
        """→ {誰: [收到幾下, 估幾下, 最近 sec 秒估幾下]}；估的加起來＝總數的 95%（扣掉開始監看以前的）."""
        O = {k: [v[0], v[1], 0.0, 0] for k, v in self.E.items()}; P = self._part()
        for _t, k, a, x in P: z = O.setdefault(k, [0, 0.0, 0.0, 0]); z[0] += a; z[1] += x
        for t, k, a, x in (P + (self.H[-1] if self.H else []) if now is not None else []):
            if t > now - sec: O[k][2] += x; O[k][3] += a
        p, q = self.mul(sum(z[0] for z in O.values()), sum(z[1] for z in O.values())); return {k: [a, round(p * a + q * x), round(p * n + q * r)] for k, (a, x, r, n) in O.items()}

    def bins(self):
        """回放用：[(最後一下的時間, 誰, 收到, 估)]，每人一分鐘一筆."""
        L = [z for P in self.H for z in P] + self._part(); p, q = self.mul(sum(z[2] for z in L), sum(z[3] for z in L)); return sorted(((t, k, a, round(p * a + q * x, 1)) for t, k, a, x in L), key=lambda z: z[0])


def of(R):
    """R＝[(時間, 幾下, 誰, 總數)]，照時間."""
    e = Est()
    for r in R: e.feed(*r)
    return e


def live(win, sid):
    """正在播、手機一直在問的那一場：只讀新的幾筆，接著上次的算. 回 (Est, {誰: 暱稱})."""
    with _LK:
        D = win.__dict__.setdefault('_lk_est', {}); z = D.pop(sid, None) or [Est(), {}, 0]; D[sid] = z
        for k in list(D)[:-24]: D.pop(k, None)
        while True:
            L = win._web_db('SELECT id,ts,COALESCE(count,1),username,nickname,room_total FROM likes WHERE session_id=? AND id>? ORDER BY id LIMIT 20000', (sid, z[2]))
            for i, ts, c, u, nk, rt in L:
                k = str(u or nk or ''); z[0].feed(ts, c, k, rt); z[2] = i
                if nk or k not in z[1]: z[1][k] = str(nk or k)
            if len(L) < 20000: return z[0], z[1]


def room(win, sid, now):
    """手機「❤ 按讚」：{likes: [[名字, 估, 最近 5 分鐘估, @帳號, 收到]], like_room, like_sum, like_n, like_pre}."""
    with _LK:
        e, N = live(win, sid); O = e.out(now); L = sorted(O.items(), key=lambda kv: -kv[1][1])[:100]
        return {'likes': [[N.get(k, k), x, r, k, a] for k, (a, x, r) in L], 'like_room': e.room(), 'like_sum': e.act, 'like_n': len(O), 'like_pre': e.pre}
