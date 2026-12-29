exec(open('/home/claude/hx2/load.py').read())
import json, hashlib
W = object.__new__(app.MainWindow)
import types as _ty; app._stt_sub_path = lambda sid: _ty.SimpleNamespace(exists=lambda: True)
subs = [[100, 104, '我是巨蟹座的'], [110, 113, '你們什麼星座'], [300, 303, '一百六十二啦'], [500, 504, '你們生日幾號'], [900, 903, '我住在台中'], [1200, 1203, '我今年二十五歲']]
cms = [(112, '阿明', '我天蠍座'), (290, '小華', '主播妳身高多少'), (510, '大哥', '10/10'), (515, '阿明', '我3月5號'), (700, '小美', '我172公分')]
W._stt_sub = lambda sid, v='': {'segs': subs}
rows_s = [(11, 'Abc'), (12, 'Abc')]
def db(sql, a=()):
    if 'FROM comments' in sql: return [(x[0], x[1], x[2], x[1]) for x in cms]
    if 'FROM sessions' in sql: return rows_s
    return []
W._web_db = db; W._jh_why_not = lambda: ''; W.cfg = lambda k: None
W._web_sessions = lambda n=0, u='': [{'id': 11, 'start': '2026-12-05 21:00:00', 'ts': __import__('time').time()}, {'id': 12, 'start': '2026-12-04 20:00:00', 'ts': __import__('time').time()}]
W._sid_label = lambda s: f'第 {s} 場'
W._yt_at = lambda sid, t: f'https://youtu.be/dQw4w9WgXcQ?t={int(t)}' if sid == 11 else ''
W._hist_ranges = lambda sid: [(0.0, 5000.0, 'a.mp4', 3.0)]
W._vb_index = lambda: {12: ['/x/a.mp4']}
n = W._pf_work(only_u='Abc'); print('worked', n)
I = W._pf_info('Abc')
print(json.dumps({k: I[k] for k in ('done', 'sessions', 'subs')}), [(c['c'], [(v['v'], v['ss']) for v in c['vals']]) for c in I['cats']], [(f['who'], [(x['c'], x['v']) for x in f['items']]) for f in I['fans']])
print('ev0', json.dumps(I['cats'][0]['vals'][0]['ev'][0], ensure_ascii=False)[:400])
fid = I['cats'][0]['vals'][0]['ev'][0]['id']; W._pf_mark('Abc', fid, 'no'); print('after no', [(c['c'], len(c['vals'])) for c in W._pf_info('Abc')['cats']][:2])
W._pf_man('Abc', 'star', '獅子座'); print('man', W._pf_info('Abc')['cats'][0]['man'])
W._pf_mark('Abc', fid, ''); W._pf_man('Abc', 'star', '')
json.dump({'GET /api/pc/hostprof': W._pf_info('Abc'), 'GET /api/pc/host': {'ok': True, 'u': 'Abc', 'name': '小A', 'pri': False, 'live': False, 'mon': True, 'cal': {}, 'notes': [], 'n_all': 2, 'n14': 2, 'h14': 3, 'n60': 2, 'h60': 3, 'pct14': 90, 'hm': [[0]*24 for _ in range(7)], 'next': None, 'top': [], 'lv': {'1': 2}, 'phone': 0, 'yt': {}, 'gb': 1.2, 'last': []},
           'GET /api/pc/hostgift': {'ok': True, 'wk': [], 'top': [], 'tot': 0}, 'POST /api/pc/hostprof/mark': {'ok': True}}, open('/home/claude/hx2/fx_pf.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('quick', W._pf_quick('Abc'))
W._web_db = lambda sql, a=(): [('大哥', 5000), ('阿明', 120)] if 'FROM gifts' in sql else db(sql, a)
W.__dict__.pop('_pf_fd', None)
print('fans', [(f['who'], f['dia']) for f in W._pf_info('Abc')['fans']])
I = W._pf_info('Abc'); v = I['cats'][0]['vals'][0]; W._pf_mark('Abc', v['ids'], 'no'); print('bulk', [c['c'] for c in W._pf_info('Abc')['cats']]); W._pf_mark('Abc', v['ids'], '')
