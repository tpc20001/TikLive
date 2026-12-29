exec(open('/home/claude/hx2/load.py').read())
import tempfile, json, time, os
from pathlib import Path
M = object.__new__(app.MainWindow); M.streamer_names={'amy':'Amy'}
d=Path(tempfile.mkdtemp(dir='/tmp/claude-0')); vr=d/'V'; vr.mkdir()
def mk(n,days):
    f=vr/n; f.write_bytes(b'0'*2000); t=time.time()-days*86400; os.utime(f,(t,t)); return str(f)
VI={1:[mk('session_1_amy_20261001.mp4',70)],2:[mk('session_2_amy_20261101.mp4',40)],3:[mk('session_3_gone_20261020.mp4',55)],4:[mk('session_4_amy_20261215.mp4',2)],5:[mk('session_5_fguy_20261105.mp4',40)]}
M._vb_index=lambda fresh=False: VI; M.cfg=lambda k: 7
M._web_db=lambda q,a=(): [(1,'amy','2026-10-01T10:00:00'),(2,'amy','2026-11-01T10:00:00'),(4,'amy',None),(5,'fguy','2026-11-05T10:00:00')]
M._jh_grades=lambda: {'amy':'A','fguy':'F'}; M._roster_ids=lambda: ['amy']
M._busy_session_ids=lambda: []; M._hlf_sids=lambda: {}; M._yt_ready_sids=lambda include_restored=True: [1]
M._yt_q=lambda: {'items':[]}; M._wd_log=print; M.video_root=lambda: vr; M._jh_d=lambda: d
M._rd_scan(); R=M.__dict__['_rd']['res']
print(R['sum'], R['months'], {k:[x['sid'] for x in v] for k,v in R['L'].items()})
M._jh_cfg=lambda: {}
print(json.dumps(M._rd_pub(),ensure_ascii=False)[:200]); json.dump(M._rd_pub(),open('/tmp/claude-0/rd.json','w'),ensure_ascii=False)
M._rd_dir=lambda: d/'_冗餘檔案'; M._yt_linkmap=lambda: {}
M._rd_scan(); print(M._rd_do('b')); time.sleep(1.5); print(M.__dict__['_rd']['job'], sorted(str(p.relative_to(d)) for p in d.rglob('*.mp4')), M._others())
