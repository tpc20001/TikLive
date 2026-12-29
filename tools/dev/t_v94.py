s=open('/home/claude/hx2/t_v93.py',encoding='utf-8').read().split("nd=OY.nodate(M)")[0]
exec(s)
import random; random.seed(1); P=[f'p{i}' for i in range(120)]; k=7000; HV={}
for p in P: HV[p]=[]; 
for p in P:
    for a in sorted(b0+random.randrange(0,500*86400) for _ in range(120)): k+=1; HV[p].append((a,a+9000,k))
rs=[]
for i in range(14000):
    p=P[i%120]; w=b0+random.randrange(0,500*86400)
    if i%46==0: w=random.choice(HV[p])[0]
    if i%3==0 and i%46: w=int(datetime.fromtimestamp(w).replace(hour=0,minute=0,second=0).timestamp())
    rs.append(dict(row('x%010d'%i,'',d=9000,f=f'{p}_{i}'),u=p,w=w,h=0 if i%3==0 and i%46 else 1,z=i+9))
setl(); OY.S(M)['have']=(time.time(),HV); M.__dict__['_oldrun_d']={'v2':1,'auto':0,'items':[]}; HR=[]
def slow(sid): HR.append((sid,threading.current_thread().name)); _s(.4); return [[0,3000,'a',0]]
M.__dict__['_hist_ranges']=slow; M.__dict__['_busy_guard']=lambda:(BZ[0],''); BZ=[True]; M.__dict__['_vb_index']=lambda fresh=False:{}
t=time.time(); j=OY.info(M); a=time.time()-t; chk('畫面馬上有，不等量影片',a<3 and j['sum'] and j['plan'] and not HR,(round(a,2),len(HR)))
T=[threading.Thread(target=OY.info,args=(M,)) for _ in range(6)]; n0=threading.active_count(); [x.start() for x in T]; [x.join() for x in T]; [_s(.1) for _ in range(100) if OY.info(M)['del'] is None or OY.info(M)['run1']['dup'] is None]; j=OY.info(M); chk('背景算好會補上',j['del'] and j['run1']['dup'] is not None,(j['del'],j['run1']['dup']))
nl=j['run1']['dup']['nl']; q=len(M.__dict__['_oldrun_lnq']); chk('重疊的排好等量',q>200,q); OR.lens_kick(M); _s(.5); chk('電腦忙：不量',not HR); BZ[0]=False; M.__dict__['_oldrun_lnq'][3:]=[]
OR.lens_kick(M); OR.lens_kick(M); [_s(.1) for _ in range(400) if M.__dict__.get('_oldrun_lnon')]; chk('不忙：背景一場一場量、只有一條線、存起來',len(HR)==3 and {x[1] for x in HR}=={'TikLiveOldLen'} and len(OY._jl(M,OR.LENF,{}))==3,HR)
r=OR.dups(M); chk('量過的：這邊漏錄（只有 50 分）列進「舊的比較長」',len(r['long'])==nl+3,(nl,len(r['long'])))
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
