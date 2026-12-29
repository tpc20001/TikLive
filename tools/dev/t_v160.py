# V1.6.59 你在用顯示卡，四套讓路
exec(open('/home/claude/hx2/load.py').read())
import threading, types, contextlib, json, tempfile, time, os, sys
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:700], flush=True)
SM = app._side_module; C = SM('sched')
P = {1: (0, 'explorer.exe'), 2: (1, 'gta5.exe'), 3: (1, 'chrome.exe'), 4: (1, 'videosift.exe'), 5: (4, 'odd_tool.exe'), 6: (99, 'python.exe'), 7: (1, 'dwm.exe'), 8: (1, 'anydesk.exe'), 9: (1, 'comfyui.exe'), 10: (9, 'comfyui.exe'), 11: (1, 'palworld-win64-shipping.exe'), 50: (1, 'tiklivemonitor.exe'), 51: (50, 'tlm_ai.exe')}
pe = {(p, '3D'): 90. for p in P} | {(2, 'VideoEncode'): 99., (77, '3D'): 90.}
chk('只剩遊戲和瀏覽器；四套、ComfyUI、Windows、遠端、認不出來的都不算', sorted(C.guests(pe, P, 50)) == [2, 3, 11], C.guests(pe, P, 50)); chk('只有編碼解碼：不算', not C.guests({(2, 'VideoDecode'): 90., (2, 'VideoEncode'): 90., (2, 'Copy'): 50.}, P, 50))
def play(seq, full=False, D=None, t=0., P_=P):
    D = {} if D is None else D; O = []
    for v in seq: O.append(C.guest_step(D, {k: float(x) for k, x in v.items() if x}, P_, t, full)[0]); t += 1.5
    return O, D, t
O, D, t = play([{2: 60}] * 12); chk('遊戲：10 秒左右開始讓', not any(O[:6]) and O[-1] and O.index(True) * 1.5 <= 12, O)
O, D, t = play([{2: 3}] * 60, D=D, t=t); chk('讀取畫面 90 秒：不會放掉', all(O))
O, D, t = play([{2: 70}] + [{2: 2}] * 110, D=D, t=t); chk('又玩起來重新算，之後低 3 分鐘才結束', all(O[:115 - 0][:100]) and O[-1] is True or O.index(False) * 1.5 >= 180, O.index(False) if False in O else O)
O, D, t = play([{2: 60}] * 10); O2, D, t = play([{}], D=D, t=t, P_={k: v for k, v in P.items() if k != 2}); chk('關掉遊戲：馬上結束', O[-1] and not O2[0])
chk('看影片、網頁 40%：不算', not any(play([{3: 40}] * 80)[0]) and not any(play([{3: 40}] * 80, True)[0])); chk('一下高一下低的：不算', not any(play([{2: 40}, {}, {}] * 40)[0])); chk('全螢幕遊戲：5 秒 10% 就算', True in play([{11: 15}] * 6, True)[0]); chk('量測漏一次不影響', play([{2: 50}] * 4 + [{}] + [{2: 50}] * 4)[0][-1])
# 中央
M = object.__new__(app.MainWindow); M._wd_log = lambda s: None; M._hlp_role = lambda: False; M.sysmon = types.SimpleNamespace(data={}); app.__dict__['PACKAGE_ROOT'] = Path(tempfile.mkdtemp()); (app.__dict__['PACKAGE_ROOT'] / '_DB_SSD').mkdir(); C.central_on = lambda w: True; app.__dict__['_nvml_rows'] = lambda: None
def rep(m, a, L, **k): return C.ingest(M, {'v': 2, 'from': m, 'app': a, 'ver': 'V', 'idle_s': 0, 'sys': {'cpu': 40, 'gpu': 60, 'ram': 30, 'vram': [5, 12]}, 'actions': [dict({'label': i, 'kind': 'compute', 'state': 'run'}, id=i, **(x or {})) for i, x in L.items()], **k})
def all_(**o):
    R = {}
    for _ in range(2):
        R['c'] = rep('3060', 'ComfyRemote', {'gen': None, 'comfy_desk': {'state': 'idle'}, 'gen_4080': {'machine': '4080'}}); R['s'] = rep('3060', 'SortCut', {'dance': None, 'cut': {'kind': 'encode'}}); R['f'] = rep('3060', 'FusionStitch', {'up': {'state': 'idle'}}); R['m'] = rep('1060', 'TikLive', {'rec': None}); R['q'] = rep('4080', 'TikLive', {'ai_dance': None}); R['t'] = rep('3060', 'TikLive', {'ai_dance': None, 'sing': {'state': 'wait'}}, **o); C.st(M)['calc'] = None
    return R
g = lambda r, i: r['actions'][i]; ot = {'other': {'gpu': 62, 's': 140}}
R = all_(**ot); chk('總開關關著：不會真的停、畫面看得到', g(R['t'], 'ai_dance')['go'] and 'you' not in R['t'] and C.state(M)['machines']['3060']['you'] == {'gpu': 62, 's': 140, 'on': 0}, C.state(M)['machines']['3060']['you'])
C.set_cfg(M, {'enabled': True}); C.set_cfg(M, {'tiers': {'ComfyRemote/*': 2}}); R = all_(); c0 = R['s']['cpu_share']; R = all_(**ot)
chk('3060 四套的顯示卡工作：停、放記憶體、寫原因', all(not z['go'] and z['unload'] and z.get('now') and z['why'] == '你在用顯示卡' for z in (g(R['t'], 'ai_dance'), g(R['t'], 'sing'), g(R['s'], 'dance'), g(R['c'], 'gen'), g(R['f'], 'up'))), R)
chk('剪片可以繼續、CPU 剩一半以下', g(R['s'], 'cut')['go'] and R['s']['cpu_share'] <= max(2, c0 / 2 + 1), (c0, R['s']['cpu_share'])); chk('4080、1060 照常', g(R['c'], 'gen_4080')['why'] != '你在用顯示卡' and g(R['q'], 'ai_dance')['why'] != '你在用顯示卡' and g(R['m'], 'rec')['go'] and R['m']['cpu_share'] == 100, (R['q'], R['m']))
chk('ComfyUI 自己按的不叫它讓', g(R['c'], 'comfy_desk')['why'] != '你在用顯示卡', R['c']); chk('告訴那台你在用', R['t'].get('you') == 1 and 'you' not in R['q'])
C.set_cfg(M, {'holds': {'SortCut/dance@3060': False}}); R = all_(**ot); chk('強制繼續的照跑', g(R['s'], 'dance')['why'] != '你在用顯示卡'); C.cfg(M)['forces'].clear()
C.set_cfg(M, {'yield_me': False}); R = all_(**ot); chk('關掉「我在用就讓路」：不停', g(R['t'], 'ai_dance')['why'] != '你在用顯示卡' and 'you' not in R['t']); C.set_cfg(M, {'yield_me': True}); R = all_(); chk('用完：接回來', g(R['t'], 'ai_dance')['why'] != '你在用顯示卡' and C.state(M)['machines']['3060']['you'] is None)
rep('1060', 'TikLive', {'rec': None}, **ot); C.st(M)['calc'] = None; chk('1060 報了也不理', not C.state(M)['machines']['1060'].get('you')); rep('3060', 'TikLive', {'a': None}, other={'gpu': 'x'}); chk('亂填的不收', not C.st(M)['rep'][('3060', 'TikLive')].get('other'))
all_(**ot); z = C.state(M); z['can'] = True; json.dump(z, open('/tmp/s160.json', 'w'), ensure_ascii=False)
# 幫手：量 → 回報
H = object.__new__(app.MainWindow); LG = []; H._wd_log = LG.append; H._hlp_role = lambda: True; H._hlp_game = lambda: False; C.central_on = lambda w: False; C.ptab = lambda w: P; T = [1000.]; rt = C.time; C.time = types.SimpleNamespace(time=lambda: T[0], monotonic=rt.monotonic, sleep=lambda s: None); C.helper_actions = lambda w: []; C.my_sys = lambda w: {}; C.me = lambda w: '3060'; H._hlp_usage = lambda: {}
H.sysmon = types.SimpleNamespace(data={'gpu_pe': {(2, '3D'): 95.}}, _gpu_c=1, _adapters={'0x00000000_0x0000AB12': {'vendor': 0x10DE}, '0x00000000_0x00000001': {'vendor': 0x8086}}, _pdh_array=lambda c: [('pid_2_luid_0x00000000_0x0000ab12_phys_0_eng_0_engtype_3D', 66.), ('pid_2_luid_0x00000000_0x00000001_phys_0_eng_0_engtype_3D', 29.), ('pid_3_luid_0x00000000_0x00000001_phys_0_eng_0_engtype_3D', 99.)])
for _ in range(10): C.guest_run(H); T[0] += 1.5
r = C.my_report(H); chk('回報只有數字，沒有程式名字', r.get('other') and r['other']['gpu'] == 66 and set(r['other']) == {'gpu', 's'} and 'gta' not in json.dumps(r).lower() + ''.join(LG).lower(), r.get('other')); H.sysmon._pdh_array = lambda c: [('pid_3_luid_0x00000000_0x00000001_phys_0_eng_0_engtype_3D', 99.)]
for _ in range(125): C.guest_run(H); T[0] += 1.5
chk('用完三分鐘：不報了、各記一行', 'other' not in C.my_report(H) and len(LG) == 2, LG)
chk('只有一張卡：直接用現成的', C.guest_pe(types.SimpleNamespace(data={'gpu_pe': {(2, '3D'): 5.}}, _adapters={'a': {'vendor': 0x10DE}})) == {(2, '3D'): 5.}); C.time = rt; print('全部通過' if ok else '★ 有錯'); os._exit(0)
