exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
d = {'mark': {'b': 'no'}, 'man': {}, 'f': [{'id': 'a', 'c': 'star', 'v': '巨蟹座', 'how': 'self', 'sid': 5, 't': 300}, {'id': 'b', 'c': 'home', 'v': '台中', 'how': 'qa', 'sid': 5, 't': 100}, {'id': 'c', 'c': 'age', 'v': '25 歲', 'how': 'qa', 'sid': 5, 't': 50, 'y': '2025'}, {'id': 'e', 'c': 'age', 'v': '20 歲', 'how': 'fan', 'sid': 5, 't': 60}, {'id': 'f', 'c': 'star', 'v': 'x', 'how': 'self', 'sid': 6, 't': 1}], 'done': {'5': 16}}
W._pf_load = lambda u: d
import types; W._pf_path = lambda u: types.SimpleNamespace(exists=lambda: True)
print(W._pf_sid('abc', '5'))
