# V1.6.61 🎨 造型版面、錯開換場、禮物、⭐、❤、導播台、歌詞幅度（要先跑 mkstate.py 12）
import sys, time, json, copy
import numpy as np, numpy.random, numpy.fft
_NP = {k: v for k, v in sys.modules.items() if k.split('.')[0] == 'numpy'}
src = open('/home/claude/hx2/sc/srv_sg.py').read().split('class HD(')[0]; sys.argv = ['x', '0']; exec(src)
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
L = SM('cutlay'); CP = SM('cutplan'); KN = SM('kinetic'); pid = SG.ids(w)[0]; p = SG.P(w, pid); p0 = copy.deepcopy(p); D = lambda **k: SG.do(w, dict(k, id=pid)); V = lambda: SG.view(w, pid); K0 = SG.show(p); a, b = SG.span(p); A, B, C1, D1 = K0[:4] if len(K0) > 3 else (K0 * 4)[:4]
A, B, C1, D1 = ('a' * 12, 'b' * 12, 'c' * 12, 'd' * 12)
def reset(**k): [p.pop(z, None) for z in list(p)]; p.update(copy.deepcopy(p0)); p.update(k); SG.S(w).get('mxc', {}).clear()
Z = L.cat(); chk('200 種以上、編號連號、沒有重複', len(Z) >= 200 and [z['v'] for z in Z] == list(range(1, len(Z) + 1)) and len({json.dumps([z['P'], z['F'], z['r']]) for z in Z}) == len(Z), len(Z))
import hashlib; h = hashlib.sha1(json.dumps([[z['f'], z['nm'], z['n']] for z in Z[:302]], ensure_ascii=False).encode()).hexdigest()[:10]; chk('舊的編號沒有換（V001～V302）', h == '161dc849ce', h)
bad = [(z['v'], g[:4]) for z in Z for gp in (0, 8, 40) for g in L.geom(z['v'], gp) if g[0] < 0 or g[1] < 0 or g[0] + g[2] > 1080 or g[1] + g[3] > 1920 or any(q % 2 for q in g[:4]) or g[2] < 30 or g[3] < 30]; chk('每一格都在畫面裡、是雙數', not bad, bad[:9]); chk('2～12 格每一種都有得挑', all(sum(1 for z in Z if z['n'] == n) >= 6 for n in range(2, 13)))
# 沒用新功能的舊專案：完全照舊
reset(mx='many', cut='beat4'); chk('舊專案不走新的那一套', not SG.newm(p) and all(len(c) == 5 for m in V()['mx'] for c in m or []))
# 一鍵造型
reset(); r = D(op='style'); v = V(); cd = v['cd']; S = v['S']; hv = v['hv']; E = lambda i: S[i + 1][0] if i + 1 < len(S) else b; MX = v['mx']; print('  ', [c[0] for c in cd])
chk('一鍵造型：有新版面、每一格都有路線', r['ok'] and v['nw'] and any(isinstance(c[0], int) and c[0] for c in cd) and all(f"{c[0]}|{c[8] if len(c) > 8 else str(c[3]) + 'x' + str(c[4])}" in v['tps'] for m in MX for c in m or []))
pt = [i for i in range(1, len(S)) if any(abs(S[i][0] - t) < .02 for t in hv)]; keep = [len(set(cd[i][1]) & set(cd[i - 1][1])) for i in pt]; chk('唱到一半只換一部分，其他留著、主角不變', pt and all(cd[i][0] == cd[i - 1][0] and S[i][1] == S[i - 1][1] and 1 <= k < len(cd[i][1]) for i, k in zip(pt, keep)), [(cd[i - 1], cd[i]) for i in pt[:3]])
chk('只換幾格的那一刀沒有過場', all(v['tr'][i][0] == 'cut' for i in pt)); chk('半句那一刀切在字上', all(any(abs(t - x + .04) < .02 for z in v['ly'] for x in z[3]) or any(abs(t - x) < .02 for x in p['bt']) for t in hv))
g = v['gi']; big = next(z for z in g if z[0] == D1); sm = next(z for z in g if z[0] == C1); at = lambda t: max(i for i, s in enumerate(S) if s[0] <= t + .01)
chk('999 的禮物：整個畫面給她', big[4] == 1 and cd[at(big[1] + 1.5)] == [0, [D1]] and cd[at(big[2] - 1.5)] == [0, [D1]], (big, cd[at(big[1] + 1.5)])); chk('200 的禮物：那幾秒一直在畫面上，別人照換', sm[4] == 0 and all(C1 in cd[at(sm[1] + x)][1] for x in (.8, 2.5, 4, 5.2)), (sm, [cd[at(sm[1] + x)] for x in (.8, 2.5, 4, 5.2)])); chk('低於 99 的不算', len(g) == 2)
gone = [(i, k) for i in range(len(S)) for k in cd[i][1] if k == B and S[i][0] >= 20 and E(i) <= 28.3]; talk = [i for i in range(len(S)) if A in cd[i][1] and S[i][0] >= 31 and E(i) <= 42]; chk('走出畫面、在聊天的時候不放', not gone and not talk, (gone, talk)); chk('分數看得出來', max(v['gs'][B][i] for i in range(len(S)) if 20.2 <= S[i][0] and E(i) <= 27.8) < 40 if any(20.2 <= S[i][0] and E(i) <= 27.8 for i in range(len(S))) else True)
# 不按隨機就定型
k0 = json.dumps([v['cd'], [s[0] for s in S]]); TQ = lambda: (lambda q: json.dumps([q['cd'], [s[0] for s in q['S']]]))(V())
for d in (dict(op='set', vol={C1: 40}), dict(op='set', sub=5), dict(op='set', kam=20), dict(op='set', lgp=20), dict(op='set', lgc=1), dict(op='set', lbg=1), dict(op='set', tr='open'), dict(op='set', main=C1), dict(op='star', k=B, on=1), dict(op='set', tk=30), dict(op='set', dts=1)): r = D(**d); chk(f'{ {k: x for k, x in d.items()} } 不會重排', r['ok'] and TQ() == k0, r)
p['K'] and SG.S(w).get('ft', {}).clear(); f_ = SG.root(w) / 'ft' / f'{A}.json'; q_ = f_.read_text(); f_.write_text(json.dumps({'v': 1, 'sg': [], 'mo': [], 'gf': [[5, 9999]]})); SG.S(w)['ft'] = {}; chk('資料後來才到：也不會自己重排', TQ() == k0); f_.write_text(q_); SG.S(w)['ft'] = {}
D(op='dice'); chk('按 🎲 才會重排', TQ() != k0); D(op='undo'); chk('上一步回來', TQ() == k0)
# ⭐
def share(k):
    n = 0
    for _ in range(8): D(op='dice'); q = V(); n += sum(1 for c in q['cd'] if k in c[1]) / len(q['cd'])
    return n / 8
reset(); D(op='style'); s0 = share(K0[7]); D(op='star', k=K0[7], on=1); s1 = share(K0[7]); chk('⭐ 的份量變多', s1 > 1.4 * s0, (round(s0, 2), round(s1, 2))); print('   出現的比例', round(s0, 2), '→', round(s1, 2))
# 導播台
reset(); D(op='style'); v = V(); i = 3; t = v['S'][i][0]; P5 = [K0[9], K0[2], K0[5], K0[6], K0[8]]; r = D(op='segk', t=t, K=P5); q = V(); chk('點五支：就是那五支、第一個是主角、別段不動', r['ok'] and q['cd'][i][1] == P5 and q['S'][i][1] == P5[0] and [c for n, c in enumerate(q['cd']) if n != i] == [c for n, c in enumerate(v['cd']) if n != i], (r, q['cd'][i]))
r = D(op='segk', t=t, y=287); q = V(); chk('換版面：人不變', q['cd'][i] == [287, P5] and q['mx'][i][4][0] == P5[0], q['cd'][i]); r = D(op='segk', t=t, y='c5.1'); chk('也可以用原本的方格', V()['cd'][i] == ['c5.1', P5]); D(op='segk', t=t, n=12); chk('放十二支', len(V()['cd'][i][1]) == 12); D(op='segk', t=t, n=1); chk('只放一支', V()['cd'][i] == [0, [P5[0]]]); D(op='segk', t=t, K=P5); m = V()['mx'][i]; r = D(op='cell', t=t, i=2, k=K0[0]); chk('長按換一格', r['ok'] and V()['mx'][i][2][0] == K0[0], r); r = D(op='seg', i=i, k=K0[11]); chk('換主角', r['ok'] and V()['cd'][i][1][0] == K0[11] and len(V()['cd'][i][1]) == 5); n = len(V()['S']); r = D(op='cutat', t=V()['S'][i][0] + 1.1, k=K0[10]); q = V(); chk('邊播邊切一刀', r['ok'] and len(q['S']) == n + 1, r); r = D(op='uncut', i=i + 1); chk('拿掉那一刀', r['ok'] and len(V()['S']) == n, r)
# ❤
reset(); D(op='style'); v = V(); t0, t1 = v['S'][2][0], v['S'][3][0]; k = next(x for x in K0 if x not in v['cd'][2][1]); r = D(op='fav', t=t0, k=k); chk('❤ 馬上放進這一段', r['ok'] and k in V()['cd'][2][1], r); hit = 0
for _ in range(6): D(op='dice'); q = V(); hit += any(k in c[1] and min(t1, q['S'][n + 1][0] if n + 1 < len(q['S']) else b) - max(t0, q['S'][n][0]) > .5 * (t1 - t0) for n, c in enumerate(q['cd']))
chk('怎麼重排都在', hit == 6, hit); D(op='fav', t=t0, k=k); chk('再按一次拿掉', not p.get('fv'))
# 鎖住
reset(); D(op='style'); v = V(); D(op='sec', t=v['S'][5][0]); D(op='seclk', i=0, on=1); x = SG.secs(p)[0][1]; f = lambda q: [[s[0], c] for s, c in zip(q['S'], q['cd']) if s[0] < x - .05]; f0 = f(V()); same = 0; n = set()
for _ in range(4): D(op='dice'); q = V(); same += f(q) == f0; n.add(json.dumps(q['cd']))
chk('鎖住的那一段怎麼重排都一樣，後面會變', same == 4 and len(n) > 2, (same, len(n), f0, f(q))); chk('鎖住的不能改', not D(op='segk', t=f0[1][0], n=3)['ok'])
D(op='no', k=K0[8], on=1); q = V(); chk('刪掉一天：每一段都沒有她、鎖住的不受影響', not any(K0[8] in c[1] for c in q['cd']) and [z for z in f0 if K0[8] not in z[1][1]] == [z for z in f(q) if z in f0], q['cd'])
# 換場的三種、造型的選法
for s_ in (0, 2): reset(); D(op='style'); D(op='set', stg=s_); q = V(); chk(f'換場 {s_}', bool(q['hv']) == bool(s_) and (s_ != 2 or all(len(set(q['cd'][n][1]) - set(q['cd'][n - 1][1])) <= 1 for n in range(1, len(q['S'])) if any(abs(q['S'][n][0] - h) < .02 for h in q['hv']))), q['cd'])
D(op='set', ls='eye,half'); chk('只要眼睛、半張臉', all(L.get(c[0])['f'] in ('eye', 'half') for c in V()['cd'] if c[0]), V()['cd']); D(op='set', ls='old'); chk('換回方格', all(not c[0] or str(c[0])[0] == 'c' for c in V()['cd']), V()['cd']); D(op='lhid', y=23, on=1); D(op='lfav', y=62, on=1); D(op='set', ls='fav'); chk('只用喜歡的', any(c[0] == 62 for c in V()['cd']) or all(len(c[1]) != 4 for c in V()['cd']), V()['cd'])
reset(); D(op='style'); r = D(op='whole', y=148); q = V(); chk('整首十二對眼睛', r['ok'] and len(q['S']) == 1 and len(q['mx'][0]) == 12 and all(c[5] == 1 for c in q['mx'][0]), r); r = D(op='out'); chk('輸出單', r['ok'] and p['R'][-1]['spec']['mb'] == [1], r)
# 眼睛真的在那一格正中間
lk = SG.look(w, C1); z = next(c for c in q['mx'][0] if c[0] == C1); tr = q['tps'][f'{C1}|{z[8]}']; e = []
for n in range(10, 230, 17):
    P = lk['P'][n]; tt = n / 5 + SG.off(p, C1); c = CP.tat(tr, tt); ex, ey = (P[3] + P[6]) / 2000, (P[4] + P[7]) / 2000; e.append((abs((ex - c[0]) / c[2] - .5), abs((ey - c[1]) / c[3] - .5)))
chk('雙眼在格子正中間', max(q_[0] for q_ in e) < .06 and max(q_[1] for q_ in e) < .22, e)
# 歌詞
LY = SG.lyric(w, p); X = lambda st, am: KN.lay(LY, st, 0, 1.0, None, (.4, .36), amt=am); chk('歌詞 100%＝原本的', all(X(s, 1.0) == KN.lay(LY, s) for s in range(4, 20))); chk('收斂以後：重點字變小、不歪、還是有變色', max(z[5] for z in X(8, .15)) < .6 * max(z[5] for z in X(8, 1)) and max(abs(z[9]) for z in X(14, 0)) < .1 and {z[6] for z in X(8, .15)} == {z[6] for z in X(8, 1)}); chk('新的三種', all(len(X(s, .5)) > 20 for s in (17, 18, 19)) and len(KN.STY) == 20)
# 工人那邊
sys.modules.update(_NP); sys.path.insert(0, APP); import singlab_core as C, tempfile, subprocess
d = tempfile.mkdtemp(); C.sg_mask(d + '/a.pgm', 200, 100, [100, 0, 200, 100, 0, 100]); m = np.frombuffer(open(d + '/a.pgm', 'rb').read()[-20000:], np.uint8).reshape(100, 200); chk('遮罩：三角形', m[90, 100] == 255 and m[5, 5] == 0 and abs(m.mean() / 255 - .5) < .01, m.mean()); C.sg_mask(d + '/a.png', 200, 100, [0, 0, 200, 0, 200, 100, 0, 100], 10); o = subprocess.run(['ffmpeg', '-v', 'error', '-i', d + '/a.png', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], capture_output=True).stdout; o = np.frombuffer(o, np.uint8).reshape(100, 200, 4); chk('白邊', o[50, 3, 3] == 255 and o[50, 100, 3] == 0)
x = np.concatenate([np.zeros(44100), .3 * np.sin(np.arange(88200) / 20)]).astype(np.float32); u = C.sg_ve(np.stack([x, x]), 44100); chk('人聲大小', len(u) == 12 and max(u[:4]) == 0 and min(u[4:]) > 90, u)
# 四分鐘、二十支：按一下要多久
reset(); X_ = [f'{n:02d}' * 6 for n in range(80, 88)]
for n, k in enumerate(p['K'] + X_):
    z = K0[n % 12]
    if k in X_: p['K'].append(k); [p[q].__setitem__(k, copy.deepcopy(p[q][z])) for q in ('T', 'px', 'al', 'vol')]; p['vol'][k] = 0; p['xt']['lk'][k] = dict(p['xt']['lk'][z])
for k in p['K']: p['px'][k]['d'] = 240.0; q = SG.look(w, K0[p['K'].index(k) % 12]); SG.S(w)['lk'][k] = dict(q, fps=10.0, P=(q['P'] * 11)[:2400])
SG.S(w)['ly'][p['lyk']] = {'L': [[3 + n * 4.0, 6.4 + n * 4.0, list('風吹起了從前'), [3 + n * 4.0 + q * .5 for q in range(6)]] for n in range(58)]}; p['bt'] = [round(.5 * n, 3) for n in range(480)]; t = time.time(); D(op='style', full=1); t1 = time.time() - t; v = V(); t = time.time(); D(op='segk', t=v['S'][20][0], n=6, full=1); t2 = time.time() - t; z = len(json.dumps(v)) // 1024; print('   四分鐘 20 支：排一次', round(t1, 1), '秒、改一段', round(t2, 1), '秒、一份', z, 'KB，', len(v['S']), '段'); chk('長歌也不會太久', t1 < 25 and t2 < 4 and z < 4000, (t1, t2, z))
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
