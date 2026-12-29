# V1.6.46 關機不開小程式、失敗的不重挑、自己停的自己接著做
import types, time, sys, subprocess, os
exec(open('/home/claude/hx2/load.py').read()); SM = app._side_module; ok = True
def chk(n, c, g=''):
    global ok; ok = ok and bool(c); print('✔' if c else '✘ 失敗', n, '' if c else str(g)[:600])
E = SM('osend'); role = [False]; w = types.SimpleNamespace(_hlp_role=lambda: role[0]); E.install(w); P1 = subprocess.Popen; E.install(w)
chk('只裝一次', subprocess.Popen is P1 and issubclass(P1, sys._tlm_popen0)); chk('平常照開', subprocess.run(['true']).returncode == 0 and subprocess.check_output('echo hi', shell=True) == b'hi\n')
N = E.name; chk('認得小程式', [N(x) for x in (['powershell', '-x'], r'C:\W\System32\nvidia-smi.exe', ['"C:\\a b\\cmd.exe"'], 'wmic cpu get', ['C:\\a\\ffmpeg.exe'])] == ['powershell', 'nvidia-smi', 'cmd', 'wmic', 'ffmpeg'], [N(x) for x in (['powershell'], 'wmic cpu get')])
sys._tlm_os_end = time.time()
def bl(a):
    try: subprocess.Popen(a).wait(); return False
    except FileNotFoundError: return False
    except OSError as e: return '關機' in str(e)
chk('正在關機：不開 PowerShell、nvidia-smi', bl(['powershell', '-x']) and bl(['nvidia-smi'])); chk('1060 正在關機：錄影、收尾要用的不擋', not bl(['true'])); role[0] = True; chk('幫手：全部不開', bl(['true'])); import threading; q = []; sys._tlm_os_end = time.time() - 43.5; t0 = time.time(); th = threading.Thread(target=lambda: q.append(bl(['true']))); th.start(); th.join(10); chk('幫手背景：停在原地，取消關機就接著做', q == [False] and time.time() - t0 > 1, q); sys._tlm_os_end = time.time() - 43.5; th = threading.Thread(target=lambda: q.append(subprocess.run(['false']).returncode)); t0 = time.time(); w_ = E.hold; sys._tlm_os_end = 0; p_ = subprocess.Popen(['false']); sys._tlm_os_end = time.time() - 43.5; th = threading.Thread(target=lambda: q.append(p_.wait())); th.start(); th.join(10); chk('被 Windows 收掉的：等一下才回報', q[-1] == 1 and time.time() - t0 > 1, q); sys._tlm_os_end = time.time() - 60; chk('取消關機：過一下恢復', not bl(['true']))
o = E.ending; sys.modules.pop(E.__name__, None); sys._tlm_osend = lambda: False; E.install(w); chk('熱更新：換新的、不會一層包一層', subprocess.Popen.__mro__[1] is sys._tlm_popen0)
OR = SM('oldrun'); n = time.time(); D = {'items': [{'v': 'A', 'ps': [{'v': 'A'}], 'st': 'err', 'nt': n - 86400, 'msg': 'YouTube 沒下載成功（影片不見了）'}, {'v': 'B', 'ps': [{'v': 'B'}], 'st': 'err', 'et': n - 8 * 86400, 'msg': 'x'}, {'v': 'C', 'ps': [{'v': 'C'}], 'st': 'err', 'et': n - 86400, 'msg': 'x'}], 'auto': 0, 'er': 3, 'why': '連續 3 部沒成功，先停下來（看下面的原因）'}
OR.load = lambda w: D; OR.save = lambda w, *a: None; chk('失敗的先跳過，過期才再試', OR.bads(w) == {'A', 'C'}, OR.bads(w))
row = lambda v: {'v': v, 'to': 'u', 'w': n - ord(v) * 90000, 'h': 1, 'd': 3600, 's': 'processed', 'f': v, 't': v}
OR.O = lambda w: types.SimpleNamespace(queue=lambda w: [row(v) for v in 'ABCD']); OR.roster = lambda w: {'u'}; OR.is_all = lambda r: False; OR.G = lambda w: {'_side_module': lambda n: types.SimpleNamespace(want=lambda w: False)}
g, why = OR.pick(w, first=True); chk('挑下一場：不會又挑到剛失敗的', g and g[0]['v'] in 'BD', (g, why)); g = OR.pick_yt(w); chk('先看那條也一樣', g and g[0]['v'] in 'BD', g); g, why = OR.pick(w, vid='A'); chk('他自己指定的：照做', g and g[0]['v'] == 'A', why)
L = []; w._wd_log = L.append; cnt = [0]
def gone(w): cnt[0] += 1; return cnt[0] > 2
OR._gone = gone; OR.threading = types.SimpleNamespace(Thread=lambda **k: types.SimpleNamespace(start=lambda: None)); role[0] = False; OR._again = lambda w: None; OR.fill = lambda w: ''; OR.runs = lambda w: []; OR.time = types.SimpleNamespace(time=time.time, sleep=lambda s: None); OR._kick(w); chk('自己停的：接著做', D['auto'] == 1 and D['er'] == 0 and L, D)
w.__dict__.pop('_oldrun_on', None); D.update(auto=0, why=''); OR._kick(w); chk('他自己按停的：不動', D['auto'] == 0)
D.update(auto=1, er=2); x = {'k': 1, 'st': 'run', 'bad': 4, 'tk': {}, 'ps': [{'v': 'Z'}]}
def boom(*a): raise RuntimeError('壞')
OR._s1 = boom; OR.up = lambda w: True; OR._one(w, x); chk('連三場壞：休息半小時、不整條停', D['auto'] == 1 and D['nt'] > time.time() + 1700 and x['st'] == 'err' and x['et'], (D['why'], x))
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
