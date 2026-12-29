import sys, time, json, numpy as np
sys.path.insert(0, '/tmp/b03'); import synth as Y, fp as P
SR = 11025
def start_of(a, seed): g = np.random.default_rng(seed); return (int(a * SR) + int(g.integers(0, 256))) / SR
MU = {m: Y.music(100 + m, d, tempo=tp, base=bs, tim=tm) for m, d, tp, bs, tm in ((0, 45, 120, 220.0, 5), (1, 40, 120, 220.0, 5), (2, 30, None, None, None), (3, 36, None, None, None), (4, 7.5, None, None, None), (5, 25, None, None, None), (6, 33, 124, 220.0, 5))}   # 0、1 同速度同調（同風格不同歌）
CL = []; TRUE = {}
def add(k, x, mus, st): CL.append((k, x)); TRUE[k] = (mus, st)
sd = 1000
def tk(m, a, b, **kw):
    global sd; sd += 10; k = f'c{len(CL):03d}'; kw.setdefault('snr', 12); add(k, Y.pcm(Y.take(MU[m], a, b, sd, **kw)), [m], {m: start_of(a, sd)}); return k
for a, b, kw in ((0, 45, {}), (0, 44, dict(vdb=0)), (2, 40, dict(vdb=6)), (0, 22, {}), (20, 45, dict(snr=6)), (5, 35, dict(vdb=3)), (0, 45, dict(gain=0.2)), (10, 30, dict(vdb=8))): tk(0, a, b, **kw)
for a, b, kw in ((0, 40, {}), (3, 38, dict(vdb=0)), (0, 20, {}), (15, 40, dict(vdb=6)), (0, 40, dict(snr=8)), (8, 30, {})): tk(1, a, b, **kw)
for a, b, kw in ((0, 30, {}), (1, 29, dict(vdb=4)), (0, 30, dict(snr=6)), (4, 26, {}), (0, 28, dict(vdb=0))): tk(2, a, b, **kw)
for a, b, kw in ((0, 36, {}), (2, 30, dict(vdb=5)), (6, 36, {})): tk(3, a, b, **kw)
for a, b, kw in ((0, 7.5, {}), (0, 7.5, dict(vdb=0)), (0.3, 7.3, dict(snr=8))): tk(4, a, b, **kw)      # 短音樂
tk(5, 0, 25); tk(5, 2, 24, vdb=3)
tk(6, 0, 33)                                                                    # 只跳過一次
# 一段裡連跳兩首（中間停 2.5 秒、有人講話）
sd += 10; a = Y.take(MU[2], 0, 30, sd, snr=12); g = Y.voice(sd, 2.5) * 0.05; sd += 10; b = Y.take(MU[3], 0, 36, sd, snr=12); x = np.concatenate([a, g.astype(np.float32), b]); kk = f'c{len(CL):03d}'
add(kk, Y.pcm(x), [2, 3], {2: start_of(0, sd - 10), 3: start_of(0, sd) - (len(a) + len(g)) / SR}); MULTI = kk
for i in range(3): k = f'c{len(CL):03d}'; add(k, Y.pcm(Y.voice(900 + i, 20) * 0.1 + np.random.default_rng(i).standard_normal(20 * SR) * 0.01), [], {})      # 只有講話
k = f'c{len(CL):03d}'; add(k, Y.pcm(np.random.default_rng(9).standard_normal(15 * SR) * 0.05), [], {})
t = time.time(); F = []
for k, x in CL: f = P.dfp_make(x); f['k'] = k; f['pre'] = 0; F.append(f)
print('fp', len(F), 'clips', f'{time.time() - t:.2f}s', 'hashes', sum(f['n'] for f in F))
def check(lv):
    t = time.time(); R = P.dgroup(F, lv); print(f'--- lv{lv}', len(R['groups']), 'groups', 'single', R['single'], R['stat'])
    ok = True
    for g in R['groups']:
        mus = None; errs = []
        ks = [m[0] for m in g['M']]; cand = set.intersection(*[set(TRUE[k][0]) for k in ks]) if ks else set()
        pure = len(cand) == 1; m_ = next(iter(cand)) if pure else None
        if pure:
            s_ref = TRUE[g['ref']][1][m_]
            for k, off, a, b, v in g['M']: errs.append(abs((TRUE[k][1][m_] - s_ref) - off))
        n_true = sum(1 for k, (mm, _) in TRUE.items() if m_ in mm) if pure else 0
        print('  group ref', g['ref'], 'n', g['n'], 'len', g['len'], 'music', m_ if pure else ('MIXED', [TRUE[k][0] for k in ks]), f'all={g["n"] == n_true}', 'max off err ms', round(1000 * max(errs), 1) if errs else '-', 'multi' if MULTI in ks else '')
        ok &= pure and g['n'] == n_true and max(errs) <= 0.035
    return R, ok, time.time() - t
for lv in (1, 2, 3):
    R, ok, sec = check(lv); print('  ', 'OK' if ok else 'NOT OK', f'{sec:.2f}s', 'maybe', R['maybe'][:6])
R1 = P.dgroup(F, 2); R2 = P.dgroup(list(F), 2); R1['stat'].pop('sec'); R2['stat'].pop('sec'); print('deterministic', json.dumps(R1) == json.dumps(R2))
print('multi spans', [(g['ref'], [m for m in g['M'] if m[0] == MULTI]) for g in R1['groups'] if any(m[0] == MULTI for m in g['M'])])
