exec(open('/home/claude/hx2/load.py').read())
import json, time, tempfile, shutil
from pathlib import Path
R = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = R; (R / '_DB_SSD').mkdir()
W = object.__new__(app.MainWindow); W._cfg = {}; now = time.time(); TB = 1e12
HOLD = {'items': []}; W._yt_hold_load = lambda: HOLD; CFG = {'yt.hold_auto': True}; W.cfg = lambda k: CFG.get(k)
shutil_du = app.shutil.disk_usage
def hist(with_hold):
    # 5 天：每天錄 300 GB；其中 280 GB 進隔離區沒刪（12/19～12/24 的情況）
    L = []
    for i in range(0, 5 * 48 + 1):
        t = now - (5 * 86400) + i * 1800; d = i / 48
        L.append([int(t), int(4.15 * TB - 300e9 * d), int(12 * TB)] + ([int(280e9 * d)] if with_hold else []))
    return L
def run(L, hold_gb):
    (R / '_DB_SSD' / 'disk_fill.json').write_text(json.dumps({'R:': L})); W.__dict__.pop('_dk_eta_c', None)
    HOLD['items'] = [{'dst': 'R:\\hold\\a.mp4', 'size': int(hold_gb * 1e9), 't': now - 5 * 86400}] if hold_gb else []
    app.shutil.disk_usage = lambda p: type('U', (), {'free': L[-1][1], 'total': L[-1][2], 'used': L[-1][2] - L[-1][1]})()
    try: return W._dkf_eta()['R:']
    finally: app.shutil.disk_usage = shutil_du
a = run(hist(False), 0); print('以前的算法（沒看隔離區）：', a['days'], '天滿，每天', round(a['per_day'] / 1e9), 'GB')
b = run(hist(True), 1400); print('現在（隔離區 1.4 TB 等著刪）：', b['days'], '天滿，每天', round(b['per_day'] / 1e9), 'GB，隔離區', round(b['hold'] / 1e9), 'GB，顯示的剩餘', round(b['free'] / 1e12, 2), 'TB')
CFG['yt.hold_auto'] = False; c = run(hist(True), 1400); print('沒開自動刪（隔離區不會自己消失）→ 不當成空間：', W._dkf_hold()[0], c['hold'])
CFG['yt.hold_auto'] = True; LOG = []; AN = []; W._wd_log = LOG.append; W._anom = lambda *a: AN.append(a[0]); W.__dict__['_used_drives'] = []
HOLD['items'] = [{'dst': 'R:\\hold\\a.mp4', 'size': int(900e9), 't': now - 3 * 86400}]
W._dkf_warn = lambda: None; W._dkf_track_work(); W._dkf_track_work(); print('提醒：', AN, LOG)
HOLD['items'] = [{'dst': 'R:\\hold\\a.mp4', 'size': int(900e9), 't': now - 3600}]; AN.clear(); W._dkf_track_work(); print('一天內的不提醒：', AN)
