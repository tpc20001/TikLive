# 真的 MainWindow（幫手）＋真的中央：幫手的上限、暫停有沒有照中央
exec(open('/home/claude/hx2/load.py').read())
import json, time, tempfile, types, threading
from pathlib import Path
app.__dict__['PACKAGE_ROOT'] = Path(tempfile.mkdtemp()); sc = app._side_module('sched'); ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
def mk(role, nm='3060'):
    W = object.__new__(app.MainWindow); W._cfg = {}; W._hlp_role = lambda: role; W._hlp_nm = lambda: nm; W.pc_role = lambda: 'main'; W.pw = 'abcd'; W._web_pw_set = lambda: True; W._web_pw_check = lambda p: p == 'abcd'
    W.sysmon = types.SimpleNamespace(data={'cpu': 11.0, 'ram': 40.0, 'gpus': [{'use': 5.0}], 'disk_busy': {'C:': 3.0}}); W._wd_log = lambda t: None
    W.engine_status = {}; W.priority_streamers = set(); W.stream_live_start = {}; W.streamer_names = {}; W._hlp_game = lambda: False; W._hlp_gtemp = lambda: None; W._sb_want = lambda: ['ai']
    return W
C = mk(False); H = mk(True)
# 幫手直接把回報交給中央（不走網路）：把 _post 換掉
sc._post = lambda url, k, obj, timeout=4: sc.ingest(C, obj) if k == sc.key(C) else {'ok': False}
sc.pushed(H, {'urls': ['http://x:9061'], 'key': sc.key(C)})
H.__dict__['_hlp_j'] = {'a': {'st': 'run', 'kind': 'ai', 'pct': 10}}
cap0 = H._hlp_cap()
sc.step(H); chk('調度關著：照原本的拉桿、不暫停', H._hlp_cap_eff()[0] == cap0 and H._hlp_over() < 9 and sc.resp(H) is None, H._hlp_cap_eff())
sc.set_cfg(C, {'enabled': True}); sc.step(H); sc.step(H)
chk('調度開著、沒人用：給 95', H._hlp_cap_eff()[0] == min(cap0, 95) and '調度中心' in H._hlp_cap_eff()[1], H._hlp_cap_eff())
sc.ingest(C, {'from': '3060', 'app': 'SortCut', 'actions': [{'id': 'ai_brain', 'kind': 'compute', 'state': 'run'}]}); sc.step(H)
chk('SortCut 也接上中央：63%，而且不再用舊的一人一半', H._hlp_cap_eff()[0] == 63 and sc.peer(H, 'SortCut'), H._hlp_cap_eff())
H.__dict__['_sb'] = {'sc': {'want': True, 't': time.time()}}
chk('（舊的 sortcut.json 還在寫也不會再砍一半）', H._hlp_cap_eff()[0] == 63, H._hlp_cap_eff())
sc.ingest(C, {'from': '3060', 'app': 'SortCut', 'actions': [{'id': 'ai_brain', 'kind': 'compute', 'state': 'idle'}]})
sc.ingest(C, {'from': '3060', 'app': 'ComfyRemote', 'actions': [{'id': 'gen_video', 'kind': 'compute', 'exclusive': True, 'state': 'wait'}]}); sc.step(H)
chk('有人要整張卡：幫手暫停（_hlp_over 很大）、上限 5、寫原因', H._hlp_over() == 9.0 and H._hlp_cap_eff()[0] == 5 and '整張顯示卡' in H._hlp_cap_eff()[1], (H._hlp_over(), H._hlp_cap_eff()))
sc.step(H); r = sc.ingest(C, {'from': '3060', 'app': 'ComfyRemote', 'actions': [{'id': 'gen_video', 'kind': 'compute', 'exclusive': True, 'state': 'wait'}]})
chk('幫手報「在等」→ 對方可以跑', r['actions']['gen_video']['go'] is True, r)
sc.ingest(C, {'from': '3060', 'app': 'ComfyRemote', 'actions': [{'id': 'gen_video', 'kind': 'compute', 'exclusive': True, 'state': 'idle'}]}); sc.step(H); sc.step(H)
chk('對方做完 → 幫手自己接著跑', H._hlp_over() < 9 and H._hlp_cap_eff()[0] == min(cap0, 95) and sc.st(H)['mine']['ai_dance'][1] == 'run', (H._hlp_over(), H._hlp_cap_eff(), sc.st(H)['mine']))
sc.st(H)['cli']['ok'] -= 25
chk('中央 20 秒連不到 → 回到原本的拉桿（舊的一人一半也回來）', H._hlp_over() < 9 and H._hlp_cap_eff()[0] == max(10, int(cap0 / 2)), H._hlp_cap_eff())
# 1060：CPU 緊的時候把別套壓低
C.sysmon.data['cpu'] = 91.0; sc.step(C); r = sc.ingest(C, {'from': '1060', 'app': 'SortCut', 'actions': [{'id': 'ai_brain', 'kind': 'compute', 'state': 'run'}]})
chk('1060 的 CPU 九成：別套只給 10%，TikLive 自己不受限', r['actions']['ai_brain']['share'] == 10 and r['cpu_share'] == 10 and sc.st(C)['cli']['r']['cpu_share'] == 100, r)
C.sysmon.data['cpu'] = 20.0
for i in range(7): sc.step(C)
r = sc.ingest(C, {'from': '1060', 'app': 'SortCut', 'actions': [{'id': 'ai_brain', 'kind': 'compute', 'state': 'run'}]})
chk('CPU 降下來 30 秒後放回共用上限', r['actions']['ai_brain']['share'] == min(95, int(C._hlp_cap())), r)
print('全部通過' if ok else '有失敗')
