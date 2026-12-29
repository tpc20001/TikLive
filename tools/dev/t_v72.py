exec(open('/home/claude/hx2/load.py').read())
import json,time,types,threading,shutil
from pathlib import Path
from collections import Counter
KL=app._side_module('keeplist'); KL.AUTO_REST=0; KL.PURGE_REST=0
R=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=str(R); (R/'_DB_SSD').mkdir(); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
class UI:
    d={}
    def value(s,k,x=None): return s.d.get(k,x)
    def setValue(s,k,v): s.d[k]=v
MW=app.MainWindow
W=type('W',(MW,),{'__init__':lambda s:None}); W.__module__='app'; w=W.__new__(W)
try: w.__dict__
except Exception: pass
cfg={'ret.on':True,'yt.auto_delete':True,'yt.hold_auto':True,'yt.hold_auto_h':0,'ret.be_days':14,'ret.yt_keep_days':7,'hl.on':False,'hl.pause':True,'perf.guard':False}
now=time.time(); iso=lambda t: app.datetime.fromtimestamp(t).isoformat()
V=R/'vid'; V.mkdir(); vi={}; Q=[]; users={}; grades={'s1':'S','a1':'A','ad':'AD','b1':'B','e1':'E'}; ends={}
def add(sid,u,state=None,age=20):
    p=V/f'{sid}.mp4'; p.write_bytes(b'x'*100); vi[sid]=[p]; users[sid]=u; ends[sid]=now-age*86400
    if state: Q.append({'sid':sid,'name':p.name,'path':str(p),'state':state,'ready_t':now-60,'t':now,'url':'u','vid':f'v{sid}'})
for i in range(1,10): add(i,'s1','ready')
add(20,'b1','wait'); add(21,'b1'); add(30,'nog','ready'); add(40,'ad','ready'); add(50,'s1','proc')
add(60,'e1',age=20); add(61,'e1',age=8); add(62,'e1',age=8); add(63,'e1',age=8); add(64,'e1',age=20)
notes={'1':{'lv':2},'2':{'lv':1},'64':{'lv':2}}; done={'61':{'t':now-7.5*86400},'62':{'t':now-3*86400}}
moved=[]; logs=[]; PS={}
def dv(uid,sid,**k):
    moved.append((int(sid),k.get('why'))); PS.update(running=False,result={'files':1,'bytes':100}); vi.pop(int(sid),None); return {'ok':True,'files':1}
F=dict(ui_settings=UI(),cfg=lambda k:cfg.get(k),_rv_grades=lambda:{k:{'g':v} for k,v in grades.items()},_vb_index=lambda fresh=False:vi,_sid_users=lambda s:{x:users[x] for x in s if x in users},_busy_session_ids=lambda:set(),
 _hlf_sids=lambda:Counter({3:1}),_snote_all=lambda:notes,_yt_q=lambda:{'items':Q},_yt_state=lambda S={'lock':threading.RLock()}:S,_lv_state=lambda:{},_purge_state=lambda:PS,_yt_out_after=lambda *a,**k:{},_lv_out_sids=lambda:[],_hold_on_c=lambda p:False,_hlf_skip_msg=lambda *a:'',
 _wd_log=lambda m:logs.append(m),delete_videos=dv,_g_sids=lambda:set(),_jh_load=lambda k,d:done if k=='done' else d,_ytd_skip=lambda sid=None,ok=None:set(),_busy_guard=lambda ignore_c=False:(False,''),
 _web_db=lambda q,a=():[(users[x],) for x in a if x in users] if q.startswith('SELECT username') else [(x,iso(ends[x])) for x in a if x in ends])
for k,v in F.items(): object.__setattr__(w,k,v) if False else w.__dict__.__setitem__(k,v)
app._app_closing=lambda:False
old=json.dumps(w._rv_gdefs())
G0={x['k']:(x['yt'],x['keep']) for x in w._rv_gdefs()}; print('原本',G0)
chk('設定改一次', KL.enable(w)); G1={x['k']:(x['yt'],x['keep']) for x in w._rv_gdefs()}; print('之後',G1)
chk('要傳的都不留、B 要傳、E 不傳、F 不傳', all(G1[k]==(1,0) for k in ('S','A','AD','AS','B','G')) and G1['E'][0]==0 and G1['F'][0]==0)
chk('E＝7 天', w._ret_days_eff()['E']==7, w._ret_days_eff()); chk('第二次不再改', KL.enable(w) is False); w.__dict__.pop('_ret72'); w._rv_gedit({'op':'edit','k':'S','keep':1}); chk('自己改回來的不會被蓋掉', KL.enable(w) is False and {x['k']:x['keep'] for x in w._rv_gdefs()}['S']==1); w._rv_gedit({'op':'edit','k':'S','keep':0})
d=w._ret_tick(dry=True); chk('E：看完 7.5 天的、沒看成但 20 天的要刪；看完 3 天、沒看成 8 天、+2 的不動', sorted(d['be_l'])==[60,61], d['be_l'])
def fin():
    for _ in range(200):
        if not w._yt_state().get('del_busy') and not w._yt_state().get('hold_busy'): return
        time.sleep(.05)
w._yt_auto_delete(); time.sleep(.2); fin(); chk('第一輪只做 6 場、從舊的開始、⭐ 跳過、+1／+2 照刪', [m[0] for m in moved]==[1,2,4,5,6,7], moved)
moved.clear(); w._yt_auto_delete(); time.sleep(.2); fin(); chk('第二輪接著：S、AD、沒等級的；還在處理／排隊的不動', [m[0] for m in moved]==[8,9,30,40], moved)
moved.clear(); add(70,'s1','ready'); W0=KL.wait; w.__dict__['_busy_guard']=lambda ignore_c=False:(True,'忙'); KL.wait=lambda a,b='',limit=900:W0(a,b,0); w._yt_auto_delete(); time.sleep(.2); fin(); chk('電腦忙：一場都不動', not moved); KL.wait=W0
w.__dict__['_busy_guard']=lambda ignore_c=False:(False,'')
w.sysmon=types.SimpleNamespace(data={'t':time.time(),'cpu':90}); chk('CPU 90%：等',KL.gate(w)); w.sysmon.data={'t':time.time(),'cpu':20,'disk_busy':{'R:':80}}; chk('硬碟 80%：等',KL.gate(w)); w.sysmon.data={'t':time.time(),'cpu':20,'disk_busy':{'R:':30}}; chk('不忙：可以',not KL.gate(w))
# 隔離區
H=R/MW.YT_HOLD_NAME; H.mkdir(); it=[]; Q.clear()
for i in range(100,130):
    p=H/f'{i}.mp4'; p.write_bytes(b'y'*10); it.append({'dst':str(p),'src':str(V/p.name),'sid':i,'t':i,'size':10}); Q.append({'sid':i,'name':p.name,'path':str(V/p.name),'state':'ready','vid':f'v{i}'})
store={'yt_hold.json':{'items':it}}
w.__dict__.update(_yt_hold_load=lambda:json.loads(json.dumps(store['yt_hold.json'])),_yt_save=lambda n,d:store.__setitem__(n,d),_yt_access=lambda:'x',_yt_urls=lambda:('',''),_yt_blk_mark=lambda *a:None)
def http(m,u,headers=None,**k):
    out=[]
    for v in u.split('id=')[1].split(','):
        if v=='v100': continue                                                  # YouTube 上找不到
        x={'id':v,'status':{'uploadStatus':'processed'},'contentDetails':{}}
        if v=='v101': x['contentDetails']={'regionRestriction':{'blocked':['TW']}}
        if v=='v102': x['status']={'uploadStatus':'rejected','rejectionReason':'copyright'}
        if v=='v103': x['status']={'uploadStatus':'uploaded'}
        out.append(x)
    return 200,{},json.dumps({'items':out}).encode()
w.__dict__['_yt_http']=http
n=w._yt_hold_auto(); time.sleep(.3); fin(); left=sorted(int(p.stem) for p in H.iterdir())
chk('隔離區一輪 20 個；找不到／版權擋／被拒／沒處理好的都留著', n==20 and left==[100,101,102,103]+list(range(124,130)), (n,left))
w._yt_state()['hold_auto_t']=0; w._yt_hold_auto(); time.sleep(.3); fin(); left=sorted(int(p.stem) for p in H.iterdir()); chk('下一輪刪完，只剩那 4 個', left==[100,101,102,103] and len(store['yt_hold.json']['items'])==4, left)
print('全部通過' if ok else '★ 有錯'); print(logs[-3:]); os._exit(0)
