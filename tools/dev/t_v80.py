import sys,os,json,time,tempfile,importlib.util,types
sys.path.insert(0,'/home/claude/hx2/sc'); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
try: import numpy
except Exception: pass
sp=importlib.util.spec_from_file_location('sc_core','/home/claude/tiklive/app/singlab_core.py'); C=importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
pd=tempfile.mkdtemp(); os.environ['ProgramData']=pd; os.makedirs(pd+'/TikLive'); f=pd+'/TikLive/sing_ctl.json'
def w(**k): json.dump(k,open(f,'w'))
def lim(): C.LIM['t']=0; return C.limit()
C.urllib.request.build_opener=lambda *a:(_ for _ in ()).throw(OSError())
chk('沒有那個檔（沒裝小幫手的）：照舊',C.yield_why()=='' ); w(t=time.time(),pause=0,why='',cap=18,set=100); chk('小幫手開著：照跑、上限 18',C.yield_why()=='' and lim()==18)
w(t=time.time()-60,pause=0,why='',cap=18,set=100); chk('小幫手關掉：自動的停；上限最多 40（以前是 100）',C.yield_why()=='TikLive 小幫手關著' and lim()==40,(C.yield_why(),lim())); w(t=time.time(),pause=0,cap=25,set=100); chk('又打開：接著做',C.yield_why()=='' and lim()==25)
# 自動的工作真的會停在原地、手動的不停
R=C.Runner.__new__(C.Runner); L=[]; msg=[]; R.__dict__.update(stop=lambda:len(msg)>3,log=L.append,cb=lambda k,p,m:msg.append(m),k=0,j={'auto':1},pzc=0,pzl=__import__('threading').Lock(),t_dl=0); C.time=types.SimpleNamespace(time=time.time,sleep=lambda x:None,strftime=time.strftime)
w(t=time.time()-60,pause=0,cap=25,set=100)
try: R.prog(.5,'x'); z=0
except C.Cancel: z=1
chk('自動的：停在原地寫原因',z and '小幫手關著' in msg[-1],msg); msg.clear(); R.j={'auto':0}; R.prog(.5,'y'); chk('你在實驗室自己按的：照跑（有上限）',msg==['y']); C.LIM['t']=0; R.prog(.6,''); C.LIM['t']=0; R.prog(.7,''); chk('上限變一次寫一次、沒變不重寫',len(L)==2,L)
from fake import Win,_side_module
S=_side_module('sched')
P={100:(1,'videosift.exe'),10:(1,'tiklive.exe'),11:(10,'tlm_aifast.exe'),12:(11,'tlm_aifast.exe'),20:(999,'tlm_ai.exe'),21:(20,'tlm_ai.exe'),30:(100,'tlm_ai.exe'),40:(1,'tlm_sing.exe'),50:(12,'ffmpeg.exe')}
chk('孤兒找得到；自己開的、唱歌的、ffmpeg 不動（SortCut 的再用資料夾擋）',sorted(S.strays(P,10))==[20,21,30],S.strays(P,10)); chk('1060 不會去清',S.reap(Win())==0)
print('全部通過' if ok else '★ 有錯')
