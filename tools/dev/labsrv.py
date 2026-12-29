import sys, json, os, socketserver, sqlite3, threading, time
sys.argv=['x']
exec(open('/home/claude/hx2/load.py').read())
from pathlib import Path
W = object.__new__(app.MainWindow); R='/home/claude/sl/hub'; os.makedirs(R,exist_ok=True); app.PACKAGE_ROOT=Path(R); app.__dict__['PACKAGE_ROOT']=Path(R)
MP4='/home/claude/sl/work/syn.mp4'; D=681
class E:
    def emit(s,f,*a): f(*a)
W._ui_call=E(); W.streamer_names={'amy':'小艾 Amy','bob':'阿寶'}; W._web_auth=lambda s,t:t=='tok'; W._web_pw_set=lambda:False
def db(q,a=()):
    c=sqlite3.connect(':memory:'); c.execute('create table sessions(id,username,started_at,ended_at)')
    c.executemany('insert into sessions values(?,?,?,?)',[(9001,'amy','2026-12-20T20:00:00','2026-12-20T20:11:21'),(9000,'amy','2026-12-18T20:00:00','2026-12-18T23:11:00'),(8000,'bob','2026-12-10T10:00:00','2026-12-10T12:00:00')]); return c.execute(q,a).fetchall()
W._web_db=db; W._vb_index=lambda *a,**k:{9001:[Path(MP4)],9000:[Path(MP4)]}; W._yt_linkmap=lambda:{8000:[(0.0,'https://youtu.be/abcdefghijk',1)]}
W._web_replay_files=lambda sid:(0,[{'path':Path(MP4),'kind':'video'}],[{'f':0,'start':0.0,'end':D,'off':0.0}]) if sid!=8000 else (0,[],[])
W._experiment_ffmpeg=lambda:'ffmpeg'; W._hlp_base=lambda:'http://x'; W._wd_log=lambda m:print('LOG',m,flush=True); W.cfg=lambda k:{'phone.port':8799}.get(k)
def hh(p,data=None,**k): print('HLP',p,data and {a:b for a,b in data.items() if a!='key'},flush=True); return {'ok':True,'message':'ok','inst':'','alive':False}
W._hlp_http=hh; W._web_send_file0=None
class Addr:
    def toString(s): return '127.0.0.1'
class Sock:
    def __init__(s,c): s.c=c; s.ev=threading.Event()
    def write(s,b): s.c.sendall(b); return len(b)
    def flush(s): pass
    def disconnectFromHost(s): s.ev.set()
    def peerAddress(s): return Addr()
def sendfile(sock,path,ct,**k):
    n=os.path.getsize(path); r=sock._hdr.get('range'); a,b=0,n-1; code='200 OK'; x=''
    if r: q=r.split('=')[1].split('-'); a=int(q[0]); b=int(q[1]) if q[1] else n-1; code='206 Partial Content'; x=f'Content-Range: bytes {a}-{b}/{n}\r\n'
    sock.write(f'HTTP/1.1 {code}\r\nContent-Type: {ct}\r\nContent-Length: {b-a+1}\r\nAccept-Ranges: bytes\r\n{x}Connection: close\r\n\r\n'.encode())
    with open(path,'rb') as f:
        f.seek(a); left=b-a+1
        while left>0:
            z=f.read(min(1<<18,left)); left-=len(z)
            try: sock.c.sendall(z)
            except OSError: break
    sock.ev.set()
W._web_send_file=sendfile
class H(socketserver.BaseRequestHandler):
    def handle(s):
        c=s.request; b=b''
        while b'\r\n\r\n' not in b:
            z=c.recv(65536)
            if not z: return
            b+=z
        h,body=b.split(b'\r\n\r\n',1); L=h.decode('latin-1').split('\r\n'); m,p,_=L[0].split(' '); hd={k.strip().lower():v.strip() for k,v in (x.split(':',1) for x in L[1:])}; n=int(hd.get('content-length',0))
        while len(body)<n: body+=c.recv(65536)
        k=Sock(c); k._hdr=hd
        if '/media/' in p: sendfile(k,MP4,'video/mp4'); return
        try: W._web_route(k,m,p,body); k.ev.wait(60)
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception: import traceback; traceback.print_exc()
class TS(socketserver.ThreadingMixIn,socketserver.TCPServer): daemon_threads=True; allow_reuse_address=True
print('ready',flush=True); TS(('127.0.0.1',8799),H).serve_forever()
