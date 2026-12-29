# V1.6.23 復原上一筆；排除的滿一天自己慢慢從 YouTube 刪（他打開才會）
s=open('/home/claude/hx2/t_v93.py',encoding='utf-8').read().split("nd=OY.nodate(M)")[0]
exec(s)
OD=SM('olddel'); NOW=[time.time()]; R=[]
for i,(nm,n) in enumerate((('公主小安',3),('公主小安安',2),('朵朵',4),('行車',2),('路人',5))): R+=[dict(row('p%d%09d'%(i,j),'',d=3600,f=f'{nm}_2025010{j+1}_200000'),u='',g=nm,w=b0+i*1e7+j*86400,z=100*i+j,p='unlisted') for j in range(n)]
R.append(dict(row('S~000000001','路人',d=3600,f='路人_20250109_200000'),u='',src='sc',w=b0+9e7,z=7,p='unlisted'))
rs[:]=R; setl(); OY.S(M)['have']=(time.time(),{}); PV.clear(); PV.update({r['v']:'unlisted' for r in rs}); M.__dict__['_hlp_role']=lambda:False
Z=lambda:{z['name']:z for z in OY.plan(M)['P']}; K={n:z['k'] for n,z in Z().items()}; W=lambda **k:OY.do(M,'who',k); U=lambda:OY.do(M,'undo',{})
chk('還沒按過：沒得復原',not U()['ok'] and OY.undo_top(M) is None)
W(k=K['路人'],to='out'); t=OY.undo_top(M); chk('記得上一筆是什麼',t=={'nm':'路人','tx':'排除'},t); r=U(); chk('復原：回到還沒核對、告訴他是哪一堆',r['ok'] and r['k']==K['路人'] and Z()['路人']['st']=='' and OY.undo_top(M) is None,r)
W(k=K['朵朵'],to='new',name='朵朵'); W(k=K['朵朵'],to='out'); U(); chk('本來是新增的：復原回新增',Z()['朵朵']['st']=='new' and Z()['朵朵']['tn']=='朵朵')
W(k=K['公主小安'],to='new',name='小安',also=[K['公主小安安']]); chk('一起勾的兩堆',Z()['公主小安安']['st']=='new'); r=U(); chk('一起還原',Z()['公主小安']['st']==Z()['公主小安安']['st']=='' and '一共 2 堆' in r['message'] and r['k']==K['公主小安'],r)
W(k=K['行車'],to='life',name='行車',b='77'); W(k=K['路人'],to='life',name='行車',b='77'); r=U(); chk('整批按的一次還原、回第一堆',Z()['行車']['st']==Z()['路人']['st']=='' and r['k']==K['行車'],r); U(); chk('可以一直往回',Z()['朵朵']['st']=='' and not U()['ok'])
p=OY.pick(M,K['路人']); chk('視窗裡沒有可復原的就不放按鈕',p['un'] is None); W(k=K['路人'],to='out'); chk('有就放',OY.pick(M,K['朵朵'])['un']['nm']=='路人' and OY.info(M)['undo']['tx']=='排除'); U()
# 已經開始做的
W(k=K['朵朵'],to='new',name='朵朵'); d=OR.load(M); d['items'][:]=[]; mk=lambda v,k,**z:dict({'v':v,'u':'h_x','nm':'朵朵','w':1,'d':1,'f':'x','st':'run','k':k,'msg':'','t':1,'tk':{},'ps':[{'v':v,'w':1,'d':1,'z':1,'jid':'a'*16}]},**z); FRE=[]; OR._free=lambda w,x:FRE.append(x['v']); vs=[r['v'] for r in rs if r['g']=='朵朵']; a,b=mk(vs[0],1),mk(vs[1],4,sid=9500001); d['items']+=[a,b]
r=U(); _s(.1); chk('抓到一半的收回來、3060 那份清掉；建好的不動',d['items']==[b] and a['st']=='err' and FRE==[vs[0]] and '1 場收回來' in r['message'] and '1 場已經建好' in r['message'],(r,d['items'])); d['items'][:]=[]
# ---- 排除的自己刪
class T2(FT): time=staticmethod(lambda:NOW[0])
OD.time=T2; OD.GAP=0; OY._js(M,OY.TOK,{'refresh':'r','channel_id':'CH'}); DEL=[]; apiX=OY.api
def apiD(w,m,p,q,body=None):
    if m=='DELETE': DEL.append(q['id'])
    return apiX(w,m,p,q,body)
OY.api=apiD; ot=[r['v'] for r in rs if r['g']=='路人' and r.get('src')!='sc']; W(k=K['路人'],to='out'); run=lambda n=60:[(M.__dict__.pop('_olddel_at',None),M.__dict__.pop('_olddel_i',None),OD.kick(M),_s(.03)) for _ in range(n)]
run(10); chk('沒打開：排除了也不會刪',not DEL and not OD.load(M)['q']); i=OD.info(M); chk('先看得到總數',i['k']['out']['n']==5 and i['ao']==0,i)
r=OY.do(M,'delauto1',{}); run(10); chk('打開了、還沒滿一天：先不刪',r['ok'] and not DEL and OD.info(M)['aw']==5,(DEL,OD.info(M))); NOW[0]+=86400+60; run(40); chk('滿一天：只刪 YouTube 上那 5 部，3060 本機的不碰',sorted(DEL)==sorted(ot) and not [v for v in DEL if 'S~' in v],DEL)
chk('別人的一部都沒動',set(PV)=={r['v'] for r in R}-set(ot),PV); W(k=K['行車'],to='out'); NOW[0]+=86400*2; M.__dict__.pop('_olddel_at',None); OD.kick=lambda w:None; OD.auto(M); q=OD.load(M)['q']; chk('排進來了',len(q)==2 and all(x['a'] for x in q)); W(k=K['行車'],to=''); OD._one(M); OD._one(M); chk('排著的時候改回來：拿掉、不刪',not OD.load(M)['q'] and not OD.load(M)['no'] and len(DEL)==5)
W(k=K['行車'],to='out'); NOW[0]+=86400*2; M.__dict__.pop('_olddel_at',None); OD.auto(M); OD.load(M)['q'].append({'v':vs[0],'k':'done','sid':1,'d':1,'f':'x'}); seen=[]; ck=OD.check; OD.check=lambda w,x:(seen.append(x['k']),'先不刪')[1]; OD.cand=(lambda f:lambda w,k,fresh=False:{vs[0]:rs[0]} if k=='done' else f(w,k,fresh))(OD.cand); OD._one(M); chk('他自己按的先做',seen==['done'],seen); OD.check=ck
r=OY.do(M,'delauto0',{}); chk('關掉：排著的也拿掉',r['ok'] and not OD.load(M)['q'] and not OD.load(M)['ao']); OY.do(M,'delauto1',{}); OY.do(M,'delstop',{}); chk('按停止：一起關掉',not OD.load(M)['ao'] and not OD.load(M)['q'])
OD.load(M)['ao']=1; OD.load(M)['q'][:]=[]; w0=OY._jl; OY._jl=lambda w,f,df:({} if f==OY.WHO else w0(w,f,df)); OY.S(M).pop('plan',None); M.__dict__.pop('_olddel_at',None); OD.auto(M); chk('分類檔讀不到：一部都不會排',not OD.load(M)['q'])
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
