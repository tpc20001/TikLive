exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
import types as _ty; app._stt_sub_path = lambda sid: _ty.SimpleNamespace(exists=lambda: True)
subs = [[100, 104, '我是巨蟹座的'], [16, 19, '祕密啦不告訴你'], [400, 404, '你猜啊']]
cms = [(10, 'a', '主播多高'), (390, 'b', '妳多高啊'), (30, 'c', '主播什麼星座')]
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms] if 'comments' in sql else ([(31, 'Q')] if 'FROM sessions' in sql else [])
W._jh_why_not = lambda: ''; W._web_sessions = lambda n=0, u='': []; W._sid_label = lambda s: str(s)
W._pf_work(only_u='Q'); import json; a = W._pf_info('Q')['asked']; print(json.dumps(a, ensure_ascii=False)[:600])
