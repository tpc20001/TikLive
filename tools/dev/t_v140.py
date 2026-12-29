# V1.6.45 4080 幫忙聽唱歌、B01 顯示卡版和省 CPU 版
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types, os, hashlib
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
SM = app._side_module; SL = SM('singlab'); C = SM('sched'); H = SM('hlp2'); T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; LG = []
M = object.__new__(app.MainWindow); M._wd_log = M._jh_log = LG.append; M._hlp_role = lambda: False; M.pc_role = lambda: 'main'; SL.root = lambda w: T; M._jh_cfg = lambda: {}; ON = [True]; OFF = ['']
H.on = lambda w: True; H.P = lambda w: types.SimpleNamespace(_hlp_ping=lambda: {'ok': 1} if ON[0] else None, _p=1); C.off = lambda w, a: OFF[0] if hasattr(w, '_p') else ''; C.cfg = lambda w: CF; CF = {}; SL.lab_need = lambda w: ''; SL.hold_on = lambda w, sec=0: None; SL.hold_off = lambda w: None; SL.start4 = lambda w: S4.append(1); S4 = []
MK = {}; SL.a_mark = lambda w, sid, **k: MK.__setitem__(sid, k); SL.a_done = lambda w: {}; CA = [(1, 'u', 'lo', 0), (2, 'u', 'lo', 0), (3, 'u', 'yt', 0)]; SL.auto_cands = lambda w, fresh=False: [x for x in CA if x[0] not in MK or MK[x[0]].get('st') == 'wait' and MK[x[0]]['nx'] < time.time()]
M._hist_ranges = lambda s: []; SL.parts_of = lambda w, s: ([{'i': 0, 'a': 0, 'dur': 3600}], 'lo'); M._web_db = lambda q, a=(): [('2026-12-01T00:00:00', '2026-12-01T01:00:00')]; M._sg2_users = lambda: {'u'}
SL.cfg(M).update(key='a' * 48, key4='b' * 48, b1228=1); sha = SL.core()['sha']; idle = {'idle': 1}; P4 = lambda st=idle, **k: SL.poll4(M, dict({'sha': sha, 'st': st}, **k)); P3 = lambda st=idle: SL.poll(M, {'sha': sha, 'st': st})
r = P4(); j = r.get('job'); chk('4080：拿到一場來聽', j and j['sid'] == 1 and j['auto'] and 'models' in j, r); r3 = P3(); chk('3060：有檔案的讓給 4080，自己做只剩 YouTube 的', r3.get('job', {}).get('sid') == 3, r3.get('job')); chk('做到一半：不會再派', not P4({'run': j['run'], 'k': 2, 'f': .5}).get('job'))
SL.jl = SL.jl; (T / 'x').mkdir(); M._jh_d = lambda: T / 'x'; SL.finish(M, {'run': j['run'], 'ok': True, 'res': {'songs': [{'a': 1}], 'sec': 100, 'aud': 3600, 'tm': [], 'dur': 3600}}, '4080'); chk('結果收得回來、記得是誰聽的', MK[1]['st'] == 'cut' and MK[1]['m'] == '4080' and any('4080 花' in x for x in LG), (MK, LG)); j = P4()['job']; chk('接著下一場', j['sid'] == 2)
SL.finish(M, {'run': j['run'], 'ok': False, 'err': 'x'}, '4080'); chk('4080 失敗：不算那一場壞', MK[2]['st'] == 'wait' and 'try' not in MK[2], MK[2]); MK[2]['nx'] = 0; j = P4()['job']; SL.finish(M, {'run': j['run'], 'ok': False, 'err': 'x'}, '4080'); chk('連兩次：六小時內改由 3060 聽', not P4().get('job') and not SL.s4_live(M)); MK[2]['nx'] = 0; SL.L(M)['cur'] = None; chk('3060 接手', P3().get('job', {}).get('sid') == 2)
SL.L(M)['cur'] = None; SL.s4(SL.L(M))['off'] = 0; MK.clear(); OFF[0] = '停'; chk('4080 的聽唱歌按了先停：不派', not P4().get('job')); OFF[0] = ''; ON[0] = False; chk('4080 沒開：3060 照舊', P3()['job']['sid'] == 1); SL.L(M)['cur'] = None; ON[0] = True
C._force = lambda w, c, k: 1; P4({'run': 'x'}); chk('你按了 3060 強制繼續：3060 也聽', SL.auto_next(M) and SL._turn(M, SL.L(M))['sid'] == 1); C._force = lambda w, c, k: 0
j = P4()['job']; chk('同一場不會兩台一起聽', SL._turn(M, SL.L(M))['sid'] == 3); r = P4({'run': j['run'], 'k': 0}, sha='old'); chk('換新版：先停再換', r.get('stop') == j['run'], r); SL.finish(M, {'run': j['run'], 'ok': False, 'stopped': 1, 'err': '停掉了'}, '4080'); chk('停掉的：之後再聽，不算失敗', MK[1]['st'] == 'wait')
SL.lab_need = lambda w: 'songcut'; chk('實驗室要用：先不聽唱歌', not P4().get('job')); SL.lab_need = lambda w: ''
# B01
F = {f['id']: f for f in SL.core()['ns']['FLOWS']}; st = SL.core()['ns']['flow_steps']; chk('B01 多兩種：同樣三種同時做', [x[0] for x in st(F['f7'])] == [x[0] for x in st(F['f8'])] == [x[0] for x in st(F['f1'])] and F['f7']['asr'] == 'whisper' and F['f8']['lite'] == 1)
SL.cfg(M).pop('b1228'); SL.index = lambda w: [{'sid': 7, 'wf': SL.AUTO_WF, 'ok': True, 't': 5, 'rg': [100, 1900]}, {'sid': 8, 'wf': 'w1', 'ok': True, 't': 9, 'rg': [0, 100]}]; ST = []; o_ = SL.start; SL.start = lambda w, d: (ST.append(d), {'ok': True, 'message': 'ok'})[1]; SL.L(M)['agt'] = time.time(); SL.L(M)['q'] = []; SL.bench(M); SL.bench(M); chk('自動排一次比較：他上次那一段、只排一次', len(ST) == 1 and ST[0]['sid'] == 7 and SL.rg_of(ST[0]) == (100, 1900) and ST[0]['wfs'] == [SL.AUTO_WF, 'f7', 'f8'], ST)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
