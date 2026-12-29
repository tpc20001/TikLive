exec(open('/home/claude/hx2/load.py').read())
import json,time,tempfile,threading,urllib.parse,base64
from pathlib import Path
from datetime import datetime
O=app._side_module('oldyt'); R=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=str(R); (R/'_DB_SSD').mkdir(); app._app_closing=lambda:False; ok=True
_o=(globals().get('OY') or app._side_module('oldyt')); _o._dates0=_o._dates; _o._dates=lambda w,L:L; _o.S(type('w',(),{})()) if 0 else None
_s=time.sleep; O.time=type('T',(),{'sleep':staticmethod(lambda x:_s(min(x,.01))),'time':time.time})
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
W=type('W',(app.MainWindow,),{'__init__':lambda s:None}); W.__module__='app'; w=W.__new__(W)
main={'refresh':'MAIN','email':'me@x','channel_id':'UCmain','channel':'TPC20003'}; (R/'_DB_SSD/yt_token.json').write_text(json.dumps(main)); (R/'_DB_SSD/yt_client.json').write_text(json.dumps({'id':'c','secret':'s'*12}))
nm={'dora_x':'朵拉🎀','amy.tw':'艾咪Amy','lili88':'莉莉','lili99':'莉莉'}
t0=datetime(2025,3,4,20,15).timestamp()
def db(q,a=()):
    if 'DISTINCT' in q: return [('dora_x','朵拉舊名'),('gone_u','消失的人'),('amy.tw','艾咪Amy')]
    return [(7,'dora_x',t0+300,''),(8,'amy.tw',None,'2025-01-01T00:00:00')]
w.__dict__.update(streamer_names=nm,_web_db=lambda q,a=():[tuple(x)+(None,) if 'ended_at' in q and len(x)==4 else x for x in db(q,a)],_hlp_role=lambda:False,_wd_log=lambda m:None)
V={}
def add(v,f,t='',p='private',s='processed',d='PT5M',z=1000): V[v]={'id':v,'snippet':{'title':t or f,'publishedAt':'2025-05-01T00:00:00Z'},'status':{'privacyStatus':p,'uploadStatus':s,'embeddable':False,'license':'youtube'},'contentDetails':{'duration':d},'fileDetails':{'fileName':f,'fileSize':str(z)}}
add('v1','朵拉🎀_20250304_201500.mp4',d='PT1H2M3S'); add('v2','2024-12-01 dora_x 05.mp4'); add('v3','艾咪amy 2025.1.7.mp4',d='PT2M'); add('v4','@amy.tw_20250108-2130.mp4'); add('v5','朵拉舊名 2023年5月6日.mp4',p='unlisted')
add('v6','莉莉 20250101.mp4'); add('v7','路人甲 (3) 20250101.mp4'); add('v8','路人甲 20250102.mp4'); add('v9','20250103_1.mp4',s='failed',d='P0D'); add('v10','消失的人_20240202.mp4',d='PT3M')
for i in range(60): add(f'z{i}',f'路人乙 2025-02-{i%28+1:02d}.mp4',d='PT9M')
ch='UCmain'; calls=[]; mode={}; em='me@x'
def jwt(): return 'a.'+base64.urlsafe_b64encode(json.dumps({'email':em}).encode()).decode().rstrip('=')+'.b'
def http(m,u,data=None,headers=None,timeout=60):
    calls.append((m,u)); U=urllib.parse.urlparse(u); q=dict(urllib.parse.parse_qsl(U.query)); J=lambda c,o:(c,{},json.dumps(o).encode())
    if U.path=='/device/code': return J(200,{'device_code':'d','user_code':'ABCD-EFGH','expires_in':1800,'interval':5})
    if U.path=='/token': return J(200,{'refresh_token':'OLD','access_token':'AT','expires_in':3600,'id_token':jwt(),'scope':'https://www.googleapis.com/auth/youtube'}) if not mode.get('deny') else J(403,{'error':'access_denied'})
    if U.path=='/oembed': return J(200 if V[u.split('%3D')[-1]]['status']['privacyStatus']!='private' else 401,{})
    if mode.get('quota'): return J(403,{'error':{'errors':[{'reason':'quotaExceeded'}]}})
    assert headers['Authorization']=='Bearer AT'
    if U.path.endswith('/channels'): return J(200,{'items':[{'id':ch,'snippet':{'title':ch},'contentDetails':{'relatedPlaylists':{'uploads':'UU'}},'statistics':{'videoCount':'70'}}]})
    if U.path.endswith('/playlistItems'):
        k=list(V); a=int(q.get('pageToken') or 0); return J(200,{'items':[{'contentDetails':{'videoId':x}} for x in k[a:a+50]],'pageInfo':{'totalResults':len(k)},**({'nextPageToken':str(a+50)} if a+50<len(k) else {})})
    if m=='PUT':
        b=json.loads(data); assert set(b)=={'id','status'} and b['status']['selfDeclaredMadeForKids'] is False and b['status']['embeddable'] is False and b['status']['license']=='youtube'
        if b['id'] in mode.get('stuck',()): return J(400,{'error':{'errors':[{'reason':'invalidVideoMetadata'}]}})
        V[b['id']]['status']['privacyStatus']=b['status']['privacyStatus']; return J(200,{})
    if 'fileDetails' in q['part'] and mode.get('nofd'): return J(403,{'error':{'errors':[{'reason':'forbidden'}]}})
    return J(200,{'items':[{k:v for k,v in V[x].items() if k!='fileDetails' or 'fileDetails' in q['part']} for x in q['id'].split(',') if x in V]})
w.__dict__['_yt_http']=http
def fin():
    for _ in range(600):
        s=O.S(w)
        if not s['run'] and not (s.get('dev') or {}).get('on'): return s
        _s(.02)
def go(op): r=O.do(w,op); s=fin(); return r,s
main0=(R/'_DB_SSD/yt_token.json').read_bytes()
r,s=go('link'); chk('選到現在上傳的帳號：不連、不撤銷',not (R/'_DB_SSD/yt_old_token.json').exists() and '現在上傳用的' in s['dev']['msg'] and not any('revoke' in u for _,u in calls),s['dev'])
mode['deny']=1; r,s=go('link'); chk('被 Google 擋：說要加測試使用者','測試使用者' in s['dev']['msg']); mode.clear()
r,s=go('read'); chk('還沒連結不能讀','還沒連結' in s['msg'],s['msg'])
ch='UCold'; r,s=go('link'); chk('同一個 Google 帳號、不同頻道也能連',O.info(w)['linked'] and O.info(w)['ch']=='UCold',s['dev'])
r,s=go('read'); chk('70 部、兩頁都讀到',s['msg']=='✔ 讀到 70 部',s['msg']); L={x['v']:x for x in O.rows(w)}
want={'v1':('dora_x','20250304 2015'),'v2':('dora_x','20241201'),'v3':('amy.tw','20250107'),'v4':('amy.tw','20250108 2130'),'v5':('dora_x','20230506'),'v6':('','20250101'),'v7':('','20250101'),'v10':('gone_u','20240202')}
for v,(u,d) in want.items():
    x=L[v]; g=datetime.fromtimestamp(x['w']).strftime('%Y%m%d'+(' %H%M' if x['h'] else '')); chk(f"{x['f']} → {u or '對不到'} {d}",(x['u'],g)==(u,d),(x['u'],g,x['how']))
chk('同名兩位：不亂猜',L['v6']['how']=='many'); chk('這邊已經有的認得出來',L['v1']['x']==7); chk('對不到的照名字分堆',L['v7']['g']==L['v8']['g']=='路人甲',(L['v7']['g'],L['v8']['g'])); chk('長度',L['v1']['d']==3723)
m=O.info(w)['sum']; chk('總數',(m['n'],m['hit'],m['dup'],m['p'])==(70,6,1,{'private':69,'unlisted':1}),m); chk('給畫面的資料沒有密碼類','OLD' not in json.dumps(O.info(w)) and 'AT"' not in json.dumps(O.info(w)))
puts=lambda:[u for m_,u in calls if m_=='PUT']; chk('讀清單沒有改任何影片',not puts())
mode['stuck']=('v3',); r,s=go('try'); T=O._jl(w,O.TRY,[]); chk('試最短的 3 部；草稿改不動的寫原因',len(T)==3 and T[0]['v']=='v3' and not T[0]['ok'] and 'invalidVideoMetadata' in T[0]['msg'] and T[1]['ok'] and T[1]['open'] and len(puts())==3,(T,s['msg'])); print(s['msg'])
r,s=go('back'); chk('改回私人',V['v10']['status']['privacyStatus']=='private' and s['msg']=='改回私人 2 部',s['msg'])
# V1.5.86 核對
import types
RO=['dora_x','amy.tw','lili88','lili99']
w.__dict__.update(_rv_grades=lambda:{'dora_x':{'g':'A'},'amy.tw':{'g':'S'}},_rv_gdefs=lambda:[{'k':'S'},{'k':'A'},{'k':'B'}],_roster_ids=lambda:RO,_paused=lambda:{'lili99':1},_cats=lambda:[],_cat_of=lambda:{},engine_status={}); mode.clear(); O.S(w).pop('plan',None)
P=lambda:O.plan(w); z=lambda k:next(x for x in P()['P'] if x['k']==k); D=lambda **k:O.do(w,'who',k)
p=P(); n=len(p['P']); tot=sum(c[1] for c in p['c'].values()); chk('一開始全部還沒核對、什麼都不做',p['c'][''][0]==n and p['n']==0 and O.queue(w)==[] and tot==70,p['c']); chk('可以一次並入的只有清單上對到的 2 位',p['sug']==2)
k=O.pick(w,'g:路人甲'); chk('核對頁：檔名、可以選的人',k['ok'] and len(k['L'])==4 and any('路人甲' in f for f in k['F'])); k=O.pick(w,'u:dora_x'); chk('對到的排第一個',k['L'][0]['u']=='dora_x' and k['L'][0]['s']==9); chk('封存的看得出來',next(x for x in k['L'] if x['u']=='lili99')['cat']=='封存')
b0=json.dumps(w.streamer_names); np0=len(puts())
chk('並入',D(k='g:路人甲',to='join',u='amy.tw')['ok'] and z('g:路人甲')['tn']=='艾咪Amy' and z('g:路人甲')['g']=='S'); chk('不在清單的人不給並入',not D(k='g:路人乙',to='join',u='nobody')['ok']); chk('新增要有名字',not D(k='g:路人乙',to='new',name='  ')['ok'] and D(k='g:路人乙',to='new',name=' 小 乙 ')['ok'] and z('g:路人乙')['tn']=='小 乙')
chk('排除',D(k='u:gone_u',to='out')['ok'] and z('u:gone_u')['st']=='out'); r=O.do(w,'whoall'); chk('一次並入',r['message']=='並入 2 位' and z('u:dora_x')['to']=='dora_x' and z('u:gone_u')['st']=='out',r)
q=O.queue(w); chk('同一位的兩堆排在一起、照日期新的先、S 先',[x['v'] for x in q[:4]]==['v4','v3','v8','v7'] and {x['to'] for x in q[:4]}=={'amy.tw'},[x['v'] for x in q[:6]]); chk('排除、重複、傳壞、這邊已經有的都不在裡面',not {'v10','v9','v1'}&{x['v'] for x in q} and len(q)==P()['n'],(len(q),P()['n']))
chk('並入以後才發現這邊已經有那一場：不做',(lambda:(O._have(w),D(k='g:路人甲',to='join',u='dora_x'),True)[2])()); O.do(w,'top',{'k':'u:dora_x'}); chk('排最前面',P()['P'][0]['to']=='dora_x'); D(k='g:路人甲',to=''); chk('改回還沒核對',z('g:路人甲')['st']=='' and P()['c'][''][0]>=1)
chk('亂傳的不收',not D(k='g:沒有這堆',to='out')['ok'] and not D(k='g:路人甲',to='kill')['ok'] and not O.pick(w,'x')['ok']); O.S(w).clear(); chk('重開還記得',O.plan.__call__ and (O.S(w).update(lk=threading.Lock(),run='',msg='',n=0,tot=0) or z('g:路人乙')['st']=='new'))
RR=O.rows(w); [RR.append(dict(next(r for r in RR if r['v']=='v7'),v=f'sim{i:08d}',g=g,w=0)) for i,g in enumerate(('路人甲✨','路人甲甲','完全不同','路'))]; D(k='g:路人甲',to=''); O.S(w).pop('plan',None); m=[x['k'] for x in O.like(w,'g:路人甲')]; chk('名字很像的列出來（路人乙不算、一個字的不算）',set(m)=={'g:路人甲✨','g:路人甲甲'},m); r=D(k='g:路人甲',to='out',also=['g:路人甲甲','g:路人乙','亂寫']); chk('勾的一起、已經核對過的不會被蓋掉',z('g:路人甲甲')['st']=='out' and z('g:路人甲✨')['st']=='' and z('g:路人乙')['st']=='new' and '2 堆' in r['message'],r)
chk('YouTube 影片、主播清單、上傳授權都沒動',len(puts())==np0 and json.dumps(w.streamer_names)==b0 and (R/'_DB_SSD/yt_token.json').read_bytes()==main0)
O.S(w)['rows']=[dict(v=f'{i:011d}',t='',f=f'n{i}.mp4',z=1,d=9000,p='private',s='processed',a='',u='',how='',w=i*1000,h=1,g=f'g{i%624}',x=0) for i in range(14100)]; O.S(w).pop('plan',None); a=time.time(); O.plan(w); t1=time.time()-a; O.S(w).pop('plan',None); a=time.time(); O.plan(w); chk('14,100 部、624 位：每按一次 0.3 秒內',time.time()-a<.3,(t1,time.time()-a)); print('第一次',round(t1,2),'之後',round(time.time()-a,2))
print('全部通過' if ok else '★ 有錯')
