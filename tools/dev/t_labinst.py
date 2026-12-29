import sys,types,time,os,json
from pathlib import Path
sys.path.insert(0,'/home/claude/tiklive/app'); import singlab as S
R='/home/claude/sl/helper'; import shutil; shutil.rmtree(R,ignore_errors=True); os.makedirs(R)
m=types.ModuleType('fk'); sys.modules['fk']=m; m.PACKAGE_ROOT=Path(R); m._stt_exe_cuda=lambda:None; m._stt_exe=lambda:None; m._stt_model_path=lambda x:Path('/none')
class W:
    def _hlp_cfg(s): return {}
    def _stt_cfg(s): return {'model':'x'}
    def _experiment_ffmpeg(s): return 'ffmpeg'
    def _wd_log(s,x): print('LOG',x)
    def _hlp_cancel(s,k): print('cancel',k)
W.__module__='fk'; w=W(); print(S.a_run(w,{'hubs':['http://192.168.1.2:8787','file:///x'],'key':'ab'*24})); 
while S.a_state(w)['inst']=='run': time.sleep(1)
print(S.a_state(w)); print(json.load(open(R+'/tools/sing/agent.json')));
for r,d,f in os.walk(R+'/tools/sing/tlm_sing'):
    if r.count('/')<8: print(r[-40:],len(f))
w._hlp_j={'a1':{'st':'run'},'b':{'st':'done'}}; print(S.a_hold(w,200),w._hlp_j,S.a_held(w),S.a_hold(w,0),S.a_held(w)); print(S.a_run(w,{'hubs':['http://1.2.3.4:8787;x'],'key':'ab'*24}))
