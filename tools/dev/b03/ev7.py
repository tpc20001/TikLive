import sys, time, json, numpy as np
sys.path.insert(0, '/tmp/b03'); import synth as Y, fp as P
SR = 11025; t = time.time(); F = []; TR = {}; g = np.random.default_rng(1)
def addc(m, x): f = P.dfp_make(Y.pcm(x)); f['k'] = f'c{len(F):04d}'; f['pre'] = 0; F.append(f); TR[f['k']] = m
for m in range(20):
    mu = Y.music(200 + m, 30)
    for i in range(15): a = float(g.uniform(0, 6)); addc(m, Y.take(mu, a, a + float(g.uniform(14, 24)), 5000 + m * 100 + i, snr=float(g.uniform(6, 20)), vdb=(None if g.random() < 0.5 else float(g.uniform(-6, 5))), rm=False))
mu = Y.music(999, 20)
for i in range(150): a = float(g.uniform(0, 3)); addc(99, Y.take(mu, a, a + float(g.uniform(12, 17)), 9000 + i, snr=float(g.uniform(8, 20)), rm=False))
for i in range(30): addc(1000 + i, Y.take(Y.music(3000 + i, 15), 0, 15, 12000 + i, rm=False))
print('made', len(F), 'clips', f'{time.time() - t:.1f}s', 'hashes', sum(f['n'] for f in F))
def ev(R):
    bad = 0; miss = 0
    for gq in R['groups']:
        ms = {TR[m[0]] for m in gq['M']}
        if len(ms) != 1: bad += 1
    by = {}
    for gq in R['groups']:
        for m in gq['M']: by.setdefault(TR[m[0]], set()).add(gq['ref'])
    split = sum(1 for m, s in by.items() if len(s) > 1); ing = {m[0] for gq in R['groups'] for m in gq['M']}; lost = [k for k in TR if TR[k] < 1000 and k not in ing]
    return f"groups {len(R['groups'])} mixed {bad} split-music {split} lost-takes {len(lost)} single {len(R['single'])} biggest {R['groups'][0]['n'] if R['groups'] else 0} {R['stat']}"
for lv in (1, 2, 3): print('lv', lv, ev(P.dgroup(F, lv)))
P.DGR_EMAX = 20000; print('EMAX small →', ev(P.dgroup(F, 2))); P.DGR_EMAX = 3000000
