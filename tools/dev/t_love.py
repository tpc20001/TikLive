exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
subs = [[100, 102, '沒有啦'], [400, 402, '有啊']]
cms = [(95, 'a', '主播有男朋友嗎', 'a'), (395, 'b', '姊姊有女朋友嗎', 'b')]
W._stt_sub = lambda sid, v='': {'segs': subs}; W._web_db = lambda sql, a=(): cms
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], r[3])
