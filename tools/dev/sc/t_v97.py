import sys;sys.path.insert(0,'/home/claude/hx2/sc')
from fake import Win,_side_module
sc=_side_module('sched');W=Win();ok=True
def chk(n,c,g=''):
    global ok;ok&=bool(c);print('✔' if c else '✘ 失敗',n,'' if c else g)
def rep(frm,app,acts): return sc.ingest(W,{'v':2,'from':frm,'app':app,'ver':'V1','idle_s':5,'actions':[{'kind':'compute','label':a,'id':a,'state':s} for a,s in acts]})
sc.set_cfg(W,{'enabled':True}); A=lambda:(rep('3060','TikLive',[('motion','run')]),rep('3060','ComfyRemote',[('gen','run')]),rep('4080','TikLive',[('yt_old','run')])); a0=A(); a0=A()
sc.flash(W,60); a,b,c=A(); chk('搜尋中：3060 別的先停、不卸模型',not a['actions']['motion']['go'] and not b['actions']['gen']['go'] and not b['actions']['gen']['unload'] and '搜尋' in b['actions']['gen']['why'],(a,b)); chk('CPU 先給 TikLive',a['cpu_share']==80 and b['cpu_share']==5,(a['cpu_share'],b['cpu_share'])); chk('很快再來問',b.get('next_s')==2,b.get('next_s')); chk('4080 不受影響',c['actions']['yt_old']['go'] and c['cpu_share']==a0[2]['cpu_share'])
sc.flash(W,0); a=A(); chk('找完：跟原本一模一樣',[(x['actions'],x['cpu_share']) for x in a]==[(x['actions'],x['cpu_share']) for x in a0],a)
sc.flash(W,60); sc.st(W)['flash']['until']=0; sc.st(W)['calc']=None; chk('忘了關也會自己過期',A()[1]['actions']['gen']['go']); sc.set_cfg(W,{'enabled':False}); sc.flash(W,60); chk('總開關關著：不管別人',A()[1]['actions']['gen']['go'])
print('全部通過' if ok else '★ 有錯')
