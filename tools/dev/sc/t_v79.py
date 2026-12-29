import sys; sys.path.insert(0,'/home/claude/hx2/sc'); import time,json
from fake import Win,_side_module
sc=_side_module('sched'); M=Win(); H=Win(role=True,nm='3060'); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
LM={'unit':'MB/s','now':41.2,'cap':0,'set':[0,10,25,50,100,200]}
def sc_(m='3060',lim=LM,st='run',cpu=40,**k):
    x={'id':'xfer','label':'搬檔','kind':'cpu','state':st,'prog':25,'note':'50/200 個'}
    if lim: x['limit']=lim
    return sc.ingest(M,{'v':2,'from':m,'app':'SortCut','ver':'V0.9.17','idle_s':0,'use':{'cpu':cpu},'actions':[x,{'id':'ai_brain','label':'AI 大腦','kind':'compute','state':'run'}],**k})
def cell(m='3060',i='xfer'): return next(a for x in sc.state(M)['machines'][m]['apps'] if x['app']=='SortCut' for a in x['actions'] if a['id']==i)
sc.set_cfg(M,{'enabled':True}); r=sc_(); chk('收得到速度、沒設＝0',cell()['limit']==LM and cell()['note']=='50/200 個' and r['actions']['xfer']['limit']==0 and 'limit' not in r['actions']['ai_brain'],(cell(),r))
chk('設 50：馬上回新的',sc.set_cfg(M,{'limits':{'SortCut/xfer@3060':50}})['ok'] and sc_()['actions']['xfer']['limit']==50 and cell()['lim']==50); chk('只改 3060',sc_('4080')['actions']['xfer']['limit']==0)
sc.st(M)['cfg']=None; chk('重開還記得',sc_()['actions']['xfer']['limit']==50); sc.set_cfg(M,{'enabled':False}); chk('調度關著：不限',sc_()['actions']['xfer']['limit']==0); sc.set_cfg(M,{'enabled':True})
chk('設回自動',sc.set_cfg(M,{'limits':{'SortCut/xfer@3060':0}})['ok'] and sc_()['actions']['xfer']['limit']==0); chk('亂打的不收',not sc.set_cfg(M,{'limits':{'x':5,'SortCut/xfer@3060':'abc'}})['ok'] and sc.set_cfg(M,{'limits':{'SortCut/xfer@3060':99999}})['ok'] and sc_()['actions']['xfer']['limit']==5000); sc.set_cfg(M,{'limits':{'SortCut/xfer@3060':0}})
r=sc_(lim=None); chk('舊版沒有 limit：照常',cell()['limit'] is None and 'limit' not in r['actions']['xfer']); sc_(st='idle'); chk('沒在搬：閒著',cell()['state']=='idle')
sc_(lim={'unit':'C:\\\\Users\\\\me MB','now':'x','cap':None,'set':list(range(50))}); q=cell()['limit']; chk('只收數字和短單位',len(q['unit'])<=8 and '\\' not in q['unit'] and len(q['set'])<=10 and q['now']==0,q)
sc.set_cfg(M,{'holds':{'SortCut/xfer@3060':True}}); chk('先停',sc_()['actions']['xfer']['go'] is False); sc.set_cfg(M,{'holds':{'SortCut/xfer@3060':False}}); chk('放行',sc_()['actions']['xfer']['go'] is True)
# CPU 分法
def tl(acts,cpu=60): return sc.ingest(M,{'v':2,'from':'3060','app':'TikLive','ver':'V','idle_s':0,'use':{'cpu':cpu},'sys':{'cpu':100},'actions':[{'id':i,'label':i,'kind':'compute','state':s} for i,s in acts]})
def feed(acts): 
    r=tl(acts); sc.st(H)['cli'].update(r=r,ok=time.time()); sc.st(H)['mine']={i:('compute',s) for i,s in acts}; return r
A3=[('motion','run'),('ai_dance','run'),('sing','run')]; sc_(st='idle'); r=feed(A3); print({k:v['share'] for k,v in r['actions'].items()},'cpu',r['cpu_share'],sc.cap(H))
c=sc.cap(H)[0]; a,b=sc.part(H,True),sc.part(H,False); chk('你截圖那個情況：TikLive 三件＋SortCut：唱歌＋其他加起來＝分到的那份（以前各拿一整份＝兩倍）',abs(a+b-1)<1e-9 and round(c*a)+round(c*b)<=c+1 and a<b,(c,a,b)); print('唱歌',round(c*a),'其他',round(c*b),'；以前',c,'＋',c)
H.__dict__['_hlp_cap_eff']=lambda:sc.cap(H) or (100,''); v=sc.box(H); chk('Windows 上限比分到的少一點',v==max(5,int(c*b*.92)),v)
feed([('ai_dance','run'),('sing','wait')]); chk('只有一邊在做：拿整份',sc.part(H,False)==1.0); feed([('sing','run')]); chk('只有唱歌：拿整份',sc.part(H,True)==1.0); feed(A3); sc.st(H)['cli']['ok']=time.time()-60; chk('中央斷線：不分（照原本的）',sc.part(H,True)==1.0 and sc.box(H)==100)
chk('1060 主程式不受影響',sc.part(M,False)==1.0)
# 誰用超過
tl(A3,cpu=75); time.sleep(.2); tl(A3,cpu=75); ap={x['app']:x for x in sc.state(M)['machines']['3060']['apps']}; chk('看得到用多少／分到多少',ap['TikLive']['cu']==75 and ap['TikLive']['cs']==53 and ap['SortCut']['cu']==40,ap['TikLive']); L=sc.log_line(M); print(L[-330:]); chk('LOG 寫誰超過','TikLive@3060 用 75' in L and '用超過的時間' in L)
sc.ingest(M,{'v':2,'from':'3060','app':'ComfyRemote','ver':'V','actions':[{'id':'g','label':'g','kind':'cpu','state':'run'}]}); chk('沒回報的也看得出來',{x['app']:x for x in sc.state(M)['machines']['3060']['apps']}['ComfyRemote']['cu'] is None)
json.dumps(sc.state(M)); print('全部通過' if ok else '★ 有錯')
