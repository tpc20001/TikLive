# V1.6.24 🖼 H 級的大頭照：從影片找臉最清楚的；長按重設；監控的不能動
src=open('/home/claude/hx2/t_v89.py',encoding='utf-8').read().split("chk('歸到生活'")[0]; exec(src)
import types,base64
FC=SM('oldface'); SC=SM('oldsc'); SD=SM('sched'); OR=SM('oldrun'); PL=SM('oldpre'); PL.kick=lambda w:None
SD.off=lambda w,i:OFF.get('x',''); OFF={}; SD.box=lambda *a:None; HOLD=['']; SD.job_hold=lambda w,x,drop=True:HOLD[0]; app._no_window_kwargs=lambda **k:{}
FC.time=type('T',(),{'sleep':staticmethod(lambda x:_s(min(x,.05))),'time':time.time})
def until(f,n=1500):
    for _ in range(n):
        if f(): return True
        _s(.02)
    return False
# 清單：甲＝SortCut 三部（糊、清楚、沒人）；乙＝只在 YouTube；丙＝沒有臉；阿監＝有在監控的
rs=[]; IX={}
import subprocess as sp
def vid(n,png):
    f=R/n; sp.run(['ffmpeg','-loglevel','error','-y','-loop','1','-t','100','-r','1','-i','/tmp/fc/'+png,'-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p',str(f)],check=True); return f
F={'S~000000001':vid('a1.mp4','a_blur.png'),'S~000000002':vid('a2.mp4','a.png'),'S~000000003':vid('a3.mp4','none.png'),'S~000000009':vid('c1.mp4','cat.png')}
for v,g in (('S~000000001','甲'),('S~000000002','甲'),('S~000000003','甲'),('S~000000009','丙')): rs.append(dict(row(v,g,d=100),src='sc',na=0)); IX[v]={'p':str(F[v]),'z':F[v].stat().st_size,'d':100,'k':'x'}
for i in range(4): rs.append(row('ytonly%05d'%i,'乙',d=300))
rs.append(row('monitor0001','阿監',d=300))
OY._js(M,OY.LIST,{'ch':'CH','rows':rs}); OY.S(M).pop('plan',None); OY.S(M).pop('Q',None)
SC.h_path=lambda w,j:next((Path(x['p']) for v,x in IX.items() if SC.jid(v)==j),None)
D=lambda op,**k:OY.do(M,op,k); M.__dict__['_hlp_role']=lambda:False
ids={}
OY.plan(M,1) if OY.plan.__code__.co_argcount>1 else OY.plan(M)
for n in '甲乙丙': r=D('who',k='g:'+n,to='new',name=n+'甲名'); ids[n]=next((z['to'] for z in OY.plan(M)['P'] if z['tn']==n+'甲名'),''); chk('新增 '+n,r['ok'],r)
OY.plan(M); H_=OY.hlist(M); chk('三位都是 H 級',set(ids.values())<=set(H_),H_)
SAVED=[]; M.__dict__['_save_avatar_bytes']=lambda u,b:(SAVED.append((u,b)),True)[1]
im=lambda f:open('/tmp/fc/'+f,'rb').read(); TH={'ytonly%05d'%i:im('hi.jpg' if i==2 else 'yt.jpg') for i in range(4)}
OY.api=lambda w,m,p,q,body=None:{'items':[{'id':v,'snippet':{'thumbnails':{'high':{'url':f'https://i.ytimg.com/vi/{v}/h.jpg'},'maxres':{'url':f'https://i.ytimg.com/vi/{v}/m.jpg'}}}} for v in q['id'].split(',') if v in TH]}
G_=[]; M.__dict__['_yt_http']=lambda m,u,d,h,t:(G_.append(u),(200,{},TH[u.split('/')[4]]))[1]
CORE=Path('/home/claude/tiklive/app/aicore.py'); W=R/'run.sh'; W.write_text('#!/bin/sh\nshift\nexec python3 "$@"\n'); W.chmod(0o755)
H.__dict__.update(_ai_fast_exe=lambda:(W,CORE),_ai_exe=lambda:'/home/claude/aicomp/tlm_ai/tlm_ai',_experiment_ffmpeg=lambda:'ffmpeg'); BUSY=['']
def http(path,data=None,raw=None,timeout=0):
    if BUSY[0]=='down': raise ConnectionRefusedError()
    if BUSY[0]=='old': return {'ok':False,'message':'編號不對'}
    return json.loads(json.dumps(OR.h_do(H,data)))
M.__dict__['_hlp_http']=http
chk('要找的＝三位 H 級',set(FC.todo(M))==set(ids.values()),FC.todo(M))
OFF['x']='幫手先停'; FC.kick(M); chk('調度先停：不開始',not M.__dict__.get('_oldface_on')); OFF.clear()
FC.kick(M); chk('三位都處理完',until(lambda:not M.__dict__.get('_oldface_on') and not FC.todo(M),6000),FC.load(M)); L=FC.load(M)
chk('甲：挑清楚的那一部',L[ids['甲']]['st']=='ok' and L[ids['甲']]['pk']=='S~000000002' and L[ids['甲']]['s']>=55,L[ids['甲']])
chk('乙：用最大張的縮圖、挑清楚的',L[ids['乙']]['st']=='ok' and all(u.endswith('/m.jpg') for u in G_),(L[ids['乙']],G_[:2]))
chk('丙：貓不是人臉，不亂放',L[ids['丙']]['st']=='no' and '找不到' in L[ids['丙']]['msg'] and L[ids['丙']]['nx']>time.time(),L[ids['丙']])
chk('只存那兩位的、是真的 jpg',{u for u,_ in SAVED}=={ids['甲'],ids['乙']} and all(b[:3]==b'\xff\xd8\xff' for _,b in SAVED)); open('/tmp/fc/av1.jpg','wb').write(SAVED[0][1])
r=D('avnew',u='monitor_user'); chk('有在監控的不能重設',not r['ok'] and '只有 H 級' in r['message'],r)
n=len(SAVED); t0=L[ids['乙']]['t']; _s(1.1); r=D('avnew',u=ids['乙']); chk('重設：收到',r['ok'] and r['t']==t0,r); chk('重設：有換一張',until(lambda:len(SAVED)>n) and until(lambda:not FC.info(M,ids['乙'])['run']) and FC.info(M,ids['乙'])['t']>t0,FC.info(M,ids['乙']))
BUSY[0]='down'; until(lambda:not M.__dict__.get('_oldface_on')); D('avnew',u=ids['甲']); until(lambda:FC.info(M,ids['甲'])['msg']); I=FC.info(M,ids['甲']); chk('3060 沒開：說出來、記得等一下再做',I['msg'] and not I['run'] and FC.load(M)[ids['甲']].get('want'),I)
until(lambda:not M.__dict__.get('_oldface_on')); BUSY[0]='old'; M.__dict__.pop('_oldface_nt',None); FC.kick(M); until(lambda:'更新' in FC.info(M,ids['甲'])['msg']); chk('3060 還沒更新：叫他更新','更新' in FC.info(M,ids['甲'])['msg'],FC.info(M,ids['甲']))
until(lambda:not M.__dict__.get('_oldface_on')); BUSY[0]=''; HOLD[0]='先停'; M.__dict__.pop('_oldface_nt',None); FC.kick(M); until(lambda:not M.__dict__.get('_oldface_on')); chk('做到一半叫停：馬上停、之後接著做',FC.load(M)[ids['甲']].get('want'),FC.load(M)[ids['甲']]); HOLD[0]=''
n=len(SAVED); M.__dict__.pop('_oldface_nt',None); FC.kick(M); chk('放行以後接著做',until(lambda:len(SAVED)>n) and until(lambda:not M.__dict__.get('_oldface_on')),FC.load(M)[ids['甲']])
chk('沒有留下暫存檔',not list(H._hlp_jdir().rglob('*.face.json')) and not list(H._hlp_jdir().rglob('*.out.json')))
M.__dict__.pop('_oldface',None); chk('重開還記得',FC.load(M)[ids['甲']]['st']=='ok' and not FC.todo(M),FC.load(M))
import inspect; s=inspect.getsource(FC); chk('LOG 沒有名字',not any('甲名' in x for x in LOG),LOG)
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
