exec(open('/home/claude/hx2/load.py').read())
import time, json, tempfile
from pathlib import Path
M = object.__new__(app.MainWindow); M.streamer_names = {}
d=Path(tempfile.mkdtemp(dir='/tmp/claude-0'))
CF={'sing_users':['wuna']}; M._jh_cfg=lambda: CF
M._web_db=lambda q,a: [('wuna',1765800000,'x','2026-12-15T05:00:00')] if 'username, live' in q else [(30,1765800000,'x','2026-12-15T05:00:00','ENDED')]
st={'sdone':{'30':{'st':'done','n':0,'u':'wuna'}},'items':{}}
M._jh_load=lambda k,dd=None: st.setdefault(k,{})
M._jh_save=lambda k: None
M._jh_cands=lambda dk='done': []
M._jh_grades=lambda: {'wuna':'AS'}
M._jh_d=lambda: d
M._jh_ai_p=lambda sid: d/f'{sid}.json'
import random
P=[[i*5, .05 if (i//40)%2 else .2, .2, .7 if (i//40)%2==0 else .1] for i in range(400)]
(d/'30.json').write_text(json.dumps({'t':1,'files':{'a.mp4':{'ver':'1.0.6','sg':{'p':P}}}}))
M._hist_ranges=lambda sid: [(0.0, 2000.0, 'a.mp4', 0.0)]
M._vb_index=lambda: {}
M._experiment_ffmpeg=lambda: None
M._stt_sub=lambda sid: {'segs':[]}
M._jh_S=lambda: {'lk':__import__('threading').Lock()}
M._jh_log=lambda m: print('LOG',m[:300])
M._jh_do_sing=lambda sid,u,t0,sub,P: ('done', len(M._jh_sing_segs(P)))
print(M._jh_sing_force(30)); time.sleep(1.5)
for x in M._sing_fx[30]['steps']: print(x)
print(open(d/'sgdiag'/'30.csv',encoding='utf-8-sig').read()[:150])
