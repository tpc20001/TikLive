s=open('/home/claude/hx2/t_v93.py',encoding='utf-8').read().split("nd=OY.nodate(M)")[0]
exec(s)
import tempfile,hashlib,base64,shutil
SC=SM('oldsc'); from pathlib import Path
R_=Path(tempfile.mkdtemp())/'SortCut'; J_=R_/'Data'/'dance'; (J_/'歷程').mkdir(parents=True); src=R_.parent/'片'; out=src/'精華'; (src/'a').mkdir(parents=True); out.mkdir(); (src/'_待查壞檔').mkdir(); (src/OR.BUFN).mkdir()
(R_/'Data'/'settings.json').write_text(json.dumps({'dance':{'src':str(src),'out':str(out)}}),encoding='utf-8')
KS='\n'.join(open('/home/claude/SortCut/app/vs_dance.py',encoding='utf-8').read().split('\ndef _key(p):')[1].split('\n\n')[0].split('\n')); ns={'os':os,'hashlib':hashlib}; exec('def _key(p):'+KS,ns); KEY=ns['_key']
def mk(rel,dur,n=1000,res=True,hist=True,**kw):
    p=src/rel; p.write_bytes(os.urandom(n)); 
    if res:
        e=np_e(3); (J_/(KEY(str(p))+'.json')).write_text(json.dumps({'v':1,'ver':3,'dur':dur,'kf':{'t':[1.0,11.0,21.0],'np':[1,1,1],'st':[0,0,0],'h':[0,0,0],'clip':{'dance':[.1,.2,.3]},'e10':{'k':[0,1,2],'d':base64.b64encode(e).decode()}},'dn':[{'a':1.0,'b':9.0,'t':[2.0],'s':.9}],'aw':[[1.0,9.0,.8]],'au':{'rms':[5]*int(dur),'bt':[1]*int(dur),'mu':[1]*int(dur)},'_src':str(p),'_by':'x',**kw}),encoding='utf-8')
        if hist: open(J_/'歷程'/'2026-12.jsonl','a',encoding='utf-8').write(json.dumps({'p':str(p),'dur':dur,'z':n,'segs':1,'err':kw.get('_err',''),'part':bool(kw.get('_part'))})+'\n')
    return p
def np_e(n): return b''.join(bytes([i+1])*1024 for i in range(n))
A1=mk('a/amy_20250105_200000.mp4',3000); A2=mk('a/amy_20250105_205100.mp4',1800,1100,hist=False); A3=mk('amy_20250110_200000.mp4',2400,1200); mk('amy_20250111_200000.mp4',2400,1300,res=False); mk('amy_20250112_200000.mp4',2400,1400,_err='x'); mk('amy_20250113_200000.mp4',2400,1500,_part=1)
mk('_待查壞檔/amy_20250114_200000.mp4',2400); mk('精華/amy_20250115_200000.mp4',2400); mk(OR.BUFN+'/amy_20250116_200000.mp4',2400); mk('amy_20250117_200000_跳舞精華.mp4',2400)
before={p:(p.stat().st_mtime,p.stat().st_size) for p in R_.rglob('*') if p.is_file()}
PEND=src/'amy_20250111_200000.mp4'; NEWF=mk('amy_20250118_200000.mp4',2400,1700,res=False); os.utime(PEND,(1.7e9,1.7e9)); before={p:(p.stat().st_mtime,p.stat().st_size) for p in R_.rglob('*') if p.is_file()}; g0=OR.G(M); fi_=g0['ffmpeg_info']; FI=[]; g0['ffmpeg_info']=lambda ff,p,*a:(FI.append(str(p)),(720,1280,'h264',2400.0))[1]
def http(path,data=None,raw=None,timeout=0):
    r0=type(M)._hlp_role; M.__dict__['_hlp_role']=lambda:True
    try: return json.loads(json.dumps(OR.h_do(M,dict(data))))
    finally: M.__dict__['_hlp_role']=lambda:False
M.__dict__['_hlp_http']=http; M.__dict__['_hlp_role']=lambda:False; SC.time=type('T',(),{'time':staticmethod(time.time),'sleep':staticmethod(lambda s:_s(.02))})
M.__dict__['_oldrun_d']={'v2':1,'auto':0,'items':[]}
rs[:]=[dict(row('y0000000001','',d=2400,f='amy_20250110_200000.mp4'),z=1200),dict(row('y0000000002','',d=3600,f='amy_20250301_200000.mp4'),z=77)]; setl(); OY.S(M)['have']=(time.time(),{}); PV.update({r['v']:'unlisted' for r in rs}); OY.match(M,rs); setl(); OY.S(M)['have']=(time.time(),{})
chk('還沒選：說清楚',not OY.do(M,'scget',{})['ok']); chk('不是 SortCut 的資料夾不收',not OY.do(M,'scset',{'p':str(src)})['ok'])
SC._drives=lambda:[str(R_.parent)]; r=OY.do(M,'scfind',{}); chk('自己找得到',r['L']==[str(R_)],r)
r=OY.do(M,'scset',{'p':str(R_)}); [_s(.05) for _ in range(300) if OY.S(M)['run']]; C=SC.load(M); chk('還沒算的也收、標起來；剛寫的先不收',[x['f'] for x in C['rows'] if x.get('na')]==[PEND.name] and FI==[str(PEND)],FI); N_=[x for x in C['rows'] if x.get('na')][0]; M.__dict__['_hlp_role']=lambda:True; SC._scan(M,{'n':0}); M.__dict__['_hlp_role']=lambda:False; chk('第二次不重讀',len(FI)==1); chk('沒看的拿不到結果',not http('',{'op':'scres','vid':N_['v']})['ok']); OY.who_set(M,{'k':OY._k(N_,{}),'to':'join','u':'amy'}); q_=OY.queue(M); chk('沒看的排在看好的後面、YouTube 前面',[(x.get('src'),bool(x.get('na'))) for x in q_]==[('sc',False)]*3+[('sc',True)]+[(None,False)],q_); chk('頁面數字',SC.info(M)['n']==3 and SC.info(M)['na']==1); (J_/(KEY(str(PEND))+'.json')).write_text(json.dumps({'dur':2400,'kf':{'t':[1.0]}}),encoding='utf-8'); M.__dict__['_hlp_role']=lambda:True; SC._scan(M,{'n':0}); chk('後來 SortCut 看完了：改用它的',not SC._idx(M)['m'][N_['v']].get('na') and http('',{'op':'scres','vid':N_['v']})['ok']); (J_/(KEY(str(PEND))+'.json')).unlink(); PEND.unlink(); before.pop(PEND,None); SC._scan(M,{'n':0}); M.__dict__['_hlp_role']=lambda:False; SC.refresh(M); OY._js(M,OY.WHO,{}); OY.S(M).pop('plan',None); C=SC.load(M)
chk('算好的 3 部；沒算、壞的、精華、暫存、待查的都不收',len(C['rows'])==3 and C['left']==1 and C['bad']==2,(OY.S(M)['msg'],len(C['rows']),C['left'],C['bad']))
chk('沒歷程的從結果檔讀長度',sorted(x['d'] for x in C['rows'])==[1800,2400,3000]); chk('清單沒有路徑',str(src) not in json.dumps(C['rows'],ensure_ascii=False))
L=OY.rows(M); chk('放在 YouTube 前面',len(L)==5 and [x.get('src') for x in L[:3]]==['sc']*3); chk('編號送不到 YouTube',not any(re.fullmatch(r'[\w-]{11}',x['v']) for x in L[:3]))
print([(x['v'],x['u'],x['w'],x['h']) for x in L]); print(OY.who_set(M,{'k':OY._k(L[0],{}),'to':'join','u':'amy'}),L[0].get('g')); P=OY.plan(M); chk('兩邊都有的那一部：只做本機的',P['no'].get('twice')==1 and OY._dup(M,OY.rows(M))=={'y0000000001'},P['no'])
OY.rematch(M); chk('重新對主播：兩份清單不會混',len(OY._jl(M,OY.LIST,{})['rows'])==2 and len(OY._jl(M,SC.LST,{})['rows'])==3 and len(OY.rows(M))==5); OY.S(M)['have']=(time.time(),{})
M.__dict__['_roster_ids']=lambda:['amy']; g,why=OR.pick(M,first=True); chk('先做 SortCut 的',g and all(x['src']=='sc' for x in g),why)
ORD=[]
for _ in range(3):
    g,why=OR.pick(M,first=True)
    if not g: break
    OR._add(M,g); ORD.append((bool(g[0].get('src')),len(g)))
chk('全部輪得到、斷掉的兩段是同一場',sorted(ORD)==[(False,1),(True,1),(True,2)],ORD)
OR.load(M)['items'][:]=[{'v':'q%d'%i,'sc':1,'st':'done','ps':[{'v':'q%d'%i}]} for i in range(3)]; g,_=OR.pick(M,first=True); chk('SortCut 三場以後輪 YouTube 一場',g[0].get('src')!='sc'); OR.load(M)['items'][:]=[]
g=next(g for g in OR.groups([r for r in OY.queue(M)]) if len(g)==2); OR._add(M,g); x=OR.load(M)['items'][-1]; chk('整場都是本機的',x.get('sc')==1 and all(p['sc'] for p in x['ps']))
API=[]; o_=OY._state; OY._state=lambda *a:API.append(a); OR._s0(M,x); chk('不用問 YouTube',not API); OY._state=o_
x['nojoin']=1; OR._s1(M,x); chk('不用下載，直接拿',[p['size'] for p in x['ps']]==[1000,1100] and x['size']==2100,x['ps']); M.__dict__['_hlp_role']=lambda:True; f=OR.h_file(M,x['ps'][0]['jid']); M.__dict__['_hlp_role']=lambda:False; chk('拿到的是原檔',f==A1,f)
OR._free(M,x); M.__dict__['_hlp_jdir']=lambda:R_.parent; 
try: OR.h_sweep(M)
except Exception as e: print('sweep',e)
chk('用完、清暫存：原檔都還在',A1.exists() and A2.exists() and A3.exists())
AP={}; MJ=Path(tempfile.mkdtemp()); M.__dict__['_jh_ai_p']=lambda sid:MJ/f'{sid}.json'; M.__dict__['_jh_ai_put']=lambda sid,nm,ai,yt=None:AP.update({sid:(nm,ai)}); M.__dict__['_vb_index']=lambda fresh=False:{9700001:['/v/phone_x.mp4']}
x['sid']=9700001; x['src']=[dict(p) for p in x['ps']]; r=SC.ai(M,x); nm,ai=AP[9700001]; chk('AI 放進去：檔名是這邊的',r and nm=='phone_x.mp4' and x['aip'])
chk('兩段接起來：時間往後推',ai['dur']==4800 and ai['kf']['t']==[1.0,11.0,21.0,3001.0,3011.0,3021.0] and [d['a'] for d in ai['dn']]==[1.0,3001.0] and ai['dn'][1]['t']==[3002.0] and ai['aw'][1][:2]==[3001.0,3009.0] and len(ai['au']['rms'])==4800 and len(ai['kf']['clip']['dance'])==6)
e=ai['kf']['e10']; chk('搜尋用的特徵也接好',e['k']==[0,1,2,300,301,302] and len(base64.b64decode(e['d']))==6*1024,e['k']); chk('SortCut 自己的欄位、路徑不帶過來',not any(k.startswith('_') for k in ai) and str(src) not in json.dumps(ai))
y={'sid':9700002,'ps':[dict(x['ps'][0],d=5000)]}; chk('長度對不上就不用，這邊自己看',SC.ai(M,y) is False)
chk('編號',OR.tag(9700001)=='S00001' and OR.tag(9500012)=='Y00012' and M._sid_label(9700001)=='S00001' and M._sid_label(9500012)=='Y00012' and M._sid_label(9000003)=='P0003')
import sqlite3; DBP=G_DB=A_=None
db=MJ/'t.db'; c=sqlite3.connect(db); c.execute('CREATE TABLE sessions(id INTEGER PRIMARY KEY,username,streamer_name,room_id,started_at,ended_at,live_start_epoch,time_source,status)'); c.commit(); g_=OR.G(M); od=g_['DB_PATH']; g_['DB_PATH']=str(db); OR._mk_h=lambda *a:None; z={'u':'amy','nm':'艾咪','w':1.7e9,'dur':10}
ids_=[OR._new_sid(M,dict(z,sc=1)),OR._new_sid(M,dict(z)),OR._new_sid(M,dict(z,sc=1)),OR._new_sid(M,dict(z))]; g_['DB_PATH']=od; chk('S、Y 各編各的',ids_==[9700001,9500001,9700002,9500002],ids_)
# 刪原檔
x.update(st='done',nm='艾咪'); OR.load(M)['items'][:]=[x]; M.__dict__['_yt_blk']=lambda:{'v':{}}; Q['items'][:]=[{'sid':9700001,'state':'ready','vid':'NS','n':1},]; x['ps']=x['ps'][:1]; NEW['NS']=4790; M.__dict__.pop('_olddel_d',None); OY._js(M,DL.FN,{}); DL.time=time; DL._gone=lambda w:False; time.sleep=lambda s:_s(.02)
cS=DL.cand(M,'sc'); chk('可以刪的：分在 SortCut 那一格',len(cS)==2 and not [v for v in DL.cand(M,'done') if SC.is_sc(v)],(list(cS)))
B0=[]; oa=OY.api; OY.api=lambda w,m,p,q,b=None:(B0.append(m) if m=='DELETE' else None) or oa(w,m,p,q,b)
NEW['NS']=3000; r=DL.do(M,'delgo',{'kind':'sc','vs':list(cS)[:1],'n':1}); [_s(.05) for _ in range(200) if M.__dict__.get('_olddel_on')]; chk('新的比較短：不刪',A1.exists() and A2.exists() and len(DL.load(M)['no'])==1,(r,DL.load(M)['no']))
NEW['NS']=4790; DL.do(M,'delretry',{}); DL.load(M)['nt']=0; cS=DL.cand(M,'sc'); r=DL.do(M,'delgo',{'kind':'sc','vs':list(cS),'n':2}); 
for _ in range(400):
    DL.load(M)['nt']=0
    if not M.__dict__.get('_olddel_on'): break
    _s(.05)
chk('按了、確認過：刪 3060 上那兩個原檔，其他不動',not A1.exists() and not A2.exists() and A3.exists() and not B0 and len(SC.load(M)['rows'])==1,(DL.load(M)['no'],B0)); chk('不算 YouTube 一天 40 部',DL.today(M)==0)
chk('YouTube 清單沒被動到',len(OY._jl(M,OY.LIST,{})['rows'])==2)
chk('SortCut 的資料一個字都沒動',all(p.exists() and (p.stat().st_mtime,p.stat().st_size)==v for p,v in before.items()))
# 交接單
MV=src/'換地方'; MV.mkdir(); K3=KEY(str(A3)); st3=A3.stat(); A3b=MV/A3.name; os.replace(A3,A3b); PT=src/'amy_20250113_200000.mp4'; os.utime(PT,(1.7e9,1.7e9)); OY._js(M,SC.IDX,dict(SC._idx(M),m={},t=0)); M.__dict__.pop('_oldsc_ix',None)
def rs_(): M.__dict__['_hlp_role']=lambda:True; SC._scan(M,{'n':0}); M.__dict__['_hlp_role']=lambda:False; return SC._idx(M)
HF=J_/SC.HAND; IT=[{'n':A3.name,'z':1200,'k':K3,'st':'ok'},{'n':PT.name,'z':1500,'k':KEY(str(PT)),'st':'part'},{'n':'不見了.mp4','z':5,'k':'','st':'none'}]
HF.write_text(json.dumps({'v':1,'t':1766700000,'frozen':False,'items':IT}),encoding='utf-8'); chk('還沒凍結的不算交接',rs_()['hand'] is None)
HF.write_text(json.dumps({'v':1,'t':1766700000,'frozen':True,'items':IT}),encoding='utf-8'); c_=rs_(); X_={os.path.basename(x['p']):x for x in c_['m'].values()}
chk('交接單：對得到幾部、幾部不見',c_['hand']=={'t':1766700000,'n':3,'ok':1,'none':2,'bad':0,'miss':1},c_['hand']); chk('搬過家的照交接單找回結果',X_[A3.name]['k']==K3 and not X_[A3.name].get('na') and X_[A3.name]['d']==2400,X_[A3.name]); chk('只看一部分的：這邊整支看',X_[PT.name].get('na')==1 and not X_[PT.name].get('e'),X_[PT.name])
HF.write_text(json.dumps({'v':1,'t':1766700000,'frozen':True,'items':IT,'sum':{'ok':4012,'none':978,'part':3,'err':9,'bad':12,'hl':3900,'hl_b':207000000000,'x':'<b>壞</b>','y':True}}),encoding='utf-8'); c_=rs_(); chk('交接單上 SortCut 自己數的總數：只收數字',c_['hand']['sum']=={'ok':4012,'none':978,'part':3,'err':9,'bad':12,'hl':3900,'hl_b':207000000000},c_['hand']); HF.write_text('{壞',encoding='utf-8'); chk('單子壞掉不會當機',rs_()['hand'] is None); HF.unlink(); os.replace(A3b,A3); os.utime(A3,(st3.st_mtime,st3.st_mtime)); before.pop(HF,None); PT.unlink(); rs_(); SC.refresh(M)
# V1.6.16 兩段、進度、斷線、量一半
W_=[mk('b%d_20250201_2000%02d.mp4'%(i,i),2400,3000+i,res=False) for i in range(6)] if (src).exists() else []; [os.utime(p,(1.7e9,1.7e9)) for p in W_]
def fresh():
    OY._js(M,SC.IDX,{'root':str(R_),'t':0}); M.__dict__.pop('_oldsc_ix',None); SC.put(M,{'root':str(R_),'t':0,'rows':[]}); M.__dict__.pop('_oldsc_s',None)
fresh(); gate=threading.Event(); FI[:]=[]; slow=lambda ff,p,*a:(FI.append(str(p)),gate.wait(20) if len(FI)==3 else None,(720,1280,'h264',2400.0))[2]; g0['ffmpeg_info']=slow
base=len([1 for p in src.rglob('*.mp4') if p.name.startswith('amy_20250110')]); chk('還沒開始：寫等一下會開始',SC.info(M).get('wt')=='1' and not SC.info(M).get('er'),SC.info(M))
OY.do(M,'scget',{}); [_s(.05) for _ in range(300) if len(SC.load(M)['rows'])==0]; i_=SC.info(M); chk('看好的先收進來，還在量長度',i_['n']==base and i_['na']==0 and i_['t']==0 and i_['pg']['pt']==1 and i_['pg']['W']==len(FI)-3+i_['pg']['W'] and OY.S(M)['run'],i_)
[_s(.05) for _ in range(100) if SC.info(M).get('pg',{}).get('w',0)<2]; i_=SC.info(M); chk('進度數字',i_['pg']['w']==2 and i_['pg']['W']>=6,i_.get('pg'))
r_=http('',{'op':'sclist','off':0}); chk('舊版 1060 來問：照樣說還在跑',r_.get('run')==1 and 'rows' not in r_,r_); r_=http('',{'op':'sclist','off':0,'part':1}); chk('先給的只有看好的',r_['tot']==base and not any(x.get('na') for x in r_['rows']),r_)
h_=M.__dict__['_hlp_http']; bad_=[0]
def flaky(*a,**k): bad_[0]+=1; raise OSError('斷線')
M.__dict__['_hlp_http']=flaky; [_s(.05) for _ in range(100) if bad_[0]<3]; chk('斷線：接著等，寫出來',OY.S(M)['run'] and SC.info(M)['pg']['miss']>=1,SC.info(M).get('pg')); M.__dict__['_hlp_http']=h_; gate.set(); [_s(.05) for _ in range(300) if OY.S(M)['run']]; i_=SC.info(M); chk('全部量完：都收進來',i_['n']==base and i_['na']>=6 and i_['t']>0 and not {'pg','er','wt'}&set(i_),i_)
n_=len(FI); OY._js(M,SC.IDX,dict(SC._idx(M),t=0)); M.__dict__.pop('_oldsc_ix',None); OY.do(M,'scget',{}); [_s(.05) for _ in range(300) if OY.S(M)['run']]; chk('再看一次：量過的不重量',len(FI)==n_,len(FI)-n_)
fresh(); FI[:]=[]; hit=[0]
def boom(ff,p,*a):
    FI.append(str(p))
    if len(FI)==4: raise ValueError('x')
    return 720,1280,'h264',2400.0
g0['ffmpeg_info']=boom; OY.do(M,'scget',{}); [_s(.05) for _ in range(300) if OY.S(M)['run']]; i_=SC.info(M); chk('中間出錯：寫原因，看好的留著',i_.get('er') and i_['t']==0 and i_['n']==base,i_)
g0['ffmpeg_info']=lambda ff,p,*a:(FI.append(str(p)),(720,1280,'h264',0 if 'b1_' in str(p) else 2400.0))[1]; FI[:]=[]; OY.do(M,'scget',{}); [_s(.05) for _ in range(300) if OY.S(M)['run']]; i_=SC.info(M); chk('再來一次就好了，錯誤字拿掉',not i_.get('er') and i_['t']>0,i_); na_=i_['na']
g0['ffmpeg_info']=lambda ff,p,*a:(FI.append(str(p)),(720,1280,'h264',2400.0))[1]; FI[:]=[]; OY._js(M,SC.IDX,dict(SC._idx(M),t=0)); M.__dict__.pop('_oldsc_ix',None); OY.do(M,'scget',{}); [_s(.05) for _ in range(300) if OY.S(M)['run']]; chk('上次量不出來的：只重量那一部',len(FI)==1 and 'b1_' in FI[0] and SC.info(M)['na']==na_+1,(FI,SC.info(M)['na'],na_))
fresh(); gate.clear(); FI[:]=[]; g0['ffmpeg_info']=slow; OY.do(M,'scget',{}); [_s(.05) for _ in range(300) if len(FI)<3]; R2=Path(tempfile.mkdtemp())/'SC2'; shutil.copytree(R_,R2); r_=http('',{'op':'scset','p':str(R2)}); gate.set(); [_s(.05) for _ in range(300) if OY.S(M)['run']]; chk('找到一半換位置：不會寫回舊的',r_['ok'] and SC._idx(M)['root']==str(R2) and SC.load(M)['root']==str(R2),(SC._idx(M).get('root'),SC.info(M)))
http('',{'op':'scset','p':str(R_)}); [p.unlink() for p in W_]; [_s(.05) for _ in range(200) if M.__dict__.get('_oldsc_s',{}).get('run')]; SC._idx(M); M.__dict__['_hlp_role']=lambda:True; SC._scan(M,{'n':0}); M.__dict__['_hlp_role']=lambda:False; SC.refresh(M)
j=OY.info(M); chk('頁面資料',j['sc']['n']==1 and j['sc']['root']==str(R_),j['sc']); OY._js(M,SC.LST,{'root':'/x','rows':[]}); 
M.__dict__['_hlp_http']=lambda *a,**k:{'ok':False,'message':'編號不對'}; chk('3060 還沒更新：講清楚','V1.6.11' in OY.do(M,'scfind',{})['message'])
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
