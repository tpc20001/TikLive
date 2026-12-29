exec(open('/home/claude/hx2/load.py').read())
import time
M = object.__new__(app.MainWindow); M.streamer_names = {'wuna': '巫娜'}
M._jh_cfg = lambda: {'sing_users': ['wuna']}
M.__dict__['_hlp_s'] = {'ai_cur': 'x', 'ai_now': {'sid': 1, 'u': 'wuna', 'sing': True}, 'ai_q': [{'sid': 2, 'u': 'b'}], 'ai_qn': 5}
M.__dict__['_hlp_al_run'] = True
M.__dict__['_hlp_pc'] = (time.time(), {'ai': {'inst': 'run', 'pct': 33, 'msg': '下載中', 'ok': True}})
print(M._hlp_ai_stat())
# _jh_cands sort
out=[(1,'a','S',0,100),(2,'wuna','AS',0,50),(3,'b','A',0,200)]
SGU={'wuna'}; out.sort(key=lambda x: (x[1] not in SGU, -x[4])); print(out)
M.__dict__['_hlp_al_run'] = False; M.__dict__['_hlp_s'] = {'ai_why': ''}
M._jh_cands = lambda: [(9, 'wuna', 'AS', 0, 1), (8, 'x', 'A', 0, 1)]
M._hlp_ai_cands = lambda local: [(1.0, 5, 'x', []), (2.0, 6, 'wuna', [])]
print(M._hlp_ai_stat())
