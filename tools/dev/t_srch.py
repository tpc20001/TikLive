exec(open('/home/claude/hx2/load.py').read())
M = object.__new__(app.MainWindow); M.streamer_names = {'amy': '巫娜Wuna'}
I = {'a': {'id':'a','k':'sing','u':'amy','sid':1,'t':10,'d':60,'song':'成都','made':2}, 'b': {'id':'b','k':'dance','u':'amy','sid':1,'t':200,'d':30,'made':1}, 'c': {'id':'c','k':'dance','u':'bob','sid':2,'t':0,'d':30,'hid':1}}
M._jh_load = lambda k, d=None: I if k == 'items' else {}
M._stt_sub = lambda sid: {'segs': [[205, 210, '今天去百貨公司看小熊維尼'], [12, 15, '讓我掉下眼淚的']]}
print([x['id'] for x in M._jh_search('成都')['items']], [ (x['id'], x['hit']) for x in M._jh_search('百貨')['items']], len(M._jh_search('巫娜')['items']), M._jh_search('bob')['items'])
