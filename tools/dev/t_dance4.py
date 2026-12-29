exec(open('/home/claude/hx2/load.py').read())
import time
W = object.__new__(app.MainWindow)
W._cg2_level = lambda: 0; W._jh_scan_pause = lambda d: ''; W._jh_hdd_drv = lambda p: ''; W._jh_log = print
S = {'pz': ''}; W._jh_S = lambda: S
p = '/tmp/claude-0/-home-claude/436ebfff-7575-58db-b7b1-ca3f7a70cafd/scratchpad/all.mp4'
t0 = time.time(); R = W._jh_scan_file('ffmpeg', p, 0); print('scan', len(R), round(time.time() - t0, 1), 's')
T = []; B = []; SV = []
for ft, *bb in R: sv = bb.pop(); T.append(ft); B.append(list(bb)); SV.append(sv)
W._jh_pose(B, SV)
for i in range(0, len(T), 30): print(int(T[i]), 'pk', B[i][9], 'dv', B[i][10], 'M', round(sum(B[i][:8]) / 8, 1))
print(app.MainWindow._jh_dance_find(T, B, 1.0, 40, None))
print([round(sum(B[i][:8]) / 8, 1) for i in range(len(T)) if 125 < T[i] < 205][:40])
