# 1060 ↔ 真的幫手程式（同一套 app）用 HTTP 接起來；yt-dlp 是假的，AI 是假的
exec(open('/home/claude/hx2/load.py').read())
import json,threading,time,shutil,re,os
from pathlib import Path
BaseHTTPRequestHandler, ThreadingHTTPServer = _real_http_server.BaseHTTPRequestHandler, _real_http_server.ThreadingHTTPServer   # load.py 把 http.server 擋掉了（跟 EXE 一樣），測試自己的假伺服器用留下來的那一份
R=Path('/tmp/y50'); shutil.rmtree(R,ignore_errors=True); (R/'j').mkdir(parents=True); (R/'t').mkdir(); app.__dict__['PACKAGE_ROOT']=R
rs=time.sleep; app.time.sleep=lambda s: rs(min(s,0.05)); h=app._side_module('hlp2'); LOG=[]
y=R/'t/yt-dlp'; y.write_text('''#!/usr/bin/env python3
import sys,time
a=sys.argv; o=a[a.index('-o')+1].replace('%(ext)s','mp4'); v=a[-1][-11:]
open('/tmp/y50/args','a').write(' '.join(a[1:])+'\\n')
if v.startswith('BAD'): print('ERROR: [youtube] Sign in to confirm'); sys.exit(1)
for p in (10,50,100): print(f'[download]  {p}.0% of  900.00MiB at    1.00MiB/s ETA 00:10',flush=True); time.sleep(.05)
open(o,'wb').write(b'x'*20000)
'''); y.chmod(0o755); (R/'t/deno').write_text(''); (R/'t/deno').chmod(0o755)
# 幫手
A=object.__new__(app.MainWindow); A._hlp_role=lambda:True; A._hlp_jdir=lambda:R/'j'; A._ai_exe=lambda:Path('x'); A._experiment_ffmpeg=lambda:'/usr/bin/ffmpeg'; A._ytdlp_paths=lambda:(y,R/'t/deno'); A._hlp_joblog=lambda x:None; A._wd_log=LOG.append
SC=[]; SI={}
def scan(x,src,ff,win,auto,thumbs,dur): assert Path(src).exists(); SC.append((src,thumbs)); rs(.1); return {'dur':10,'kf':[],'th':{'3':''}}
A._hlp_ai_scan=scan; LAN=['192.168.1.9']; POST=[]
class H(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def go(s):
        b=s.rfile.read(int(s.headers.get('Content-Length') or 0)); p=s.path.split('/api/pc/')[1]; q=dict(re.findall(r'(\w+)=([^&]*)',p)); p=p.split('?')[0]; POST.append(p)
        if p=='helper/info': o={'ok':True,'stt':'stt/install' in SI,'gpu':'RTX' if 'stt/cuda' in SI else 'CPU','jh':True,'nm':'4080','role':'helper','ver':app.APP_VERSION,'lan':LAN,'jobs':[],'ai':{'ok':True,'have':True,'ver':'9.9.9'}}
        elif p=='helper/aiyt': o=h.yt_start(A,json.loads(b))
        elif p=='helper/stt': o=A._hlp_stat(q['id'])
        elif p in ('stt/install','stt/cuda'): SI[p]=1; o={'ok':True,'message':'開始'}
        else: o={'ok':True}
        b=json.dumps(o).encode(); s.send_response(200); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    do_GET=do_POST=go
v=ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=v.serve_forever,daemon=True).start()
# 1060
W=object.__new__(app.MainWindow); W._cfg={}; W._jh_log=W._wd_log=LOG.append; W._hlp_role=lambda:False; W._hlp_lan_ips=lambda:['192.168.1.5']; S={'lk':threading.RLock()}
W._jh_S=lambda:S; W._jh_cfg=lambda:{'on':True,'ai':True}; W._kvm_state=lambda:{}; W._jh_sgu=lambda:set(); W._noai=lambda:set(); W._jh_pz=lambda:set(); W._jh_sing_hold=lambda:None; W._hlp_jh_pending=lambda:False; W._jh_cands=lambda:[]
W._jh_ai_p=lambda s:R/f'ai{s}.json'; PUT=[]
def put(sid,nm,r,yt=None): PUT.append((sid,nm,yt['vid'],yt['ra'])); (R/f'ai{sid}.json').write_text('{}')
W._jh_ai_put=put; W._jh_ai_apply=lambda s,rescore=False:0; W._jh_ai_yt_items=lambda s,u:2; NF=[0]
def cands(local): NF[0]+=1; return [] if local else [(float(i),i,f'u{i}',[]) for i in range(9,0,-1)]
W._hlp_ai_cands=cands; bad=set([7]) ; allbad='bad' in sys.argv
W._yt_linkmap=lambda:{i:[(0.0,f"https://youtu.be/{'BAD' if (i in bad or allbad) else 'vid'}{i:08d}",1)]+([(3600.0,f'https://youtu.be/two{i:08d}',2)] if i%2 else []) for i in range(1,10)}
W._hlp_c={}; print(W._hlp_cfg_set({'h2':{'url':f'127.0.0.1:{v.server_port}/t','hpw':'p','mode':(sys.argv+['yt'])[1] if len(sys.argv)>1 and sys.argv[1]=='auto' else '','yr':'0'}}))
if 'far' in sys.argv: LAN[0]='10.0.0.7'
P=h.P(W); D=W.__dict__['_hlp2_st']
for k in range(40):
    h.tick(W); rs(.4)
    if not D.get('_y1') and not D.get('_y2') and k>3: break
rs(.5); print('做完',sorted({p[0] for p in PUT}),len(PUT),PUT[:3]); print(h.pub(W)['stat'],'far',h.pub(W)['far'],'claims',D['_claim']); print('留下的檔',list((R/'j').iterdir()),'cands',NF)
print(open('/tmp/y50/args').readline()[:420]); print([l for l in LOG if '沒成功' in l or '休息' in l][:5]); print('jh傳檔',P._hlp_cfg().get('jh'),P._hlp_why(), json.dumps(h.second(W),ensure_ascii=False)[:300])
print(h.yt_start(A,{'vid':'../../etc'}))
# 3060 那條（原本的 1060 線）也走同一套
PUT.clear(); W._hlp_c['url']=f'127.0.0.1:{v.server_port}/t'; W._hlp_c['pw']='p'
print('3060 線', W._hlp_ai_yt(8,'u8'), W._hlp_ai_yt(7,'u7'), PUT, {k:v for k,v in W.__dict__['_hlp_s'].items() if k.startswith('yt')}, h.yt_ok(W._hlp_s,7), h.yt_ok(W._hlp_s,8)); print(h.first(W))
