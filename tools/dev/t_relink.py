exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, os
from pathlib import Path
W = object.__new__(app.MainWindow)
T = Path(tempfile.mkdtemp()); jd = T / 'ALL_JSON'; (jd / '_整理紀錄').mkdir(parents=True)
orig = T / 'TikLive_精華' / 'a_@a' / '20261201-2000_#1' / 'dance_1.mp4'; moved = T / 'E01' / 'a_20261201.mp4'; moved.parent.mkdir(parents=True); moved.write_bytes(b'x' * 100)
gone = T / 'TikLive_精華' / 'b' / 'g.mp4'
(jd / '_整理紀錄' / '整理_1.json').write_text(json.dumps({'steps': [{'moves': [[str(orig), str(moved)], [str(T / 'other.mp4'), str(T / 'E01/o.mp4')]]}]}), encoding='utf-8')
I = {'x1': {'id': 'x1', 'f': str(orig)}, 'x2': {'id': 'x2', 'f': str(gone)}}
W._lib_json_dirs = lambda: [jd]; W._jh_load = lambda k, d: I; W._jh_save = lambda k: None
print('path before', W._jh_path('x1'))
print(W._jh_relink(), orig.is_file(), moved.exists(), W._jh_path('x1'))
