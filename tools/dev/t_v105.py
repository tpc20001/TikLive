# V1.6.17 D15 核對：H 級找得到、並入得了；小圖（私人影片用舊帳號問、S 開頭跟 3060 要）
s=open('/home/claude/hx2/t_v93.py',encoding='utf-8').read().split("nd=OY.nodate(M)")[0]
exec(s)
import tempfile,hashlib; from pathlib import Path
R=[]
for i,(nm,n) in enumerate((('淚海姐姐',5),('淚海',3),('淚海小號',2),('公主',4))): R+=[dict(row('p%d%09d'%(i,j),'',d=3600,f=f'{nm}_2025010{j+1}_200000'),u='',g=nm,w=b0+i*1e7+j*86400,z=100*i+j,p='private' if j else 'unlisted') for j in range(n)]
rs[:]=R; setl(); OY.S(M)['have']=(time.time(),{}); PV.update({r['v']:'private' for r in rs}); M.__dict__['_roster_ids']=lambda:['amy']; M.__dict__['_hlp_role']=lambda:False
P={z['name']:z for z in OY.plan(M)['P']}; chk('四堆',{n:z['all'] for n,z in P.items()}=={'淚海姐姐':5,'淚海':3,'淚海小號':2,'公主':4},P)
r=OY.pick(M,P['淚海']['k']); chk('還沒新增過：沒有 H 級',not [x for x in r['L'] if x['g']=='H'])
OY.who_set(M,{'k':P['淚海姐姐']['k'],'to':'new','name':'淚海'}); h=OY.hid(M,'淚海'); r=OY.pick(M,P['淚海小號']['k']); H=[x for x in r['L'] if x['g']=='H']; chk('新增過的：H 級找得到、寫幾堆幾部',len(H)==1 and H[0]['u']==h and H[0]['name']=='淚海' and '1 堆 5 部' in H[0]['nt'],H); chk('名字像的排得上最像的',H[0]['s']>0,H)
x=OY.who_set(M,{'k':P['淚海小號']['k'],'to':'join','u':h}); Z={z['name']:z for z in OY.plan(M)['P']}; chk('點 H 級那位＝並進去、同一個帳號',x['ok'] and 'H 級' in x['message'] and Z['淚海小號']['to']==h==Z['淚海姐姐']['to'] and Z['淚海小號']['st']=='new' and Z['淚海小號']['g']=='H',(x,Z['淚海小號']))
Q_=OY.queue(M); chk('排的時候算同一位',{q['to'] for q in Q_}=={h} and len(Q_)==7,(len(Q_),{q['to'] for q in Q_})); H=OY.hlist(M); chk('兩堆加起來',H[h]==['淚海',2,7],H)
r=OY.pick(M,P['淚海']['k']); chk('數字跟著變','2 堆 7 部' in next(x for x in r['L'] if x['u']==h)['nt']); chk('亂給的帳號不收',not OY.who_set(M,{'k':P['公主']['k'],'to':'join','u':'h_00000000'})['ok'] and not OY.who_set(M,{'k':P['公主']['k'],'to':'join','u':'nobody'})['ok'])
OR.load(M)['hs']={OY.hid(M,'朵拉'):'朵拉','h_deadbeef':'改過名'}; chk('以前做完的 H 級也列、對不上名字的不列',OY.hid(M,'朵拉') in OY.hlist(M) and 'h_deadbeef' not in OY.hlist(M)); x=OY.who_set(M,{'k':P['公主']['k'],'to':'join','u':OY.hid(M,'朵拉'),'also':[P['淚海']['k']]}); Z={z['name']:z for z in OY.plan(M)['P']}; chk('連勾的一起',x['ok'] and Z['公主']['tn']==Z['淚海']['tn']=='朵拉',Z)
OY.who_set(M,{'k':P['公主']['k'],'to':'join','u':'amy'}) if 'amy' in M._roster_ids() else 0; chk('並入監控中的照舊',{z['name']:z for z in OY.plan(M)['P']}['公主']['to']=='amy')
r=OY.pick(M,P['淚海姐姐']['k']); chk('小圖：看得到的先挑、最多 6 張、不重複',r['V'][0]=='p0000000000' and len(r['V'])==len(set(r['V']))==5,r['V'])
# 小圖
TH=SM('oldth'); T=Path(tempfile.mkdtemp()); OR.G(M)['PACKAGE_ROOT']=T; J=b'\xff\xd8\xff'+b'x'*3000; AP=[]; GT=[]; OY.api=lambda w,m,p,q,b=None:(AP.append(q['id'].split(',')),{'items':[{'id':v,'snippet':{'thumbnails':{'medium':{'url':('http://evil/' if v.endswith('66') else 'https://i9.ytimg.com/vi/')+v}}}} for v in q['id'].split(',') if not v.endswith('77')]})[1]
def yh(m,u,b=None,h=None,t=0): GT.append((u,h)); return (404,{},J) if u.endswith('88') else (200,{},J)
M.__dict__['_yt_http']=yh; TH.time.sleep=lambda s:_s(.05) if False else _s(min(s,.3)); V=['th%09d'%i for i in range(100,170)]+['th000000%03d'%i for i in (66,77,88)]; OUT={}
ts=[threading.Thread(target=lambda v=v:OUT.update({v:TH.get(M,v)})) for v in V]; [t.start() for t in ts]; [t.join(30) for t in ts]
good=[v for v in V if OUT[v]]; chk('一起要 73 張：併成幾次問',len(good)==69 and len(AP)<=4 and max(len(a) for a in AP)<=50,(len(good),[len(a) for a in AP])); chk('沒給、灰色的、怪網址 → 沒有圖',not OUT[V[-1]] and not OUT[V[-2]] and not OUT[V[-3]] and not any('evil' in u for u,_ in GT)); chk('抓圖不帶帳號的鑰匙',not any(h for _,h in GT)); n=len(GT); TH.get(M,V[0]); TH.get(M,V[-1]); chk('抓過的、拿不到的不會再問',len(GT)==n)
import subprocess; f=T/'S.mp4'; subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc=s=360x640:d=6:r=10','-pix_fmt','yuv420p',str(f)],check=True); M.__dict__['_experiment_ffmpeg']=lambda:'ffmpeg'; TH2=TH.frame(M,f,6); SC=SM('oldsc'); HT=[]
M.__dict__['_hlp_http']=lambda path,data=None,raw=None,timeout=0:(HT.append((path,data)),TH2)[1]; p=TH.get(M,'S~123456789'); chk('S 開頭：3060 從原檔抓一格',p and p.read_bytes()[:3]==b'\xff\xd8\xff' and HT==[('helper/oldget',{'op':'scth','vid':'S~123456789'})],HT); TH.get(M,'S~123456789'); chk('存起來不再抓',len(HT)==1)
z=SC.jid('S~123456789'); M.__dict__['_oldsc_ix']={'root':'x','m':{'S~123456789':{'p':str(f),'z':f.stat().st_size,'d':6,'k':'a'}}}; M.__dict__['_hlp_role']=lambda:True; chk('3060 那邊接得到這個指令',OR.h_do(M,{'op':'scth','vid':'S~123456789'}).get('ok') and not OR.h_do(M,{'op':'scth','vid':'S~999999999'}).get('ok'))
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
