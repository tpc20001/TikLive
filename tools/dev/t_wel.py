exec(open('/home/claude/hx2/load.py').read())
import time
M = object.__new__(app.MainWindow); M._wd_log = print
class US(dict):
    def value(s, k, d=None): return s.get(k, d)
    def setValue(s, k, v): s[k] = v
M.ui_settings = US(); M.isVisible = lambda: True; M._hlp_role = lambda: False; M.rect = lambda: None
M._bg_then = lambda fn, cb: cb(fn())
M._hlp_base = lambda: 'http://x'; M._hlp_ping = lambda: {'ver': '1.4.50', 'ai': {'ver': '1.0.2', 'dev': 'DML'}, 'cap_eff': 80}
M._kvm_state = lambda: {}; M._kvm_alive = lambda s: False; M._hlp_cfg = lambda: {'kvm_idle': 180}
M._ytdlp_paths = lambda: (None, None); M._web_pw_set = lambda: True; M.cfg = lambda k: True
M.pc_role_name = lambda: '24/7'
M._wel_show('wel'); O = M._wel_o; print('cnt', O['cnt'], O['n'])
M._wel_say = lambda k, t, e=False: print('SAY', k, t, e)
M._wel_show('tools')
for k in O['sl']: print(k, getattr(O['sl'][k], '_t', None))
M._wel_close(); print('closed', '_wel_o' in M.__dict__)
