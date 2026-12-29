exec(open('/home/claude/hx2/load.py').read())
import json,time,tempfile,zipfile,io,base64,struct,threading,urllib.request as UR
from pathlib import Path
V=app._side_module('vecs'); C=app._side_module('sched'); ok=True; T=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=T; app._app_closing=lambda:False; app._io_background=lambda on:None
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
W=type('W',(app.MainWindow,),{'__init__':lambda s:None}); W.__module__='app'; w=W.__new__(W); LOG=[]; ON=[True]; CALL=[]
vec=lambda i:base64.b64encode(struct.pack('<512e',*[1.0 if k==i else 0 for k in range(512)])).decode()
def http(p,data=None,**k): CALL.append((p,data)); return {'ok':True,'v':vec(3)}
w.__dict__.update(_edit_roots=lambda:[T],_lib_root=lambda:T,_jh_d=lambda:T/'jh',_jh_vec_dir=lambda:T/'jh/vec',_jh_why_not=lambda:'',_busy_guard=lambda **k:(False,''),_hlp_base=lambda:'x',_hlp_ping=lambda fresh=False:{'ok':1} if ON[0] else None,_hlp_http=http,_hlp_err_text=str,_jh_log=LOG.append,_hlp_role=lambda:False,sysmon=type('S',(),{'data':{'cpu':10,'ram':50,'t':time.time()+1e6,'disk_busy':{}}})())
V.T0=0; V.shutil=type('U',(),{'disk_usage':staticmethod(lambda p:type('D',(),{'free':1e12})())}); _s=time.sleep; V.time=type('X',(),{'sleep':staticmethod(lambda x:_s(min(x,.001))),'time':time.time})
v=V.textvec(w,'聖誕'); chk('3060 有開：用 3060、說是使用者在等',v[3]==1 and CALL==[('helper/aitext',{'q':'聖誕','hi':1})] and V.st(w)['src']=='3060'); V.textvec(w,'聖誕'); V.st(w).pop('txc'); V.textvec(w,'聖誕'); chk('算過的記在檔案、不再問',len(CALL)==1)
ON[0]=False; chk('3060 沒開但以前找過的字：照樣能找',V.textvec(w,'聖誕') is not None and len(CALL)==1); chk('3060 沒開、元件還沒好：寫清楚',V.textvec(w,'紅衣') is None and '3060 沒開' in V.st(w)['msg'] and len(CALL)==1,V.st(w)['msg'])
# 下載：假的 zip，會斷線一次
exe=b"#!/usr/bin/env python3\nimport sys,json,base64,struct\nassert sys.argv[1]=='text' and '--cpu' in sys.argv\nprint(json.dumps({'ok':True,'v':base64.b64encode(struct.pack('<512e',*[1.0 if k==9 else 0 for k in range(512)])).decode()}))\n"
b=io.BytesIO(); z=zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED); BIG=os.urandom(3<<20)
for n,d in (('tlm_ai/tlm_ai',exe),('tlm_ai/_internal/a.dll',b'dll'*99),('tlm_ai/models/clip.onnx',os.urandom(5<<20)),('tlm_ai/models/mtext.onnx',BIG),('tlm_ai/models/mvocab.txt',b'voc'),('tlm_ai/models/mdense.npy',b'npy')): z.writestr(n,d)
z.close(); B=b.getvalue(); GOT=[0]; CUT=[1]
class R:
    def __init__(s,a): s.b=io.BytesIO(B); s.b.seek(a); s.status=206; s.headers={'Content-Range':f'bytes {a}-{len(B)-1}/{len(B)}'}
    def read(s,n):
        if n>1<<19 and CUT[0]: CUT[0]-=1; raise OSError('reset')
        d=s.b.read(n); GOT[0]+=len(d); return d
    def close(s): pass
o_=UR.urlopen; UR.urlopen=lambda rq,timeout=0,context=None:R(int(rq.headers['Range'][6:-1])); w.sysmon.data['cpu']=70; V.tx_get(w); chk('1060 有點忙（CPU 70%）：不下載',not V.st(w).get('tx_run') and 'CPU' in V.st(w)['tx_why'])
w.sysmon.data['cpu']=10; V.tx_get(w)
for _ in range(300):
    if not V.st(w).get('tx_run'): break
    _s(.05)
E_=V.tx_exe(w); chk('斷線會接著、下載好了',bool(E_) and (T/'tools/ai_txt/tlm_ai/models/mtext.onnx').read_bytes()==BIG,V.st(w)); chk('用不到的模型不抓',not (T/'tools/ai_txt/tlm_ai/models/clip.onnx').exists() and GOT[0]<4.2*(1<<20),GOT)
UR.urlopen=o_; E_.chmod(0o755); v=V.textvec(w,'紅衣'); chk('3060 沒開：1060 自己算出來',v and v[9]==1 and V.st(w)['src']=='1060',V.st(w).get('msg'))
w.sysmon.data['cpu']=95; tt=[0]; V.time=type('X',(),{'sleep':staticmethod(lambda x:tt.__setitem__(0,tt[0]+x)),'time':lambda:1e9+tt[0]}); chk('1060 很忙：等一分鐘就放棄、不硬跑',V.textvec(w,'帽子') is None and '很忙' in V.st(w)['msg'],V.st(w)['msg']); chk('原本的 AI 元件位置沒動（1060 不會變成自己跑 AI）',w._ai_exe() is None)
# 搜尋中：手上的工作先停
x={'st':'run','kind':'ai'}; C.srch(w,True); chk('幫手：搜尋時手上的停在原地',C.job_hold(w,x) and x['pz']==1); C.srch(w,False); chk('找完馬上放行',C.job_hold(w,x)=='' and 'pz' not in x)
C.srch(w,True); C.st(w)['srch_t']-=61; chk('出錯也會自己放行',C.job_hold(w,x)==''); FL=[]; of=C.flash; C.flash=lambda w_,s:FL.append(s)
try: V.hot(w,lambda:1/0)
except ZeroDivisionError: pass
chk('搜尋出錯也會還回去',FL==[60,0]); print('全部通過' if ok else '★ 有錯'); os._exit(0)
