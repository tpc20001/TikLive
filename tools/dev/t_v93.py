exec(open('/home/claude/hx2/t_v89.py',encoding='utf-8').read().split("chk('歸到生活'")[0])
OY._dates=OY._dates0; DL=SM('olddel'); DL.time=FT; DL.GAP=0; NEW={}; M.__dict__.update(_yt_access=lambda:'t',_yt_urls=lambda:('',''),_yt_http=lambda m,u,b=None,headers=None,timeout=0:(200,{},json.dumps({'items':[{'id':v,'status':{'uploadStatus':'processed'},'contentDetails':{'duration':f'PT{NEW[v]}S'}} for v in u.split('id=')[1].split(',') if v in NEW]}).encode()))
OD={}
def api2(w,m,p,q,body=None):
    if m=='GET' and q.get('part')=='contentDetails': return {'items':[{'contentDetails':{'duration':f'PT{OD[v]}S'}} for v in q['id'].split(',') if v in OD and v in PV]}
    return api(w,m,p,q,body)
OY.api=api2; b0=T0
ids=['d%010d'%i for i in range(9)]
rs=[dict(row(v,'',d=3600,f=f'amy_{i}'),u='amy',w=b0+i*86400,z=9000+i) for i,v in enumerate(ids)]; rs+=[dict(rs[0],v='twin0000000')]; rs+=[dict(row('nodate00001','',f='不知道'),u='dora',w=0,h=0)]+[dict(row(f'dayonly000{k}','',d=1000,f=f'dora 2025-03-0{k//2+1} {k}'),u='dora',w=round(time.mktime((2025,3,k//2+1,0,0,0,0,0,-1))),h=0,z=7000+k) for k in range(4)]
def setl(): OY._js(M,OY.LIST,{'ch':'CH','rows':rs}); OY.S(M).clear(); OY.S(M).update({'dev':None,'run':'','msg':'','n':0,'tot':0,'lk':threading.Lock()})
setl(); PV.update({r['v']:'unlisted' for r in rs}); OD.update({r['v']:r['d'] for r in rs})
nd=OY.nodate(M); chk('看不出時間的只剩一部',[x['v'] for x in nd]==['nodate00001'],nd); R_={r['v']:r for r in OY.rows(M)}; chk('只有日期的：那一天排成連續的',R_['dayonly0001']['w']-R_['dayonly0000']['w']==1001 and R_['dayonly0002']['h'] and time.localtime(R_['dayonly0002']['w'])[2:4]==(2,0))
chk('亂填不收',not OY.date_set(M,'nodate00001','')['ok'] and not OY.date_set(M,'x','skip')['ok'] and not OY.date_set(M,'nodate00001','2035-01-01T00:00')['ok']); r=OY.date_set(M,'nodate00001','2025-01-28T02:53'); chk('填好了：算有時間、重開還在',r['ok'] and not OY.nodate(M) and (OY.S(M).clear() or True) and (OY.S(M).update({'dev':None,'run':'','msg':'','n':0,'tot':0,'lk':threading.Lock()}) or True) and next(x for x in OY.rows(M) if x['v']=='nodate00001')['h']==1)
OY._js(M,OR.RUN,{'v2':1,'auto':0,'items':[{'v':ids[i],'sid':9500001+i,'st':'done','u':'amy','nm':'艾咪','w':1,'d':3600,'f':'x','ps':[{'v':ids[i],'w':1,'d':3600}]} for i in range(3)]}); M.__dict__.pop('_oldrun_d',None); M.__dict__['_yt_blk']=lambda:{'v':{}}
Q['items'][:]=[{'sid':9500001+i,'state':'ready','vid':f'N{i}','n':1} for i in range(3)]; NEW.update(N0=3600,N1=3000,N2=3590); M.__dict__['_vb_index']=lambda fresh=False:{}
OY.who_set(M,{'k':'u:dora','to':'out'}); C=DL.cand(M,'done'); chk('可以刪的：傳好的 3 部＋重複傳的那一部',set(C)=={*ids[:3],'twin0000000'},list(C)); chk('排除的另外一份',len(DL.cand(M,'out'))==5)
chk('數字不對、不在清單：不收',not DL.do(M,'delgo',{'kind':'done','vs':[ids[0]],'n':2})['ok'] and not DL.do(M,'delgo',{'kind':'done','vs':[ids[5]],'n':1})['ok'] and not DL.do(M,'delgo',{'kind':'done','vs':['dayonly0000'],'n':1})['ok']); n0=len([c for c in CALL if c[0]=='DELETE']); chk('沒按之前一部都沒刪',n0==0)
t=DL.table(M,'done'); chk('清單',t['n']==4 and t['L'][0]['lb']=='Y00001' and len(t['all'])==4)
DL.do(M,'delgo',{'kind':'done','vs':list(C),'n':4}); [_s(.05) for _ in range(300) if M.__dict__.get('_olddel_on')]; G_=DL.load(M); chk('一樣長的刪、比較短的留著寫原因',set(G_['gone'])=={ids[0],ids[2],'twin0000000'} and '比較短' in G_['no'][ids[1]]['why'] and ids[1] in PV and ids[0] not in PV,(G_['gone'],G_['no'])); chk('清單跟著少',len(OY.rows(M))==len(rs)-3 and ids[0] not in {r['v'] for r in OY._jl(M,OY.LIST,{})['rows']})
DL.DAY=3; DL.do(M,'delgo',{'kind':'out','vs':['dayonly0000','dayonly0001'],'n':2}); _s(.3); chk('一天的量滿了就等明天','明天' in G_['why'] and len(G_['q'])==2,G_['why']); r=DL.do(M,'delstop',{}); chk('停得下來',r['ok'] and not G_['q'] and 'dayonly0000' in PV)
DL.DAY=40; G_['nt']=0; DL.do(M,'delgo',{'kind':'out','vs':['dayonly0000'],'n':1}); [_s(.05) for _ in range(200) if M.__dict__.get('_olddel_on')]; chk('排除的：按了才刪那一部','dayonly0000' not in PV and 'dayonly0001' in PV); chk('LOG 沒有名字',not any('amy' in x or 'dora' in x for x in LOG),LOG)
b=OR.brief(M); chk('首頁那一行',b and '一共 3 場' in b[0],b); OR.load(M)['items'][0]['tk']={'1':time.time(),'4':time.time()}; chk('每天的表',OR.days(M)[-1][1:]==[1,0,1,0],OR.days(M)); 
OS=OY._start; ST_=[]; OY._start=lambda w,a,f:ST_.append(a); OY._mt=lambda w:time.time()-8*86400; DT_=OR.datetime; OR.datetime=type('D',(DT_,),{'now':classmethod(lambda c,*a:DT_(2026,1,1,6))}); OR.weekly(M); OR.weekly(M); chk('每週清晨讀一次、一天只試一次',ST_==['讀清單（每週一次）'],ST_)
OY.S(M)['have']=(time.time(),{'dora':[(time.mktime((2025,3,2,0,5,0,0,0,-1)),time.mktime((2025,3,2,3,0,0,0,0,-1)),77)]}); OY.who_set(M,{'k':'u:dora','to':'join','u':'dora'}); P_=OY.plan(M); chk('只有日期、那天已經有場次：不做也不會被當成可以刪',P_['no'].get('day')==2 and not any(x[1]==77 for x in OY.S(M)['hv']),(P_['no'],OY.S(M)['hv']))
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
