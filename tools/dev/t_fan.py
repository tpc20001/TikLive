exec(open('/home/claude/hx2/load.py').read())
import json
W = object.__new__(app.MainWindow)
import types as _ty; app._stt_sub_path = lambda sid: _ty.SimpleNamespace(exists=lambda: True)
subs = [[500, 504, '你們生日幾號']]
cms = [(510, '大哥', '10/10', 'bigbro'), (700, '小美', '我172公分', 'mei')]
W._stt_sub = lambda sid, v='': {'segs': subs}
def db(sql, a=()):
    if 'FROM comments' in sql: return cms
    if 'SELECT id, username FROM sessions' in sql: return [(21, 'Abc')]
    if 'SELECT username, started_at' in sql: return [('Abc', '2026-12-05T21:00:00')]
    return []
W._web_db = db; W._jh_why_not = lambda: ''; W.streamer_names = {'Abc': '小A'}
W._yt_at = lambda sid, t: f'https://youtu.be/dQw4w9WgXcQ?t={int(t)}'
print(W._pf_work(only_u='Abc'))
F = W._pf_fan('BigBro'); print(json.dumps([(x['lab'], x['v'], x['hn'], x['start'], x['yt']) for x in F['items']], ensure_ascii=False))
d = json.load(open('/home/claude/hx2/fx_pf.json', encoding='utf-8')); d['GET /api/pc/fanprof'] = F; json.dump(d, open('/home/claude/hx2/fx_pf.json', 'w', encoding='utf-8'), ensure_ascii=False)
