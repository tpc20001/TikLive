exec(open('/home/claude/hx2/load.py').read())
import types, time
W = object.__new__(app.MainWindow)
L = []
W.hero_user = types.SimpleNamespace(setText=lambda t: L.append(('t', t)), setToolTip=lambda t: L.append(('tip', t)))
W.streamer_names = {'abc': '小A'}; W._pf_quick = lambda u: [['♋ 星座', '巨蟹座', 2, 0], ['📏 身高', '162 cm', 2, 0]]
W._ui_call = types.SimpleNamespace(emit=lambda f: f()); W._pf_news1 = lambda u: {'v': '下禮拜要去日本', 'start': '2026-12-05 21:00'}
W._set_hero_identity('abc'); time.sleep(0.3); print(L)
