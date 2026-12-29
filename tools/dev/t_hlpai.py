exec(open('/home/claude/hx2/load.py').read())
from pathlib import Path
import shutil,os,sys,time,threading,json
P=Path('/tmp/pr3'); shutil.rmtree(P,ignore_errors=True); app.__dict__['PACKAGE_ROOT']=P
(P/'tools/ai').mkdir(parents=True); os.symlink('/home/claude/aicomp/tlm_ai',P/'tools/ai/tlm_ai')
D=P/'tools/sing/tlm_sing'; D.mkdir(parents=True); bad=len(sys.argv)>1
(D/'tlm_sing').write_text('#!/bin/sh\n'+('exit 9\n' if bad else 'exec python3 /home/claude/tiklive/tools/sing/tlm_sing.py "$@"\n')); os.chmod(D/'tlm_sing',0o755)
e=P/'tools/ai/tlm_ai/tlm_ai'; e.write_text('#!/bin/sh\nexec python3 /home/claude/aicomp/tlm_ai/tlm_ai.py "$@"\n'); os.chmod(e,0o755)
W=object.__new__(app.MainWindow); L=[]
W._wd_log=lambda t:L.append(t); J=P/'j'; J.mkdir(); W._hlp_jdir=lambda:J; W._hlp_cap_wait=lambda:None; W._hlp_over=lambda:0; W._hlp_comfy_q=lambda:0; W._hlp_joblog=lambda x:None; W._cfg={}
W._hlp_usage=lambda:{'cpu':90}; W._hlp_cap=lambda:80; W._experiment_no_window_kwargs=lambda:{}
W._hlp_j={'a':{'st':'wait','t':time.time(),'ai':'1'}}; m=J/'a.mp4'; shutil.copy('/tmp/ast.mp4',m)
t=threading.Thread(target=W._hlp_run_jh,args=('a',m,'/usr/local/bin/ffmpeg')); t.start(); st=[]
while t.is_alive():
    s=W._hlp_j['a'].get('step')
    if not st or st[-1]!=s: st.append(s)
    if len(sys.argv)>2 and len(st)>5: W._hlp_j['a']['cancel']=1
    time.sleep(.3)
x=W._hlp_j['a']; print(x['st'],x.get('msg'),x.get('tsp'),len(x.get('res') or []),type(x.get('ai_res')),x.get('ai_err')); print(st[:4],'…',st[-3:],len(st)); print(L, sorted(p.name for p in D.iterdir()), list((J/'ai').iterdir()), m.exists())
