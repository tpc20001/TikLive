# V1.6.13 🗓 監控天數：第一次估、之後照實記；移除／封存不算、加回來接著算
exec(open('/home/claude/hx2/load.py').read())
import json,time,tempfile,threading
from pathlib import Path
from datetime import datetime
R=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=str(R); (R/'_DB_SSD').mkdir(); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g,flush=True)
MD=app._side_module('mondays'); W=type('W',(app.MainWindow,),{'__init__':lambda s:None}); W.__module__='app'; w=W.__new__(W); LOG=[]
NOW=1766700000.0; D=86400; iso=lambda t:datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds')
S=[(1,'Amy',NOW-40*D,''),(2,'amy',NOW-3*D,''),(3,'bob',None,iso(NOW-100*D)),(4,'bob',NOW-20*D,''),(5,'bob',NOW-10*D,''),(6,'dora',NOW-50*D,''),(7,'eve',NOW-30*D,''),(9500001,'amy',NOW-700*D,''),(9000002,'cat',NOW-500*D,'')]
w.__dict__.update(_web_db=lambda q,a=():[(u.lower(),e,sa) for i,u,e,sa in S if i<9000000],_roster_removed=lambda:{'bob':{'t':NOW-70*D,'n':1},'eve':{'t':NOW-5*D,'n':2},'amy':{'t':NOW-90*D}},_paused=lambda:PZ,_wd_log=LOG.append,_hlp_role=lambda:False)
PZ={'Dora':NOW-10*D}; RO=['Amy','bob','cat','Dora']
chk('還沒估以前：沒有數字、不會亂寫',MD.days(w,NOW)=={})
MD.tick(w,[],NOW); chk('名單是空的：什麼都不做',not w.__dict__.get('_md_bg'))
m=MD.sync(w,RO,NOW); d=MD.days(w,NOW); chk('第一次估：從第一場算、舊帳號和手機的場次不算',d['amy']==40 and d['cat']==0,d)
chk('移除過又加回來：兩段加起來',d['bob']==30+20,d['bob']); chk('封存的：算到封存那天',d['dora']==40,d['dora']); chk('現在不在名單的：算到移除那天',d['eve']==25,d['eve'])
chk('估的有標記',m['amy'].get('est')==1 and m['cat'].get('est')==0); chk('存起來了',json.loads((R/'_DB_SSD/roster_days.json').read_text())['m']['bob']=={'a':30*D,'on':round(NOW-20*D),'est':1} and LOG)
d=MD.days(w,NOW+3*D); chk('過三天：在監控的多三天，封存、移除的不動',(d['amy'],d['bob'],d['dora'],d['eve'])==(43,53,40,25),d)
# 之後照實記
T=NOW+3*D; MD.tick(w,RO+['fay'],T); chk('名單第一次不一樣：先不動（怕是還沒載完）','fay' not in MD.load(w)['m']); MD.tick(w,RO+['fay'],T+60); chk('連續兩次一樣：新加的開始算',MD.load(w)['m']['fay']=={'a':0,'on':round(T+60)})
MD.tick(w,['bob','cat','Dora','fay'],T+D); MD.tick(w,['bob','cat','Dora','fay'],T+D+60); x=MD.load(w)['m']['amy']; chk('移出名單：停',x['on']==0 and abs(x['a']-(44*D+60))<5,x)
d=MD.days(w,T+10*D); chk('移出的那幾天不算',d['amy']==44 and d['fay']==9,d)
MD.tick(w,['Amy','bob','cat','Dora','fay'],T+10*D); MD.tick(w,['Amy','bob','cat','Dora','fay'],T+10*D+60); d=MD.days(w,T+16*D); chk('加回來：接著原本的算',d['amy']==44+6,d['amy'])
PZ.pop('Dora'); MD.tick(w,['Amy','bob','cat','Dora','fay'],T+16*D); MD.tick(w,['Amy','bob','cat','Dora','fay'],T+16*D+60); PZ['bob']=1; MD.tick(w,['Amy','bob','cat','Dora','fay'],T+17*D); MD.tick(w,['Amy','bob','cat','Dora','fay'],T+17*D+60); d=MD.days(w,T+20*D); chk('解除封存接著算、新封存的停',d['dora']==40+3 and d['bob']==50+3+17,d)
MD.tick(w,[],T+21*D); MD.tick(w,[],T+21*D+60); chk('名單突然是空的：不會把大家都停掉',MD.load(w)['m']['amy']['on'])
time.sleep(.3); w2=W.__new__(W); w2.__dict__.update(w.__dict__); w2.__dict__.pop('_md_d'); chk('重開程式：讀回來一樣',MD.days(w2,T+20*D)==d)
# 第一次由每分鐘那個觸發：背景估
(R/'_DB_SSD/roster_days.json').unlink(); w3=W.__new__(W); w3.__dict__.update({k:v for k,v in w.__dict__.items() if not k.startswith('_md')}); PZ.clear(); MD.tick(w3,RO,NOW); time.sleep(.5); chk('沒打開主播清單也會自己估',MD.days(w3,NOW).get('amy')==40,MD.days(w3,NOW))
(R/'_DB_SSD/roster_days.json').write_text('{壞'); w4=W.__new__(W); w4.__dict__.update({k:v for k,v in w.__dict__.items() if not k.startswith('_md')}); MD.tick(w4,RO,NOW); MD.tick(w4,RO,NOW+60); chk('檔案壞掉：從現在開始記，不亂估',MD.days(w4,NOW+2*D)['amy']==1,MD.days(w4,NOW+2*D))
time.sleep(.4); (R/'_DB_SSD/roster_days.json').unlink(missing_ok=True); w6=W.__new__(W); w6.__dict__.update({k:v for k,v in w.__dict__.items() if not k.startswith('_md')}); db0=w6.__dict__['_web_db']; w6.__dict__['_web_db']=lambda q,a=():[]
MD.tick(w6,RO,NOW); time.sleep(.4); chk('資料庫讀不到：先不估、不存',MD.days(w6,NOW)=={} and not (R/'_DB_SSD/roster_days.json').exists() and MD.load(w6).get('new')); w6.__dict__['_web_db']=db0; MD.tick(w6,RO,NOW+60); time.sleep(.4); chk('下一分鐘讀得到：再估一次',MD.days(w6,NOW+60).get('amy')==40,MD.days(w6,NOW+60))
# 每分鐘那條線不是畫面執行緒：不能碰畫面上的清單
app._lz('mw_yt','_yt_tick'); w5=W.__new__(W); TOUCH=[]; w5.__dict__.update({k:v for k,v in w.__dict__.items() if not k.startswith('_md')}); w5.__dict__.update(streamer_names={'Amy':'艾咪','bob':'B','h_12345678':'舊帳號的'},_roster_ids=lambda:TOUCH.append(1) or [],_yt_auth_remind=lambda:None)
SEEN=[]; ot=MD.tick; MD.tick=lambda win,ro,*a,**k:SEEN.append(sorted(ro))
try: w5._yt_tick()
except Exception as ex: pass
MD.tick=ot; chk('每分鐘對名單：用名字表、不碰畫面上的清單、H 級的不算',SEEN[:1]==[['Amy','bob']] and not TOUCH,(SEEN,TOUCH))
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
