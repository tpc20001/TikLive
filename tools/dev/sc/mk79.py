import sys; sys.path.insert(0,'/home/claude/hx2/sc'); import json
from fake import Win,_side_module
sc=_side_module('sched'); M=Win(); sc.set_cfg(M,{'enabled':True})
f=lambda i,l,k='compute',s='run',**z:dict(id=i,label=l,kind=k,state=s,**z)
sc.ingest(M,{'v':2,'from':'1060','app':'TikLive','ver':'V1.5.79','idle_s':0,'ui':3,'sys':{'cpu':33,'ram':40},'actions':[f('record','錄影監控','cpu',note='50 場')]})
for _ in range(2): sc.ingest(M,{'v':2,'from':'3060','app':'TikLive','ver':'V1.5.79','idle_s':0,'ui':3,'use':{'cpu':35},'sys':{'cpu':100,'gpu':49},'actions':[f('motion','看動作',prog=74),f('ai_dance','AI 看跳舞',prog=25),f('sing','聽唱歌')]})
sc.ingest(M,{'v':2,'from':'3060','app':'SortCut','ver':'V0.9.17','idle_s':0,'ui':3,'use':{'cpu':55},'actions':[f('ai_brain','AI 大腦',prog=1),f('xfer','搬檔','cpu',prog=25,note='50/200 個',limit={'unit':'MB/s','now':41.2,'cap':0,'set':[0,10,25,50,100,200]})]})
json.dump(sc.state(M,can=True),open('/tmp/s79.json','w')); P=_side_module('sched_page'); open('/tmp/s79.html','w').write(P.page(M,{})); open('/tmp/s79ro.html','w').write(P.page(M,{},ro=True))
