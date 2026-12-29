import sys,json;sys.path.insert(0,'/home/claude/hx2/sc')
from fake import Win,_side_module
sc=_side_module('sched');W=Win();ok=True
def chk(n,c,g=''):
    global ok;ok&=bool(c);print('✔' if c else '✘ 失敗',n,'' if c else g)
def rep(frm,app,acts,idle=5,**kw): return sc.ingest(W,dict({'v':2,'from':frm,'app':app,'ver':'V1','idle_s':idle,'actions':[dict({'kind':'compute','label':a[0]},id=a[0],state=a[1],**(a[2] if len(a)>2 else {})) for a in acts]},**kw))
def go(tl=(('motion','run'),('ai_dance','run'),('sing','run')),sc_=(('ai_brain','run'),),idle=5):
    rep('3060','TikLive',tl,idle);b=rep('3060','SortCut',sc_,idle);a=rep('3060','TikLive',tl,idle);o={k:v['share'] for r in (a,b) for k,v in r['actions'].items()};return o,a['cpu_share'],b['cpu_share']
sc.set_cfg(W,{'enabled':True});o,c1,c2=go();chk('沒微調：23/23/23/11、CPU 53/27（跟你的截圖一樣）',list(o.values())==[23,23,23,11] and (c1,c2)==(53,27),(o,c1,c2))
K=['TikLive/motion','TikLive/ai_dance','TikLive/sing','SortCut/ai_brain'];S=lambda *v:sc.set_cfg(W,{'pcts':{'3060':dict(zip(K,v))}})
r=S(23,23,23,20);chk('沒有先降就加：不給',not r['ok'] and '先把別的降下來' in r['message'],r)
chk('先降唱歌到 10',S(23,23,10,11)['ok']);o,c1,c2=go();chk('數字照你的，空出來的 13% 留著',list(o.values())==[23,23,10,11],o);chk('CPU 跟著降',c1<53 and c1+c2<80,(c1,c2))
chk('再加給 AI 大腦 24',S(23,23,10,24)['ok']);o,c1,c2=go();chk('加上去了、總共 80',list(o.values())==[23,23,10,24] and c1+c2<=81 and c2>27,(o,c1,c2))
o,_,_=go(idle=3600);chk('沒人用：照比例放大到 95',94<=sum(o.values())<=96 and o['ai_brain']>24,o)
o,_,_=go(tl=(('motion','run'),('ai_dance','idle'),('sing','run')));chk('有一個停工：份量給其他的，不閒著',79<=o['motion']+o['sing']+o['ai_brain']<=81,o)
o,_,_=go(tl=(('motion','run'),('ai_dance','run'),('sing','run'),('stt','run')));chk('新來的也分得到、沒超過',o['stt']>=10 and sum(o.values())<=82 and o['sing']<=10,o)
S(20,20,10,10);o,_,_=go();chk('留 20% 不分',sum(o.values())==60,o);o,_,_=go(tl=(('motion','run'),('ai_dance','run'),('sing','run'),('stt','run')));chk('新來的先拿空著的，你調的不會變多',o['stt']>=20 and o['motion']<=20 and sum(o.values())<=82,o)
rep('3060','ComfyRemote',[('gen','wait',{'exclusive':True})]);sc.set_cfg(W,{'tiers':{'ComfyRemote/*':3}});o,_,_=go();chk('整張卡來了：照樣全部讓',not any(o.values()),o);rep('3060','ComfyRemote',[('gen','idle',{'exclusive':True})])
sc.set_cfg(W,{'tiers':{'TikLive/sing@3060':3}});chk('重新選高中低：那個微調拿掉','TikLive/sing' not in sc.cfg(W)['pcts']['3060']['v'])
for bad in ({'TikLive/x':0},{'../x':5},{'TikLive/x':'a'},[1],{'TikLive/x':float('nan')}): chk(f'亂的不收 {bad}',not sc.set_cfg(W,{'pcts':{'3060':bad}})['ok'])
j=sc.state(W,True);chk('畫面拿得到',j['machines']['3060']['avo']==80 and j['machines']['3060']['pin']==1 and any(x['pin'] for a in j['machines']['3060']['apps'] for x in a['actions']))
sc.set_cfg(W,{'tiers':{'TikLive/sing@3060':2},'pcts':{'3060':None}});rep('3060','ComfyRemote',[]);o,c1,c2=go();chk('恢復自動：跟原本一模一樣',list(o.values())==[23,23,23,11] and (c1,c2)==(53,27),(o,c1,c2))
json.dump(sc.state(W,True),open('/tmp/s85.json','w'),ensure_ascii=False)
print('全部通過' if ok else '★ 有錯')
