"""V1.6.46 共用規則 8（使用者 12/28）：Windows 要關機、登出時自己收工. 起因：3060 每次關機都跳「PowerShell 應用程式錯誤 0xc0000142」——
Windows 正在關，程式還去開 PowerShell、nvidia-smi 這類小程式，開不起來就跳那個框.
做法：①開任何小程式之前先問 Windows 是不是正在關（全部的地方一次擋，不用一個一個改）②聽 Qt 的「要關機了」③就算有漏掉的也不要跳框. 不擋 Windows 關機；使用者取消關機，過一下就恢復."""
import os, sys, time, ctypes, subprocess, threading

TOOLS = ('powershell', 'pwsh', 'cmd', 'nvidia-smi', 'wmic', 'reg', 'netsh', 'schtasks', 'tasklist', 'taskkill', 'sc', 'net')


def ending():
    """Windows 正在關機／登出嗎."""
    if time.time() - float(getattr(sys, '_tlm_os_end', 0) or 0) < 45: return True
    try: return bool(ctypes.windll.user32.GetSystemMetrics(0x2000)) if os.name == 'nt' else False      # SM_SHUTTINGDOWN
    except Exception: return False


def name(a):
    try: a = a if isinstance(a, (str, bytes, os.PathLike)) else list(a)[0]; s = os.fsdecode(a).strip(); s = s[1:].split('"')[0] if s.startswith('"') else s.split(' ')[0] if isinstance(a, str) and ' ' in s and not os.path.exists(s) else s
    except Exception: return ''
    s = s.replace('\\', '/').rsplit('/', 1)[-1].lower(); return s[:-4] if s.endswith('.exe') else s


def hold(f, sec=20):
    """背景的線停在原地，最多 sec 秒；畫面那條線不等."""
    if threading.current_thread() is threading.main_thread(): return
    t = time.monotonic()
    while f() and time.monotonic() - t < sec: time.sleep(0.3)


def install(win):
    """裝一次就好（熱更新以後換成新的）. 1060 只擋小工具，錄影、轉檔要用的 FFmpeg 不擋；幫手全部擋."""
    if getattr(sys, '_tlm_osend', None) is ending: return
    sys._tlm_osend = ending; o = sys.__dict__.setdefault('_tlm_popen0', subprocess.Popen); hp = win._hlp_role
    class Popen(o):
        def __init__(self, args, *a, **k):
            f = getattr(sys, '_tlm_osend', None)
            if f and f() and (name(args) in TOOLS or hp()):
                if hp(): hold(f)                                                # 幫手：停在原地等，不算失敗；取消關機就接著做（SortCut 提的）
                if f() or not hp(): raise OSError('Windows 正在關機，不再開新的程式')
            super().__init__(args, *a, **k)
        def wait(self, timeout=None):
            c = super().wait(timeout); f = getattr(sys, '_tlm_osend', None)
            if c and f and hp() and f(): hold(f)                                # 小程式先被 Windows 收掉的，不要急著回報做壞了
            return c
        def __del__(self, *a, **k):
            if hasattr(self, 'returncode'): super().__del__(*a, **k)
    subprocess.Popen = Popen
    try:
        if os.name == 'nt': k = ctypes.windll.kernel32; k.SetErrorMode(k.GetErrorMode() | 0x0001)      # 開不起來也不要跳框（小程式會跟著用這個設定）
    except Exception: pass
    def hook():
        try:
            A = sys.modules[type(win).__module__].__dict__['QApplication'].instance()
            if getattr(A, '_tlm_oshook', 0): return
            f = lambda *a: setattr(sys, '_tlm_os_end', time.time()); A.commitDataRequest.connect(f); A._tlm_oshook = f
        except Exception: pass
    try: win._ui_call.emit(hook)
    except Exception: pass
