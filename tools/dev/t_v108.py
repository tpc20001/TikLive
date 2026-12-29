# V1.6.22 schedq：1060 這邊各種還有多少（場、GB、小時）；不碰影片硬碟
src=open('/home/claude/hx2/t_v87.py',encoding='utf-8').read().splitlines(); i=next(n for n,l in enumerate(src) if l.startswith('M=mk(False)')); exec('\n'.join(src[:i+1]))
SQ=SM('schedq'); from datetime import datetime as D_; import types
iso=lambda t:D_.fromtimestamp(t).astimezone().isoformat(timespec='seconds'); T0=1760000000; con=sqlite3.connect(app.DB_PATH)
for i in range(1,7): con.execute("INSERT INTO sessions(id,username,started_at,ended_at) VALUES(?,?,?,?)",(1000+i,'amy',iso(T0),iso(T0+3600*i)))
con.commit(); (R/'ai').mkdir(); (R/'ai'/'1003.json').write_text('{}'); VB={1000+i:[Path(f'R:/v/{1000+i}.mp4')] for i in range(1,6)}; EX=[]
_ex=Path.exists; Path.exists=lambda s,**k:(EX.append(str(s)),_ex(s))[1]
M.__dict__.update(_vb_index=lambda f=False:VB,_vb_idx={'sz':{str(VB[k][0]):2_500_000_000 for k in VB}},_jh_load=lambda k,d:{str(1000+i):{'st':'done','g':'AD' if i!=5 else 'E','u':'amy'} for i in range(1,7)} if k=='done' else d,_jh_cands=lambda dk='done':[(1001,'amy','S',0,0),(1002,'amy','S',0,0)],_jh_ai_p=lambda s:R/'ai'/f'{int(s)}.json',_jh_sgu=lambda:set(),
  _hlp_s={'ai_ytc':(5,[(0,1006,'amy',[]),(0,1003,'amy',[])])})
SM('singlab').auto_cands=lambda w,fresh=False:[(1004,'amy','lo',0)]; PR=SM('oldpre'); PR.cands=lambda w,far=False:([{'d':3600,'size':4e9,'k':'a'},{'d':7200,'size':6e9,'k':'b'}],2)
OY.plan_now=lambda w:{'P':[{'k':'g','st':'join'},{'k':'o','st':'out'}]}; OY.S(M)['Q']={'g':[{'v':'v1','z':5e9,'d':3600},{'v':'v2','z':5e9,'d':3600},{'v':'S~1','src':'sc','z':1,'d':1}],'o':[{'v':'v9','z':1,'d':1}]}; OR.load(M)['items'].append({'v':'v2','st':'done','ps':[{'v':'v2'}]})
v=SQ.calc(M); chk('看動作',v['motion']==[{'what':'場次','n':2,'gb':5.0,'h':3.0}],v); chk('AI 看跳舞：做過的、E 級、沒影片的不算',v['ai_dance']==[{'what':'場次','n':3,'gb':7.5,'h':7.0}],v['ai_dance']); chk('YouTube 舊場次',v['yt_old']==[{'what':'YouTube 舊場次','n':1,'h':6.0}],v.get('yt_old')); chk('聽唱歌',v['sing'][0]['n']==1 and v['sing'][0]['h']==4.0,v['sing'])
chk('舊帳號：先看好＋還沒抓的',v['old_acct']==[{'what':'先看好','n':2,'gb':10.0,'h':3.0},{'what':'還沒抓的','n':1,'gb':5.0,'h':1.0}],v['old_acct']); chk('沒有出錯、沒有一個一個去問影片硬碟','_err' not in v and not [x for x in EX if 'R:' in x],(v.get('_err'),EX[:3]))
n=[0]; c0=SQ.calc; SQ.calc=lambda w:(n.__setitem__(0,n[0]+1),{'motion':[]})[1]; a=SQ.get(M); [_s(.02) for _ in range(50) if M.__dict__['_schedq']['on']]; SQ.get(M); SQ.get(M); chk('五分鐘數一次、不擋人',a in ({},{'motion':[]}) and n[0]==1,(a,n,M.__dict__['_schedq'])); M.__dict__['_jh_cands']=lambda dk='done':1/0; chk('一種算不出來，別的照算',(lambda z:'motion' not in z and z['ai_dance'] and z['_err'][0]=='motion:ZeroDivisionError')(c0(M)))
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
