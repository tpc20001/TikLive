exec(open('/home/claude/hx2/load.py').read())
import json, time, types, random
W = object.__new__(app.MainWindow)
W.sysmon = types.SimpleNamespace(data={'cpu': 35, 'ram': 60, 'gpus': [{'name': 'NVIDIA GeForce GTX 1060 6GB', 'use': 22, 'temp': 61}], 'disk_busy': {'C:': 12, 'R:': 40}})
W._net_rx_rate = 3e6; W._net_tx_rate = 1e5; W.video_recorders = {1: 1}; W.experiment_recorders = {}
S = {'busy': False, 'qn': 12, 'cur': '', 'pz': '', 'msg': ''}; W._jh_S = lambda: S; W._jh_why_not = lambda: 'CPU 忙（85%）'
W._hl_state = lambda: {'running': False, 'left': 30, 'wait': ''}
W.cfg = lambda k: {'stt.auto': True, 'hl.pause': True, 'hl.on': True}.get(k)
W._cg2_level = lambda: 1; W._memx = lambda: {'me': 2.7 * 2**30}
t = time.time()
for i in range(3):
    W.__dict__['_res_a'] = None; W._res_acc(); W.__dict__['_res_a']['t0'] -= 61; W._res_acc(); time.sleep(0.3)
print(W._res_rows(t - 600, t + 10)[-1])
V = W._res_api(24); print('\n'.join(V['v']['lines'])); print(V['pts'][-1], V['now'])
