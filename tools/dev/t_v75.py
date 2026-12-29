exec(open('/home/claude/hx2/load.py').read())
import json,time,types,sqlite3,threading,traceback
from pathlib import Path
R=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=str(R); (R/'_DB_SSD').mkdir(); db=R/'t.db'; app.DB_PATH=db
H=app._side_module('hostmerge'); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
c=sqlite3.connect(db); c.execute("CREATE TABLE sessions(id INTEGER PRIMARY KEY,username TEXT,streamer_name TEXT,started_at TEXT DEFAULT '2026-12-01T10:00:00+08:00')")
c.executemany('INSERT INTO sessions(id,username,streamer_name) VALUES(?,?,?)',[(i,'old_a' if i%2 else 'OLD_A','舊名') for i in range(1,251)]+[(i,'new_a','小美') for i in range(300,310)]+[(400,'other','別人')]); c.commit()
W=type('W',(app.MainWindow,),{'__init__':lambda s:None}); W.__module__='app'; w=W.__new__(W)
ro=['old_a','new_a','other','pz2']; nm={'old_a':'小美舊','new_a':'小美','other':'別人','pz2':'封存2'}; PZ={'old_a':111.0,'pz2':5}; gr={'old_a':{'g':'S','t':1},'new_a':{'g':'E'},'other':{'g':'A'}}
V=R/'vec'; V.mkdir(); (V/'5.json').write_text(json.dumps({'t':1,'u':'old_a','g':'1-1','sp':[]})); (V/'400.json').write_text(json.dumps({'u':'other'}))
J={'items':{'i1':{'u':'old_a','sid':5,'k':'dance'},'i2':{'u':'other','sid':400}},'done':{'5':{'u':'old_a','t':1},'400':{'u':'other'}},'sg2done':{'7':{'u':'old_a'}}}; saved=[]
JS={'lk':threading.RLock()}; phr={'items':{'p':{'psid':9,'u':'old_a'}}}; logs=[]; PS={'running':False}; busy=set()
class Sig:
    def emit(s,f): threading.Thread(target=f).start()
def rm(us,why=''):
    for u in us: ro.remove(u); nm.pop(u,None)
    return {'ok':True}
class It:
    def setData(s,a,b): s.u=b
    def setCheckState(s,x): pass
class SL:
    def addItem(s,it): ro.append(it.u)
app.QListWidgetItem=It
def q(sql,a=()): 
    k=sqlite3.connect(db); r=k.execute(sql,a).fetchall(); k.close(); return r
w.__dict__.update(_web_db=q,_roster_ids=lambda:list(ro),streamer_names=nm,_paused=lambda:PZ,_rv_grades=lambda:gr,_rv_save=lambda:None,engine_status={},_purge_state=lambda:PS,_yt_q=lambda:{'items':[{'sid':5,'state':'ready'},{'sid':7,'state':'wait'}]},
 _vb_index=lambda fresh=False:{5:['a'],7:['b'],9:['c'],400:['d']},_rv_gdefs=lambda:[{'k':'S','yt':1},{'k':'A','yt':1},{'k':'E','yt':0}],_ret_days_eff=lambda:{'E':7},_jh_load=lambda k,d:J.setdefault(k,d),_jh_S=lambda:JS,_jh_save=lambda k:saved.append(k),_jh_vec_dir=lambda:V,
 _phr_db=lambda:phr,_phr_save=lambda:None,_busy_session_ids=lambda:busy,_cat_of=lambda:{'old_a':'c1'},_cats=lambda:[{'id':'c1','name':'舞'}],_ui_call=Sig(),_paused_save=lambda:None,_pzlog_add=lambda *a:None,_roster_remove_many=rm,_wd_log=lambda m:logs.append(m),_lib_invalidate=lambda:None,_cats_kick=lambda:None,
 stream_list=SL(),save_streamer_library=lambda:None,update_selected_count=lambda:None,update_pending_tiles=lambda:None,rebuild_streamer_manager_page=lambda:None,_write_portable_settings=lambda:None,_jh_d=lambda:R/'jh')
p=H.pick(w,'old_a'); chk('選單：像的排前面、沒有自己和封存的',[x['u'] for x in p['L']]==['new_a','other'],p)
chk('有場數、日期、分類、舊帳號自己',p['me']['c']==250 and p['me']['cat']=='舞' and p['L'][0]['c']==10 and p['L'][0]['b']>1.7e9,p)
v=H.preview(w,'old_a','new_a'); print(v); chk('先算給你看：250 場、YouTube 1、沒傳的原檔 2、E 級不傳 7 天',v['ok'] and (v['sess'],v['yt'],v['raw'],v['gy'],v['gdel'],v['clips'])==(250,1,2,0,7,1))
chk('沒封存的不能合併',not H.run(w,'other','new_a')['ok']); chk('不能合併到封存的',not H.run(w,'old_a','pz2')['ok']); chk('不能合併到自己',not H.run(w,'old_a','OLD_A')['ok'])
busy.add(3); chk('舊帳號還有一場沒收尾：不做',not H.run(w,'old_a','new_a')['ok'] and q("select count(*) from sessions where username='new_a'")[0][0]==10); busy.clear()
def bad(us,why=''): return {'ok':False,'message':'忙'}
w.__dict__['_roster_remove_many']=bad; r=H.run(w,'old_a','new_a'); chk('清單拿不掉：會說，不當成功',not r['ok'] and '再按一次' in r['message'],r); w.__dict__['_roster_remove_many']=rm; chk('還封存著',PZ.get('old_a')==111.0)
r=H.run(w,'@OLD_A','new_a'); print(r)
chk('250 場都改掛新帳號、別人的沒動',r['ok'] and r['n']==250 and q("select count(*) from sessions where username='new_a'")[0][0]==260 and q("select username from sessions where id=400")==[('other',)])
chk('精華、AI、唱歌、搜尋、手機場次都改了；別人的沒動',J['items']['i1']['u']==J['done']['5']['u']==J['sg2done']['7']['u']==phr['items']['p']['u']=='new_a' and json.loads((V/'5.json').read_text())['u']=='new_a' and J['items']['i2']['u']=='other' and json.loads((V/'400.json').read_text())['u']=='other')
chk('離開封存、清單、等級；新帳號等級不變','old_a' not in PZ and 'old_a' not in ro and 'old_a' not in gr and gr['new_a']['g']=='E'); chk('新帳號看得到舊帳號',H.olds(w,'new_a')[0]['n']==250)
P=app._side_module('pzlive'); w.__dict__['_pzl']={'old_a':{'t':0}}; w.__dict__['_hlp_role']=lambda:False; app._cg=lambda:{'level':2}; P.tick(w); chk('不再去問舊帳號','old_a' not in P.data(w))
rid=H.olds(w,'new_a')[0]['id']; u=H.undo(w,rid); print(u); chk('拆開：場次、名字、等級、封存都回來',u['ok'] and u['n']==250 and q("select count(*) from sessions where username='old_a' and streamer_name='舊名'")[0][0]==250 and q("select count(*) from sessions where username='new_a'")[0][0]==10 and 'old_a' in ro and 'old_a' in PZ and J['items']['i1']['u']=='old_a' and not H.olds(w,'new_a'))
(R/'_DB_SSD'/'host_merge.json').write_text('{壞'); 
try: H.run(w,'old_a','new_a'); z=False
except Exception: z=True
chk('紀錄檔壞掉：不合併',z and q("select count(*) from sessions where username='new_a'")[0][0]==10)
print('全部通過' if ok else '★ 有錯'); os._exit(0)
