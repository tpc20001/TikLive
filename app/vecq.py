"""3060 上比對畫面索引（V1.5.69）：tlm_aifast.exe test vecq.py；參數在 TLM_VEC_ARGS。每場 <場次>.bin＝每 10 秒一個 512 維 float16，.json 的 t＝開播後秒數."""
import base64, json, os, sys


def run(a):
    import numpy as np, threading
    v = np.frombuffer(base64.b64decode(a['v']), '<f2').astype(np.float32); d = a['d']
    if v.size != 512: return {'ok': False, 'message': '文字向量大小不對'}
    F = [e.path for e in os.scandir(d) if e.name.endswith('.bin')]; R = {}; it = iter(F); lk = threading.Lock()
    def work():
        while True:
            with lk: p = next(it, None)
            if p is None: return
            try:
                x = np.fromfile(p, '<f2'); n = x.size // 512
                if n: R[p] = x[:n * 512].reshape(n, 512).astype(np.float32) @ v
            except Exception: pass
    T = [threading.Thread(target=work) for _ in range(4)]; [t.start() for t in T]; [t.join() for t in T]
    if not R: return {'ok': True, 'n': 0, 'r': []}
    A = np.concatenate(list(R.values())); A = A[np.isfinite(A)]; mu = float(A.mean()); sd = float(A.std()) or 0.01
    hi = max(0.22, mu + 3 * sd); lo = max(0.2, mu + 2 * sd); out = []           # 門檻跟以前一樣：比平常像很多才開始，還算像就接著算同一段
    for p, s in R.items():
        if not s.max() >= hi: continue
        try:
            with open(p[:-4] + '.json', encoding='utf-8') as f: t = json.load(f)['t']
        except Exception: continue
        sid = int(os.path.basename(p)[:-4]); cur = None
        for i in np.nonzero(s >= lo)[0]:
            if i >= len(t): break
            x = float(s[i]); y = float(t[i])
            if cur and y - cur[1] <= 20: cur[1] = y; cur[2] = max(cur[2], x)
            elif x >= hi:
                if cur: out.append([sid] + cur)
                cur = [y, y, x]
        if cur: out.append([sid] + cur)
    out.sort(key=lambda r: -r[3]); return {'ok': True, 'n': len(R), 'r': out[:int(a.get('top') or 80)]}


if os.environ.get('TLM_VEC_ARGS'):
    try: o = run(json.loads(os.environ['TLM_VEC_ARGS'])); rc = 0
    except BaseException as ex: o = {'ok': False, 'message': f'{type(ex).__name__}: {ex}'[:200]}; rc = 1
    sys.stdout.write('\n' + json.dumps(o) + '\n'); sys.stdout.flush(); os._exit(rc)
