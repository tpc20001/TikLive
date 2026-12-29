# V1.6.51 ✂ 出場區間、音量曲線、主唱／和聲、換格子
import sys, time
src = open('/home/claude/hx2/sc/srv_sg.py').read().split('class HD(')[0]; sys.argv = ['x', '0']; exec(src)
def itp(t, L):
    for (x, y), (x2, y2) in zip(L, L[1:]):
        if t <= x2: return y + (y2 - y) * max(0, t - x) / (x2 - x)
    return L[-1][1]
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
pid = SG.ids(w)[0]; p = SG.P(w, pid); p.update(R=[], aj={}, mr={}, fx={}, lay='cut', cut='s5', sq={}, tr='cut', tx={}, lk=[], mx='off', mw={}, vf=0, sub=0, no=[]); [p.pop(k, None) for k in ('rg', 'ld', 'cv', 'cx', 'fixd', 'du', 'cr')]; D = lambda **k: SG.do(w, dict(k, id=pid)); V = lambda: SG.view(w, pid)
K = SG.show(p); a, b = SG.span(p); m = p['main']; k = K[1]; print('  ', len(K), '支', a, b); p['vol'] = {q: 100 if q == m else 0 for q in p['K']}
def scr(v):
    o = {q: 0.0 for q in K}; S = v['S']
    for i, s in enumerate(S): o[s[1]] += (S[i + 1][0] if i + 1 < len(S) else b) - s[0]
    return o
v0 = V(); chk('沒用到新功能：跟以前一樣（沒有曲線）', v0['ev'] == {}); r = D(op='rg', k=k, v='h2'); g = p['rg'][k]; v = V(); u = scr(v); print('  ', '區間', g, '各出來幾秒', {q[:3]: round(x, 1) for q, x in u.items()}, '以前', {q[:3]: round(x, 1) for q, x in scr(v0).items()})
chk('只在後半段出來', r['ok'] and abs(g[0] - (a + b) / 2) < 4 and g[1] >= b - .1 and all(s[0] >= g[0] - .1 for s in v['S'] if s[1] == k) and u[k] > 0, (g, v['S'])); chk('整支影片裡差不多一樣多', u[k] >= .5 * (b - a) / len(K), u)
D(op='role', k=k, v='lead'); e = V()['ev']; at = lambda q, t: itp(t, e[q]); t2 = g[0] + 3; t1 = a + 2
chk('後半段由她主唱：前面沒她的聲音、後面換她，原本的停', at(k, t1) == 0 and at(k, t2) >= .99 and at(m, t1) >= .99 and at(m, t2) < .01, (at(k, t1), at(k, t2), at(m, t1), at(m, t2))); w_ = [at(k, g[0] + x) for x in (-.4, -.1, 0, .1, .4)]; chk('慢慢進來，不是突然', w_[0] == 0 and 0 < w_[2] < 1 and w_[4] > .95 and w_ == sorted(w_), w_)
D(op='set', du=30); e = V()['ev']; chk('原本的主唱改成小聲和聲', abs(at(m, t2) - .3) < .02); D(op='role', k=k, v='harm'); e = V()['ev']; chk('改當和聲', abs(at(k, t2) - .35) < .02 and at(m, t2) > .99, at(k, t2))
D(op='dip', k=k, a=g[0] + 3, b=g[0] + 5); e = V()['ev']; q = [at(k, g[0] + x) for x in (2.2, 2.75, 4, 5.25, 5.8)]; chk('聊天那一截關掉，頭尾淡掉', abs(q[0] - .35) < .02 and 0 < q[1] < .35 and q[2] < .01 and 0 < q[3] < .35 and abs(q[4] - .35) < .02, q); n = len(p['cv'][k]); D(op='dip', k=k, a=g[0] + 2.5, b=g[0] + 5.5); chk('再關大一點：不會越疊越多點', len(p['cv'][k]) == n, p['cv'][k])
D(op='cv', k=k, v=[[g[0], .2], [b, 1]]); e = V()['ev']; q = [at(k, g[0] + (b - g[0]) * x) for x in (.12, .5, .9)]; chk('慢慢補上來', q == sorted(q) and q[0] < .15 and q[2] > .3, q); chk('曲線的點不會太多', max(len(z) for z in e.values()) < 900, [len(z) for z in e.values()])
D(op='set', vf=1); v = V(); e = v['ev']; S = v['S']; i = next(i for i, s in enumerate(S) if s[1] not in (m, k)); tt = S[i][0] + .5; chk('「畫面換到誰就誰唱」一起用', at(S[i][1], tt) > .9 and at(m, tt) < .4, (S[i], at(S[i][1], tt), at(m, tt))); D(op='set', vf=0)
bad = D(op='rg', k=k, v=[a, a + 1]); chk('太短不行', not bad['ok'] and k in p['rg']); X = [D(op='rg', k=q, v='h2') for q in K]; chk('不能弄到有一段都沒人', not X[-1]['ok'] and len(p['rg']) == len(K) - 1, [x['message'] for x in X]); [D(op='rg', k=q, v=None) for q in K]; chk('從頭到尾：拿掉', not p.get('rg'))
D(op='rg', k=m, v='h2'); v = V(); chk('主唱設成後半段：前面換別人開頭', v['S'] and v['S'][0][1] != m and all(s[0] >= p['rg'][m][0] - .1 for s in v['S'] if s[1] == m), v['S'][:3]); D(op='rg', k=m, v=None)
D(op='set', mx='four'); D(op='rg', k=k, v='h2'); v = V(); gk = p['rg'][k][0]; chk('田字：前半段也沒有她', all(all(c[0] != k for c in z) for s, z in zip(v['S'], v['mx']) if z and s[0] < gk - .1), v['mx']); i = next((i for i, z in enumerate(v['mx']) if z and len(z) >= 2), -1); chk('有田字可以測', i >= 0)
z = v['mx'][i]; t = v['S'][i][0]; on = [c[0] for c in z]; nw = next((q for q in K if q not in on), None) or on[-1]; r = D(op='cell', t=t, i=1, k=nw); v2 = V(); z2 = [c[0] for c in v2['mx'][i]]; chk('點一格換人：只動那一格，其他都不變', r['ok'] and z2[1] == nw and [s[:2] for s in v2['S']] == [s[:2] for s in v['S']] and all([c[0] for c in x or []] == [c[0] for c in y or []] for q, (x, y) in enumerate(zip(v['mx'], v2['mx'])) if q != i), (on, z2)); chk('換過的格子有切的位置', all(f'{c[0]}|{c[3]}x{c[4]}' in v2['tps'] for c in v2['mx'][i])); chk('已經定案', SG.info(w, pid)['fixd'] == 1); D(op='set', vol={m: 90}); chk('調別的：格子還在', [c[0] for c in V()['mx'][i]] == z2)
D(op='keep'); D(op='dice', v=1); chk('換一種切法：定案解除', not p.get('fixd') and not p.get('cx')); D(op='load', i=len(p['sv']) - 1); chk('記住的排法連格子、曲線一起回來', [c[0] for c in V()['mx'][i]] == z2 and p.get('rg') and p.get('cv'), V()['mx'][i])
r = SG.out(w, p, {}); sp = p['R'][-1]['spec']; chk('輸出：每一支帶自己的曲線', r['ok'] and all('ev' in z for z in sp['K']) and k in [z['k'] for z in sp['K']], r)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
