exec(open('/home/claude/hx2/load.py').read())
import time,types,json,tempfile
from pathlib import Path
P=app._side_module('pzlive'); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
R=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=str(R)
W=type('W',(app.MainWindow,),{'__init__':lambda s:None}); W.__module__='app'; w=W.__new__(W)
gr={'back':{'g':'F','done':1},'Keep':{'g':'A'},'CaSe':{'g':'F','done':1}}
w.__dict__.update(_rv_grades=lambda:gr,_rv_save=lambda:None,_hlp_role=lambda:False,_paused=lambda:PZ)
n=w._rv_default_new(['back','new1','keep','case']); print(gr)
chk('刪掉過又加回來 → E；全新 → E；等級還在的不動；大小寫不同也認得', n==3 and gr['back']['g']=='E' and not gr['back'].get('done') and gr['new1']['g']=='E' and gr['Keep']['g']=='A' and 'keep' not in gr and gr['case']['g']=='E' and 'CaSe' not in gr)
PZ={'a':1,'b':1}; calls=[]; ans={'a':{'code':'OK','live':True},'b':{'code':'NOT_FOUND'}}
app.quick_live_probe_tl=lambda u,s='':(calls.append(u),ans[u])[1]; LV={'level':1}; app._cg=lambda:LV
def go(): 
    r=P.tick(w); time.sleep(.15); return r
go(); chk('一次只問一位', len(calls)==1); chk('3 分鐘內不再問', not go()); S=w._pzl_st; S['t']=0; go(); chk('換下一位', sorted(calls)==['a','b'],calls)
S['t']=0; chk('都問過、還沒 30 分鐘：不問', not go()); chk('a 開播中', P.get(w,'a')['s']=='on' and P.get(w,'a')['lt']); chk('b 第一次找不到：先寫問不到', P.get(w,'b')['s']=='unk')
for _ in range(2): P.note(w,'b',ans['b'])
chk('b 連續 3 次：帳號不存在', P.get(w,'b')['s']=='gone'); P.note(w,'a',{}); chk('問不到不當成沒開播、記得最後看到', P.get(w,'a')['s']=='unk' and P.get(w,'a')['lt'])
for x in P.data(w).values(): x['t']=0
S['t']=0; LV['level']=2; chk('TikTok 大幅限制：不問', not go()); LV['level']=1; PZ.pop('b'); go(); chk('解封的拿掉', 'b' not in P.data(w)); w.__dict__['_hlp_role']=lambda:True; S['t']=0; chk('幫手版不問', not go())
print('全部通過' if ok else '★ 有錯'); os._exit(0)
