exec(open('/home/claude/hx2/load.py').read())
import json, time, tempfile, os
from pathlib import Path
M = object.__new__(app.MainWindow); M._wd_log = print
D = Path(tempfile.mkdtemp()); M._buddy_dir = lambda: D
(D/'handoff'/'TikLive').mkdir(parents=True)
(D/'handoff'/'TikLive'/'index.json').write_text(json.dumps({'items':[{'id':'03_open_cr','sha':'abc'},{'id':'02_buddy.md','sha':'def'},{'id':'09_x','sha':'zzz'}]}))
M._buddy_ack(); print(sorted(p.name for p in (D/'handoff'/'TikLive').glob('*.ack')), (D/'handoff'/'TikLive'/'03_open_cr.ack').read_text())
# launch_me
M._hlp_role = lambda: True
print(M._hlp_launch_me('Notepad'))
print(M._hlp_launch_me('ComfyRemote'))
(D/'ComfyRemote.launch.json').write_text(json.dumps({'proto':'buddy/1','app':'ComfyRemote','exe':'/bin/true','args':[],'cwd':'/tmp','pid':999999,'t':time.time()-900,'keep':True}))
M._buddy_alive = lambda pid: False
print(M._hlp_launch_me('ComfyRemote'))
# OPTIONS
class S:
    def __init__(s,h): s._hdr=h; s.out=b''
    def write(s,b): s.out+=b
    def flush(s): pass
    def disconnectFromHost(s): pass
s=S({'origin':'https://pc3060.tail0example.ts.net:7761'})
M._web_route(s,'OPTIONS','/api/pc/helper/launch',b''); print(s.out.decode()[:200])
s2=S({'origin':'https://evil.example.com'}); M._phone_send=lambda *a,**k: print('send',a[2] if len(a)>2 else '')
M._web_pw_set=lambda: True; M._web_session_ok=lambda sock: False; M._web_login_page=lambda: 'login'
M._web_route(s2,'OPTIONS','/api/pc/helper/launch',b''); print('evil cors?', getattr(s2,'_cors',None))
