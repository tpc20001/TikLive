# V1.6.20 🗄 倉庫流程：大硬碟放、SSD 看、看好了等上傳；3060＋4080 一起；1060 只派工作
src=open('/home/claude/hx2/t_v89.py',encoding='utf-8').read().split("chk('歸到生活'")[0].replace("SM('sched').job_hold=lambda w,x:False","JH0=SM('sched').job_hold")
exec(src)
import types,base64,urllib.request,shutil as sh
PR=SM('oldpre'); PR.ahead=lambda w:[]; SC=SM('oldsc'); SD=SM('sched'); app.APP_VERSION='T'; PR.time=type('T',(),{'sleep':staticmethod(lambda x:_s(min(x,.02))),'time':time.time,'strftime':time.strftime,'localtime':time.localtime})
def until(f,n=600):
    for _ in range(n):
        if f(): return True
        _s(.02)
    return False
# ---- 一台一台：1060＝M、3060＝H、4080＝H4
H4=mk(True); H4.__dict__['_hlp_cfg']=lambda:{'stage':str(R/'4080')}; (R/'4080').mkdir(); (R/'T槽').mkdir(exist_ok=True)
bc=OR._bufc; OR._bufc=lambda w:{} if w is H4 else bc(w)
SD.job_fn=lambda w,x:[]; SD.box=lambda *a:None; SD.off=lambda w,i:OFF.get('4080' if w is globals().get('p4') else '3060',''); OFF={}; SD.srching=lambda w:False
AI=[]; GATE=threading.Event(); GATE.set(); BADF=set(); SRC=(R/'src.mp4').read_bytes()
def scan(tag):
    def f(x,src,ff,win='',auto=True,thumbs='',dur=0,**k):
        p=Path(src); b=p.read_bytes(); AI.append((tag,x['label'],str(p),len(b),hashlib.sha1(b).hexdigest()))
        while not GATE.is_set(): _s(.02)
        if x.get('label') in BADF: x['ai_err']='看不出來'; return None
        return {'v':1,'dur':dur,'kf':{'t':[0,1],'np':[1,1],'st':[0,0],'h':[0,0]},'dn':[{'a':1,'b':5,'t':[1]}],'aw':[],'pv':'大小圖'}
    return f
import hashlib
for w,t in ((H,'3060'),(H4,'4080')): w.__dict__.update(_hlp_ai_scan=scan(t),_ai_exe=lambda:'ai',_hlp_ping=lambda *a:None,_video_encoder=lambda ff:'libx264',_video_encoder_args=lambda e:['-c:v','libx264','-preset','ultrafast','-crf','21','-pix_fmt','yuv420p'])
app._no_window_kwargs=lambda **k:{}
PING={'3060':{'role':'helper','ai':{'ok':True}},'4080':{'role':'helper','ai':{'ok':True}}}; CALLS=[]; DOWN=set()
def route(w,tag):
    def h(path,data=None,raw=None,timeout=0):
        if tag in DOWN: raise ConnectionRefusedError()
        CALLS.append((tag,path,dict(data or {})))
        if path=='helper/peer': return {'ts':f'http://127.0.0.1:{sv.server_port}/abcdef'}
        if path=='helper/oldget': return json.loads(json.dumps(OR.h_do(w,data)))
        if path=='helper/aiyt': return H2.yt_start(w,data)
        if path=='helper/cancel': return w._hlp_cancel(data['id'],False)
        if path.startswith('helper/stt?id='): return json.loads(json.dumps(w._hlp_stat(path.split('=')[1])))
        raise RuntimeError(path)
    return h
class P4:
    nm='4080'; FAR=False; _hlp_http=staticmethod(route(H4,'4080')); _hlp_s={}
    def _hlp_ping(s): return None if '4080' in DOWN else PING['4080']
    def far(s): return s.FAR
    def raw(s): return {'bw':200}
p4=P4(); p4.__dict__['_hlp_s']={}
M.__dict__.update(_hlp_http=route(H,'3060'),_hlp_ping=lambda *a:None if '3060' in DOWN else PING['3060']); PR.H=lambda w,m:M if m=='3060' else p4; H2.on=lambda w:ON[0]; ON=[True]
# 4080 來拿檔走的真的 HTTP：跟 mw_web 一樣看票
TK=[]; DROP={'n':1}
class HD(_real_http_server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s):
        TK.append((dict(s.headers),s.path)); f=PR.h_ticket(H,s.headers.get('X-Old-Key','')) if s.path=='/api/pc/helper/oldtk' else None
        if not f: s.send_response(404); s.end_headers(); return
        b=f.read_bytes(); a=int(re.match(r'bytes=(\d+)',s.headers['Range']).group(1)); s.send_response(206 if a else 200); s.send_header('Content-Length',str(len(b)-a)); s.end_headers()
        if DROP['n']: DROP['n']-=1; s.wfile.write(b[a:a+40000]); s.wfile.flush(); s.connection.close(); return
        s.wfile.write(b[a:])
sv=_real_http_server.ThreadingHTTPServer(('127.0.0.1',0),HD); threading.Thread(target=sv.serve_forever,daemon=True).start(); M.__dict__['_hlp_base']=lambda:f'http://127.0.0.1:{sv.server_port}'
# ---- SortCut 那批：還沒看的 6 部（原檔在「M 槽」）；兩位核對好、一位還沒、一位排除
MM=R/'M槽'; MM.mkdir(); IX={}; RS=[]
for i,(g,n) in enumerate((('小安',2),('朵朵',2),('沒核對',1),('排除的',1),('生活的',1))):
    for k in range(n):
        f=MM/f'{g}{k}.mp4'; f.write_bytes(SRC+bytes([i,k])*50); v='S~%09x'%(i*16+k+1); IX[v]={'p':str(f),'z':f.stat().st_size,'d':30,'k':'x','na':1}; RS.append(dict(row(v,g,d=30,f=f'{g}{k}'),src='sc',na=1,z=IX[v]['z'],w=T0+i*1e6+k*86400,p='unlisted'))
SHA={v:hashlib.sha1(Path(x['p']).read_bytes()).hexdigest() for v,x in IX.items()}
OY._js(M,SC.IDX,{'root':str(R/'SC'),'src':str(MM),'m':IX,'t':time.time()}); rs[:]=[]; OY._js(M,OY.LIST,{'ch':'CH','rows':[]}); OY.rows=lambda w:RS; OY._have=lambda w:{}; S_=OY.S(M); S_.clear(); S_.update({'dev':None,'run':'','msg':'','n':0,'tot':0,'lk':threading.Lock()})
P={z['name']:z for z in OY.plan(M)['P']}
for g,to in (('小安','new'),('朵朵','new'),('排除的','out'),('生活的','life')): OY.who_set(M,{'k':P[g]['k'],'to':to,'name':g})
OY.plan(M); L,n=PR.cands(M); chk('要看的：核對好的先、還沒核對的後面；排除、生活的不看',n==5 and {u['nm'] for u in L[:4]}=={'小安','朵朵'} and L[4]['nm']=='沒核對',[(u['nm'],u['k']) for u in L])
chk('核對表還沒算好：不亂猜',(lambda p:(S_.pop('plan'),PR.cands(M)[1],S_.update(plan=p))[1])(S_['plan']) is None); until(lambda:S_.get('plan'))
# ---- 硬碟設定
LF._roots=lambda:[str(MM),str(R/'T2'),str(HD_)]; (R/'T2').mkdir(); (R/'T2'/'分析').mkdir()
chk('SSD：亂的不給選',not OY.do(M,'prssd',{'p':'/etc'})['ok']); r=OY.do(M,'prssd',{'p':str(R/'T2'/'分析')}); chk('SSD：選好了',r['ok'] and bc(H).get('ssd')==str(R/'T2'/'分析') and (R/'T2'/'分析'/PR.WORK).is_dir(),r); chk('不會動到幫手原本的暫存',H._hlp_jdir().parent==R/'T槽')
i=PR.h_info(H); chk('問得到兩顆剩多少',i['ssd'].endswith('分析') and not i['def'] and i['sfree']>0 and i['src']==str(MM),i)
_du=sh.disk_usage; FREE=[2e12]; PR.shutil=types.SimpleNamespace(disk_usage=lambda p:types.SimpleNamespace(free=FREE[0],total=4e12,used=0),copyfileobj=sh.copyfileobj); app._thr_copy.__globals__['os']=os
CP=[]; tc=app._thr_copy
def thr(a,b,prog=None,stop=None,wait=None): CP.append((str(a),str(b))); return tc(a,b,prog=prog,stop=stop,wait=wait)
app._thr_copy=thr; lk0=os.link; os.link=lambda a,b:(_ for _ in ()).throw(OSError('不同顆'))
# ---- 3060、4080 一起看
S=PR.S(M); PR.kick(M); chk('全部看完',until(lambda:PR.cands(M)[0]==[] and not S['now'],1500),(PR.cands(M),S['why'],S['now'])); Z=PR.load(M)['R']
chk('五部都有結果、兩台都有做',sorted(z['st'] for z in Z.values())==['ok']*5 and {z['m'] for z in Z.values()}=={'3060','4080'},Z)
chk('一部只看一次',len(AI)==5 and len({a[1]+a[4] for a in AI})==5,AI); chk('看的內容跟原檔一模一樣',{a[4] for a in AI}=={SHA[v] for v in Z},AI)
chk('3060：複製到選的 SSD 上看',all(a[2].startswith(str(R/'T2'/'分析'/PR.WORK)) for a in AI if a[0]=='3060') and CP and all(b.startswith(str(R/'T2')) for a,b in CP),AI); chk('4080：拿到自己的硬碟看',all(a[2].startswith(str(R/'4080')) for a in AI if a[0]=='4080'))
chk('原檔都還在、一個字都沒變',all(hashlib.sha1(Path(x['p']).read_bytes()).hexdigest()==SHA[v] for v,x in IX.items()) and len(list(MM.iterdir()))==7); left=[f for d in (R/'T2',R/'4080') for f in d.rglob('*') if f.is_file()]; chk('SSD 上的看完就清掉',until(lambda:not [f for d in (R/'T2',R/'4080') for f in d.rglob('*') if f.is_file()]),left)
chk('拿檔：只帶票，沒有密碼、沒有代碼',TK and all(p=='/api/pc/helper/oldtk' and 'X-Pw' not in h and 'X-TLM-PW' not in {k.upper() for k in h} for h,p in TK)); chk('給 4080 的網址沒有代碼',all('abcdef' not in json.dumps(d) for t,p,d in CALLS if t=='4080')); chk('斷線有接著拿',any(int(re.search(r'\d+',h['Range']).group())>0 for h,_ in TK),[h['Range'] for h,_ in TK])
chk('亂的票拿不到',PR.h_ticket(H,'0'*48) is None and PR.h_ticket(M,next(iter(H.__dict__['_hlp_ptk']))) is None); r=PR.res(M,RS[0]['v']); chk('結果存在 1060、沒有存大小圖',r and r['kf']['t'] and 'pv' not in r and r['av']=='T' and len(list((R/'_DB_SSD'/PR.RESD).glob('*.gz')))==5)
i=PR.info(M); chk('畫面數字',i['ok']==5 and i['left']==0 and sum(m['n24'] for m in i['m'])==5 and i['hi'] and i['hi']['ssd'],i)
# ---- 上傳的時候直接用
x={'v':RS[0]['v'],'sc':1,'sid':9700001,'k':3,'st':'run','nm':'小安','u':'u','ps':[dict({k:r_[k] for k in ('v','w','d','z')},sc=1) for r_ in RS[:2]]}; PUT=[]
M.__dict__.update(_jh_ai_p=lambda sid:R/f'ai{sid}',_vb_index=lambda f=False:{9700001:[R/'a.mp4']},_jh_ai_put=lambda sid,f,r:PUT.append((sid,f,r)))
chk('SortCut 那批：用這邊看好的、兩段接起來',SC.ai(M,x) and x['aip'] and PUT[0][0]==9700001 and PUT[0][2]['dur']==60 and [d['a'] for d in PUT[0][2]['dn']]==[1,31],PUT); chk('用掉就刪、不會再看一次',Z[RS[0]['v']]['st']=='used' and not PR._rp(M,RS[0]['v']).exists() and not PR.cands(M)[0]); chk('沒有去問 SortCut 要',not [c for c in CALLS if c[2].get('op')=='scres'])
# ---- 先讓新下播的
xx=lambda k,**z:dict({'kind':k,'st':'wait','label':k,'cancel':False},**z); W_=types.SimpleNamespace(); W_=mk(True); J=W_.__dict__.setdefault('_hlp_j',{}); lk=threading.Lock(); J['a']=a=xx('pre',lkq=1); J['b']=b=xx('jh')
chk('沒人在等：可以看',SD.job_hold(W_,a)==''); b['lkq']=1; chk('有新下播的在排：讓',SD.job_hold(W_,a)=='先讓新下播的' and a['pz']); b['kind']='aiurl'; chk('YouTube 舊場次：不用讓（一樣急）',SD.job_hold(W_,a)==''); b['kind']='jh'
a.pop('lkq'); lk.acquire(); a['lk']=lk; a['st']='run'; SD.job_hold(W_,a); chk('正在看也讓出位子',not lk.locked() and a.get('lkoff')); lk.acquire(); b.pop('lkq'); b['lk']=lk; chk('它在跑：繼續等',SD.job_hold(W_,a)); b.pop('lk'); lk.release(); b['st']='done'; chk('它做完：接著看',SD.job_hold(W_,a)=='' and lk.locked() and not a.get('lkoff'))
b.update(st='wait',lkq=1); chk('最多讓 45 分鐘',SD.job_hold(W_,a) and (a.update(yt0=time.time()-2701),SD.job_hold(W_,a))[1]=='' and SD.job_hold(W_,a)==''); a['yfree']=0; chk('之後再讓',bool(SD.job_hold(W_,a))); c_=xx('pre'); chk('還在複製的不用讓',PR.yld(W_,c_)=='')
# ---- 出狀況
def again(st='ok'):
    for v in IX: Z.pop(v,None)
    AI[:]=[]; CP[:]=[]; S.update(t=0,why={},bad={},rest={}); PR.save(M)
again(); FREE[0]=3e10; ON[0]=False; PR.kick(M); chk('SSD 快滿：先不複製、不算失敗',until(lambda:'剩不到 40 GB' in S['why'].get('3060','')) and not AI and not [z for z in Z.values() if z['st']=='err'],(S['why'],Z)); FREE[0]=2e12; chk('4080 沒設定：寫出來',until(lambda:'還沒設定第二台' in S['why'].get('4080','')))
until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick']); again(); MM.rename(R/'M拔掉'); PR.kick(M); chk('大硬碟拔掉：停下來等，不會一部一部算失敗',until(lambda:'大硬碟不見了' in S['why'].get('3060','')) and not Z.keys()&IX.keys(),(S['why'],Z)); (R/'M拔掉').rename(MM); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick'])
again(); OFF['3060']='🚦 效能調度按了「先停」'; PR.kick(M); chk('調度按先停：不派',until(lambda:S['why'].get('3060','').startswith('🚦')) and not AI); OFF.clear(); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick'])
again(); BADF.add('🗄 小安'); PR.kick(M); until(lambda:len([z for z in Z.values() if z['st']=='ok'])==3 and not S['now'],1500); E_=[z for v,z in Z.items() if z['st']=='err']; chk('看不出來的：記一次、6 小時後再試、別的照做',len(E_)==2 and all(z['try']==1 and z['nx']>time.time()+20000 for z in E_) and '看不出來' in E_[0]['er'],Z); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick']); BADF.clear()
OY.do(M,'preretry',{}); chk('按再試就再看',until(lambda:not PR.cands(M)[0] and not S['now'],1500),(S['why'],Z)); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick'])
# 1060 重開：3060 手上那一件接著等，不會做兩次
again(); GATE.clear(); ON[0]=False; PR.kick(M); until(lambda:len(AI)==1 and len(S['now'])==2); PR.G(M)['_app_closing']=lambda:True; chk('1060 關掉：線收工',until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick'])); PR.G(M)['_app_closing']=lambda:False; n0=len(H.__dict__['_hlp_j']); M.__dict__.pop('_oldpre'); S=PR.S(M); Z=PR.load(M)['R']; PR.kick(M); until(lambda:len(S['now'])==2); _s(.2); chk('1060 重開：接回原本那兩件',len(H.__dict__['_hlp_j'])==n0,(n0,len(H.__dict__['_hlp_j']))); GATE.set(); chk('接著看完',until(lambda:not PR.cands(M)[0] and not S['now'],1500) and len(AI)==5,(len(AI),S['why'])); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick'])
# 先停 / 4080 不要幫
again(); r=OY.do(M,'pre0',{}); PR.kick(M); _s(.3); chk('按先不要看：不派',r['ok'] and not AI and '你關掉了' in S['why']['3060'],S['why']); OY.do(M,'preb0',{}); r=OY.do(M,'pre1',{}); ON[0]=True; until(lambda:not PR.cands(M)[0] and not S['now'],1500); chk('4080 不幫：都是 3060 看',{a[0] for a in AI}=={'3060'} and '沒有勾' in S['why']['4080'],S['why']); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick']); OY.do(M,'preb1',{}); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick'])
# ---- 4080 在外面：3060 先轉 480p
again(); ON[0]=True; P4.FAR=True; DOWN.clear(); OFF['3060']='🚦 停'; CALLS[:]=[]; TK[:]=[]; big=R/'big.mp4'; subprocess.run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i','testsrc=s=720x1280:r=10:d=30','-f','lavfi','-i','sine=d=30','-c:v','libx264','-preset','ultrafast','-crf','8','-pix_fmt','yuv420p','-c:a','aac','-shortest',str(big)],check=True)
v0=RS[0]['v']; Path(IX[v0]['p']).write_bytes(big.read_bytes()); IX[v0]['z']=RS[0]['z']=big.stat().st_size; OY._js(M,SC.IDX,{'root':str(R/'SC'),'src':str(MM),'m':{v0:IX[v0]},'t':time.time()}); H.__dict__.pop('_oldsc_ix',None); M.__dict__.pop('_oldsc_ix',None); S_['Q']={k:[r for r in q if r['v']==v0] for k,q in S_['Q'].items()}
PR.kick(M); until(lambda:'4080' in S['why'] and S['why']['4080'],300); time.sleep(.3); chk('V1.6.49 在外面：不跟家裡拿檔',(Z.get(v0) or {}).get('st')!='ok' and not [1 for t,p,d in CALLS if d.get('op') in ('prnet','prpx')],(S['why'],Z.get(v0))); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick'])
# 480p 的大小
j,_=PR._job(H,{'op':'prpx','key':'zz','dur':30},''); PR._px(H,j,H.__dict__['_hlp_j'][j],'ffmpeg',big); q=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',str(PR.h_px(H,j))],capture_output=True,text=True).stdout.strip(); chk('短邊 480',q=='480,854' or q=='480,853' or q.startswith('480,85'),q); OR.h_do(H,{'op':'prfree','id':j}); chk('清得掉',PR.h_px(H,j) is None)
chk('網址只准自己家的',[PR._url_ok(u) for u in ('http://192.168.1.5:8787','http://100.80.1.2:8787','https://pc.tail1.ts.net','http://8.8.8.8','http://evil.com','http://192.168.1.5/tok','http://a@192.168.1.5','file:///x','http://192.168.1.5?x=1')]==[True,True,True]+[False]*6)
OFF.clear(); P4.FAR=False
# ---- 舊 YouTube：抓好放在大硬碟的
d=OR.load(M); d['bufd']=str(MM); jj='ab'*8; c=bc(H); c['dir']=str(MM); OY._js(H,OR.BUFF,c); (MM/OR.BUFN).mkdir(exist_ok=True); (MM/OR.BUFN/f'{jj}.mp4').write_bytes(SRC); y={'v':'y'*11,'u':'amy','nm':'艾咪','w':T0,'d':30,'f':'x','ps':[{'v':'y'*11,'w':T0,'d':30,'z':1,'jid':jj,'size':len(SRC)}],'st':'run','k':2,'msg':'','t':1,'tk':{}}; d['items'].append(y); S_['Q']={}
L,_n=PR.cands(M); chk('抓好在等的也先看',[u['k'] for u in L]==['y'*11] and L[0]['jid']==jj,L); d['bufd']=''; chk('沒選大硬碟：照以前的，不在這裡先看',not PR.cands(M)[0]); d['bufd']=str(MM); y['xf']=1; chk('已經在傳的不碰',not PR.cands(M)[0]); y.pop('xf')
GATE.clear(); AI[:]=[]; S['t']=0; ON[0]=False; PR.kick(M); until(lambda:len(AI)==1); OR.room=lambda w:''; r=OR._s2(M,y); chk('正在看：先不傳到 1060',r==30 and '正在看' in y['msg'],(r,y['msg'])); GATE.set(); until(lambda:not S['now']); OR._fetch=lambda *a:None; chk('看完就可以傳',OR._s2(M,y) is None and y.get('xf')); chk('原檔留在大硬碟',(MM/OR.BUFN/f'{jj}.mp4').read_bytes()==SRC)
y.update(sid=9500001,k=3); PUT[:]=[]; M.__dict__['_vb_index']=lambda f=False:{9500001:[R/'b.mp4']}; chk('建好場次直接用',PR.ai(M,y) and PUT[0][0]==9500001 and y['aip']); until(lambda:not S['run'] and not [t for t in threading.enumerate() if t.name=='TikLivePreTick'])
y2=dict(y,v='z'*11,sid=None,k=1,aip=None,ps=[{'v':'z'*11,'w':T0,'d':30,'z':1,'un':1}]); y2.pop('xf'); d['items'].append(y2); L,_n=PR.cands(M,True); chk('4080 在外面：舊 YouTube 自己抓',[(u['k'],u.get('yt')) for u in L]==[('z'*11,'z'*11)],L)
H2._yt_run=lambda win,jid,x,vid,ff,rate,gap=None:(x.update(dur=30),(R/'4080'/'y.mp4').write_bytes(SRC),win._hlp_run_ai(jid,str(R/'4080'/'y.mp4'),ff,True)); P4.FAR=True; ON[0]=True; OFF['3060']='🚦'; S.update(t=0); PR.kick(M); chk('看完存起來',until(lambda:(Z.get('z'*11) or {}).get('st')=='ok'),(S['why'],Z.get('z'*11))); q=[dd for t,p,dd in CALLS if p=='helper/aiyt'][0]; chk('帶著先看好的記號、慢慢抓',q['pre']==1 and q['rate']==1 and q['gap']==H2.YT_GAP); chk('算在舊 YouTube 帳號',[x['kind'] for x in H4.__dict__['_hlp_j'].values() if x.get('prk')=='z'*11+'yt']==['pre'] and SD.KIND['pre']=='old_acct')
# ---- 4080 的 SortCut 有沒有放手
st=SD.st(M); rep=lambda s,m='4080':{'t':time.time(),'ver':'V0.9.22','acts':[{'id':'dance','label':'跳舞分析','machine':m,'state':s,'kind':'compute'}]}
chk('沒在回報',PR.sc_state(M)=={'on':0}); st['rep'][('4080','SortCut')]=rep('idle'); chk('開著、沒工作',PR.sc_state(M)=={'on':1,'ver':'V0.9.22','run':[],'wait':[]},PR.sc_state(M)); st['rep'][('4080','SortCut')]=rep('run'); chk('還在做',PR.sc_state(M)['run']==['跳舞分析'])
js=OY.info(M); until(lambda:'pre' in OY.heavy(M,0)); js=OY.info(M); json.dumps(js); chk('D15 有這一塊',js.get('pre') and js['pre']['hdd']==str(MM)); json.dump(js['pre'],open('/tmp/pre_real.json','w'),ensure_ascii=False)
# ---- 網頁那一關：只有票能拿，沒票、錯票 404（不管有沒有設密碼）
SNT=[]; me=mk(True); me.__dict__.update(_hlp_ptk=dict(H.__dict__['_hlp_ptk']),_web_send_file=lambda s,f,m,touch=True,dlname=None:SNT.append(str(f)),_phone_send=lambda s,st,b,*a,**k:SNT.append(st),_web_pw_set=lambda:True,_web_auth=lambda s,f:False,_web_session_ok=lambda s:False)
f_=MM/OR.BUFN/f'{jj}.mp4'; me.__dict__['_hlp_ptk']['ab'*24]=(f_,time.time()+60); me.__dict__['_hlp_ptk']['cd'*24]=(f_,time.time()-1); rt=lambda h,p='/api/pc/helper/oldtk':(SNT.clear(),app.MainWindow._web_route(me,types.SimpleNamespace(_hdr=h),'GET',p,b''),list(SNT))[2]
chk('網頁：票對了才給檔',rt({'x-old-key':'ab'*24})==[str(f_)],SNT); chk('網頁：沒票、錯票、過期都不給',[rt(h)[0][:3] for h in ({},{'x-old-key':'ff'*24},{'x-old-key':'cd'*24})]==['404']*3); chk('網頁：別的照樣要登入',rt({'x-old-key':'ab'*24},'/api/pc/helper/oldfile?id='+jj)[0].startswith('401'),SNT)
chk('紀錄檔沒有網址、票、檔名',not [l for l in LOG if 'http' in l or '.mp4' in l or any(t in l for t in H.__dict__['_hlp_ptk'])],LOG)
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
