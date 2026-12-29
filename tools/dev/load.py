import sys, os, types, tempfile
import http.server as _real_http_server, socketserver as _real_socketserver    # 測試自己要開假伺服器時用這兩個名字
sys.modules['http.server'] = None; sys.modules['socketserver'] = None    # EXE 裡沒有這兩個模組（V1.5.57 的教訓）：測試時也當作沒有
sys.path.insert(0, '/home/claude/hx2'); import stub
APP = os.environ.get('TK_APP', '/home/claude/tiklive/app')
sys.path.insert(0, APP); os.chdir(tempfile.mkdtemp())
import importlib.util
spec = importlib.util.spec_from_file_location('app', APP + '/app.py'); app = importlib.util.module_from_spec(spec); sys.modules['app'] = app
spec.loader.exec_module(app)
print('loaded', app.APP_VERSION, hasattr(app, 'MainWindow'))
class _QA:
    _i = types.SimpleNamespace()
    @staticmethod
    def instance(): return _QA._i
app.QApplication = _QA
