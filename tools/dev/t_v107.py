# V1.6.21 R 槽最多 50 支、剩 40 支才補、挑早上開播最少的時候補；別的時間只補到夠傳
src=open('/home/claude/hx2/t_v89.py',encoding='utf-8').read().split("chk('歸到生活'")[0]
exec(src)
import types,datetime as dt_
d=OR.load(M); d['bufd']='M'; VI={}; M.__dict__['_vb_index']=lambda f=False:VI; NOW=[dt_.datetime(2026,12,27,3,10)]
class DT(dt_.datetime):
    @classmethod
    def now(c,tz=None): return NOW[0]
OR.datetime=DT; T_=lambda:NOW[0].timestamp(); OR.time=type('T',(),{'sleep':staticmethod(lambda x:None),'time':staticmethod(T_)})
# 早上哪幾個小時開播最少：假資料＝晚上很多、8～12 點最少
iso=lambda t:dt_.datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds'); RW=[]
for day in range(14):
    b=dt_.datetime(2026,12,13+day,0,0).timestamp()
    for h,n in ((20,8),(23,9),(1,6),(5,3),(6,2),(14,3)): RW+=[(iso(b+h*3600),iso(b+h*3600+7200))]*n
M.__dict__['_web_db']=lambda q,a=():RW if 'ended_at FROM sessions WHERE id<9000000' in q else db(q,a)
chk('自己挑開播最少的 6 小時',OR.quiet(M)==(8,14),OR.quiet(M)); M.__dict__.pop('_oldrun_qh'); RW2=RW; RW=RW[:20]; chk('場次太少：用 7～13 點',OR.quiet(M)==(7,13)); RW=RW2; M.__dict__.pop('_oldrun_qh'); OR.quiet(M)
I=d['items']; I[:]=[]; k_=[0]
def add(n,**k):
    for _ in range(n): k_[0]+=1; I.append(dict({'v':'v%05d'%k_[0],'sid':9700000+k_[0],'st':'done','k':6,'size':int(6e8),'ps':[{'v':'v%05d'%k_[0],'w':1,'d':10}],'u':'amy','tk':{}},**k)); VI[9700000+k_[0]]=['f']
OR.dayn=lambda w:999                                                            # V1.6.64 一天傳得完幾支另外在 t_v165 測
def fillup():                                                                   # 可以拿就一直拿，直到它說不
    n=0
    while not OR.room(M) and n<200: add(1); n+=1
    return n
def sent(n):                                                                    # 傳好、確認、刪掉
    for x in [x for x in I if x.get('up')!='ready'][:n]: x['up']='ready'; x['upt']=T_(); VI.pop(x['sid'],None)
at=lambda D,h,m=0:NOW.__setitem__(0,dt_.datetime(2026,12,D,h,m))
n=fillup(); chk('半夜、R 槽是空的：先補 20 支夠傳就停',n==20 and OR.rnum(M)==20 and '8～14 點再補' in OR.room(M),(n,OR.room(M))); at(27,8); n=fillup(); chk('早上：補到 50',OR.rnum(M)==50 and n==30 and '的 50 支' in OR.room(M),(n,OR.room(M)))
sent(1); chk('傳掉一支：不補',fillup()==0 and '還有 49 支，剩 40 支再補' in OR.room(M),OR.room(M)); sent(8); chk('剩 41：還不補',fillup()==0); sent(1); chk('剩 40：一次補 10 支',fillup()==10 and OR.rnum(M)==50)
at(27,15); sent(25); chk('下午剩 25：等明天早上',fillup()==0 and '8～14 點再補' in OR.room(M),OR.room(M)); at(28,2); sent(14); chk('半夜剩 11：還夠，不動',fillup()==0); sent(2); chk('剩 9：先補到 20',fillup()==11 and OR.rnum(M)==20); at(28,9); chk('早上補滿',fillup()==30)
# 補到一半過了時間
sent(20); chk('30 支開始補',not OR.room(M)); at(28,14); chk('補到一半過了 14 點：停、寫原因',fillup()==0 and not d['rf'] and '30 支夠傳' not in '' and OR.room(M).startswith('抓好了，放在 3060 的大硬碟；R 槽還有 30 支'),OR.room(M))
# 算不算
I.append({'v':'x1','st':'run','k':2,'xf':1,'ps':[{'v':'x1','w':1,'d':1}],'tk':{}}); chk('正在傳過來的也算',OR.rnum(M)==31); I.pop(); x=I[-1]; x['up']='ready'; x['upt']=T_(); chk('傳好、還沒刪：還算',OR.rnum(M)==30); x['upt']=T_()-3*86400; chk('兩天還沒刪（收藏）：不算，不會卡住',OR.rnum(M)==29); I.append({'v':'x2','sid':1,'st':'err','k':3,'ps':[{'v':'x2','w':1,'d':1}],'tk':{}}); chk('失敗、檔不在：不算',OR.rnum(M)==29); I.pop()
b0=OR.BUFR; OR.BUFR=1e10; at(29,9); chk('檔很大：看 GB 也會停','GB' in OR.room(M),OR.room(M)); OR.BUFR=b0
# 設定
D_=lambda **k:OY.do(M,'rbuf',k); r=D_(n='30'); chk('改成 30 支',r['ok'] and OR.rcfg(M)['n']==30 and '剩 20 支才補' in r['message'],r); D_(s=5); D_(h='1-7'); c=OR.rcfg(M); chk('一次 5 支、半夜補',(c['s'],c['a'],c['b'])==(5,1,7)); D_(h='all'); chk('整天',(OR.rcfg(M)['a'],OR.rcfg(M)['b'])==(0,24)); chk('亂的不收',not D_(h='x')['ok'] and not D_(n='abc')['ok']); D_(n=99999); chk('最多 200',OR.rcfg(M)['n']==200); d['rb']={}
M.__dict__['_yt_q']=lambda:{'items':[]}; i=OR.info(M); chk('畫面有數字',i['rb']['n']==50 and i['rb']['have']==29 and i['rb']['a']==8,i['rb']); json.dumps(i); d['bufd']=''; chk('沒選大硬碟：照以前的',OR.room(M)=='' and OR.info(M)['rb'] is None)
# 傳到一半的不用再等
d['bufd']='M'; at(28,20); d['rf']=0; y={'v':'q1','st':'run','k':2,'xf':1,'ps':[{'v':'q1','w':1,'d':1,'jid':'a'*16,'size':5}],'u':'amy','nm':'A','tk':{}}; FT_=[]; OR._fetch=lambda *a:FT_.append(1); chk('重開以前傳到一半：先傳完',OR._s2(M,y) is None and FT_); y.pop('xf'); chk('新的：照規則等',OR._s2(M,y)==30 and '再補' in y['msg'],y['msg'])
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
