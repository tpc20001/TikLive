src=open('/home/claude/hx2/t_v87.py',encoding='utf-8').read().splitlines()
i=next(n for n,l in enumerate(src) if l.startswith('M=mk(False)')); exec('\n'.join(src[:i+1]))
LF=SM('oldlife'); LF.time=FT; LF.GAP=0; T0=1760000000
def row(v,g,d=30,p='private',f=''): return {'v':v,'t':f or v,'f':(f or v)+'.mp4','z':1000+hash(v)%999,'d':d,'p':p,'s':'processed','a':'','u':'','g':g,'w':T0,'h':1,'x':0,'how':''}
V=['life00000%02d'%i for i in range(1,6)]
rs=[row(V[0],'行車',f='行車 前'),row(V[1],'行車',f='行車 前'),row(V[2],'行車',d=99,f='長度錯'),row(V[3],'旅行',f='a/b:c'),row('dance000001','小安')]
OY._js(M,OY.LIST,{'ch':'CH','rows':rs}); OY._js(M,OY.TOK,{'refresh':'r','channel_id':'CH'}); OY.S(M)
CALL=[]; PV={r['v']:'private' for r in rs}
def api(w,m,p,q,body=None):
    CALL.append((m,q.get('id') or (body or {}).get('id')))
    if m=='GET': v=q['id']; return {'items':[{'status':{'privacyStatus':PV[v]}}] if v in PV else []}
    if m=='PUT': PV[body['id']]=body['status']['privacyStatus']; return {}
    if m=='DELETE': PV.pop(q['id']); return {}
OY.api=api
HD_=R/'F槽'; (HD_/'行車資料').mkdir(parents=True); LF._roots=lambda:[str(HD_)]
H2._yt_tool=lambda w,x,old=False:('y','d'); H2._yt_pause=lambda w,x:None; H2._yt_paced=lambda *a:None
def get(win,jid,x,vid,ff,rate,tool): D=win._hlp_jdir(); D.mkdir(parents=True,exist_ok=True); f=D/f'{jid}.yt.mp4'; shutil.copy(R/'src.mp4',f); GOT.append((vid,PV.get(vid))); return f
GOT=[]; H2._yt_get=get; SM('sched').job_hold=lambda w,x:False
H.__dict__['_hlp_joblog']=lambda x:None; M.__dict__['_hlp_base']=lambda:'http://x'; M.__dict__['_hlp_http']=lambda path,data=None,raw=None,timeout=0:OR.h_do(H,data)
app._calm_move=lambda w,a,b:(MV.append(1),shutil.move(str(a),str(b))); MV=[]
D=lambda op,**k:OY.do(M,op,k)
chk('歸到生活',D('who',k='g:行車',to='life',name='行車記錄')['ok'] and D('who',k='g:旅行',to='life',name='')['ok']); I=LF.info(M); chk('數得到，不算進要做的場次',I['all']==4 and OY.plan(M)['n']==0 and not OY.queue(M) and OY.plan(M)['c']['life']==[2,4],(I,OY.plan(M)['c']))
chk('沒選資料夾：不開始',not D('lifeon')['ok'])
r=D('lifels',p=''); chk('列硬碟',r['ok'] and [x['p'] for x in r['L']]==[str(HD_)],r); r=D('lifels',p=str(HD_)); chk('列資料夾',[x['n'] for x in r['L']]==['行車資料'],r)
chk('外面的、跳上層的不給',not D('lifels',p=str(R))['ok'] and not D('lifels',p=str(HD_)+'/../')['ok'] and not D('lifedir',p='/etc')['ok']); chk('選好',D('lifedir',p=str(HD_/'行車資料'))['ok'] and not list((HD_/'行車資料').iterdir()))
chk('開始',D('lifeon')['ok'])
def wt(f,n=600):
    for _ in range(n):
        if f(): return True
        _s(.05)
d=LF.load(M)
for _ in range(900):
    if not d.get('on'): break
    if d.get('nt',0)>time.time()+1: d['nt']=0
    _s(.05)
I=LF.info(M); chk('抓完會停；長度不對的算沒成功、不能刪',I['ready']==3 and I['err']==1 and '長度不對' in I['E'][0]['msg'] and not I['on'],I)
A=sorted(str(p.relative_to(HD_)) for p in HD_.rglob('*.mp4')); chk('照分類放、同名不蓋掉、怪字拿掉',A==sorted(['行車資料/行車記錄/行車 前.mp4','行車資料/行車記錄/行車 前 (2).mp4','行車資料/生活/a b c.mp4']),A)
chk('抓的時候是不公開、抓完改回私人',all(p=='unlisted' for _,p in GOT) and PV[V[0]]=='private',(GOT,PV)); chk('用慢慢搬的',len(MV)>=3); chk('只碰生活的，跳舞那部沒動','dance000001' not in str(CALL)); chk('一部都沒自己刪',not any(c[0]=='DELETE' for c in CALL))
t=LF.table(M); chk('清單有圖、有總數',t['n']==3 and all(len(x['pic'])>500 for x in t['L']) and len(t['all'])==3,[len(x['pic']) for x in t['L']]); (R/'p.jpg').write_bytes(__import__('base64').b64decode(t['L'][0]['pic'])); shutil.copy(R/'p.jpg','/tmp/p3.jpg')
g=[x for x in t['L']]
chk('數字不對、夾帶別的：不收',not D('lifedel',vs=[V[0]],n=2)['ok'] and not D('lifedel',vs=[V[0],'dance000001'],n=2)['ok'] and not D('lifedel',vs=[V[2]],n=1)['ok'] and not D('lifedel',vs=[],n=0)['ok'])
mv=Path(next(x['path'] for x in t['L'] if x['v']==V[1])); mv.rename(mv.with_name('搬走.mp4')); r=D('lifedel',vs=[V[0],V[1]],n=2); wt(lambda:not d['del'] and not M.__dict__.get('_oldlife_on'))
chk('檔還在的刪掉、檔不見的不刪',V[0] not in PV and V[1] in PV and V[3] in PV and '不在原本的位置' in d['dwhy'],(PV,d['dwhy'])); chk('刪掉以後不再列',[x['v'] for x in LF.table(M)['L']]==sorted([V[1],V[3]],key=lambda v:d['items'][v]['f']),LF.table(M)['all'])
chk('3060 的檔沒動到',len(list(HD_.rglob('*.mp4')))==3); chk('改分類就不能刪',D('who',k='g:旅行',to='out')['ok'] and not D('lifedel',vs=[V[3]],n=1)['ok'])
D('who',k='g:旅行',to='life',name='生活'); d['items'].pop(V[3]); n=len(GOT); d['on']=1; LF.kick(M); wt(lambda:not d.get('on')); chk('3060 已經存好的：重做也不會再抓一次',len(GOT)==n and d['items'][V[3]]['st']=='done',d['items'].get(V[3]))
M.__dict__['_oldlife_d']['items'][V[3]]['size']=5; D('lifedel',vs=[V[3]],n=1); wt(lambda:not d['del']); chk('大小不一樣：不刪',V[3] in PV)
d['items'][V[3]]['size']=(HD_/'行車資料/生活/a b c.mp4').stat().st_size; OY._js(M,OY.TOK,{'refresh':'r','channel_id':'別的'}); D('lifedel',vs=[V[3]],n=1); wt(lambda:not d['del']); chk('連到別的帳號：不刪',V[3] in PV and '帳號' in d['dwhy'],d['dwhy'])
chk('怪檔名',LF.clean('CON')=='_CON' and LF.clean('a/b\\c:d.. ')=='a b c d' and LF.clean('...')=='',(LF.clean('CON'),LF.clean('a/b\\c:d.. ')))
import inspect; s=inspect.getsource(LF); chk('LOG 沒有檔名、路徑',not any('行車' in x or 'F槽' in x for x in LOG),LOG)
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
