exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
W.__dict__['_hlp_j'] = {'j1': {'st': 'wait', 'sid': '123', 'kind': 'jh'}}
print(W._hlp_cancel('j1', back=True), W.__dict__['_hlp_j']['j1'].get('msg'))
print(W._hlp_peer_in({'st': {}})['back'])
