# V1.6.53 上一步／下一步、草稿、前面鎖住、YouTube 片段留 500 GB
src = open('/home/claude/hx2/t_v146.py').read().split("K = SG.show(p); a, b")[0]; exec(src)
for z in ('uh','rh','dr','hd','sx'): p.pop(z, None)
K = SG.show(p); a, b = SG.span(p); m = p['main']; k = K[1]; p['vol'] = {q: 100 if q == m else 0 for q in p['K']}; T = lambda v: [[s[0], s[1]] for s in v['S']]; J = lambda: SG.info(w, pid); V()
st = lambda: json.dumps([SG.snapd(p)[z] for z in SG.EDK if z != 'sq'] + [T(V()), V()['mx'], V()['tr'], V()['ev']], sort_keys=True)
X = [st()]
for d in (dict(op='set', vol={k: 40}), dict(op='set', sub=5), dict(op='set', cut='beat4'), dict(op='dice', v=1), dict(op='rg', k=k, v='h2'), dict(op='role', k=k, v='lead'), dict(op='cv', k=k, v=[[a+1,1],[a+3,0],[b,1]]), dict(op='set', mx='four'), dict(op='fix'), dict(op='seg', i=1, k=K[2]), dict(op='set', tr='open'), dict(op='adj', k=k, v=.2), dict(op='mir', k=k), dict(op='ly', o=.3), dict(op='up', k=K[2]), dict(op='set', main=k)):
    p.get('uh') and p['uh'][-1].update(t=0); u0 = len(p.get('uh') or []); r = D(**d); s2 = st(); s2 != X[-1] and len(p.get('uh') or []) == u0 and print('✘ 變了沒記', d); X.append(s2) if len(p['uh']) > u0 else print('  沒變', d, r)
n = J()['un']; chk('每個動作都記一步', n == len(X) - 1, (n, len(X)))
bad = []
for i in range(len(X) - 2, -1, -1):
    r = D(op='undo'); (r['ok'] and st() == X[i]) or bad.append(i)
chk('一路退回最前面，每一步都一樣', not bad, bad); chk('退到底', not D(op='undo')['ok'] and J()['rn'] == n); bad = []
for i in range(1, len(X)): r = D(op='redo'); (r['ok'] and st() == X[i]) or bad.append(i)
chk('再一路往前，每一步都一樣', not bad and not D(op='redo')['ok'], bad)
D(op='undo'); D(op='set', sub=2); chk('退回去再改別的：下一步清掉', J()['rn'] == 0); n = J()['un']; p['uh'][-1]['t'] = time.time(); [D(op='set', bk=x) for x in (90, 80, 70)]; chk('同一條拉桿連續拉算一步', J()['un'] == n + 1, (n, J()['un'])); D(op='undo'); chk('一次退回拉之前', p.get('bk') in (None, 100), p.get('bk'))
q = json.loads((SG.root(w) / 'p' / f'{pid}.json').read_text(encoding='utf-8')); chk('每按一下就存進硬碟（連上一步也在）', q['sub'] == p['sub'] and len(q['uh']) == len(p['uh'])); SG.S(w)['P'].clear(); p = SG.P(w, pid); chk('重開以後還能退', D(op='undo')['ok'])
# 草稿
s0 = st(); r = D(op='dsave', v='A01 這個我喜歡'); r2 = D(op='dsave'); dr = J()['dr']; chk('草稿：自己取名、沒取就編號', r['ok'] and [z['n'] for z in dr] == ['A01', 'A01 這個我喜歡'], dr); D(op='set', cut='s5'); D(op='dice', v=1); D(op='set', vol={q: 77 for q in K}); s1 = st(); chk('大改了', s1 != s0); D(op='dload', i=dr[1]['i']); chk('回到 A01：一模一樣', st() == s0); D(op='undo'); chk('回到草稿也可以退', st() == s1); D(op='dname', i=dr[0]['i'], v='大修版'); D(op='ddel', i=dr[1]['i']); chk('改名、刪掉', [z['n'] for z in J()['dr']] == ['大修版']); L = SG.plist(w); chk('清單看得到草稿和日期', L[0]['dr'][0]['n'] == '大修版' and L[0]['ut'] > 0, L[0])
# 鎖住前面
for mx, tr in (('off', 'cut'), ('all', 'mix')):
    for z in ('hd', 'sx', 'rg', 'cv', 'ld', 'cx', 'fixd', 'mw'): p.pop(z, None)
    p.update(cut='s5', vol={q: 100 if q == m else 0 for q in p['K']}, main=m, no=[], lk=[], tx={}); SG.replan(p); D(op='set', mx=mx, tr=tr); D(op='role', k=k, v='harm'); v0 = V(); t = v0['S'][len(v0['S']) // 2][0]; r = D(op='hold', t=t + .3); hd = max([q_[1] for q_ in J()['sx'] if q_[2]] or [0]); HDX = lambda: max([q_[1] for q_ in J()['sx'] if q_[2]] or [0]); pre = lambda v, h: [[s[0], s[1], c, x] for s, c, x in zip(v['S'], v['mx'], v['tr']) if s[0] < h - .05]; v1 = V(); chk(f'{mx} 鎖住，吸到那一刀，樣子不變', r['ok'] and abs(hd - t) < .02 and T(v1) == T(v0) and v1['mx'] == v0['mx'] and v1['tr'] == v0['tr'], (t, hd, r, T(v0), T(v1)))
    df = 0; bad = []
    for d in [dict(op='dice', v=1)] * 6 + [dict(op='set', cut='beat4'), dict(op='set', cut='lineh'), dict(op='set', mx='two'), dict(op='set', tr='open'), dict(op='dice', v=1), dict(op='set', mx=mx)]:
        D(**d); v = V(); df += [z for z in T(v) if z[0] >= hd] != [z for z in T(v0) if z[0] >= hd]
        if pre(v, hd) != pre(v0, hd): bad.append((d, pre(v, hd), pre(v0, hd)))
        if any(y[0] - x[0] < .25 for x, y in zip(v['S'], v['S'][1:])): bad.append(('太短', T(v)))
    chk(f'{mx} 怎麼重排，前面一格都沒動', not bad, bad[:1]); chk(f'{mx} 後面有變', df >= 6, df)
    e0 = V()['ev']; D(op='set', vol={k: 90}); D(op='dip', k=m, a=hd + 1, b=hd + 3); e = V()['ev']; at = lambda E, q, t: itp(t, E[q]); chk(f'{mx} 聲音：前面照舊、後面照新的', all(abs(at(e, q, x) - at(e0, q, x)) < .02 for q in K for x in (a + .5, (a + hd) / 2, hd - .1)) and abs(at(e, k, hd + 1) - .9) < .03 and at(e, m, hd + 2) < .02, [(at(e, q, hd - .1), at(e0, q, hd - .1)) for q in K])
    chk(f'{mx} 前面不能點到、後面可以', not D(op='seg', i=0, k=K[2])['ok'] and D(op='seg', i=len(V()['S']) - 1, k=next(q for q in K if q != V()['S'][-1][1]))['ok']); v2 = V(); h2 = v2['S'][-1][0]; D(op='hold', t=h2); v3 = V(); chk(f'{mx} 鎖往後推', HDX() >= h2 - .02 and T(v3) == T(v2)); D(op='dice', v=1); D(op='dice', v=1); chk(f'{mx} 推過以後，更長的前面都沒動', pre(V(), HDX()) == pre(v2, HDX())); D(op='hold'); chk(f'{mx} 解開：樣子先留著', HDX() == 0 and T(V())[:3] == T(v2)[:3])
t = V()['S'][2][0]; D(op='set', mx='four'); D(op='hold', t=V()['S'][3][0]); D(op='hold'); v = V(); i = next(i for i, z in enumerate(v['mx']) if z); z = [c[0] for c in v['mx'][i]]; D(op='cell', t=v['S'][i][0], i=1, k=next((q for q in K if q not in z), z[-1])); chk('解開以後，以前鎖住的那一張可以換', [c[0] for c in V()['mx'][i]][1] == next((q for q in K if q not in z), z[-1]), z); D(op='hold', t=(a + b) / 2); w.video_root = lambda: '/tmp'; r = SG.out(w, p, {}); chk('鎖住也能輸出', r['ok'], r)
# V1.6.54 分段鎖住、分段重排
for mx, tr, seed in (('off', 'cut', 0), ('all', 'mix', 3), ('four', 'open', 5)):
    for z in ('hd', 'sx', 'rg', 'cv', 'ld', 'cx', 'fixd', 'mw'): p.pop(z, None)
    p.update(cut='beat4', vol={q: 100 if q == m else 30 for q in p['K']}, main=m, no=[], lk=[], tx={}, sd=seed, vf=0); SG.replan(p); D(op='set', mx=mx, tr=tr); full = lambda v: [[s[0], s[1], c, x] for s, c, x in zip(v['S'], v['mx'], v['tr'])]; 
    def seg_(v, i):
        u, w_ = J()['sx'][i][:2]; F_ = full(v); at_ = lambda t: next(z for z in F_[::-1] if z[0] <= t); return [at_(u + (w_ - u) * (n_ + .5) / 24)[1:3] for n_ in range(24)] + [z for z in F_ if u + .1 < z[0] < w_ - .1]
    v0 = V(); D(op='sec', t=a + (b - a) * .2); D(op='sec', t=a + (b - a) * .75); X_ = J()['sx']; chk(f'{mx} 切成三段，樣子不變', len(X_) == 3 and full(V()) == full(v0), X_); D(op='seclk', i=1, on=1); chk(f'{mx} 鎖中間，樣子不變', full(V()) == full(v0) and [q_[2] for q_ in J()['sx']] == [0, 1, 0])
    A_ = [seg_(V(), i) for i in range(3)]; bad = []; ch = [0, 0, 0]
    for i in (0, 0, 0, 0, 2, 2, 2, 2, 0, 2):
        r = D(op='dice', i=i, v=1); B_ = [seg_(V(), q_) for q_ in range(3)]; ch[i] += B_[i] != A_[i]
        for q_ in range(3):
            if q_ != i and B_[q_] != A_[q_]: bad.append((i, q_, A_[q_], B_[q_]))
        A_ = B_
    chk(f'{mx} 重排哪一段就只動哪一段', not bad, bad[:1]); chk(f'{mx} 真的有換', ch[0] + ch[2] >= 5 and ch[2] >= 2, ch); chk(f'{mx} 鎖住的不給重排', not D(op='dice', i=1, v=1)['ok']); [D(op='dice', v=1) for _ in range(3)]; B_ = [seg_(V(), q_) for q_ in range(3)]; chk(f'{mx} 全部重排：只有鎖住的沒動', B_[1] == A_[1] and (B_[2] != A_[2] or B_[0] != A_[0]), (A_, B_))
    e0 = V()['ev']; D(op='set', vol={k: 90}); e = V()['ev']; at = lambda E, q, t: itp(t, E[q]); u, w_ = J()['sx'][1][:2]; chk(f'{mx} 中間的聲音照舊、前後照新的', abs(at(e, k, (u + w_) / 2) - .3) < .02 and abs(at(e, k, u - 1) - .9) < .02 and abs(at(e, k, w_ + 1) - .9) < .02 and all(y[0] >= x[0] for x, y in zip(e[k], e[k][1:])), e[k]); D(op='set', tr='fade'); v = V(); chk(f'{mx} 換過場：鎖住的不換', seg_(v, 1) == B_[1] and all(z[3] is None or z[3][0] in ('fade', 'cut') or u - .05 <= z[0] < w_ for z in full(v)), full(v)); s1 = st(); D(op='secdel', i=1); chk(f'{mx} 併起來、退回去', len(J()['sx']) == 2 and D(op='undo')['ok'] and st() == s1); D(op='secmv', i=1, t=J()['sx'][1][0] + 1.2); chk(f'{mx} 移切點', len(J()['sx']) == 3)
    D(op='hold'); chk(f'{mx} 全部解開', not any(q_[2] for q_ in J()['sx'])); v = V(); D(op='seceq', n=8); n = len(J()['sx']); chk(f'{mx} 平均切 8 段', 5 <= n <= 8 and full(V()) == full(v), J()['sx']); [D(op='seclk', i=q_, on=1) for q_ in range(n) if q_ != 3]; A_ = [seg_(V(), q_) for q_ in range(n)]; [D(op='dice', v=1) for _ in range(3)]; B_ = [seg_(V(), q_) for q_ in range(n)]; chk(f'{mx} 八段鎖七段，只動那一段', all(A_[q_] == B_[q_] for q_ in range(n) if q_ != 3), [(q_, A_[q_], B_[q_]) for q_ in range(n) if q_ != 3 and A_[q_] != B_[q_]][:1]); D(op='seclk', i=3, on=1); chk(f'{mx} 全鎖了就不重排', not D(op='dice', v=1)['ok'] and full(V())); D(op='seceq', n=1); chk(f'{mx} 分段清掉', len(J()['sx']) == 1 and not p.get('sx'))
# 上一版存的「前面好了」
SG.replan(p); p.pop('hd', None); v0 = V(); t = v0['S'][2][0]; G_ = SG.grab(w, p); p['hd'] = {'t': t, 'S': [z for z in G_['S'] if z[0] < t - .05], 'mx': G_['mx'], 'tr': G_['tr'], 'ev': {q: [z for z in e_ if z[0] <= t] for q, e_ in G_['ev'].items()}}; D(op='dice', v=1); D(op='dice', v=1); chk('上一版鎖住的，更新以後還是鎖著', T(V())[:2] == T(v0)[:2] and J()['sx'][0][2] == 1, (T(v0), T(V()), J()['sx'])); D(op='hold')
# 片段留 500 GB
import tempfile, importlib.util
sp = importlib.util.spec_from_file_location('core_', os.environ.get('TK_APP', '/home/claude/tiklive/app') + '/singlab_core.py'); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C); d0 = tempfile.mkdtemp(); now = time.time()
def mk(i, home, days):
    d = C.sg_dir(d0, f'{i:012x}'); open(d + '/full.mp4', 'wb').write(b'x' * 1000); C.jdump(d + '/from.json', {'t': now - days * 86400, 'home': home}); os.utime(d + '/full.mp4', (now - 9e4, now - 9e4)); return d
Y = [mk(i, 0, 10 - i) for i in range(8)]; H = [mk(20 + i, 1, 10 - i) for i in range(5)]; os.makedirs(d0 + '/songcut/_out'); C.SG_KEEP, C.SG_HOME = 5300, 2300; C.sg_room(d0, '', free=9e12); left = lambda L: [int(os.path.exists(d)) for d in L]; chk('YouTube 的超過就從最舊的刪，家裡有的另外算', left(Y) == [0, 0, 0, 1, 1, 1, 1, 1] and left(H) == [0, 0, 0, 1, 1] and os.path.exists(d0 + '/songcut/_out'), (left(Y), left(H)))
C.SG_KEEP = 9e9; C.SG_HOME = 9e9; C.sg_room(d0, Y[3], free=60e9 - 2500); chk('硬碟快滿：先清暫存的，再清最舊的；正在用的不動', left(H) == [0] * 5 and left(Y) == [0, 0, 0, 1, 0, 1, 1, 1], (left(Y), left(H))); C.sg_room(d0, '', free=9e12); chk('沒滿就都留著', sum(left(Y)) == 4)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
