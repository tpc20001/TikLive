# V1.5.61：LOG 裡隔離區那一行（把 mw_log.py 那一行原封不動拿出來跑）
exec(open('/home/claude/hx2/load.py').read())
import time, re
src = open('/home/claude/tiklive/app/mw_log.py', encoding='utf-8').read().split('\n')
i = [k for k, x in enumerate(src) if 'hd_, ho_ = self._dkf_hold()' in x][0]
blk = '\n'.join(x[16:] for x in src[i:i + 3])                                   # 三行：try／except／if … o.append
class W: pass
now = time.time(); G1 = 1e9
def run(hold, old, keep, mv_n=93, mv_f=120, mv_g=309.2, mv_c=0, dl_f=82.0, dl_g=267.8, boom=False):
    w = W(); w.__dict__['_dkf_keep'] = keep
    def dh():
        if boom: raise RuntimeError('x')
        return hold, old
    w._dkf_hold = dh; o = []
    exec(blk, {'time': time}, {'self': w, 'o': o, 'mv_n': mv_n, 'mv_f': mv_f, 'mv_g': mv_g, 'mv_c': mv_c, 'dl_f': dl_f, 'dl_g': dl_g})
    return o
a = run({'R:': 30 * G1, 'D:': 5 * G1}, now - 0.4 * 86400, (14, 113 * G1, 22)); print(a[0])
ok = '等著刪 22 個（35 GB，最舊放了 0.4 天）' in a[0] and '版權被擋故意留著 14 個（113 GB）' in a[0] and '移進去 93 場' in a[0] and '自動刪原檔 82 個（267.8 GB）' in a[0]
b = run({}, None, (0, 0, 0), mv_n=0, dl_f=0, dl_g=0); print(b[0]); ok &= '等著刪 0 個（0 GB）' in b[0] and '最舊' not in b[0]
c = run({}, None, None, boom=True); print(c); ok &= len(c) == 1 and '等著刪' not in c[0]            # 算不出來：照以前的寫法，不出錯
d = run({}, None, None, mv_n=0, dl_f=0, dl_g=0, boom=True); print(d); ok &= d == []                 # 什麼都沒有：跟以前一樣不寫
print('全部通過' if ok else '有失敗')
