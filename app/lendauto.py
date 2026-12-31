"""🧳 C 槽快滿 → 自動借 D 槽放（V1.6.66，使用者 01/01 01:23）.

使用者：「有一顆硬碟是 D 槽，可以有 1 TB 讓你使用，平常會監看抖音那邊的，每個月增幅只有幾十 GB…C 槽如果快滿了（一百二十 G），那顆硬碟還沒準備好，我現在就直接讓你使用 D 槽。」
搬檔、核對大小才刪、慢慢搬、轉好再搬去影片庫，都是原本「借用空間」那一套；這裡只決定什麼時候自動開始借. 只碰自己建的 D:\\TikLiveMonitor_Buffer，D 槽別的檔案完全不動.
"""
import json, os, shutil, sys, time
from pathlib import Path

DRV = 'D:'; GB = 1024 ** 3
AT = 120; KEEP = 100 * GB; TOP = 1000e9                                        # C 剩不到 120 GB 開始；D 槽至少留 100 GB；最多用 1 TB


def G(win): return sys.modules[type(win.__dict__.get('_w') or win).__module__].__dict__
def _p(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'lend_auto.json'


def on(win):
    try: return json.loads(_p(win).read_text(encoding='utf-8')).get('on', True) is not False
    except Exception: return True


def sets(win, v):
    v = bool(v) and str(v) not in ('0', 'false'); p = _p(win); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp'); t.write_text(json.dumps({'on': v}), encoding='utf-8'); os.replace(t, p)
    return {'ok': True, 'message': f'C 槽剩不到 {AT} GB 就自動借 {DRV[0]} 槽放' if v else '關掉了：要借的時候自己按'}


def info(win): return {'on': on(win), 'at': AT, 'd': DRV[0]}


def tick(win):
    """_lend_tick（背景，每分鐘）."""
    d = win.__dict__; now = time.time()
    if win._hlp_role() or not win._ssd_root(): return
    cur = str(win._ovf_set_dir() or '')
    if cur.upper().startswith(DRV):                                             # 正在借：D 槽快不夠、已經放了 1 TB → 先不再放新的，裡面的照樣轉、搬走
        try: fr = shutil.disk_usage(DRV + '\\').free
        except OSError: return
        if fr < KEEP or float(win._ovf_st().get('i_b') or 0) > TOP: win._lend_stop(); d['_lend_st_t'] = 0; d['_lda_w'] = now; win._wd_log('借用空間：D 槽放到上限了，先不再放新的')
        return
    if cur or not on(win) or now - float(d.get('_lend_st_t') or 0) < 6 * 3600 or now - float(d.get('_lda_w') or 0) < 3600: return      # 你自己按停止：6 小時內不再自動借
    if not 0 < float(win._ssd_free() or 0) < AT * GB: return
    c = next((x for x in win._lend_info()['cand'] if x['d'] == DRV), None)
    if not c or c['free'] < KEEP + 50 * GB: d['_lda_w'] = now; win._wd_log('借用空間：C 槽快滿，想自動借 D 槽，但是' + ('D 槽不能借（找不到，或是程式自己在用的那顆）' if not c else 'D 槽剩太少')); return
    win._wd_log(f'借用空間：C 槽剩不到 {AT} GB，照使用者 01/01 說的自動借 D 槽'); win._lend_use(DRV)
