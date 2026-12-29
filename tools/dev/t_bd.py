exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
subs = [[100, 104, '謝謝你們記得我的生日'], [110, 113, '對啊就是下禮拜'], [900, 904, '你們生日幾號'], [2000, 2004, '我生日快到了喔']]
cms = [(90, 'a', '10/10'), (95, 'b', '主播10/10生日快樂'), (98, 'c', '10月10號'), (905, 'd', '3/5'), (1990, 'e', '主播生日幾號'), (2010,'f','12/25嗎')]
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms] if 'comments' in sql else []
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], r[3], (r[4] or {}).get('who'))
