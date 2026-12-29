# V1.6.55 加同一首歌的其他影片、刪掉某一天
src = open('/home/claude/hx2/t_v146.py').read().split("K = SG.show(p); a, b")[0]; exec(src)
for z in ('uh','rh','dr','hd','sx','ad','adk'): p.pop(z, None)
NW = ['e' * 12, 'f' * 12]
for i, q in enumerate(NW): I[q] = dict(I['b' * 12], id=q, sid=105 + i, f='/tmp/x.mp4')
SG.S(w).clear(); p = SG.P(w, pid) or p; p.update(R=[], aj={}, mr={}, fx={}, lay='cut', cut='beat4', sq={}, tr='mix', tx={}, lk=[], mx='all', mw={}, vf=0, sub=0, no=[]); K0 = SG.show(p); m = p['main']; p['vol'] = {q: 100 if q == m else 0 for q in p['K']}; J = lambda: SG.info(w, pid); L_ = lambda q: next(x for x in J()['L'] if x['k'] == q)
full = lambda: (lambda v: [[s[0], s[1], [c[0] for c in c_ or []], t] for s, c_, t in zip(v['S'], v['mx'], v['tr'])])(V()); sp0 = SG.span(p); V(); t_ = SG.get(w, 'takes', {'u': 'amy', 's': p['sk']}); chk('找得到同一首的其他次', len(t_['L']) == 6, [x['k'] for x in t_['L']])
for tag in ('auto', 'mn'):
    if tag == 'mn': D(op='seg', i=1, k=next(q for q in K0 if q != V()['S'][1][1]))
D(op='sec', t=V()['S'][3][0]); D(op='seclk', i=0, on=1); f0 = full(); un = J()['un']; r = D(op='addk', K=NW); chk('加兩段：先在旁邊，排法不動', r['ok'] and full() == f0 and L_(NW[0])['ad'] == 0 and len(SG.show(p)) == 4 and J()['un'] == un, (r, full(), f0)); chk('重複加不行', not D(op='addk', K=NW)['ok'])
chk('排了工作去拿影片', sorted(SG._left(p)) == NW, SG._left(p))
D(op='set', cut='s5'); D(op='undo'); chk('還在準備的時候照樣可以剪、可以退', full() == f0, (full(), f0))
import shutil as sh
for i, q in enumerate(NW):
    p['px'][q] = dict(p['px']['b' * 12]); [sh.copy(f, str(f).replace('b' * 12, q)) for f in list(SG.root(w).rglob('*' + 'b' * 12 + '*'))]
al0 = dict(p['al']); chk('準備好 → 再對齊一次，用原本那支當標準', set(NW) <= set(SG._al_need(p)))
M = {q: {'o': al0[q]['o'] + 3 if q in al0 else al0['b' * 12]['o'], 'q': 90, 'dr': 0, 'key': 0, 'how': 'same'} for q in p['K']}; bt = list(p.get('bt') or []); SG.fin(w, {'kind': 'sga', 'pid': pid}, {'ok': 1, 'res': {'ref': p['ref'], 'M': M, 'bpm': 1, 'bt': [1, 2]}}); chk('對齊回來：原本的時間、拍子都不改，只收新的', all(p['al'][q] == al0[q] for q in al0) and p['bt'] == bt and set(NW) <= set(p['al']), p['al']); J(); chk('臉還沒找好：先不放進來', L_(NW[0])['ad'] == 0 and full() == f0); [p.setdefault('xt', {}).setdefault('lk', {}).__setitem__(q, {'ok': 1, 'v': 3, 'n': 5}) for q in NW]; chk('放進來了，排法一格都沒動', L_(NW[0])['ad'] == 1 and len(SG.show(p)) == 6 and full() == f0 and SG.span(p) == sp0, (full(), f0)); chk('不會馬上有聲音', p['vol'][NW[0]] == 0)
c0 = SG._sig(w, p); SG.info(w, pid); chk('看幾次都一樣', full() == f0); D(op='undo'); f1 = full(); J(); chk('退回加以前的動作，也不會亂跳', full() == f1); D(op='redo'); J(); chk('再往前回到剛剛', full() == f0, (full(), f0))
hd = J()['sx'][0][1]; [D(op='dice', v=1) for _ in range(4)]; f2 = full(); got = {q for z in f2 for q in [z[1]] + z[2]}; chk('重排：新的混進來、鎖住的不動', got & set(NW) and [z for z in f2 if z[0] < hd - .05] == [z for z in f0 if z[0] < hd - .05], (got, f2))
# 刪掉一天
bad_ = NW[0] if any(NW[0] in [z[1]] + z[2] for z in f2) else NW[1]; r = D(op='no', k=bad_, on=1); f3 = full(); chk('刪掉那一天：都不見了', r['ok'] and not any(bad_ in [z[1]] + z[2] for z in f3), (r, f3)); keep = [z for z in f2 if bad_ not in [z[1]] + z[2]]; chk('沒有它的那幾格都沒動', all(any(z[:3] == y[:3] for y in f3) for z in keep), ([z for z in keep if not any(z[:3] == y[:3] for y in f3)], f3)); D(op='undo'); chk('後悔可以退', full() == f2, (full(), f2)); D(op='redo'); chk('再往前', full() == f3)
r = D(op='no', k=bad_, on=0); chk('放回來：現在的不動', r['ok'] and full() == f3 and bad_ in SG.show(p)); D(op='no', k='c' * 12, on=1); chk('原本的也能刪', not any('c' * 12 in [z[1]] + z[2] for z in full()) and SG.span(p)[1] >= sp0[1] - .01); chk('主唱要先換人', not D(op='no', k=m, on=1)['ok'])
D(op='dsave', v='A01'); s_ = full(); D(op='dice', v=1); D(op='dload', i=J()['dr'][0]['i']); chk('草稿照樣', full() == s_, (full(), s_)); w.video_root = lambda: '/tmp'; r = SG.out(w, p, {}); chk('輸出', r['ok'] and not any(z['k'] == 'c' * 12 for z in p['R'][-1]['spec']['K']), r)
F = SG.jobs(w)['F'] if True else 0; p['R'] = []; [p['xt'].setdefault(z, {}).setdefault(q, {}).__setitem__('ok', 1) for z in ('lk', 'ly', 'sv') for q in p['K']]; F = SG.jobs(w)['F']; chk('剛做好的：有日期、編輯時間', F and F[0]['t'] and F[0]['ut'] >= F[0]['t'] and [max(x['t'], x['ut'], x['rt']) for x in F] == sorted([max(x['t'], x['ut'], x['rt']) for x in F], reverse=True), F[:2])
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
