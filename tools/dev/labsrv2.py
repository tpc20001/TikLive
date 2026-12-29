src=open('/home/claude/hx2/labsrv.py').read(); a,b=src.split("print('ready',flush=True)")
exec(a.replace('/home/claude/sl/hub','/home/claude/sl/hub2').replace("(9001,'amy','2026-12-20T20:00:00','2026-12-20T20:11:21')","(9001,'amy','2026-12-20T20:00:00','2026-12-20T20:11:21')"))
_db=db
def db2(q,a_=()):
    c=sqlite3.connect(':memory:'); c.execute('create table sessions(id,username,started_at,ended_at,status,live_start_epoch)')
    c.executemany('insert into sessions values(?,?,?,?,?,?)',[(9001,'amy','2026-12-20T20:00:00','2026-12-20T20:11:21','DONE',None),(8000,'bob','2026-12-10T10:00:00','2026-12-10T12:00:00','DONE',None)]); return c.execute(q,a_).fetchall()
W._web_db=db2; W._vb_index=lambda *a,**k:{9001:[Path(MP4)]}; W._hist_ranges=lambda sid:[(0.0,float(D),'syn.mp4',0.0)] if sid==9001 else []
W._jh_grades=lambda:{'amy':'A','bob':'A'}; W._jh_why_not=lambda:''; W._jh_log=lambda m:print('JH',m,flush=True); W.video_root=lambda:'/home/claude/sl/hub2/vid'; W._is_ssd_path=lambda p:False
W._jh_free_gb=lambda:500; W._jh_thumb=lambda i:None; W.engines={}; W.paused_streamers={}; W._roster_ids=lambda:['amy','bob']; W._others=lambda:{}; W._others_sum=lambda:{}; W._yt_linkmap=lambda:{8000:[(0.0,'https://youtu.be/abcdefghijk',1)]}
W._ytdlp_paths=lambda:(None,None); os.makedirs('/home/claude/sl/hub2/vid',exist_ok=True)
import threading
def cutter():
    while True:
        time.sleep(4)
        try: app._side_module('singlab').auto_cut(W,W._jh_S(),time.time()+600)
        except Exception: import traceback; traceback.print_exc()
threading.Thread(target=cutter,daemon=True).start()
exec("print('ready',flush=True)"+b)
