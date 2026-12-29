exec(open('/home/claude/hx2/load.py').read())
import tempfile
from pathlib import Path
W = object.__new__(app.MainWindow)
p = '/tmp/claude-0/-home-claude/436ebfff-7575-58db-b7b1-ca3f7a70cafd/scratchpad/all.mp4'
W._cg2_level = lambda: 0; W._jh_scan_pause = lambda d: ''; W._jh_hdd_drv = lambda p: ''; W._jh_log = print
S = {'pz': ''}; W._jh_S = lambda: S; d = Path(tempfile.mkdtemp()); W._jh_d = lambda: d
W._hist_ranges = lambda sid: [(0, 550, 'all.mp4', 0)]; W._vb_index = lambda: {5: [p]}; W._jh_why_not = lambda: ''; W._experiment_ffmpeg = lambda: 'ffmpeg'
F = W._jh_feat(5, 'x', 0); print(F['v'], len(F['b'][0]))
print(app.MainWindow._jh_dance_find(F['t'], F['b'], 1.0, 40, [[150, 155, '啦啦啦']]))
F2 = W._jh_feat(5, 'x', 0); print('cached', F2 is not None and F2['v'])
