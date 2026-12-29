exec(open('/home/claude/hx2/load.py').read())
import json,time,tempfile,threading,subprocess,sqlite3,os,re,shutil
from pathlib import Path
from datetime import datetime
R=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=R; (R/'_DB_SSD').mkdir(); app.DB_PATH=str(R/'db.sqlite3'); app._app_closing=lambda:False
SM=app._side_module; OY,OR,H2=SM('oldyt'),SM('oldrun'),SM('hlp2'); ok=True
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

HM=SM('hostmerge'); GR={'amy':{'g':'A'}}; M.__dict__.update(_rv_grades=lambda:GR,_rv_save=lambda:SV.append(1),_talkon=lambda:set(),_jh_cfg=lambda:CF,_jh_save=lambda k:None,_cat_of=lambda:{},_cats=lambda:[],_ui_call=type('U',(),{'emit':staticmethod(lambda f:f())})(),_cats_kick=lambda:None,_pzlog_add=lambda *a:PZL.append(a)); SV=[]; PZL=[]; CF={}; app._RV_LOCK=getattr(app,'_RV_LOCK',threading.RLock()); IT0={}
del M.__dict__['_rv_gdefs']; US={}; M.__dict__['ui_settings']=type('U',(),{'value':lambda s,k,d=None:US.get(k,d),'setValue':lambda s,k,v:US.__setitem__(k,v)})()
GD=M._rv_gdefs(); k=[x['k'] for x in GD]; chk('等級多一個 H（在 G、F 前面，傳好就清）','H' in k and k.index('H')<k.index('F') and next(x for x in GD if x['k']=='H')['yt']==1 and next(x for x in GD if x['k']=='H')['keep']==0,k); chk('H 刪不掉',not M._rv_gedit({'op':'del','k':'H'})['ok'] and M._rv_gedit({'op':'edit','k':'H','n':'老帳號'})['ok'])
RW2=[row('hhhhhhhhhh1','',t0,g='小桃子',f='小桃子 20250109.mp4'),row('hhhhhhhhhh2','',t0-3*86400,g='小桃子',f='小桃子 20250106.mp4')]; OY._js(M,OY.LIST,{'rows':RW2}); OY.S(M).pop('rows',None)
OY.who_set(M,{'k':'g:小桃子','to':'new','name':'小桃子🍑'}); p=OY.plan(M)['P'][0]; h=p['to']; chk('新增 → H 級、有固定帳號',re.fullmatch(r'h_[0-9a-f]{8}',h) and p['g']=='H' and h==OY.hid(M,'小桃子🍑'),p)
x=dict(OY.queue(M)[0]); chk('排得進來、名字帶著',x['to']==h and x['tn']=='小桃子🍑',x); r=OR.start(M); chk('可以跑',r['ok'],r); x=OR.load(M)['items'][0]
def until(f,t=25):
    e=time.time()+t
    while time.time()<e:
        for y in OR.load(M)['items']: y['nt']=0
        if f(): return True
        _s(.05)
DROP['n']=0; chk('跑到等 AI',until(lambda:x['k']==4),x); s1=x['sid']; chk('場次掛在 H 級的新主播、名字對',db('SELECT username,streamer_name FROM sessions WHERE id=?',(s1,))==[(h,'小桃子🍑')] and GR[h]['g']=='H' and M.streamer_names[h]=='小桃子🍑'); chk('不在監控名單',h not in M._roster_ids()); chk('預設：跳舞＋有趣的話',h in CF['talkon'] and h not in M._noai())
chk('不能直接改等級，講怎麼做',not M._rv_set(h,'A')['ok'] and '合併' in M._rv_set(h,'A')['message'] and not M._rv_set(h,'')['ok'] and GR[h]['g']=='H'); chk('一般主播不能設成 H',not M._rv_set('amy','H')['ok'] and GR['amy']['g']=='A')
M.streamer_names.pop(h); OR.names(M); chk('重開程式名字還在',M.streamer_names[h]=='小桃子🍑')
M.__dict__.pop('_jh_grades'); M.engines={}; chk('精彩：分在 H',M._jh_grades()[h]=='H')
pk=HM.pick(M,h); chk('可以合併：選現在的帳號',pk['ok'] and {z['u'] for z in pk['L']}=={'amy','dora'},pk); chk('不能合併到 H',HM.check(M,'amy',h)[2]!='' and HM.check(M,h,'dora')[2]=='')
M.__dict__.update(_purge_state=lambda:{},_roster_remove_many=lambda *a,**k:1/0,_jh_vec_dir=lambda:R/'vec',_jh_S=lambda:{'lk':threading.Lock(),'nohlp':set()})
r=HM.run(M,h,'amy'); chk('合併到 amy（不碰主播清單）',r['ok'] and db('SELECT username FROM sessions WHERE id=?',(s1,))==[('amy',)] and h not in GR and GR['amy']['g']=='A',r); OY.S(M).pop('plan',None); chk('還沒做的那幾部，之後直接歸到 amy',{z['to'] for z in OY.queue(M)}=={'amy'},OY.queue(M))
u=HM.undo(M,HM.load(M)[0]['id']); chk('拆得開：回到 H',u['ok'] and GR[h]['g']=='H' and db('SELECT username FROM sessions WHERE id=?',(s1,))==[(h,)],u)
# 精彩卡片的數字
I={}; n=0
for k_,sid,c in (('dance',1,3),('dance',2,1),('sing',3,50),('sing',4,20),('talk',5,2),('dance',6,2)):
    for _ in range(c): n+=1; I[str(n)]={'id':str(n),'u':'amy','k':k_,'sid':sid,'sg2':1 if k_=='sing' else 0,'made':n}
SN={str(a):1 for a in (5,6)}; SN.update({str(a):1 for a in range(n-1,n+1)}); LD={'items':I,'seen':SN,'done':{}}
M.__dict__.update(_jh_load=lambda k,d:LD.get(k,d),_jh_S=lambda:{'busy':False},_jh_sing_ai_on=lambda:True,_jh_cfg=lambda:{},_jh_aiw=lambda:{},_notalk=lambda:set(),_sg2_users=lambda:set(),_others=lambda:{},_others_sum=lambda:{},_jh_allg=lambda:{},_jh_free_gb=lambda:0); SM('singlab').auto_status=lambda w:{}
H_=M._jh_home(); a=next(z for g in H_['groups'] for z in g['rows'] if z['u']=='amy'); chk('跳舞 2 場、唱歌 2 場、有趣的話 1 場；總共 6 支舞、70 首歌',(a['new'],a['ns'],a['nb'],a['nd'],a['nsg'])==(2,2,1,6,70),a); chk('上面分頁的數字只算跳舞的場次',H_['new']==2); chk('有 H 那一組',any(g['g']=='H' and g['rows'] for g in H_['groups']),[g['g'] for g in H_['groups']])
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
