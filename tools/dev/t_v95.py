import os,sys,json,base64,struct,tempfile,random
import numpy as np
sys.argv=['x']; T=tempfile.mkdtemp(); ok=True; rng=np.random.default_rng(2)
src=open('/home/claude/tiklive/app/vecq.py',encoding='utf-8').read(); ns={'__name__':'v'}; os.environ.pop('TLM_VEC_ARGS',None); exec(compile(src,'vecq','exec'),ns); run=ns['run']
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
def mk(sid,hot):
    X=rng.normal(0,1,(200,512)); X/=np.linalg.norm(X,axis=1,keepdims=True); X*=.95
    for i,(a,b) in hot.items(): X[i,7]+=a; X[i,9]+=b
    X/=np.linalg.norm(X,axis=1,keepdims=True); X.astype('<f2').tofile(f'{T}/{sid}.bin'); json.dump({'t':[i*10 for i in range(200)]},open(f'{T}/{sid}.json','w'))
for s in range(1,60): mk(s,{})
for i in range(120): mk(200+i,{60:(.1+i*.002,0)})
mk(100,{50:(.6,.5),51:(.6,.5)}); mk(101,{80:(.6,0)}); mk(102,{20:(.2,0)}); mk(103,{120:(.16,0)}); mk(104,{10:(.6,0),60:(0,.6)})
E=lambda k:base64.b64encode(np.eye(512)[k].astype('<f2').tobytes()).decode()
n=[len(run({'v':E(7),'d':T,'top':1200,'lv':l})['r']) for l in range(1,11)]; chk('十檔：越準列越少、最低檔幾乎全收',n==sorted(n,reverse=True) and n[0]>=n[1]>n[3]>n[9]>=1,n); f=run({'v':E(7),'d':T,'top':99999,'lv':1}); chk('亂搜：每一場都有、一段不超過五分多鐘',len({x[0] for x in f['r']})>=f['n']-1 and max(x[2]-x[1] for x in f['r'])<=320,(len({x[0] for x in f['r']}),f['n'])); import collections; chk('同一場最多三段',max(collections.Counter(x[0] for x in f['r']).values())==3)
r=run({'v':E(7),'d':T}); o=run({'v':E(7),'d':T,'lv':4}); chk('沒動拉桿＝普通（4）',r['r']==o['r'] and r['mu'] is not None and r['lv']==1)
r=run({'v':E(7),'v2':E(9),'d':T,'lv':6})['r']; chk('第二層：聖誕而且兔耳朵，只剩那一段（別的時間才有兔耳朵的不算）',[x[0] for x in r if x[0]<200]==[100] and r[0][:3]==[100,500.0,510.0],r)
r=run({'v':E(7),'d':T,'sids':[101,104]})['r']; chk('第二層：主播的場次',{x[0] for x in r}=={101,104},r); chk('那位沒有場次：空的',run({'v':E(7),'d':T,'sids':[]})['r']==[])
exec(open('/home/claude/hx2/load.py').read()); w=object.__new__(app.MainWindow); V=app._side_module('vecs'); CALL=[]
w.__dict__.update(streamer_names={'amy':'艾咪Amy','dora':'朵拉🎀'},_jh_load=lambda k,d:{'1':{'id':'1','u':'amy','k':'dance','sid':1,'note':'聖誕'},'2':{'id':'2','u':'dora','k':'dance','sid':2,'note':'聖誕'}} if k=='items' else {},_jh_brain=lambda:{},_jh_vsearch=lambda *a:CALL.append(a) or [],_stt_sub=lambda s:{},_jh_log=print); V.info=lambda w:{'have':5}; V.st(w)
r=w._jh_search('聖誕'); chk('平常：不限 40 段',CALL[-1]==('聖誕',400,4,'',None,0) and len(r['items'])==2,CALL); r=w._jh_search('聖誕',2,'朵拉'); chk('第二層打主播名字：認得出來',CALL[-1]==('聖誕',900,2,'',['dora'],0) and [x['u'] for x in r['items']]==['dora'] and r['who']==['朵拉🎀'],CALL[-1]); r=w._jh_search('聖誕',10,'兔耳朵'); chk('第二層打畫面：交給 AI',CALL[-1]==('聖誕',120,10,'兔耳朵',None,0) and r['who']==[],CALL[-1])
print('全部通過' if ok else '★ 有錯'); os._exit(0)
