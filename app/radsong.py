"""📻 背景電台「只聽歌曲」（V1.6.13）.

使用者 12/26 17:2x：「加一個打勾：只聽歌曲，自己跳過中間聊天的部分；未知歌曲也跳過，那些理論上都是不完整的」.
歌是精彩那邊唱歌卡片認出來的（k=sing、有歌名、不是未知、沒被按 👎／藏起來／刪掉）；時間是開播後第幾秒，換成錄音檔的秒數（跟跳過 PK 同一種算法）.
只讀，不改任何資料.
V1.6.28「只聽一首」：one＝唱歌剪輯那邊整理好的歌（簡繁、Live 都算同一首）→ 只回那一首的時間.
"""
import sys
from datetime import datetime


def get(win, sids, one=''):
    """→ {'ok', 'sg': {場次: {'r': [[開始, 結束, 歌名]…]（錄音檔的秒數）, 'n': 幾首, 'unk': 跳過幾段（未知、👎）, 'tot': 歌一共幾秒}}}."""
    try: L = [int(x) for x in str(sids or '').split(',') if x.strip().isdigit()][:400]
    except Exception: L = []
    out = {}
    if not L: return {'ok': True, 'sg': out}
    W = set(L); by = {}; nk = None
    if one: sc = sys.modules[type(win).__module__].__dict__['_side_module']('songcut'); nk = {str(x['id']) for T in (sc._all(win) or {}).values() for k, z in T.items() if k == one for x in z['L']}
    for it in list((win._jh_load('items', {}) or {}).values()):
        try:
            if it.get('k') != 'sing' or it.get('del') or it.get('hid') or nk is not None and str(it.get('id')) not in nk: continue
            s = int(it.get('sid') or 0)
            if s in W: by.setdefault(s, []).append(it)
        except Exception: continue
    info = {}
    for i in range(0, len(L), 200):
        part = L[i:i + 200]
        try:
            for sid, lse, st in win._web_db(f'SELECT id, live_start_epoch, started_at FROM sessions WHERE id IN ({",".join("?" * len(part))})', tuple(part)) or []: info[int(sid)] = (lse, st)
        except Exception: pass
    for sid in L:
        off = 0.0
        try:
            lse, st = info.get(sid, (None, None))
            if lse and st: off = max(0.0, datetime.fromisoformat(str(st).replace('T', ' ')[:19]).timestamp() - float(lse))
        except Exception: off = 0.0
        R = []; unk = 0
        for it in sorted(by.get(sid) or [], key=lambda x: float(x.get('t') or 0)):
            try:
                nm = str(it.get('song') or '').strip(); t = float(it.get('t') or 0); d = float(it.get('d') or 0)
                if it.get('unk') or not nm or int(it.get('fb') or 0) < 0: unk += 1; continue
            except Exception: continue
            a = t - off - 1.0; b = t + d - off + 0.5                              # 前面多留 1 秒，第一個字不會被切掉
            if b <= 1 or d < 8: continue
            a = max(0.0, a)
            if R and a < R[-1][1]:                                              # 跟前一首疊到：接在前一首後面；剩不到 5 秒就併進去
                if b - R[-1][1] < 5: R[-1][1] = max(R[-1][1], round(b, 1)); continue
                a = R[-1][1]
            R.append([round(a, 1), round(b, 1), nm[:60]])
        out[sid] = {'r': R, 'n': len(R), 'unk': unk, 'tot': round(sum(x[1] - x[0] for x in R))}
    return {'ok': True, 'sg': out}
