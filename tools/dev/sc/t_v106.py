import sys,os,json,time; sys.path.insert(0,'/home/claude/hx2/sc'); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
import fake; from fake import Win,_side_module
from pathlib import Path
class FO:
    load=None
S=_side_module('sched'); fake._MODS['oldyt']=type('Y',(),{'_jl':staticmethod(lambda w,n,d:{})}); fake._MODS['oldrun']=type('R',(),{'left':staticmethod(lambda w:5120)})
W=Win(); H=S.cfg(W)['holds']; chk('舊帳號預設先停（只有一次）',H=={'TikLive/old_acct@3060':True} and S.cfg(W)['seeded']==['old_acct'],H)
def rep(app,frm,acts,gpu=10,cpu=20): return S.ingest(W,{'from':frm,'app':app,'ver':'1','actions':acts,'sys':{'gpu':gpu,'cpu':cpu},'idle_s':9999})
A=lambda i,s='idle',**k:dict({'id':i,'label':i,'kind':'compute','state':s},**k)
T=[A('motion','run'),A('old_acct')]; rep('TikLive','3060',T); r=rep('ComfyRemote','3060',[A('gen_image','wait',q=3,block='SortCut'),A('gen_video')])
s=S.state(W,True); X={(a['app'],x['id']):x for a in s['machines']['3060']['apps'] for x in a['actions']}; chk('幫 1060 的標出來、ComfyRemote 不標',X['TikLive','motion']['hp']=='1060' and not X['ComfyRemote','gen_image']['hp'])
L=s['alerts']; chk('被停但有東西在等：列出來（舊帳號 5120、ComfyRemote 被別人停的）',{(x['id'],x['q'],x['blk']) for x in L}=={('old_acct',5120,''),('gen_image',3,'SortCut')},L); chk('剛開始量：先不說很閒',not any(x['free'] for x in L))
g=S.st(W)['gavg']['3060']; S.st(W)['gavg']['3060']=(time.time(),20.0,time.time()-400); L=S.state(W)['alerts']; chk('顯示卡閒了幾分鐘：提示要不要放行',all(x['free'] and x['gpu']==20 for x in L),L)
class P: pass
import types
chk('總開關關著：TikLive 的先停也有用',not S.cfg(W)['enabled'] and S.hname(W)=='3060' and '先停' in S.off(W,'old_acct') and S.off(W,'motion')=='',S.off(W,'old_acct'))
sp=__import__('importlib.util').util.spec_from_file_location('scl','/home/claude/tiklive/app/sched_client.py'); C=__import__('importlib.util').util.module_from_spec(sp); sp.loader.exec_module(C); chk('公版第 4 次修',C.REV==4 and C.SPEC==3)
ST={'gen_image':'wait'}; D=C.Dispatch('ComfyRemote','1',['http://x'],'a'*40,lambda:[A('gen_image',ST['gen_image'],q=3)],machine='3060',sys_fn=lambda:{'gpu':10,'cpu':10}); D._post=lambda u,o,timeout=4:json.loads(json.dumps(S.ingest(W,o))); D.step(); chk('沒按過：照舊',D.mode()=='view' and D.go('gen_image') and D.forced('gen_image')==0)
S.set_cfg(W,{'holds':{'ComfyRemote/gen_image@3060':True}}); D.step(); chk('總開關關著按先停：別套也停、寫得出原因',D.held('gen_image') and not D.go('gen_image') and '先停' in D.reason('gen_image') and D.wait_go('gen_image',timeout=.3) is False and D.go('gen_video'))
S.set_cfg(W,{'holds':{'ComfyRemote/gen_image@3060':False}}); D.step(); f=D.forced('gen_image'); chk('放行：可以跑、帶 forced（別人的暫停要解開）',D.go('gen_image') and f>0 and D.wait_go('gen_image',timeout=1) and D.forced('gen_video')==0); time.sleep(1.1); S.set_cfg(W,{'holds':{'ComfyRemote/gen_image@3060':False}}); D.step(); chk('再按一次繼續：編號變大',D.forced('gen_image')>f)
D.ok_t=0; chk('連不到中央：不卡死、不強制',D.go('gen_image') and D.forced('gen_image')==0 and not D.held('gen_image'))
S.set_cfg(W,{'enabled':True}); D.step(); chk('總開關打開：照中央的',D.mode()=='central' and D.go('gen_image')); S.set_cfg(W,{'holds':{'TikLive/old_acct@3060':False}}); chk('放行舊帳號：馬上可以跑',S.off(W,'old_acct')=='')
S.st(W)['cfg']=None; chk('重開還記得放行（不會又先停）',not S.cfg(W)['holds'].get('TikLive/old_acct@3060'))
S.set_cfg(W,{'enabled':False,'holds':{'TikLive/old_acct@3060':True}}); S.st(W)['gavg']['3060']=(time.time(),20.0,time.time()-400); rep('TikLive','3060',T); rep('ComfyRemote','3060',[A('gen_image','wait',q=3,block='SortCut'),A('gen_video')]); json.dump(S.state(W,True),open('/tmp/s106.json','w'),ensure_ascii=False)
SP=_side_module('sched_page'); h=next(v for k,v in vars(SP).items() if isinstance(v,str) and 'id="grid"' in v); open('/tmp/s106.html','w').write(h)
W2=Win(); fake._MODS['oldyt']=type('Y',(),{'_jl':staticmethod(lambda w,n,d:{'auto':1})}); S.st(W2)['cfg']=S._merge(S.DEF,{}); chk('他自己按過自動做的：不停；熱更新（設定已經在記憶體）也會設',not S.cfg(W2)['holds'] and S.cfg(W2)['seeded']==['old_acct'])
W3=Win(); fake._MODS['oldyt']=type('Y',(),{'_jl':staticmethod(lambda w,n,d:{'auto':1,'auto0':1})}); S.st(W3)['cfg']=S._merge(S.DEF,{}); chk('預設的自動：先停著等放行',S.cfg(W3)['holds']=={'TikLive/old_acct@3060':True})
W4=Win(); OFF=[]; fake._MODS['singlab']=type('L',(),{'hold_off':staticmethod(lambda w:OFF.append(1))}); W4.__dict__['_slab']={'hold':time.time()+500}; W4.__dict__['_hlp_s']={'ai_qn':7}; W4._jh_S=lambda:{'qn':52}
S.ingest(W4,{'from':'3060','app':'TikLive','ver':'1','actions':[A('motion'),A('ai_dance'),A('old_acct')],'idle_s':9}); S.ingest(W4,{'from':'3060','app':'SortCut','ver':'1','actions':[A('dance','wait',q=2,block='ComfyRemote')],'idle_s':9})
def X4(): return {(a['app'],x['id']):x for a in S.state(W4,True)['machines']['3060']['apps'] for x in a['actions']}
x=X4(); chk('排隊數在 1060 這邊也算得到',x['TikLive','motion']['q']==52 and x['TikLive','ai_dance']['q']==7,x['TikLive','motion']); chk('實驗室占著 3060：寫得出來',x['TikLive','motion']['blk']=='唱歌實驗室在用這台' and any(z['id']=='motion' for z in S.state(W4)['alerts']))
S.set_cfg(W4,{'holds':{'TikLive/motion@3060':False,'SortCut/dance@3060':False}}); time.sleep(.2); chk('按繼續：實驗室還回來',OFF==[1]); C4=S.cfg(W4); C4['forces']['SortCut/dance@3060']-=90; S.st(W4)['calc']=None; x=X4(); chk('按了一分鐘還沒動：寫為什麼、要更新',x['SortCut','dance']['stk']=='還被停著：ComfyRemote（它要先更新才會聽調度）',x['SortCut','dance']['stk'])
chk('有紀錄、最多 20 筆',[z[1:] for z in C4['log']]==[['TikLive/motion@3060',1],['SortCut/dance@3060',1]]); [S.set_cfg(W4,{'holds':{'SortCut/dance@3060':bool(i%2)}}) for i in range(30)]; chk('紀錄不會一直長大',len(C4['log'])==20)
D._post=lambda u,o,timeout=4:json.loads(json.dumps(S.ingest(W4,o))); D.ok_t=0; D.step(); chk('公版會報自己是 REV 4',next(a['rev'] for a in S.state(W4)['machines']['3060']['apps'] if a['app']=='ComfyRemote')==4)
print('全部通過' if ok else '★ 有錯')
