exec(open('/home/claude/hx2/load.py').read())
import base64, struct, tempfile
from pathlib import Path
M = object.__new__(app.MainWindow); M.streamer_names = {}
d = Path(tempfile.mkdtemp(dir='/tmp/claude-0')); M._jh_d = lambda: d
v=[0.0]*512; v[0]=1
def b(x): return base64.b64encode(struct.pack('<512e',*x)).decode()
e1=[0.0]*512; e1[0]=0.9; e2=[0.0]*512; e2[1]=1
M._jh_brn = {'a': {'t': [0, 2], 'E': [b(e2), b(e1)]}, 'b': {'t': [0], 'E': [b(e2)]}}
M._hlp_base = lambda: 'x'; M._hlp_http = lambda p, data=None, timeout=0: {'ok': True, 'v': b(v)}
print(M._jh_brain_sim('白衣服'))
I = {'a': {'id':'a','k':'dance','u':'amy','sid':1,'t':0,'d':10,'made':1}, 'b': {'id':'b','k':'dance','u':'bob','sid':2,'t':0,'d':10,'made':2}}
M._jh_load = lambda k, dd=None: I if k == 'items' else {}; M._stt_sub = lambda sid: {'segs': []}
r = M._jh_search('白衣服'); print([(x['id'], x['hit']) for x in r['items']], r['brain'])
print(len(M._jh_brain_todo()))
