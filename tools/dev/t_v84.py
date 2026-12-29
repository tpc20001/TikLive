exec(open('/home/claude/hx2/load.py').read())
import json,time,tempfile,threading,urllib.parse,base64
from pathlib import Path
from datetime import datetime
O=app._side_module('oldyt'); R=Path(tempfile.mkdtemp()); app.PACKAGE_ROOT=str(R); (R/'_DB_SSD').mkdir(); app._app_closing=lambda:False; ok=True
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
w.__dict__.update(streamer_names=nm,_web_db=db,_hlp_role=lambda:False,_wd_log=lambda m:None)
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
# V1.5.84 排順序
w.__dict__.update(_rv_grades=lambda:{'dora_x':{'g':'A'},'amy.tw':{'g':'S'}},_rv_gdefs=lambda:[{'k':'S'},{'k':'A'},{'k':'B'}]); mode.clear(); O.S(w).pop('plan',None)
if O.rows(w)==[]: O.do(w,'read'); fin()
p=O.plan(w); ks=[z['k'] for z in p['P']]; chk('順序：S → A → 不在清單的 → 對不到（多的先）',ks[:4]==['u:amy.tw','u:dora_x','u:gone_u','g:路人乙'],ks)
chk('已經有的、傳壞的不排',p['no']=={'have':1,'bad':1,'twice':32} and p['n']==36,(p['n'],p['no']))
O.do(w,'top',{'k':'g:路人甲'}); O.do(w,'top',{'k':'u:gone_u'}); O.do(w,'skip',{'k':'g:路人乙'}); p=O.plan(w); chk('排最前面、先不做',[z['k'] for z in p['P']][:2]==['u:gone_u','g:路人甲'] and p['P'][-1]['skip'] and p['n']==8,p['n'])
q=[r['v'] for r in O.queue(w)]; chk('一部一部：照人、同一位新的先',q[0]=='v10' and q[1:3]==['v8','v7'] and q[3:5]==['v4','v3'] and not any(v[0]=='z' for v in q),q)
O.do(w,'norm',{'k':'g:路人乙'}); chk('改回來',O.plan(w)['n']==36); chk('亂傳的不收',not O.do(w,'top',{'k':'zzz'})['ok'] and not O.do(w,'try1',{'v':'../x'})['ok'])
n0=len(puts()); V['abcdefghijk']=json.loads(json.dumps(V['v8'])); V['abcdefghijk']['id']='abcdefghijk'; O.rows(w).append(dict(next(r for r in O.rows(w) if r['v']=='v8'),v='abcdefghijk',p='private')); O.do(w,'try1',{'v':'abcdefghijk'}); fin(); chk('自己挑一部試：只動那一部',V['abcdefghijk']['status']['privacyStatus']=='unlisted' and len(puts())==n0+1)
chk('現在上傳的授權檔沒被動過',(R/'_DB_SSD/yt_token.json').read_bytes()==main0)
import random
O.S(w)['rows']=[dict(v=f'{i:011d}',t='',f=f'n{i}.mp4',z=1,d=9000,p='private',s='processed',a='',u='',how='',w=i,h=0,g=f'g{i%430}',x=0) for i in range(14100)]; O.S(w).pop('plan',None); a=time.time(); O.queue(w); chk('14,100 部排一次很快',time.time()-a<1.5,time.time()-a)
print('全部通過' if ok else '★ 有錯')
