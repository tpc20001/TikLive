# V1.6.13 D15 打不開：每一塊各算各的、卡住的不拖累其他、畫面執行緒不等、合併場次的算法變快但結果一樣
s=open('/home/claude/hx2/t_v93.py',encoding='utf-8').read().split("nd=OY.nodate(M)")[0]
exec(s)
import random,importlib.util,sys
exec(open('/tmp/gen.py',encoding='utf-8').read())
# ① 新舊算法：同樣的清單，分出來的場次一模一樣
sp=importlib.util.spec_from_file_location('oldrun_old','/tmp/oldrun_old.py'); OLD=importlib.util.module_from_spec(sp); sp.loader.exec_module(OLD)
bad=0
for seed in range(60):
    random.seed(seed); L=[]; t=1700000000
    for i in range(random.choice([5,40,200])):
        t+=random.choice([0,30,600,3500,3700,7200,86400]); d=random.choice([60,600,3600,7200]); al=random.random()<.35
        L.append({'v':'v%04d'%i,'to':random.choice(['a','b']),'w':t if random.random()<.95 else 0,'h':1,'d':d,'f':f"x_{i}{'_ALL' if al else ''}.mp4",'t':''})
    random.shuffle(L); a=[[r['v'] for r in g] for g in OR.groups(L)]; b=[[r['v'] for r in g] for g in OLD.groups(L)]; bad+=a!=b
chk('合併場次：新算法跟舊的結果一樣（60 組亂數）',bad==0,bad)
# ② 一萬四千部、兩千多支 _ALL：第一次打開也很快
rs_,names,grp=gen(datetime); rs[:]=rs_; NM2={f'u{i}':names[i] for i in range(42)}; M.__dict__['streamer_names']=NM2; M.__dict__['_roster_ids']=lambda:list(NM2); OY.match(M,rs); setl(); OY.S(M)['have']=(time.time(),{})
W={'u:u%d'%i:{'to':'join','u':'u%d'%i} for i in range(4)}; gs=sorted({r['g'] for r in rs if not r['u']}); W.update({'g:'+g:{'to':'new','name':'新'+g} for g in gs[:30]}); W.update({'g:'+g:{'to':'life','name':'生活'} for g in gs[30:40]}); OY._js(M,OY.WHO,W)
M.__dict__['_oldrun_d']={'v2':1,'auto':1,'items':[{'v':rs[0]['v'],'sid':9500001,'st':'done','up':'ready','u':'u0','nm':names[0],'w':rs[0]['w'],'d':3600,'f':'x','t':time.time(),'tk':{str(i):i+1 for i in range(6)},'k':6,'ps':[{'v':rs[0]['v'],'w':1,'d':3600,'size':5}],'size':5}]}; Q['items'][:]=[{'sid':9500001,'state':'ready','vid':'N0','n':1,'url':'u'}]
t=time.time(); j=OY.info(M); a=time.time()-t; chk('14,000 部第一次打開：3 秒內、每一塊都有',a<3 and j['sum'] and j['plan'] and j['run1'] and j['life'] and j['sc'] is not None and j['calc'] is None and not j['st']['pend'] and not j['st']['stuck'] and not j['st']['err'],(round(a,2),j['st'],j['calc']))
t=time.time(); OY.info(M); chk('第二次馬上有',time.time()-t<.5)
import json
for _ in range(60):
    j=OY.info(M)
    if j['del'] is not None and j['run1']['dup'] is not None: break
    _s(.1)
b=json.dumps(app._json_safe(j),ensure_ascii=False); open('/tmp/info_real.json','w',encoding='utf-8').write(b); chk('整包可以送出去',len(b)>5000 and '"error"' not in b[:30])
# ③ 剛按完「並入」：拿到的是按了以後算的
c0=j['plan']['c']['join'][0]; OY.who_set(M,{'k':'u:u5','to':'join','u':'u5'}); j=OY.info(M); chk('按完馬上是新的',j['plan']['c']['join'][0]==c0+1,(c0,j['plan']['c']))
# ④ 其中一塊卡住：其他的照樣出來、不會一條一條疊上去、卡在哪寫進紀錄
OY.WAIT=.3; OY.STUCK=1.0; EV=threading.Event(); oi=OR.info; N=[0]
def hang(w): N[0]+=1; EV.wait(30); return oi(w)
OR.info=hang; M.__dict__.pop('_oldyt_hv',None); OY.S(M).pop('plan',None); LOG.clear()
t=time.time(); j=OY.info(M); a=time.time()-t; chk('卡住：最多等 0.3 秒就回',a<1 and j['calc'] and j['calc']['nm']=='一場一場做的進度' and set(j['st']['pend'])=={k for k,_ in OY.SECS} and j['run1'] is None and j['sum'] is None,(round(a,2),j['calc'],j['st']))
_s(1.2); j=OY.info(M); _s(.3); j=OY.info(M); chk('過了門檻：其他的都出來，卡住的那塊標出來',j['sum'] and j['plan'] and j['life'] and j['run1'] is None and [x['k'] for x in j['st']['stuck']]==['run1'] and j['st']['pend']==['run1'] and j['calc'] is None,(j['st'],j['calc'],bool(j['sum'])))
chk('紀錄寫了停在哪一行',any('算了' in x and '停在' in x and 'hang' in x for x in LOG),LOG)
n0=threading.active_count()
for _ in range(8): OY.info(M); _s(.15)
chk('一直問也不會越開越多條',N[0]==1 and threading.active_count()<=n0+1,(N[0],n0,threading.active_count()))
t=time.time(); P=OY.plan_now(M); chk('畫面執行緒要的：馬上回',time.time()-t<.2 and P)
EV.set(); _s(.3); j=OY.info(M); chk('後來算好了：自己補上、標記拿掉',j['run1'] and not j['st']['stuck'] and not j['st']['pend'] and any('後來算好了' in x for x in LOG),(j['st'],LOG[-2:]))
OR.info=oi
# ⑤ 其中一塊出錯：寫出來，其他的照出來；好了以後自己消失
def boom(w): raise RuntimeError('測試用的錯')
SC_=SM('oldsc'); osi=SC_.info; SC_.info=boom; j=OY.info(M); chk('出錯：寫是哪一塊',j['st']['err']=={'SortCut 那批':'測試用的錯'} and j['plan'] and j['run1'],j['st']); SC_.info=osi; j=OY.info(M); chk('好了就不寫了',not j['st']['err'])
# ⑥ 核對表正在算（鎖被別人拿著）：畫面執行緒、調度回報、首頁那一行都不等
OY.S(M).pop('plan',None); lk=OY.S(M)['plk']; lk.acquire(); OY.WAIT=.2
t=time.time(); a=OY.plan_now(M); b_=OR.left(M); c=OR.brief(M); SM('oldlife').load(M).update(dir='/x',on=0); SM('oldlife').kick(M); d=time.time()-t; chk('不等：0.5 秒內全部回來',d<.5 and a is None and b_ is None and c and '還有約' not in c[0],(round(d,2),a,b_,c))
try: OY.plan(M,wait=.2); e=''
except RuntimeError as ex: e=str(ex)
chk('要等的那種：到時間就放棄、講原因','還在算' in e,e); t=time.time(); j=OY.info(M); chk('網頁也不會被拖住：先給上次的、寫正在算',time.time()-t<1.5 and j['sum'] and j['plan'] and j['calc'] and j['calc']['nm']=='主播核對表',(round(time.time()-t,2),j['st'],j['calc']))
lk.release(); _s(.4); j=OY.info(M); _s(.2); j=OY.info(M); chk('放開以後補上',bool(j['plan']) and OR.left(M) is not None,j['st'])
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
