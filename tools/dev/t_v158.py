# V1.6.57 一鍵回顧、日期
src = open('/home/claude/hx2/t_v146.py').read().split("K = SG.show(p); a, b")[0]; exec(src)
import subprocess, importlib.util, tempfile
for z in ('uh','rh','dr','hd','sx','ad','adk','hm','dts','dtx','dty','dtz','dtf','ord'): p.pop(z, None)
p.update(vf=0,sub=1); m = p['main']; K = SG.show(p); a, b = SG.span(p); W0 = sorted(K, key=lambda k: p['T'][k]['w']); p['vol'] = {q: 100 if q == m else 0 for q in p['K']}; V(); s0 = SG.snapd(p)
r = D(op='retro', n=1); v = V(); S = v['S']; chk('一次：一支一格、照日期', r['ok'] and [s[1] for s in S] == W0, S); L = [(S[i + 1][0] if i + 1 < len(S) else b) - s[0] for i, s in enumerate(S)]; chk('差不多平均', max(L) < 1.95 * min(L), L)
r = D(op='retro', n=2); v = V(); S = v['S']; chk('兩次：照日期輪兩輪', [s[1] for s in S] == W0 * 2, S); chk('輪到誰就誰唱', p['vf'] == 1); e = v['ev'] or {}; hv = {p['vol'][k] for k in p['K'] if k != m}; chk('和聲每個人一樣、越多人越小', hv == {round(35 / 3 ** .5)}, hv); D(op='set', hm=60); chk('一起調', {p['vol'][k] for k in p['K'] if k != m} == {round(60 / 3 ** .5)})
dt = V()['dt']; tx = lambda k: time.strftime('%Y.%m.%d', time.localtime(p['T'][k]['w'])); chk('日期跟著畫面', [(z[0], z[6]) for z in dt] == [(round(s[0], 3), tx(s[1])) for s in S] and dt[0][1] == dt[1][0], dt[:2]); D(op='set', dtf=2); chk('年月日', '年' in V()['dt'][0][6] and V()['dt'][0][6].endswith('日'), V()['dt'][0]); D(op='set', dtf=0)
D(op='sec', t=S[4][0]); D(op='seclk', i=0, on=1); [D(op='dice', v=1) for _ in range(3)]; S2 = V()['S']; chk('鎖住前面，後面重排', [s[:2] for s in S2[:4]] == [s[:2] for s in S[:4]], (S, S2)); un = J_ = SG.info(w, pid)['un']; n = un; 
while D(op='undo')['ok']: pass
chk('一路退回原本的', {z: x for z, x in SG.snapd(p).items() if z not in ('sq',)} == {z: x for z, x in s0.items() if z not in ('sq',)}, [(z, SG.snapd(p)[z], s0[z]) for z in s0 if z != 'sq' and SG.snapd(p)[z] != s0[z]])
D(op='retro', n=2); D(op='set', mx='four'); v = V(); i = next(i for i, x in enumerate(v['mx']) if x); t0 = v['S'][i][0]; chk('多格：每一格自己的日期', len([z for z in v['dt'] if z[0] == round(t0, 3)]) == len(v['mx'][i])); D(op='set', lay='grid'); chk('幾格一起：每一格都有', len(V()['dt']) == len(K)); D(op='set', lay='cut'); D(op='set', mx='off')
for st in range(1, 6):                                                           # 輸出的字幕檔真的畫一張
    D(op='set', dts=st, dtx=86, dty=94, dtz=130); w.video_root = lambda: '/tmp'; p['R'] = []; SG.out(w, p, {}); sp = p['R'][-1]['spec']
    if st == 1:
        sp_ = importlib.util.spec_from_file_location('core_', '/home/claude/tiklive/app/singlab_core.py'); C = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(C); x, y, em = sp['dt']['L'][0][2:5]; chk('貼邊也不會跑出去', x + em * .56 * 5 < 1080 and y < 1920 - em * .5, sp['dt']['L'][0])
    A = C.sg_dass(sp.get('ass'), sp['dt'], sp['t0'], sp['t1']); f = f'/tmp/dt{st}.ass'; open(f, 'w', encoding='utf-8-sig').write(A); r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=0x3a5a80:s=1080x1920:r=30:d=2', '-vf', f'ass={f}', '-ss', '1', '-frames:v', '1', f'/tmp/dt{st}.png'], capture_output=True); chk(f'D0{st + 1} 畫得出來', r.returncode == 0 and not r.stderr and A.count('\nStyle: ') == 2, r.stderr[-300:])
A = C.sg_dass(None, sp['dt'], sp['t0'], sp['t1']); chk('沒有字幕也可以只有日期', 'Style: DT' in A and 'Dialogue' in A)
print('全部通過' if ok else '★ 有錯'); os._exit(0)
