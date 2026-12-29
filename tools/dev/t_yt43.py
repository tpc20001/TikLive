exec(open('/home/claude/hx2/load.py').read())
import time,json
from pathlib import Path
import shutil
P=Path('/tmp/p43'); shutil.rmtree(P,ignore_errors=True); (P/'_DB_SSD').mkdir(parents=True); app.__dict__['PACKAGE_ROOT']=P
def run(cnt,why,hold,g=False,okshot=False):
    W=object.__new__(app.MainWindow); f=P/'a.mp4'; f.write_bytes(b'x'*10); ST={}; mv=[]
    W._purge_state=lambda:ST; W._busy_session_ids=lambda:set(); W._hlf_sids_strict=lambda:{}; W.streamer_names={}; W.cfg=lambda k:True
    W._sid_is_g=lambda s:g; W._shot60_session=lambda s:{'ok':okshot,'made':cnt,'msg':'只截到'}; W._shot10_count=lambda s:cnt; W._clip_cfg=lambda:{'auto':0,'names':[],'min':0}
    W._video_files=lambda u,s:([f],[]) if s else ([],[]); W._edit_roots=lambda:[]; W._hold_on_c=lambda f:False; W._yt_hold_move=lambda f,s:mv.append(s); W._hl_yield=lambda s:0; W._wd_log=lambda t:0
    W._edit_state=lambda:{'lock':app.threading.Lock(),'q':[],'cur':None}; W._mig_load=lambda:{}; W._yt_pipe=lambda:{}; W._yt_must_hold=lambda s,w:(s,0,'')
    W.delete_videos('u',8366,only_mp4=True,force_shots=True,why=why,hold=hold)
    for _ in range(40):
        time.sleep(.05)
        if ST.get('result') or mv or not ST.get('running'): break
    return bool(mv), f.exists()
print('YT 有、截 5 張',run(5,'yt',True)); print('YT 有、0 張',run(0,'yt',True)); print('G 級',run(5,'yt',True,g=True)); print('手動刪、5 張',run(5,'manual',False)); print('截滿',run(20,'yt',True,okshot=True))
W=object.__new__(app.MainWindow); W._ytds={'8366':{'n':3,'u':time.time()+9e5}}; print(W._ytd_skip()); W._ytd_skip(5,ok=False); print(W._ytd_skip(),W._ytds.keys())
