# 兩台假幫手（真的 HTTP）：不重複做、4080 中途斷線 → 3060 接手、AI 補跑也分開
exec(open('/home/claude/hx2/load.py').read())
import json, threading, time, shutil, re, base64
from pathlib import Path
BaseHTTPRequestHandler, ThreadingHTTPServer = _real_http_server.BaseHTTPRequestHandler, _real_http_server.ThreadingHTTPServer   # load.py 把 http.server 擋掉了（跟 EXE 一樣），測試自己的假伺服器用留下來的那一份
R=Path('/tmp/two'); shutil.rmtree(R,ignore_errors=True); R.mkdir(); app.__dict__['PACKAGE_ROOT']=R
rs=time.sleep; app.time.sleep=lambda s: rs(min(s,0.02))
LOGS=[]; CALL={'A':[],'B':[]}; DEAD={'B':0}; UP={'A':0,'B':0}; PEER={}
def mk(n,gpu):
    J={}
    class H(BaseHTTPRequestHandler):
        def log_message(s,*a): pass
        def out(s,o): b=json.dumps(o).encode(); s.send_response(200); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
        def go(s):
            if DEAD.get(n) and len(CALL[n])>=DEAD[n]: s.connection.close(); return
            b=s.rfile.read(int(s.headers.get('Content-Length') or 0)); p=s.path.split('/api/pc/')[1]; q=dict(re.findall(r'(\w+)=([^&]*)',p)); p=p.split('?')[0]
            if s.headers.get('X-Pw')!='pw'+n: s.send_error(401); return
            if p=='helper/info': return s.out({'ok':True,'stt':False,'jh':True,'gpu':gpu,'ver':app.APP_VERSION,'now':time.time(),'role':'helper','jobs':[],'ai':{'ok':True,'have':True,'ver':'9.9.9'}})
            if p=='helper/up': UP[n]+=len(b); return s.out({'ok':True,'got':int(q['off'])+len(b)})
            if p=='helper/start': d=json.loads(b); CALL[n].append((d['kind'],int(d['sid']))); J[d['id']]=(d['kind'],time.time()); return s.out({'ok':True})
            if p=='helper/peer': PEER[n]=json.loads(b)['st']; return s.out({'ok':True})
            if p=='helper/stt':
                k,t=J.get(q['id'],('',0))
                if time.time()-t<.15: return s.out({'st':'run'})
                return s.out({'st':'done','ai':{'x':1},'res':[[1.0,5,5,5,5,5,'']]})
            s.out({'ok':True})
        do_GET=do_POST=go
    v=ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=v.serve_forever,daemon=True).start(); return v.server_port
pa,pb=mk('A','RTX 3060'),mk('B','RTX 4080'); W=object.__new__(app.MainWindow); D=W.__dict__; W._jh_log=W._wd_log=LOGS.append
W._sig=None; W._hlp_role=lambda:False; W._cfg={}
F={}; 
for i in range(1,41): p=R/f's{i}.mp4'; p.write_bytes(b'x'*3000); F[i]=p
JH=set(range(1,21)); AIDONE=set(); PUT=[]; FEAT=[]
W._jh_cands=lambda:[(i,f'u{i}','AD',0,0) for i in sorted(JH,reverse=True) if not (W._jh_d()/'feat'/f'{i}.json').exists()]
S={'lk':threading.RLock()}; W._jh_S=lambda:S; W._jh_d=lambda:R/'jh'; W._jh_cfg=lambda:{'on':True,'ai':True,'ai_yt':False}; W._jh_scan_pause=lambda d:''; W._jh_hdd_drv=lambda p:''; W._jh_sing_on=lambda u:False
W._hist_ranges=lambda s:[(0,100,F[int(s)].name,0)]; W._vb_index=lambda:{i:[str(p)] for i,p in F.items()}; W._experiment_ffmpeg=lambda:'x'; W._jh_pose=lambda *a:None; W._jh_sgu=lambda:set(); W._jh_sing_hold=lambda:None;
W._jh_ai_p=lambda s: R/f'ai{s}.json'
def put(sid,nm,r,yt=None): PUT.append(int(sid)); (R/f'ai{sid}.json').write_text('{}')
W._jh_ai_put=put; W._jh_ai_apply=lambda s,rescore=False:None; W._noai=lambda:set(); W._jh_pz=lambda:set(); W._jh_load=lambda k,d=None:{} ; W._stt_lanes=lambda:{}; W._kvm_state=lambda:{}
W._hlp_ai_cands=lambda local:[(0.,i,f'u{i}',[F[i]]) for i in range(21,41) if not (R/f'ai{i}.json').exists()] if local else []
W._hlp_jh_pending=lambda:False; W._jh_name=lambda u:u
h=app._side_module('hlp2')
W._hlp_c={}; W._hlp_cfg_set({'url':f'127.0.0.1:{pa}/tok','hpw':'pwA','stt':False})
print(W._hlp_cfg_set({'h2':{'url':f'http://127.0.0.1:{pa}/x'}}))
print(W._hlp_cfg_set({'h2':{'url':f'127.0.0.1:{pb}/tok2','hpw':'pwB','mode':'all'}}), 'pwB' in json.dumps(h.pub(W)))
print(h.test(W))
if len(sys.argv)>1: DEAD['B']=int(sys.argv[1])
# 3060 的 AI 線：用簡化版（真的那條有很多一次性整理），只測「讓給 4080」這條規則
def lane1():
    st=D.setdefault('_hlp_s',{})
    for r in W._hlp_ai_cands(True):
        sid=r[1]; st['ai_now']={'sid':sid}
        if h.took(W,sid) or W._jh_ai_p(sid).exists(): continue
        W._hlp_remote_ai(r[3],sid,r[2])
threading.Thread(target=lane1).start()
D['_hlp_al_run']=True
W._hlp_lane_tick(); h.tick(W)
for k in range(60):
    rs(.5)
    if k%4==0: W._hlp_lane_tick(); h.tick(W)
    if not W._jh_cands() and not W._hlp_ai_cands(True): break
rs(.5); allc=CALL['A']+CALL['B']
print('A',len(CALL['A']),'B',len(CALL['B']),'重複',sorted({c for c in allc if allc.count(c)>1}),'沒做',W._jh_cands(),len(W._hlp_ai_cands(True)))
print('claims',S.get('hclaim'),D['_hlp2_st']['_claim'],'flags',D.get('_hlp_jl_run'),{k:v for k,v in D['_hlp2_st'].items() if k.endswith('_run')}, 'peer',PEER.get('A',{}).get('as'),PEER.get('B',{}).get('as'))
print(h.pub(W)['stat']); print([l for l in LOGS if '沒成功' in l or '出錯' in l][:5]); print([l for l in LOGS if '4080' in l][:3])
