# 假的主視窗：只給 sched.py 用到的東西（純算法、HTTP 都用這個測）
import sys, time, threading, importlib.util, tempfile, types
sys.modules['http.server'] = None; sys.modules['socketserver'] = None    # EXE 裡沒有這兩個模組（V1.5.57 的教訓）：測試時也當作沒有，誰去 import 就會出錯
from pathlib import Path
PACKAGE_ROOT = Path(tempfile.mkdtemp()); APP_VERSION = '1.5.52'; _MODS = {}
def _app_closing(): return False
def _side_module(n):
    if n not in _MODS:
        sp = importlib.util.spec_from_file_location('tlm_' + n, f'/home/claude/tiklive/app/{n}.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); _MODS[n] = m
    return _MODS[n]
def _nvml_rows(): return None
def _merge_queue(): return {'active': None, 'waiting': []}
class Win:
    def __init__(s, role=False, nm='3060'):
        s.role = role; s.nm = nm; s.sysmon = types.SimpleNamespace(data={'cpu': 30.0, 'ram': 50.0, 'gpus': [{'use': 12.0}], 'disk_busy': {'C:': 12.0, 'R:': 85.0}}); s.logs = []; s._ts_dns = ''; s._ts_host = ''; s._ts_https = False; s.pw = 'abcd'
    def _hlp_role(s): return s.role
    def pc_role(s): return 'main'
    def _hlp_nm(s): return s.nm
    def _wd_log(s, t): s.logs.append(t)
    def _web_pw_set(s): return bool(s.pw)
    def _web_pw_check(s, p): return p == s.pw
    def _lan_ip(s): return '127.0.0.1'
    def _live_now(s): return {'t': 0, 'live': [1, 2, 3]}
    def _yt_state(s): return {'cur': {'sent': 30, 'size': 100}}
    def _stt_lanes(s): return {}
    def _jh_S(s): return {'busy': False}
    def _tailscale_refresh(s): pass
