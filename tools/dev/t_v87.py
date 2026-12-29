exec(open('/home/claude/hx2/load.py').read())
import json,time,tempfile,threading,subprocess,sqlite3,os,re,shutil
from pathlib import Path
from datetime import datetime
R=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=R; (R/'_DB_SSD').mkdir(); app.DB_PATH=str(R/'db.sqlite3'); app._app_closing=lambda:False
SM=app._side_module; OY,OR,H2=SM('oldyt'),SM('oldrun'),SM('hlp2'); ok=True
_o=(globals().get('OY') or app._side_module('oldyt')); _o._dates0=_o._dates; _o._dates=lambda w,L:L; _o.S(type('w',(),{})()) if 0 else None
_s=time.sleep; FT=type('T',(),{'sleep':staticmethod(lambda x:_s(min(x,.02))),'time':time.time}); OR.time=FT; OY.time=FT
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g,flush=True)
for nm in ('mw_phr','mw_disk','mw_yt'):
    try: app._lz(nm,'x')
    except Exception: pass
    m=sys.modules.get(nm)
    if m: m.PACKAGE_ROOT=R; m.DB_PATH=app.DB_PATH
con=sqlite3.connect(app.DB_PATH); con.execute("CREATE TABLE sessions(id INTEGER PRIMARY KEY AUTOINCREMENT,username TEXT NOT NULL,streamer_name TEXT DEFAULT '',room_id TEXT,started_at TEXT,ended_at TEXT,live_start_epoch REAL,time_source TEXT,status TEXT DEFAULT 'RUNNING',last_viewers INTEGER DEFAULT 0,last_total_viewers INTEGER DEFAULT 0,peak_viewers INTEGER DEFAULT 0)")
con.execute("INSERT INTO sessions(id,username,streamer_name,started_at,ended_at,status) VALUES(500,'amy','艾咪','2026-12-25T20:00:00+08:00','2026-12-25T22:00:00+08:00','ENDED')"); con.execute("INSERT INTO sessions(id,username,started_at) VALUES(9000003,'amy','2026-01-01T00:00:00+08:00')"); con.commit()
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i','testsrc=s=180x320:r=10:d=30','-f','lavfi','-i','sine=d=30','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-shortest',str(R/'src.mp4')],check=True); SZ=(R/'src.mp4').stat().st_size
W=type('W',(app.MainWindow,),{'__init__':lambda s:None}); W.__module__='app'
def db(q,a=()): c=sqlite3.connect(app.DB_PATH); r=c.execute(q,a).fetchall(); c.close(); return r
LOG=[]; VR=R/'R槽'; VR.mkdir(); SUB=R/'subs'; SUB.mkdir(); app._stt_subs_dir=lambda:SUB; Q={'items':[]}; DN={}; NM={'amy':'艾咪Amy','dora':'朵拉'}
def mk(role):
    w=W.__new__(W); w.__dict__.update(_hlp_role=lambda:role,_web_db=db,streamer_names=dict(NM),_wd_log=LOG.append,video_root=lambda:VR,_experiment_ffmpeg=lambda:'ffmpeg',_hlp_cfg=lambda:{'pw':'PW','stage':str(R/'T槽')},_roster_ids=lambda:list(NM),_paused=lambda:{},_rv_grades=lambda:{'amy':{'g':'E'}},
      _rv_gdefs=lambda:[{'k':'S','yt':1,'keep':0},{'k':'E','yt':0,'keep':0}],engine_status={},engines={},experiment_recorders={},video_recorders={},_jh_hdd_drv=lambda p:'',_jh_scan_pause=lambda d:'',_jh_load=lambda k,d:DN if k=='done' else d,_jh_S=lambda:{'nohlp':set()},_noai=lambda:set(),_jh_pz=lambda:set(),_vgi_done=lambda:{},_jh_grades=lambda:{'amy':'E'},_jh_d=lambda:R/'jh',
      _stt_add=lambda s,manual=True:STT.extend(s),_shot60_session=lambda sid:SHOT.append(sid) or {'ok':True},_vb_index=lambda fresh=False:vb(),_yt_q=lambda:Q,_yt_save=lambda n,d:None,_busy_session_ids=lambda:set(),_yt_state=lambda:{'lock':LK},_yt_w24=lambda:{'cap':98},_yt_inflow=lambda q=None:{'a7':50},_hist_ranges=lambda s:[],_phr_save=lambda:None,_phr_db=lambda:{'items':{}},_sid_is_g=lambda s:False,_hlp_joblog=lambda x:None,_ytdlp_paths=lambda:('y','d'),_lib_v2=lambda:True,_audio_roots=lambda:[],ui_settings=type('U',(),{'value':lambda s,k,d=None:d})())
    return w
LK=threading.RLock(); STT=[]; SHOT=[]
def vb():
    o={}
    for f in (VR/'ALL_JSON').glob('*.json') if (VR/'ALL_JSON').exists() else []:
        p=json.loads(f.read_text())
        if p.get('kind')=='video' or p.get('parts'): o.setdefault(int(p['session_id']),[]).extend(VR/x['file'] for x in p['parts'])
    return o
M=mk(False); H=mk(True); DROP={'n':1}
from email.message import Message
class HD(_real_http_server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s):
        f=OR.h_file(H,s.path.split('id=')[1])
        if s.headers.get('X-Pw')!='PW' or not f: s.send_response(404); s.end_headers(); return
        b=f.read_bytes(); a=int(re.match(r'bytes=(\d+)',s.headers['Range']).group(1)); s.send_response(206); s.send_header('Content-Length',str(len(b)-a)); s.end_headers(); SEEN.append(a)
        if DROP['n']: DROP['n']=0; s.wfile.write(b[a:a+50000]); s.wfile.flush(); s.connection.close(); return
        s.wfile.write(b[a:])
SEEN=[]; sv=_real_http_server.ThreadingHTTPServer(('127.0.0.1',0),HD); threading.Thread(target=sv.serve_forever,daemon=True).start()
M.__dict__['_hlp_base']=lambda:f'http://127.0.0.1:{sv.server_port}'; HTTP=[]
def http(path,data=None,raw=None,timeout=20): HTTP.append((path,(data or {}).get('op'))); assert path=='helper/oldget'; return OR.h_do(H,data)
M.__dict__['_hlp_http']=http; GET={'fail':0}
H2._yt_tool=lambda w,x,old=False:('y','d'); H2._yt_pause=lambda w,x:None; H2._yt_paced=lambda w,g,b=False:None
def get(w,jid,x,vid,ff,rate,tool):
    assert x['best']==1
    if GET['fail']: GET['fail']-=1; raise RuntimeError('YouTube 沒下載成功（網路不通）：x')
    x['step']='▶ 從 YouTube 下載 50%'; D=w._hlp_jdir(); D.mkdir(parents=True,exist_ok=True); shutil.copy(R/'src.mp4',D/f'{jid}.yt.mp4'); return D/f'{jid}.yt.mp4'
OR.FREE=1e6; H2._yt_get=get; SM('sched').job_hold=lambda w,x,drop=True:''
PV={}; OY._state=lambda w,v:{'privacyStatus':PV.get(v,'private')}
def priv(w,v,x): PV[v]=x; return ''
OY._priv=priv
t0=datetime(2025,1,9,20,45,48).timestamp()
def row(v,u,w,d=30,**k): return dict({'v':v,'t':'','f':f'{u}_{v}.mp4','z':SZ,'d':d,'p':'private','s':'processed','a':'','u':u,'how':'acc','w':round(w),'h':1,'g':'','x':0},**k)
RW=[row('aaaaaaaaaa1','amy',t0),row('aaaaaaaaaa2','amy',t0-86400),row('ffffffffff1','amy',t0-5*86400),row('ffffffffff2','amy',t0-5*86400+600),row('dddddddddd1','dora',t0),row('nnnnnnnnnn1','amy',t0-9*86400,h=0)]
OY._js(M,OY.LIST,{'rows':RW})
OR.load(M)['auto']=0; r=OR.start(M); chk('還沒核對：不能跑、講原因',not r['ok'] and '並入' in r['message'],r)
OY.who_set(M,{'k':'u:amy','to':'join','u':'amy'}); chk('幫手版不能按',not OR.start(H)['ok']); chk('沒並入的主播不能指定跑',not OR.start(M,'dddddddddd1')['ok'])
a=[[x['v'] for x in g] for g in OR.groups(OY.queue(M))]; chk('被切成兩段的：算同一場',a==[['aaaaaaaaaa1'],['aaaaaaaaaa2'],['ffffffffff1','ffffffffff2']],a)
def until(f,t=25):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        _s(.05)
    return False
IT=lambda v:next(x for x in OR.load(M)['items'] if x['v']==v)
GET['fail']=1; r=OR.start(M,'aaaaaaaaaa1'); chk('開始',r['ok'],r); x=IT('aaaaaaaaaa1')
def push(): 
    for y in OR.load(M)['items']: y['nt']=0
def go(f):
    def g(): push(); return f()
    return until(g)
chk('下載失敗、傳到一半斷線都自己接回來，走到等 AI',go(lambda:x['k']==4),(x,LOG)); chk('斷線從斷的地方接著傳',len(SEEN)>=2 and SEEN[1]>0,SEEN); chk('改成不公開了',PV['aaaaaaaaaa1']=='unlisted')
sid=x['sid']; S=db('SELECT username,room_id,started_at,ended_at,live_start_epoch,status FROM sessions WHERE id=?',(sid,))[0]; chk('場次：編號 Y0001、日期是當年開播那天、有下播時間',sid==9500001 and M._sid_label(sid)=='Y00001' and S[2].startswith('2025-01-09T') and S[4]==round(t0) and S[5]=='ENDED' and S[3]>S[2],S)
f=vb()[sid]; chk('MP4 進影片庫、檔名有主播和日期、長度對',len(f)==1 and f[0].exists() and '20250109_204548' in f[0].name and f[0].stat().st_size==SZ,f); chk('聲音檔也有',len(list((VR/'ALL_M4A').glob('*.m4a')))==1); chk('那位主播底下找得到（回放認得這個檔）',[Path(p['path']).name for p in M._video_parts_find(sid)]==[f[0].name]); chk('60 張截圖、字幕都排了',SHOT==[sid] and STT==[sid])
chk('3060 和 R 槽的暫存都清掉',not list((R/'T槽').rglob('*.mp4')) and not [p for p in VR.rglob('*') if p.is_file() and 'old_' in p.name],list((R/'T槽').rglob('*')))
c=OR.cands(M,{}); chk('看動作那條線拿得到',c and c[0][:3]==(sid,'amy','E')); chk('新舊穿插：舊 1 新 2',OR.mix(['o1','o2'],[1,2,3,4,5])==['o1',1,2,'o2',3,4,5])
chk('E 級、日期很舊：不會被當成到期刪掉、不會自己先排上傳',sid in OR.keep(M) and sid in OR.held(M)); chk('刪主播之前要先傳完（保護到）',sid in M._yt_must_sids([sid,500]))
chk('AI 還沒看完：不排上傳',not Q['items']); DN[str(sid)]={'u':'amy','g':'E','st':'none','t':1}; push(); _s(.5); chk('只看完動作、AI 還沒：再等',x['k']==4)
(R/'jh/ai').mkdir(parents=True); (R/f'jh/ai/{sid}.json').write_text('{}'); chk('AI 看完 → 排上傳、跑完',go(lambda:x['st']=='done') and len(Q['items'])==1 and Q['items'][0]['sid']==sid and Q['items'][0]['why']=='rd',(x,Q))
chk('看動作不會再拿一次',not OR.cands(M,DN)); i=OR.info(M); chk('畫面資料',i['L'][0]['lb']=='Y00001' and i['L'][0]['parts']['ai'] and i['L'][0]['up']=='wait' and not i['busy'] and i['n']['done']==1 and i['n']['today']==1); chk('還沒傳好：原檔繼續留著',sid in OR.keep(M)); Q['items'][0]['state']='ready'; OR.keep(M); chk('傳好了：照平常的規則',sid not in OR.keep(M) and OR.buf(M)==0)
chk('做過的不會再做',not OR.start(M,'aaaaaaaaaa1')['ok'])
# 自動
chk('名額：1060 一天 50 部 → 舊的 43',OR.quota(M)==43,OR.quota(M)); Q['items']+= [{'sid':500+k,'name':'n','state':'wait'} for k in range(70)]; chk('積欠還多：先 20',OR.quota(M)==20); del Q['items'][1:]
B0=OR.BUF; OR.BUF=0; OR.auto(M,1); _s(.6); d=OR.load(M); chk('緩衝滿了：先不抓、寫原因','緩衝滿了' in d['why'] and len(d['items'])==1,d['why']); OR.BUF=B0; d['nt']=0
def g2(): d['nt']=0; return go(lambda:len(d['items'])>=2 and d['items'][1]['k']==4)
chk('自動抓下一部',until(lambda:g2()),d); y=d['items'][1]; d['nt']=0
def g3(): d['nt']=0; return go(lambda:len(d['items'])==3 and d['items'][2]['k']==4)
chk('切成兩段的：抓兩段、建成一場',until(g3),d['items'][-1]); z=d['items'][2]; f=sorted(vb()[z['sid']]); chk('兩段接成一支：影片庫只有一個 MP4、長度是加起來',len(f)==1 and abs(app.ffmpeg_info('ffmpeg',f[0])[3]-60)<1.5 and [p['v'] for p in z['src']]==['ffffffffff1','ffffffffff2'] and len(z['ps'])==1,(f,z))
d['nt']=0; _s(.5); chk('剩下的看不出時間：停在原地講原因',len(d['items'])==3 and '看不出時間' in d['why'],d['why'])
OQ=OR.quota; OR.quota=lambda w:1; DN[str(y['sid'])]={'u':'amy','g':'E','t':1}; (R/f"jh/ai/{y['sid']}.json").write_text('{}'); go(lambda:y['k']==5); push(); _s(.5); chk('今天名額用完：等，不排',y['st']=='run' and '名額' in y['msg'] and len(Q['items'])==1,y); OR.quota=OQ; chk('有名額就排',go(lambda:y['st']=='done') and len(Q['items'])==2); chk('第二場編號接著',y['sid']==9500002)
sid2=M._phr_insert_session('amy',t0,60); chk('手機錄屏的編號不受影響',sid2==9000004,sid2); chk('直播場次編號不受影響',db('SELECT COALESCE(MAX(id),0)+1 FROM sessions WHERE id<9000000')[0][0]==501)
z['st']='done'; OR.auto(M,0); chk('停止自動：線會收掉',until(lambda:not M.__dict__.get('_oldrun_on'),6)); chk('紀錄裡沒有檔名',not any('.mp4' in l for l in LOG),LOG); chk('存檔讀得回來',len(OY._jl(M,OR.RUN,{})['items'])==3); OY._js(M,OR.RUN,{'items':[{'v':'x','w':1,'d':2,'z':3,'jid':'q','st':'run','k':1}]}); M.__dict__.pop('_oldrun_d'); chk('1.5.87 做到一半的接得上',OR.load(M)['items'][0]['ps']==[{'v':'x','w':1,'d':2,'z':3,'jid':'q'}])
T0=1.7e9; Z=lambda v,h,d=1800,to='a':{'v':v,'w':T0+h*3600,'d':d,'h':1,'to':to}; GQ=lambda L:[[x['v'] for x in g] for g in OR.groups(L)]
chk('晚上 11 點到隔天 2 點切六段＝一場',GQ([Z(str(i),i*.51) for i in range(6)])==[list('012345')]); chk('中午一場、晚上一場＝兩場',GQ([Z('n',12),Z('m',22)])==[['n'],['m']]); chk('不同主播不混',len(GQ([Z('n',1),Z('m',1.6,to='b')]))==2); chk('時間大幅重疊的不接',GQ([Z('n',1,7200),Z('m',1.5,7200)])==[])
for bad in ('../x','abc','a'*16+'/..'): chk('亂的編號不收',OR.h_file(H,bad) is None and not OR.h_do(H,{'op':'stat','id':bad})['ok'])
chk('1060 不會被叫去下載',not OR.h_do(M,{'op':'start','vid':'aaaaaaaaaa1'})['ok'])
chk('同一段錄兩份：留長的',GQ([Z('s',1,3000),Z('l',1.01,7200)])==[['l']] and GQ([Z('l',1,7200),Z('s',1.5,3000)])==[['l']]); chk('只重疊一半的：不亂動',GQ([Z('a',1,3600),Z('b',1.5,3600)])==[])
# 可以刪的清單
M.__dict__.pop('_oldrun_d'); OY._js(M,OR.RUN,{'v2':1,'items':[{'v':'a','sid':1,'st':'done','u':'amy','nm':'艾咪','ps':[{'v':'a1','w':1,'d':2},{'v':'a2','w':3,'d':2}]},{'v':'b','sid':2,'st':'done','u':'amy','nm':'艾咪','ps':[{'v':'b1','w':1,'d':2}]},{'v':'c','sid':3,'st':'done','u':'amy','nm':'艾咪','ps':[{'v':'c1','w':1,'d':2}]},{'v':'d','sid':4,'st':'run','k':4,'u':'amy','nm':'艾咪','ps':[{'v':'d1','w':1,'d':2}]}]})
Q['items'][:]=[{'sid':1,'state':'ready','vid':'N1'},{'sid':1,'state':'ready','vid':'N2'},{'sid':2,'state':'proc','vid':'N3'},{'sid':3,'state':'ready','vid':'N4'}]; M.__dict__['_yt_blk']=lambda:{'v':{'N4':{}}}
r=OR.ready_del(M); chk('可以刪：每一段都傳好、沒被擋的才算',[z['v'] for z in r['ok']]==['a1','a2'] and r['no']=={'還沒全部傳好':1,'新的那一部被版權擋':1},r); Q['items'].pop(1); chk('少一段就整場都不算',OR.ready_del(M)['ok']==[]); M.__dict__['_yt_blk']=lambda:1/0; chk('版權讀不到：一部都不算',OR.ready_del(M)['ok']==[])
l=OR.line(M); chk('LOG 一行、沒有名字',l.startswith('📦') and '等看 1' in l and '艾咪' not in l and 'amy' not in l,l)
OY._state=lambda w,v:(_ for _ in ()).throw(RuntimeError('舊帳號的授權過期了，請重新連結')); d=OR.load(M); d['auto']=1; y=d['items'][3]; y.update(k=0,nt=0,tk={}); y['ps'][0].pop('un',None)
for _ in range(7): y['nt']=0; OR._one(M,y)
chk('授權過期：不算失敗、不會停掉自動，講怎麼做',y['st']=='run' and not y.get('bad') and d['auto']==1 and '重新連結' in y['msg'],y)
# V1.6.01
J=lambda ids:OR.h_do(H,{'op':'join','ids':ids}); D=OR.h_dir(H); D.mkdir(parents=True,exist_ok=True)
def st(i):
    for _ in range(600):
        s=OR.h_do(H,{'op':'stat','id':i})
        if s['st']!='run': return s
        _s(.05)
def vid(i,s,d,au=True): subprocess.run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i',f'testsrc=s={s}:r=10:d={d}']+(['-f','lavfi','-i',f'sine=d={d}','-c:a','aac'] if au else [])+['-c:v','libx264','-pix_fmt','yuv420p','-shortest',str(D/f'{i}.mp4')],check=True); return i
import types; app.shutil.disk_usage=lambda p: types.SimpleNamespace(free=1e12); H.__dict__['_video_encoder']=lambda ff:'x'
A,B,C_=vid('a'*16,'180x320',6),vid('b'*16,'320x180',4),vid('c'*16,'180x320',5); r=J([A,B,C_]); s=st(r['id']); I=app.ffmpeg_info('ffmpeg',D/f"{r['id']}.mp4"); chk('大小不一樣的三段：轉成一支、用最長的那種大小、時間對',s['st']=='done' and I[:2]==(180,320) and abs(I[3]-15)<1,(s,I)); chk('沒留下暫存',not list(D.glob('*.tmp.mp4')) and not list(D.glob('*.txt')))
N=vid('d'*16,'180x320',4,False); r=J([A,N,B]); s=st(r['id']); I=app.ffmpeg_info('ffmpeg',D/f"{r['id']}.mp4"); chk('有一段沒有聲音：那段補靜音，照樣接成一支',s['st']=='done' and abs(I[3]-14)<1,(s,I)); chk('少一段就不接',not J([A,'e'*16])['ok']); (D/('9'*16+'.mp4')).write_bytes(b'x'*9999); s=st(J([A,'9'*16])['id']); chk('有一段壞掉：講原因',s['st']=='err' and '讀不到' in s['msg'],s)
z9={'ps':[{'v':'v1','w':1,'d':6,'jid':A,'size':1},{'v':'v2','w':900,'d':4,'jid':'9'*16,'size':1}],'st':'run','k':1,'u':'amy','nm':'艾咪'}
try:
    for _ in range(400):
        if OR._join(M,z9) is None: break
        _s(.05)
    x9=''
except RuntimeError as ex: x9=str(ex)
chk('接不起來：不收成零碎的，停下來講原因','接不成一支' in x9 and len(z9['ps'])==2 and 'jj' not in z9 and 'nojoin' not in z9,(x9,z9))
q=(D/f'{A}.mp4').stat().st_size; M.__dict__['_oldrun_d']={'v2':1,'items':[{'v':'v1','sid':9500077,'st':'run','k':4,'u':'amy','nm':'艾咪','w':1,'d':6,'ps':[{'v':'v1','w':1,'d':6,'jid':A,'size':q}]}]}
chk('3060 手上就有：直接用、不用再傳',OR.mine(M,9500077) and OR.lend(M,9500077,q,'f'*12) and (H._hlp_jdir()/('f'*12+'.part')).stat().st_size==q); (H._hlp_jdir()/('f'*12+'.part')).unlink(); chk('用完刪掉那份，原本的還在',(D/f'{A}.mp4').exists()); chk('大小不一樣、平常的場次：照平常傳',not OR.lend(M,9500077,q+1,'f'*12) and not OR.lend(M,500,q,'f'*12)); chk('亂的名字不收',not OR.h_do(H,{'op':'lend','from':A,'to':'../x','size':q})['ok'])
Y=lambda v,h,d,f='':dict(Z(v,h,d),f=f,t=''); chk('_ALL 認得出來',[OR.is_all({'f':f,'t':t}) for f,t in (('艾咪_20250101_200000_ALL.mp4',''),('','艾咪 20250101 200000 ALL'),('WE ARE ALL 20250101.mp4',''),('艾咪_20250101_BALL.mp4','')) ]==[True,True,False,False])
chk('_ALL 自己一場，它的零碎檔不用做',GQ([Y('x',1,3600),Y('A',1,7200,'a_ALL.mp4'),Y('y',2.05,3500),Y('q',9,3600)])==[['A'],['q']],GQ([Y('x',1,3600),Y('A',1,7200,'a_ALL.mp4'),Y('y',2.05,3500),Y('q',9,3600)])); chk('_ALL 旁邊比它還長的：是別場，不要丟',['w'] in GQ([Y('A',1,1800,'a_ALL.mp4'),Y('w',1.6,7200)]))
rs=[dict(row('g%010d'%i,'amy',t0-i*86400*30),f=f'amy{i}'+('_ALL.mp4' if i==3 else '.mp4')) for i in range(1,5)]; OY._js(M,OY.LIST,{'rows':rs}); OY.S(M).clear(); OY.S(M).update({'dev':None,'run':'','msg':'','n':0,'tot':0,'lk':threading.Lock()}); chk('有 _ALL 的排最前面',OY.queue(M)[0]['v']=='g%010d'%3,[x['v'] for x in OY.queue(M)])
# 重疊
con=sqlite3.connect(app.DB_PATH); iso=lambda x:datetime.fromtimestamp(x).astimezone().isoformat(); b0=t0+200*86400
for s_,h0,h1 in ((601,0,3),(602,24,25),(603,48,51),(604,72,75)): con.execute("INSERT INTO sessions(id,username,started_at,ended_at,live_start_epoch,status) VALUES(?,?,?,?,?,?)",(s_,'amy',iso(b0+h0*3600),iso(b0+h1*3600),b0+h0*3600,'ENDED'))
con.commit(); rs=[row('p1',"amy",b0+60,3600),row('p2','amy',b0+4200,6000),row('p3','amy',b0+24*3600,3*3600),row('p4','amy',b0+48*3600,3*3600),row('p5','amy',b0+72*3600,3*3600),row('p6','amy',b0+4.5*3600,3600)]
for i,x in enumerate(rs): x['z']=1000+i
OY._js(M,OY.LIST,{'rows':rs}); OY.S(M).clear(); OY.S(M).update({'dev':None,'run':'','msg':'','n':0,'tot':0,'lk':threading.Lock()}); M.__dict__.pop('_oldrun_dp',None); M.__dict__['_hist_ranges']=lambda s:[]; M.__dict__['_yt_blk']=lambda:{'v':{}}
Q['items'][:]=[{'sid':601,'state':'ready','vid':'V1','n':1},{'sid':602,'state':'ready','vid':'V2','n':1},{'sid':603,'state':'ready','vid':'V3','n':2}]; qv=[x['v'] for x in OY.queue(M)]; chk('後半段也認得是同一場、不重做；真的沒有的才做',qv==['p6'],qv)
r=OR.dups(M); chk('可以刪：這邊傳好、長度差不多',r['ok']==['p1','p2'],r); chk('舊的長很多：留著、列出來',[(x['sid'],x['o'],x['n']) for x in r['long']]==[(602,10800,3600)],r); chk('還沒全部傳好、這邊沒有影片：不算',r['no']=={'這邊的還沒傳上新的 YouTube':1,'這邊只有紀錄、沒有影片':1},r); M.__dict__.pop('_oldyt_lt',None); [OR.info(M)['dup'] or __import__('threading').Event().wait(.05) for _ in range(60)]; chk('畫面拿得到',OR.info(M)['dup']['nl']==1)
# V1.6.04 拆開
rs=[dict(row('k%d'%i,'',b0+(100+i)*86400,3600),g='公主',f=f'公主{"小安" if i<3 else "莉莉"}_{i}.mp4') for i in range(5)]+[dict(row('m1','amy',b0+9*86400,3600),f='amy.mp4')]
for i,x in enumerate(rs): x['z']=5000+i
OY._js(M,OY.LIST,{'rows':rs}); OY._js(M,OY.WHO,{}); OY.S(M).clear(); OY.S(M).update({'dev':None,'run':'','msg':'','n':0,'tot':0,'lk':threading.Lock()}); pk=lambda:{z['k']:z['all'] for z in OY.plan(M)['P']}
chk('拆之前同一堆',pk()=={'g:公主':5,'u:amy':1},pk())
chk('沒名字、沒勾、亂的編號：不動',not OY.do(M,'split',{'vs':['k0'],'name':' '})['ok'] and not OY.do(M,'split',{'vs':[],'name':'x'})['ok'] and not OY.do(M,'split',{'vs':['nope'],'name':'x'})['ok'] and pk()=={'g:公主':5,'u:amy':1})
r=OY.do(M,'split',{'vs':['k0','k1','k2'],'name':'公主小安'}); chk('勾的三部分出去',r['ok'] and pk()=={'g:公主':2,'s:公主小安':3,'u:amy':1},(r,pk()))
chk('兩堆各看各的',[len(OY.some(M,'','',k,1)['L']) for k in ('g:公主','s:公主小安')]==[2,3] and OY.pick(M,'s:公主小安')['me']['all']==3)
wr_=OY.do(M,'who',{'k':'s:公主小安','to':'join','u':'amy'}); q=OY.queue(M); chk('只有拆出去的那幾部算這一位，剩下的不會跟著',sorted(x['v'] for x in q)==['k0','k1','k2'] and {x['to'] for x in q}=={'amy'},(wr_,OY.plan(M)['no'],q))
OY.S(M).pop('sp'); OY.S(M).pop('plan'); chk('重開還記得',pk()['s:公主小安']==3)
r=OY.do(M,'split',{'vs':['m1'],'name':'別人'}); z=OY.plan(M)['P']; z=next(x for x in z if x['k']=='s:別人'); chk('從已經對到帳號的那堆拆也可以，不再當成那個帳號',z['u']=='' and not z['st'])
r=OY.do(M,'unsplit',{'k':'s:公主小安'}); chk('放回原本那堆、核對也拿掉',r['ok'] and pk()['g:公主']==5 and not OY.queue(M),(r,pk())); chk('不是拆出來的不能放回',not OY.do(M,'unsplit',{'k':'g:公主'})['ok'])
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
