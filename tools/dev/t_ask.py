exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
import types as _ty; app._stt_sub_path = lambda sid: _ty.SimpleNamespace(exists=lambda: True)
subs = [[100, 104, '我是巨蟹座的']]
cms = [(10, 'a', '主播幾歲'), (20, 'b', '妳幾歲'), (30, 'c', '主播什麼星座'), (40, 'd', '姊姊住哪'), (50, 'e', '主播住哪裡人')]
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms] if 'comments' in sql else ([(31, 'Q')] if 'FROM sessions' in sql else [])
W._jh_why_not = lambda: ''; W._web_sessions = lambda n=0, u='': []; W._sid_label = lambda s: str(s)
W._pf_work(only_u='Q'); print(W._pf_info('Q')['asked'])
