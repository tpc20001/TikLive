exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
subs = [[100, 104, '謝謝大家']]
cms = [(500 + i * 30, 'u%d' % i, ['主播生日快樂', '生日快樂', '寶貝生日快樂', '生日快樂！', '姊姊生日快樂', 'HBD'][i % 6]) for i in range(8)]
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [('2026-12-05 21:00:00',)] if 'started_at' in sql else [(x[0], x[1], x[2], x[1]) for x in cms] if 'comments' in sql else []
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], r[3], r[4].get('n'))
subs[:] = [[400, 404, '祝小明生日快樂']]
print('viewer bday:', [r[:3] for r in W._pf_session(1, 'x')])
