exec(open('/home/claude/hx2/load.py').read())
import json, os, time, hashlib
M = object.__new__(app.MainWindow); M._wd_log = print
class S:
    def __init__(s,d): s.d=d
    def value(s,k,dflt=None): return s.d.get(k,dflt)
M.ui_settings = S({})
_w=app.MainWindow._kvm_want
def kw(self):
    app.os.name='nt'
    try: return _w(self)
    finally: app.os.name='posix'
app.MainWindow._kvm_want=kw
M.__dict__['_hlp_c']={}; M.__dict__['_hlp_rl_v']=''
print('none', M._kvm_want())
M.__dict__['_hlp_c']={'url':'http://192.168.1.20:8765/abc/pc','pw':'p1'}; print('main', M._kvm_want())
M.__dict__['_hlp_rl_v']='helper'; print('helper nopw', M._kvm_want())
M.ui_settings=S({'web_pw':'s:'+hashlib.sha256(b's'+b'p1').hexdigest()}); print('helper', M._kvm_want()[0][0])
M.__dict__['_hlp_rl_v']=''
calls=[]
class FP:
    pid=4321
    def __init__(s,cmd,**k): calls.append((cmd,k['env'].get('TLM_KVM_SECRET'))); s.r=None
    def poll(s): return s.r
    def kill(s): s.r=-9; calls.append('kill')
app.subprocess.Popen=FP
app.threading.Thread=lambda *a,**k: type('T',(),{'start':lambda s:None})()
M._kvm_tick(); print(calls[-1]); M._kvm_tick(); print('no relaunch', len(calls))
print(json.loads((app.Path(app.PACKAGE_ROOT)/'_DB_SSD'/'kvm_cfg.json').read_text()))
M.__dict__['_hlp_c']['pw']='p2'; M._kvm_tick(); print(calls[-2:])
M.__dict__['_hlp_c']['kvm']=False; M._kvm_tick(); print(calls[-1], json.loads((app.Path(app.PACKAGE_ROOT)/'_DB_SSD'/'kvm_cfg.json').read_text()))
print(M._kvm_pub())
