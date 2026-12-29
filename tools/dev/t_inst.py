exec(open('/home/claude/hx2/load.py').read())
import io, json, zipfile, tempfile, time, urllib.request, os
from pathlib import Path
D = Path(tempfile.mkdtemp(dir='/tmp/claude-0'))
M = object.__new__(app.MainWindow); M._wd_log = print; M._ai_dir = lambda: D
(D/'tlm_ai').mkdir(); (D/'tlm_ai'/'old.txt').write_text('old')
zb = io.BytesIO()
with zipfile.ZipFile(zb, 'w') as z: z.writestr('tlm_ai/tlm_ai', '#!/bin/sh\necho \'{"ver":"1.0.2","dev":"CPU","models":{"a":true}}\'\n')
ZB = zb.getvalue()
class R(io.BytesIO):
    def __enter__(s): return s
    def __exit__(s, *a): pass
def uo(rq, timeout=0):
    u = rq.full_url
    if 'matching-refs' in u: return R(json.dumps([{'ref': 'refs/tags/ai-v1.0.2'}]).encode())
    if 'releases/tags' in u: return R(json.dumps({'tag_name': 'ai-v1.0.2', 'assets': [{'name': 'TikLive_AI_V1.0.2.zip', 'browser_download_url': 'x://z', 'size': len(ZB)}]}).encode())
    return R(ZB)
urllib.request.urlopen = uo
_oe = M._ai_exe
def ex():
    p = D/'tlm_ai'/'tlm_ai'
    if p.exists(): os.chmod(p, 0o755); return p
M._ai_exe = ex
print(M._ai_install()); time.sleep(3); print(M._ai_st()); print(sorted(x.name for x in D.iterdir()), sorted(x.name for x in (D/'tlm_ai').iterdir()))
