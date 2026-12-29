exec(open('/home/claude/hx2/load.py').read())
import json, time, os, sys, types, tempfile
from pathlib import Path
from urllib.parse import urlparse, parse_qs
H = object.__new__(app.MainWindow); M = object.__new__(app.MainWindow)
fw = Path(tempfile.mkdtemp()) / 'whisper.sh'; fw.write_text('#!/bin/sh\nexec python3 /home/claude/hx2/fakewhisper.py "$@"\n'); fw.chmod(0o755)
mp = Path(tempfile.mkdtemp()) / 'm.bin'; mp.write_bytes(b'x')
app._stt_exe = lambda: str(fw); app._stt_exe_cuda = lambda: str(fw); app._stt_model_path = lambda m: mp; app._stt_short = lambda p, dir_only=False: str(p)
H._stt_cfg = lambda: {'model': 'large', 'gpu': True, 'threads': 4, 'trad': True}; H._stt_gpu_name = lambda: 'RTX 3060'; H._wd_log = print
def fake_http(path, data=None, raw=None, timeout=20):
    u = urlparse('/' + path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; n = u.path.strip('/')
    if n == 'helper/info': return H._hlp_info()
    if n == 'helper/up': return H._hlp_up(q['id'], int(q['off']), int(q['size']), raw)
    if n == 'helper/start': return H._hlp_start(data['id'], data['size'])
    if n == 'helper/stt': return H._hlp_stat(q['id'])
    raise RuntimeError(n)
M._hlp_http = fake_http; M._wd_log = print
M.__dict__['_hlp_c'] = {'url': 'http://x:1/abc', 'stt': True}
print('ping', M._hlp_ping(fresh=True))
wav = Path(tempfile.mkdtemp()) / 'a.wav'; wav.write_bytes(os.urandom(40 << 20))
srt = wav.with_suffix('.srt'); ctx = {'sid': 5}; P = []
app.time.sleep = lambda s: None
ok = M._hlp_remote_stt(wav, srt, ctx, lambda p: P.append(round(p, 2)))
print('ok', ok, srt.read_text(encoding='utf-8') if srt.exists() else None, P[-3:], M.__dict__['_hlp_s'])
M.__dict__['_hlp_c'] = {'url': '', 'stt': True}; print('no url', M._hlp_remote_stt(wav, srt, ctx, lambda p: 0))
M.__dict__['_hlp_c'] = {'url': 'http://127.0.0.1:9/x/pc', 'stt': True, 'mac': '1C-87-2C-AB-CD-EF'}; print(M._hlp_base())
del M._hlp_http; M.__dict__.pop('_hlp_pc', None); print('real ping fail ->', M._hlp_ping(fresh=True), M.__dict__['_hlp_s'].get('last_err'))
print(M._hlp_wake())
print(M._hlp_cfg_set({'mac': 'zz'}))
