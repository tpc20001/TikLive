exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
subs = [[100, 102, '我要去台中玩'], [200, 202, '我是台中人'], [300, 302, '我住在高雄'], [400, 402, '我老家在花蓮'], [500, 502, '我下禮拜去日本']]
W._stt_sub = lambda sid, v='': {'segs': subs}; W._web_db = lambda sql, a=(): []
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], r[3])
