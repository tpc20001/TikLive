import sys,time,subprocess
exec(open('/home/claude/hx2/load.py').read())
from pathlib import Path
FF=open('/home/claude/ff8/F').read().strip(); V='/tmp/big.mp4'
W=object.__new__(app.MainWindow); W._cg2_level=lambda:0; W._jh_scan_pause=lambda d:''; W._jh_hdd_drv=lambda p:'R:'; W.cfg=lambda k:{'thumb.max_disk':80,'hl.gpu':False}.get(k); W._jh_S=lambda:{}; W._jh_log=print
class SM: data={'disk_busy':{'R:':10},'gpus':[]}
W.sysmon=SM()
t=time.time(); R=W._jh_scan_file(FF,V,60); print('看動作 60x',len(R),R[-1][0],round(time.time()-t,1),'秒')
t=time.time(); R2=W._jh_scan_file(FF,V,0,helper=lambda ts=0:False); print('不限速',len(R2),round(time.time()-t,1),R==R2)
W._experiment_ffmpeg=lambda:FF; W._vb_index=lambda:{1:[Path(V)]}; W._hist_ranges=lambda s:[(0,300,'big.mp4',0)]; W._hl_state=lambda:{}
import inspect
t=time.time(); r=W._hl_vis(1); print('_hl_vis',type(r),len(r or []),round(time.time()-t,1))
SM.data['disk_busy']['R:']=95
import threading; threading.Timer(6,lambda:SM.data['disk_busy'].__setitem__('R:',5)).start()
P={}; hb=[0]; W._ff_pace(P,10,60,'R:',hb); P['ck']-=3; t=time.time(); W._ff_pace(P,11,60,'R:',hb); print('硬碟忙停了',round(time.time()-t,1),'秒',P.get('wait'))
t=time.time(); print(W._clip_run_low([FF,'-hide_banner','-loglevel','error','-nostdin','-ss','10','-i',V,'-t','280','-map','0:v:0?','-map','0:a:0?','-c','copy','-movflags','+faststart','-y','/tmp/c.mp4'],{},300),round(time.time()-t,1)); print(W._clip_run_low(['sleep','9'],{},1))
W._edit_roots=lambda:[Path('/tmp/er')]; W._exp_stat=lambda *a,**k:None; SM.data['disk_busy']['R:']=5
t=time.time(); v,e=W._hl_vis2(1); print('_hl_vis2',len(v),[(x[1][:2],x[2]) for x in e.values()],round(time.time()-t,1))
