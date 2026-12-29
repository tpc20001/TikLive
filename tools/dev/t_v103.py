# V1.6.13 📻 只聽歌曲：哪些算歌、時間換成錄音檔的秒數
exec(open('/home/claude/hx2/load.py').read())
import json,time
from datetime import datetime
ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g,flush=True)
RS=app._side_module('radsong'); W=type('W',(app.MainWindow,),{'__init__':lambda s:None}); W.__module__='app'; w=W.__new__(W)
T0=1766000000.0; iso=lambda t:datetime.fromtimestamp(t).isoformat(timespec='seconds')
I={}
def add(i,sid,t,d,song='',**k): I[str(i)]={'id':str(i),'k':'sing','sid':sid,'t':t,'d':d,'song':song,**k}
add(1,7,100,180,'淚海'); add(2,7,400,200,'小幸運',bg=1); add(3,7,700,90,'',unk=1); add(4,7,900,120,'不知道',unk=1); add(5,7,1100,150,'後來',fb=-1); add(6,7,1300,150,'藏起來的',hid=1); add(7,7,1500,150,'刪掉的',**{'del':1}); add(8,7,1700,5,'太短')
add(9,7,2000,100,'A歌'); add(10,7,2090,100,'B歌'); add(11,7,2186,8,'尾巴'); add(12,8,50,100,'延後的'); I['13']={'k':'dance','sid':7,'t':10,'d':60}; add(14,9,30,60,'別場')
w.__dict__.update(_jh_load=lambda k,d:I if k=='items' else d,_web_db=lambda q,a=():[(7,T0,iso(T0)),(8,T0,iso(T0+40)),(9,None,iso(T0))])
r=RS.get(w,'7,8,x,99')['sg']; A=r[7]
chk('認出來的歌才算：未知、👎、藏起來、刪掉、太短的都不算',[x[2] for x in A['r']]==['淚海','小幸運','A歌','B歌'] and A['n']==4 and A['unk']==3,A)
chk('前面留 1 秒、後面半秒',A['r'][0][:2]==[99.0,280.5] and A['r'][1][:2]==[399.0,600.5],A['r'][:2])
chk('兩首疊到：第二首接在第一首後面；剩一點點的併進去',A['r'][2][:2]==[1999.0,2100.5] and A['r'][3][:2]==[2100.5,2194.5],A['r'][2:])
chk('錄音比開播晚 40 秒開始：時間往前推',r[8]['r']==[[9.0,110.5,'延後的']],r[8]); chk('沒有歌的場次：空的',r[99]=={'r':[],'n':0,'unk':0,'tot':0}); chk('一共幾秒',A['tot']==round(181.5+201.5+101.5+94))
chk('沒給場次不會壞',RS.get(w,'')=={'ok':True,'sg':{}} and RS.get(w,None)['ok'])
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
