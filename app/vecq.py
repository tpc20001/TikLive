"""3060 上比對畫面索引（V1.5.69）：tlm_aifast.exe test vecq.py；參數在 TLM_VEC_ARGS。每場 <場次>.bin＝每 10 秒一個 512 維 float16，.json 的 t＝開播後秒數."""
import base64, json, os, sys


def run(a):
    import numpy as np, threading
    v = np.frombuffer(base64.b64decode(a['v']), '<f2').astype(np.float32); d = a['d']
    if v.size != 512: return {'ok': False, 'message': '文字向量大小不對'}
    only = {str(int(x)) for x in a['sids']} if a.get('sids') is not None else None; v2 = np.frombuffer(base64.b64decode(a['v2']), '<f2').astype(np.float32) if a.get('v2') else None; R2 = {}      # V1.5.95 第二層：只看這幾場（主播）／再像第二句話
    F = [e.path for e in os.scandir(d) if e.name.endswith('.bin')]; R = {}; it = iter(F); lk = threading.Lock()
    def work():
        while True:
            with lk: p = next(it, None)
            if p is None: return
            try:
                x = np.fromfile(p, '<f2'); n = x.size // 512
                if n:
                    x = x[:n * 512].reshape(n, 512).astype(np.float32); R[p] = x @ v
                    if v2 is not None: R2[p] = x @ v2
            except Exception: pass
    T = [threading.Thread(target=work) for _ in range(4)]; [t.start() for t in T]; [t.join() for t in T]
    if not R: return {'ok': True, 'n': 0, 'r': []}
    A = np.concatenate(list(R.values())); A = A[np.isfinite(A)]; mu = float(A.mean()); sd = float(A.std()) or 0.01
    K = {1: (-9, -1), 2: (1, .15), 3: (1.4, .165), 4: (1.8, .18), 5: (2.5, .205), 6: (3, .22), 7: (3.5, .24), 8: (4, .262), 9: (4.6, .283), 10: (5.2, .3)}; g = int(a.get('lv') or 4); k, fl = K.get(g, K[4])      # V1.5.95 十檔：1＝幾乎亂搜 … 4＝普通 … 10＝最準（會漏掉一些）
    if v2 is not None: A2 = np.concatenate(list(R2.values())); A2 = A2[np.isfinite(A2)]; m2 = float(A2.mean()); s2 = float(A2.std()) or 0.01; h2 = m2 + max(2, k - 1) * s2
    hi = max(fl, mu + k * sd); lo = max(fl - .02, mu + (k - 1) * sd); out = []           # 門檻跟以前一樣：比平常像很多才開始，還算像就接著算同一段
    for p, s in R.items():
        if only is not None and os.path.basename(p)[:-4] not in only: continue
        if not s.max() >= hi: continue
        try:
            with open(p[:-4] + '.json', encoding='utf-8') as f: t = json.load(f)['t']
        except Exception: continue
        sid = int(os.path.basename(p)[:-4]); cur = None; b0 = len(out)
        for i in np.nonzero(s >= lo)[0]:
            if i >= len(t): break
            x = float(s[i]); y = float(t[i])
            if cur and g < 5 and y - cur[0] > 300: out.append([sid] + cur); cur = None      # 很鬆的時候一段最長 5 分鐘，不然整場黏成一段
            if cur and y - cur[1] <= 20: cur[1] = y; cur[2] = max(cur[2], x)
            elif x >= hi:
                if cur: out.append([sid] + cur)
                cur = [y, y, x]
        if cur: out.append([sid] + cur)
        if v2 is not None and len(out) > b0:
            t_ = np.asarray(t[:len(s)], np.float32); z = R2[p][:len(t_)]; G = []
            for r in out[b0:]:
                w = z[(t_ >= r[1] - 10) & (t_ <= r[2] + 10)]; m = float(w.max()) if w.size else -1
                if m >= h2: G.append(r[:3] + [r[3], (m - m2) / s2])
            out[b0:] = G
    out.sort(key=(lambda r: -r[4]) if v2 is not None else (lambda r: -r[3])); out = [r[:4] for r in out]; C = {}; O = []      # V1.5.97 使用者 12/26：同一場最多三段（留最像的）
    for r in out:
        C[r[0]] = C.get(r[0], 0) + 1
        if C[r[0]] <= 3: O.append(r)
    out = O; return {'ok': True, 'n': len(R), 'mu': mu, 'sd': sd, 'lv': 1, 'tot': len(out), 'r': out[:int(a.get('top') or 80)]}


if os.environ.get('TLM_VEC_ARGS'):
    try: o = run(json.loads(os.environ['TLM_VEC_ARGS'])); rc = 0
    except BaseException as ex: o = {'ok': False, 'message': f'{type(ex).__name__}: {ex}'[:200]}; rc = 1
    sys.stdout.write('\n' + json.dumps(o) + '\n'); sys.stdout.flush(); os._exit(rc)
