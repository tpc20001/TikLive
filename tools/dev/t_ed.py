exec(open('/home/claude/hx2/load.py').read())
import tempfile, json, time
from pathlib import Path
M = object.__new__(app.MainWindow); M.streamer_names={}
root=Path(tempfile.mkdtemp(dir='/tmp/claude-0')); vr=root/'lib'; lib=vr/'ALL_EDIT'; d=lib/'EDIT_x_20261214_#08763_e20261214_120000'; d.mkdir(parents=True)
f=d/'x_第01節.mp4'; f.write_bytes(b'0'*1000)
(d/'project.json').write_text(json.dumps({'id':'e20261214_120000','sid':8763,'u':'wuna','t':time.time(),'segs':[{'k':0,'a':100,'b':220,'n':'s.mp4'}],'files':[{'f':f.name,'kind':'seg','i':1}]}))
M.video_root=lambda: vr; jd=root/'jh'; jd.mkdir(); M._jh_d=lambda: jd
M._web_db=lambda q,a: [(1765700000,None)] if 'live_start' in q else [('wuna',)]
M._hist_ranges=lambda sid: [(0.0,5000.0,'s.mp4',0.0)]
M._experiment_ffmpeg=lambda: 'ff'
M._hlp_http=lambda path,**k: {'ok':True,'got':1000}
M._hlp_ai_wait=lambda jid,limit=0: {'dur':120,'dn':[{'t':[i*0.25 for i in range(480)],'mv':[0.08 if 160<=i<=320 else 0.005 for i in range(480)],'ml':[],'st':[0.9]*480,'np':[1]*480}]}
outs=[]
def cut(ff,src,a,b,out,aac=False): out.parent.mkdir(parents=True,exist_ok=True); out.write_bytes(b'x'); outs.append((a,b)); return True,a,out
M._jh_cut=cut; items=[]; M._jh_add=lambda it: items.append(it); M._jh_log=print; M._jh_name=lambda u:u
M._jh_ai_judge=lambda *a,**k: None
T=M._jh_ed_todo(); print(len(T), T[0]['i'] if T else None)
print(M._jh_ed_one(T[0]), outs, [(i['t'],i['d'],i['key']) for i in items])
print(list((root).rglob('delete/*/*')) or list(Path('/').glob('delete/*/*'))[:2])
