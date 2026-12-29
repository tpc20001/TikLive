exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
subs = [[100, 104, '謝謝大家今天是我生日'], [3600 * 3, 3600 * 3 + 3, '明天我生日喔']]
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [('2026-12-05 22:30:00',)] if 'started_at' in sql else []
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], r[3])
subs[:] = [[100, 104, '今天是不是我生日'], [200, 204, '我今天生日']]
W._web_db = lambda sql, a=(): [('2026-12-06T01:30:00',)] if 'started_at' in sql else []
for r in W._pf_session(2, 'x'): print(r[0], r[1], r[2], r[3])
