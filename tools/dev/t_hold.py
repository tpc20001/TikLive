exec(open('/home/claude/hx2/load.py').read())
import time,json
from pathlib import Path
P=Path('/tmp/h45/_x'); 
W=object.__new__(app.MainWindow); nm=W.YT_HOLD_NAME; D=Path('/tmp/h45')/nm; D.mkdir(parents=True,exist_ok=True)
ST={}; H={'items':[]}; L=[]
W.cfg=lambda k:{'yt.hold_auto':True,'yt.hold_auto_h':0}.get(k); W._yt_state=lambda:ST; W._yt_access=lambda:'t'; W._yt_urls=lambda:('',''); W._yt_hold_load=lambda:H; W._yt_save=lambda n,d:H.update(d); W._wd_log=L.append
W._yt_blk_why=lambda v:''; W._yt_q=lambda:{'items':[{'vid':'v1','state':'ready','sid':5,'name':'a.mp4'},{'vid':'v2','state':'ready','sid':6,'name':'b.mp4'}]}
W._yt_http=lambda m,u,headers=None:(200,{},json.dumps({'items':[{'id':'v1','status':{'uploadStatus':'processed'}}]}).encode())
def mk():
    H['items']=[{'sid':s,'src':'/x/'+n,'dst':str(D/n),'t':time.time()-9} for s,n in((5,'a.mp4'),(6,'b.mp4'))]
    for n in('a.mp4','b.mp4'): (D/n).write_bytes(b'x')
mk(); print('平常',W._yt_hold_auto(),sorted(p.name for p in D.iterdir()))
mk(); ST.clear(); ST['del_busy']=1; print('忙 0 分',W._yt_hold_auto()); ST['hold_wait_t']-=3700; print('忙 1 小時後',W._yt_hold_auto(),[p.name for p in D.iterdir()],ST)
