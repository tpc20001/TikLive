"""tlm_sing.exe：TikLive「🎤 唱歌實驗室」在 3060 上的工人（跟小幫手是分開的程式：小幫手關掉它照跑）。

  tlm_sing.exe agent <agent.json>   一直問 1060 有沒有工作；分析程式（singlab_core.py）由 1060 傳過來，用兩台共用的鑰匙驗證過才執行
  tlm_sing.exe info                 印版本、顯示卡
  tlm_sing.exe test <core.py>       打包時的自我測試

所以改分析方法只要更新 1060（熱更新），這支不用重新打包。改了這支才要把 VER 加一。
"""
VER = '1.0.0'
import base64, binascii, bisect, bz2, collections, contextlib, csv, ctypes, difflib, email, functools, gzip, hashlib, heapq, hmac, html, html.parser, http.client, http.cookiejar, io, itertools, json, lzma, math, os, platform, queue, random, re, secrets, shutil, signal, socket, sqlite3, ssl, statistics, string, struct, subprocess, sys, tarfile, tempfile, threading, time, traceback, types, unicodedata, urllib.error, urllib.parse, urllib.request, uuid, wave, xml.etree.ElementTree, zipfile, zlib   # noqa：傳過來的程式會用到，要一起打包
import numpy as np


def out(*a):
    try: print(*a, flush=True)
    except Exception: pass


def req(base, key, path, data=None, tmo=15, raw=False):
    h = {'X-Lab-Key': key, 'User-Agent': 'TikLive-Lab'}; b = None
    if data is not None: b = json.dumps(data).encode('utf-8'); h['Content-Type'] = 'application/json'
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(urllib.request.Request(base.rstrip('/') + '/api/pc/lab/w/' + path, data=b, headers=h, method='POST' if b is not None else 'GET'), timeout=tmo) as r: x = r.read()
    return x if raw else json.loads(x.decode('utf-8', 'replace') or '{}')


def load_core(src, sha):
    m = types.ModuleType('singlab_core'); m.__file__ = 'singlab_core.py'; sys.modules['singlab_core'] = m
    exec(compile(src, 'singlab_core.py', 'exec'), m.__dict__); m.SHA = sha; return m


def agent(p):
    cfgp = os.path.abspath(p); cfg = json.load(open(cfgp, encoding='utf-8')); data = cfg['data']; os.makedirs(data, exist_ok=True)
    lock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)                     # 只准開一個
    try: lock.bind(('127.0.0.1', int(cfg.get('lock') or 24861)))
    except OSError: out('已經有一個在跑了'); return 0
    out('TikLive 唱歌實驗室工人 V' + VER, '｜這個視窗可以縮小，不要關'); core = None; mt = os.path.getmtime(cfgp); said = ''
    while True:
        try:
            if os.path.getmtime(cfgp) != mt: mt = os.path.getmtime(cfgp); cfg = json.load(open(cfgp, encoding='utf-8')); data = cfg['data']; os.makedirs(data, exist_ok=True)
        except Exception: pass
        key = cfg['key']; hub = None; err = ''
        for h in cfg['hubs']:
            try: r = req(h, key, 'poll', {'v': '', 'rt': VER, 'sha': '', 'host': socket.gethostname(), 'st': {'idle': 1, 'boot': 1}}, tmo=8); hub = h; break
            except Exception as e: err = f'{h}：{e}'
        if hub is None:
            if err != said: out('連不到 1060，等它…', err); said = err
            time.sleep(5); continue
        said = ''
        try:
            if (r.get('cmd') or {}).get('op') == 'quit': return 0
            if core is None or core.SHA != r.get('core'):
                src = req(hub, key, 'core', tmo=60, raw=True); sha = hashlib.sha256(src).hexdigest()
                if sha != r.get('core') or not hmac.compare_digest(hmac.new(key.encode(), src, hashlib.sha256).hexdigest(), str(r.get('sig') or '')): raise RuntimeError('分析程式驗證不過，不執行')
                core = load_core(src, sha); out('分析程式', core.CORE_VER, sha[:8])
            H = core.Hub(hub, key); why = core.agent_main({'hub': H, 'cfg': cfg, 'data': data, 'sha': core.SHA, 'ver': VER, 'quit': lambda: False}); out('→', why)
            if why == 'quit': return 0
        except KeyboardInterrupt: return 0
        except Exception as e:
            out('出錯：', e)
            try:
                with open(os.path.join(data, 'agent.log'), 'a', encoding='utf-8') as f: f.write(time.strftime('%m-%d %H:%M:%S ') + traceback.format_exc() + '\n')
            except Exception: pass
            time.sleep(5)


def info():
    import onnxruntime as ort
    out(json.dumps({'ver': VER, 'ort': ort.__version__, 'prov': ort.get_available_providers(), 'py': sys.version.split()[0], 'np': np.__version__})); return 0


def test(p):
    import onnxruntime as ort
    m = load_core(open(p, 'rb').read(), 'test'); t = np.arange(16000 * 3) / 16000; x = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    F, C, en = m.pitch_track(x); assert abs(float(np.median(F[C > 0.8])) - 57) < 0.2, '音高不對'
    v, u = m.sustain(F, C, en); assert u.sum() > 0.6 * len(u), '長音沒認出來'
    assert len(m.FLOWS) >= 5 and all(m.flow_steps(f) for f in m.FLOWS); out('OK', m.CORE_VER, ort.get_available_providers()); return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        try: sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception: pass
    a = sys.argv[1:] or ['info']; sys.exit({'agent': lambda: agent(a[1]), 'info': info, 'test': lambda: test(a[1])}.get(a[0], info)() or 0)
