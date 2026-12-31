"""⚖ 每場平均要公平（V1.6.66，使用者 01/01 01:13）.

使用者：「只判讀 TikLive 有監控的數據的場次，像那種用手機錄的不要算進去，不監控的那種也不要算進來。」「C02 是我看到的，各種小工具裡可能還有遺漏，都一併去做調整。」

一場算不算數：
1. 編號 < 900 萬＝TikLive 自己監控到的（手機錄屏 P、舊 YouTube 帳號 Y、SortCut S 都是 900 萬以上，沒有禮物紀錄）.
2. 有收到留言、禮物或按讚（「不收集資料」、根本沒連上的，全部是 0，不能拿來除）.
3. 同一場直播斷線重連被拆成兩場（同一個房間編號）→ 只算一場.
影片大小、保存等級、清單這些不是平均的，照舊全部算.
"""
CAP = 9000000


def live(x):
    """網頁那份場次（dict）裡，TikLive 自己監控的."""
    try: return int(x.get('id') or 0) < CAP
    except Exception: return False


def counts(con):
    """每位主播可以拿來算平均的場次 → {帳號: 幾場}；第二個＝沒算進去的總共幾場."""
    N = {str(u): int(n or 0) for u, n in con.execute(
        "SELECT s.username, COUNT(DISTINCT CASE WHEN COALESCE(s.room_id,'')<>'' THEN s.room_id ELSE 'i'||s.id END) FROM sessions s WHERE s.id<? AND ("
        "EXISTS(SELECT 1 FROM comments c WHERE c.session_id=s.id) OR EXISTS(SELECT 1 FROM gifts g WHERE g.session_id=s.id) OR EXISTS(SELECT 1 FROM likes k WHERE k.session_id=s.id)) GROUP BY s.username", (CAP,))}
    return N, max(0, int(con.execute('SELECT COUNT(*) FROM sessions').fetchone()[0] or 0) - sum(N.values()))
