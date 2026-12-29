exec(open('/home/claude/hx2/load.py').read())
import time, json, tempfile
from pathlib import Path
M = object.__new__(app.MainWindow); M.streamer_names = {}
CF={'sing_users':['wuna'],'redo_t':{'wuna':int(time.time())-600}}
M._jh_cfg=lambda: CF
M._web_db=lambda q,a: [(30,1765800000,'2026-12-15T01:00:00','2026-12-15T05:00:00'),(29,None,'2026-12-14T01:00:00','2026-12-14T04:00:00')]
st={'done':{'30':{'st':'done','t':1765810000,'u':'wuna'}},'sdone':{'30':{'st':'done','n':0,'t':1765811000,'u':'wuna','av':'1.4.85','sec':3.2,'dg':{'min':240,'mx':0.31,'p90':0.12,'hi':30,'mu':120}}},'items':{'a':{'k':'sing','sid':29,'song':'成都','art':'趙雷','d':200}}}
M._jh_load=lambda k,d=None: st.get(k,d if d is not None else {})
M._vb_index=lambda: {30:['/nope/a.mp4']}
M._yt_linkmap=lambda: {29:'x'}
M._stt_sub=lambda sid: {'segs':[1,2,3]}
M._jh_feat_ready=lambda sid: True
d=Path(tempfile.mkdtemp(dir='/tmp/claude-0'))
M._jh_ai_p=lambda sid: d/f'{sid}.json'
(d/'30.json').write_text(json.dumps({'t':1765810500,'files':{'a.mp4':{'ver':'1.0.6','sg':{'p':[[0,.1,.1,.5]]*600},'mo':[[1,.1]],'sec':900,'at':1765810500,'av':'1.4.84'}}}))
M._jh_cands=lambda: [(29,'wuna','AS',0,1)]
M._jh_S=lambda: {'swt':{}}
M._hlp_base=lambda: ''
M.__dict__['_jh_shc']=(time.time(),{29})
r=M._jh_sing_dbg('wuna'); print(json.dumps(r,ensure_ascii=False)[:900])
json.dump(r,open('/tmp/claude-0/sdbg.json','w'),ensure_ascii=False)
