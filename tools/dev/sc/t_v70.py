import sys; sys.path.insert(0,'/home/claude/hx2/sc'); import time
from fake import Win,_side_module
sc=_side_module('sched'); M=Win(); H=Win(role=True,nm='4080'); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
def rep(f,a,acts): return sc.ingest(M,{'v':2,'from':f,'app':a,'ver':'V1','idle_s':9999,'actions':acts})
def tick(): r=rep('4080','TikLive',[{'id':'yt_old','label':'y','kind':'compute','state':'run'}]); sc.st(H)['cli'].update(r=r,ok=time.time()); return r
tick(); chk('關著：不算中央在管（舊的保底照跑）', not sc.ruled(H) and not sc.ruled(H,'ComfyRemote'))
sc.set_cfg(M,{'enabled':True}); tick(); chk('打開、ComfyRemote 沒接：ComfyUI 在跑還是會讓', sc.ruled(H) and not sc.ruled(H,'ComfyRemote'))
rep('3060','ComfyRemote',[{'id':'gen_image_4080','label':'g','kind':'compute','state':'idle','machine':'4080'}]); r=tick()
chk('3060 派到 4080 的也認得；peers 沒變', sc.ruled(H,'ComfyRemote') and r['peers']==[] and 'ComfyRemote' in r['here'], r)
sc.st(H)['cli']['ok']=time.time()-30; chk('中央斷線 30 秒：回到保底', not sc.ruled(H,'ComfyRemote')); print('全部通過' if ok else '★')
