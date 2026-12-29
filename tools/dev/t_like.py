exec(open('/home/claude/hx2/load.py').read())
import sqlite3,time,random,json
from pathlib import Path
c=sqlite3.connect(':memory:'); t0=time.time()-7200
c.executescript('''CREATE TABLE sessions(id INTEGER,username,started_at,ended_at,live_start_epoch,last_total_viewers,peak_viewers);
CREATE TABLE comments(id INTEGER PRIMARY KEY,session_id,ts,username,nickname,comment);CREATE TABLE gifts(id INTEGER PRIMARY KEY,session_id,ts,username,nickname,gift_name,count,diamonds,gift_id);
CREATE TABLE joins(id INTEGER PRIMARY KEY,session_id,ts,username,nickname);CREATE TABLE songs(id INTEGER PRIMARY KEY,session_id,ts,username,nickname,song);CREATE TABLE viewer_samples(session_id,ts,viewers,total_viewers);
CREATE TABLE likes(id INTEGER PRIMARY KEY,session_id,ts,username,nickname,count,room_total);CREATE TABLE shares(session_id,ts);CREATE TABLE follows(session_id,ts);''')
from datetime import datetime
c.execute('INSERT INTO sessions VALUES(5,"abc",?,?,?,900,88)',(datetime.fromtimestamp(t0).isoformat(),datetime.fromtimestamp(t0+7200).isoformat(),t0))
random.seed(1); tot=0
for i in range(20000):
    u=int(random.random()**3*300); n=random.randint(1,15); tot+=n; c.execute('INSERT INTO likes(session_id,ts,username,nickname,count,room_total) VALUES(5,?,?,?,?,?)',(t0+i*7200/20000,f'u{u}',f'觀眾{u}',n,tot+500))
for i in range(300): c.execute('INSERT INTO comments(session_id,ts,username,nickname,comment) VALUES(5,?,?,?,?)',(t0+i*24,f'u{i%40}',f'觀眾{i%40}','哈囉')); c.execute('INSERT INTO joins(session_id,ts,username,nickname) VALUES(5,?,?,?)',(t0+i*20,f'u{i%60}',f'觀眾{i%60}')); c.execute('INSERT INTO viewer_samples VALUES(5,?,?,?)',(t0+i*24,50+i%30,i*3))
for i in range(40): c.execute('INSERT INTO gifts(session_id,ts,username,nickname,gift_name,count,diamonds,gift_id) VALUES(5,?,?,?,?,?,?,?)',(t0+i*170,f'u{i%9}',f'觀眾{i%9}','Rose',1,1+i,'5655'))
W=object.__new__(app.MainWindow); W._web_db=lambda q,a=():c.execute(q,a).fetchall()
W._web_replay_files=lambda s:(t0,[],[]); W.streamer_names={'abc':'測試主播'}; W._web_active_sids=lambda:set(); W._snap_list=lambda s:[]; W._snap_from_pv=lambda s:[]; W._experiment_ffmpeg=lambda:''; W._phr_for_sid=lambda s:[]; W._mix_segs=lambda *a:[]; W._shot_layout=lambda s:{}; W._yt_linkmap=lambda:{}; W._web_lv_ok=lambda *a:False
t=time.time(); r=W._web_replay(5); print('回放',round(time.time()-t,3),len(r['lku']),len(r['lkn']),len(json.dumps(r['lku']))//1024,'KB')
S={};
for _,i,n in r['lku']: S[r['lkn'][i]]=S.get(r['lkn'][i],0)+n
t=time.time(); s=W._web_session(5,100); print('直播間',round(time.time()-t,3),s['likes'][:3],s['like_room']); assert all(S[x[0]]==x[1] for x in s['likes'])
json.dump({'r':app._json_safe(r),'s':dict(app._json_safe(s),live=True,avatar=False)},open('/tmp/like.json','w'))
