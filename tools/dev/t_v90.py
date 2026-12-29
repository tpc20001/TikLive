src=open('/home/claude/hx2/t_v87.py',encoding='utf-8').read().splitlines()
i=next(n for n,l in enumerate(src) if l.startswith('M=mk(False)')); exec('\n'.join(src[:i+1]))
Q['items'][:]=[{'sid':1000+k,'state':'wait','name':f'{k}.mp4','t':k,'size':5,'n':1,'k':1} for k in range(700)]+[{'sid':9500001,'state':'wait','name':'x.mp4','t':900,'size':5,'n':1,'k':1}]
con=sqlite3.connect(app.DB_PATH); con.execute("INSERT INTO sessions(id,username) VALUES(9500001,'amy')"); con.commit()
import types
CFG={'yt.order':'old'}; M.__dict__.update(cfg=lambda k:CFG.get(k,0),_yt_json=lambda n,d=None:{} ,_yt_state=lambda:{'lock':LK},_s_sids=lambda:set(),_snote_all=lambda:{},_yt_prep_ok=lambda s:(1,''),_yt_ready_sids=lambda:[],_yt_hold_info=lambda:{},_yt_fail_back=lambda:0,_yt_want=lambda:'')
I=M._yt_info(); L=I['items']; chk('舊帳號的一定看得到、寫前面還有幾部',L[0]['sid']==9500001 and L[0]['lb']=='Y00001' and L[0]['pos']==700 and L[0]['name']=='艾咪Amy' and len(L)==201,L[0]); 
AN=[]; ST={'lock':LK}; TK={'refresh':'r','t':time.time()-6.8*86400}
M.__dict__.update(_yt_json=lambda n,d=None:TK,_yt_state=lambda:ST,_anom=lambda *a,**k:AN.append(a),_yt_note=lambda m:None)
M._yt_auth_remind(); chk('快到期：不提醒、不跳',not AN and not M._yt_auth_info()['need']); TK['t']-=5*86400; M._yt_auth_remind(); chk('滿 7 天但還能用：也不吵',not AN and not M._yt_auth_info()['need']); ST['auth_bad']='invalid_grant'; M._yt_auth_remind(); chk('真的過期：才提醒',len(AN)==1 and M._yt_auth_info()['need'])
M.__dict__.pop('_ytd_c',None); b=time.time()//60*60-7200; M.__dict__['_ytd_scan']=lambda:{(5,datetime.fromtimestamp(b-5).strftime('%Y-%m-%d %H:%M')):b-5}; Q['items'][:]=[{'sid':5,'done_t':b+2,'state':'ready','name':'a'},{'sid':5,'done_t':b+1500,'state':'ready','name':'b'},{'sid':6,'done_t':b+2,'state':'ready','name':'c'}]; r=M._yt_daily(); chk('同一部跨一分鐘不算兩次',r['total']==3 and r['max24']==3,r)
print('全部通過' if ok else '★',flush=True); os._exit(0)
