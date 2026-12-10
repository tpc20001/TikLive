"""V1.3.97 🖱 無邊界滑鼠（TikLive 自己的，不用微軟那套）.

一支獨立的小程式（TikLiveMonitor.exe --kvm …），由 TikLive 主程式開、關；鍵盤滑鼠的「攔截」都在這支裡，
就算它當掉，Windows 也會自動把滑鼠還給這台，錄影主程式完全不受影響。

- 幫手電腦（Light）這邊「聽」（listen），24 小時那台「連過去」（connect）；連上後兩台對等：哪一台的滑鼠推到邊緣／按快速鍵，就去控制另一台。
- 使用者 12/10：「我绝对不要滑鼠移到边缘」→ 只用切換鍵：V1.4.13 起 Alt+1（數字列的 1），兩台同一組，按一下過去、再按一下回來.
  回來的切換鍵在「手上這台」判斷，另一台沒回應也一定回得來。（螢幕邊緣的程式還在，預設關，畫面上不給開）
- 另一台 3 秒沒回應、切到安全桌面（Ctrl+Alt+Del）→ 自動回來。被控制的那台：連線一斷就把還按著的鍵和滑鼠鍵全部放開。
- 切過去時把這台剪貼簿的文字帶過去，回來時把那台的帶回來（只有文字，最多 2 MB）。
- 只連區網（192.168／10／172.16-31／169.254）和 Tailscale（100.64-127），用幫手電腦的網頁密碼互相驗證（密碼本身不在網路上傳）。
"""
import os, sys, json, time, socket, struct, threading, hmac, hashlib, queue, ipaddress

PORT = 24850
MAGIC = b'TLMK1'
TAG = 0x544C4D4B                                                               # 自己送出的輸入事件做記號

# ---------------- 封包：4 bytes 長度 + 1 byte 種類 + 內容 ----------------
IDLE_BACK = 180                                                                 # V1.4.22 切到對面後幾秒沒動滑鼠／鍵盤 → 自己回這台
T_HELLO, T_MOVE, T_BTN, T_WHEEL, T_KEY, T_ENTER, T_LEAVE, T_CLIP, T_PING, T_BYE = range(1, 11)


def pack(t, payload=b''):
    return struct.pack('<IB', len(payload) + 1, t) + payload


def read_exact(sk, n):
    b = b''
    while len(b) < n:
        c = sk.recv(n - len(b))
        if not c: raise ConnectionError('closed')
        b += c
    return b


def read_frame(sk):
    n, t = struct.unpack('<IB', read_exact(sk, 5))
    if n < 1 or n > 4 * 1024 * 1024: raise ConnectionError('bad frame')
    return t, read_exact(sk, n - 1) if n > 1 else b''


def lan_ok(ip):
    try:
        a = ipaddress.ip_address(ip.split('%')[0])
        if getattr(a, 'ipv4_mapped', None): a = a.ipv4_mapped
        if a.version == 4 and a in ipaddress.ip_network('100.64.0.0/10'): return True     # Tailscale（100.x）也算自己人
        return a.is_private or a.is_link_local or a.is_loopback
    except Exception: return False


def mac(key, nonce, side):
    return hmac.new(key.encode('utf-8'), nonce + side, hashlib.sha256).hexdigest()


def key_from(rec_or_pw, salt=None):
    """幫手那台存的是「salt:sha256(salt+密碼)」；連過去那台只有密碼 → 用對方給的 salt 算出同一把."""
    if salt is None: return rec_or_pw.split(':', 1)[1]
    return hashlib.sha256((salt + rec_or_pw).encode('utf-8')).hexdigest()


# ---------------- Windows ----------------
class WinPlat:
    def __init__(self):
        import ctypes
        from ctypes import wintypes as W
        self.c = ctypes; self.W = W
        try: ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))   # 每個螢幕各自的縮放：座標才準
        except Exception:
            try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except Exception: pass
        u = ctypes.WinDLL('user32', use_last_error=True); k = ctypes.WinDLL('kernel32', use_last_error=True)
        self.u = u; self.k = k
        LRESULT = ctypes.c_ssize_t
        self.HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, W.WPARAM, W.LPARAM)
        u.SetWindowsHookExW.argtypes = [ctypes.c_int, self.HOOKPROC, W.HINSTANCE, W.DWORD]; u.SetWindowsHookExW.restype = ctypes.c_void_p
        u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, W.WPARAM, W.LPARAM]; u.CallNextHookEx.restype = LRESULT
        u.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
        u.GetMessageW.argtypes = [ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT]
        u.PostThreadMessageW.argtypes = [W.DWORD, W.UINT, W.WPARAM, W.LPARAM]
        k.GetModuleHandleW.restype = W.HMODULE
        u.OpenClipboard.argtypes = [W.HWND]; u.GetClipboardData.restype = ctypes.c_void_p; u.SetClipboardData.argtypes = [W.UINT, ctypes.c_void_p]; u.SetClipboardData.restype = ctypes.c_void_p
        k.GlobalLock.argtypes = [ctypes.c_void_p]; k.GlobalLock.restype = ctypes.c_void_p; k.GlobalUnlock.argtypes = [ctypes.c_void_p]
        k.GlobalAlloc.argtypes = [W.UINT, ctypes.c_size_t]; k.GlobalAlloc.restype = ctypes.c_void_p; k.GlobalFree.argtypes = [ctypes.c_void_p]
        u.OpenInputDesktop.restype = ctypes.c_void_p; u.OpenInputDesktop.argtypes = [W.DWORD, W.BOOL, W.DWORD]; u.CloseDesktop.argtypes = [ctypes.c_void_p]
        u.GetUserObjectInformationW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD)]
        k.OpenProcess.restype = ctypes.c_void_p; k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]; k.WaitForSingleObject.argtypes = [ctypes.c_void_p, W.DWORD]

        class MSLL(ctypes.Structure): _fields_ = [('x', ctypes.c_long), ('y', ctypes.c_long), ('data', W.DWORD), ('flags', W.DWORD), ('time', W.DWORD), ('extra', ctypes.c_size_t)]
        class KBLL(ctypes.Structure): _fields_ = [('vk', W.DWORD), ('scan', W.DWORD), ('flags', W.DWORD), ('time', W.DWORD), ('extra', ctypes.c_size_t)]
        class MI(ctypes.Structure): _fields_ = [('dx', ctypes.c_long), ('dy', ctypes.c_long), ('data', W.DWORD), ('flags', W.DWORD), ('time', W.DWORD), ('extra', ctypes.c_size_t)]
        class KI(ctypes.Structure): _fields_ = [('vk', W.WORD), ('scan', W.WORD), ('flags', W.DWORD), ('time', W.DWORD), ('extra', ctypes.c_size_t)]
        class HI(ctypes.Structure): _fields_ = [('msg', W.DWORD), ('l', W.WORD), ('h', W.WORD)]
        class U(ctypes.Union): _fields_ = [('mi', MI), ('ki', KI), ('hi', HI)]
        class INPUT(ctypes.Structure): _fields_ = [('type', W.DWORD), ('u', U)]
        self.MSLL, self.KBLL, self.MI, self.KI, self.INPUT = MSLL, KBLL, MI, KI, INPUT
        u.SendInput.argtypes = [W.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
        self.tid = 0; self._hooks = []; self._procs = []

    # 螢幕
    def vscreen(self):
        g = self.u.GetSystemMetrics
        return [g(76), g(77), max(1, g(78)), max(1, g(79))]

    def cursor(self):
        p = self.W.POINT(); self.u.GetCursorPos(self.c.byref(p)); return p.x, p.y

    def set_cursor(self, x, y): self.u.SetCursorPos(int(x), int(y))

    def remote_session(self):
        """V1.4.24 這台正被 Windows 遠端桌面連著（SM_REMOTESESSION）."""
        return bool(self.u.GetSystemMetrics(0x1000))

    def secure_desktop(self):
        """Ctrl+Alt+Del／鎖定畫面／系統管理員確認 → 輸入桌面不是 Default."""
        h = self.u.OpenInputDesktop(0, False, 0x0001)
        if not h: return bool(self.__dict__.get('_sd_ok'))                      # V1.4.13 打不開：之前打得開＝現在在安全桌面；從來打不開＝看不出來，當作不是（之前這裡一律回 True → 切過去 0.5 秒就被拉回來）
        try:
            buf = self.c.create_unicode_buffer(64); n = self.W.DWORD(0)
            if not self.u.GetUserObjectInformationW(h, 2, buf, 128, self.c.byref(n)): return False
            self._sd_ok = True
            return buf.value.lower() != 'default'
        finally: self.u.CloseDesktop(h)

    # 送出輸入
    def _send(self, inp):
        n = self.u.SendInput(1, self.c.byref(inp), self.c.sizeof(self.INPUT))
        if not n: self.inj_fail = getattr(self, 'inj_fail', 0) + 1; self.inj_ft = time.time()   # V1.4.24 被 Windows 擋（例如前面是系統管理員視窗）→ 記下來
        return n

    def no_throttle(self, thread=False):
        """V1.4.24 叫 Windows 別幫我省電降速（主程式縮小時，Windows 11 可能把整組降速 → 切不過去）."""
        c = self.c; k = self.k; ok = 0
        class PT(c.Structure): _fields_ = [('Version', c.c_ulong), ('ControlMask', c.c_ulong), ('StateMask', c.c_ulong)]
        try:
            if thread:
                k.GetCurrentThread.restype = c.c_void_p; k.SetThreadInformation.argtypes = [c.c_void_p, c.c_int, c.c_void_p, c.c_ulong]
                x = PT(1, 0x1, 0); ok += bool(k.SetThreadInformation(k.GetCurrentThread(), 3, c.byref(x), c.sizeof(x)))     # ThreadPowerThrottling：不要降速
                k.SetThreadPriority.argtypes = [c.c_void_p, c.c_int]; ok += bool(k.SetThreadPriority(k.GetCurrentThread(), 2))   # HIGHEST
            else:
                k.GetCurrentProcess.restype = c.c_void_p; k.SetProcessInformation.argtypes = [c.c_void_p, c.c_int, c.c_void_p, c.c_ulong]
                x = PT(1, 0x1 | 0x4, 0); ok += bool(k.SetProcessInformation(k.GetCurrentProcess(), 4, c.byref(x), c.sizeof(x)))  # ProcessPowerThrottling：不降速、不放慢計時器
        except Exception: pass
        return ok

    def inj_move(self, x, y):
        vx, vy, vw, vh = self.vscreen()
        nx = int((x - vx) * 65535 / max(1, vw - 1)); ny = int((y - vy) * 65535 / max(1, vh - 1))
        i = self.INPUT(type=0); i.u.mi = self.MI(nx, ny, 0, 0x0001 | 0x8000 | 0x4000, 0, TAG); self._send(i)

    BTN = {(1, 1): 0x2, (1, 0): 0x4, (2, 1): 0x8, (2, 0): 0x10, (3, 1): 0x20, (3, 0): 0x40, (4, 1): 0x80, (4, 0): 0x100, (5, 1): 0x80, (5, 0): 0x100}

    def inj_btn(self, b, down):
        f = self.BTN.get((b, 1 if down else 0))
        if not f: return
        i = self.INPUT(type=0); i.u.mi = self.MI(0, 0, (1 if b == 4 else 2) if b >= 4 else 0, f, 0, TAG); self._send(i)

    def inj_wheel(self, horiz, delta):
        i = self.INPUT(type=0); i.u.mi = self.MI(0, 0, delta & 0xFFFFFFFF, 0x1000 if horiz else 0x0800, 0, TAG); self._send(i)

    def inj_key(self, vk, scan, ext, up):
        i = self.INPUT(type=1); i.u.ki = self.KI(vk, scan, (1 if ext else 0) | (2 if up else 0), 0, TAG); self._send(i)

    # 剪貼簿（只有文字）
    def clip_get(self):
        if not self.u.OpenClipboard(None): return None
        try:
            h = self.u.GetClipboardData(13)
            if not h: return None
            p = self.k.GlobalLock(h)
            if not p: return None
            try: return self.c.wstring_at(p)[:1_000_000]
            finally: self.k.GlobalUnlock(h)
        finally: self.u.CloseClipboard()

    def clip_set(self, s):
        data = (s + '\0').encode('utf-16-le')
        h = self.k.GlobalAlloc(0x0002, len(data))
        if not h: return
        p = self.k.GlobalLock(h); self.c.memmove(p, data, len(data)); self.k.GlobalUnlock(h)
        if not self.u.OpenClipboard(None): self.k.GlobalFree(h); return
        try:
            self.u.EmptyClipboard()
            if not self.u.SetClipboardData(13, h): self.k.GlobalFree(h)
        finally: self.u.CloseClipboard()

    # 攔截（掛在呼叫的這條執行緒上，跑 Windows 訊息迴圈）
    def hook_loop(self, on_mouse, on_key, stop):
        c = self.c; u = self.u
        def mp(code, wp, lp):
            if code == 0:
                s = c.cast(lp, c.POINTER(self.MSLL)).contents
                try:
                    if on_mouse(int(wp), s.x, s.y, s.data, bool(s.flags & 1) or s.extra == TAG): return 1
                except Exception: pass
            return u.CallNextHookEx(None, code, wp, lp)
        def kp(code, wp, lp):
            if code == 0:
                s = c.cast(lp, c.POINTER(self.KBLL)).contents
                try:
                    if on_key(int(wp), s.vk, s.scan, bool(s.flags & 1), bool(s.flags & 0x80), bool(s.flags & 0x10) or s.extra == TAG): return 1
                except Exception: pass
            return u.CallNextHookEx(None, code, wp, lp)
        self._procs = [self.HOOKPROC(mp), self.HOOKPROC(kp)]
        try: self.no_throttle(thread=True)                                       # V1.4.24 攔截這條最重要：不降速、最高優先
        except Exception: pass
        hm = self.k.GetModuleHandleW(None)
        self.tid = self.k.GetCurrentThreadId()
        self._hooks = [u.SetWindowsHookExW(14, self._procs[0], hm, 0), u.SetWindowsHookExW(13, self._procs[1], hm, 0)]
        msg = self.W.MSG()
        try: u.SetTimer(None, 0, 120000, None)                                  # V1.4.13 每 2 分鐘重掛一次：後掛的先收到，別的軟體（Hub、PowerToys）就搶不到我們的切換鍵
        except Exception: pass
        try:
            while not stop.is_set():
                r = u.GetMessageW(c.byref(msg), None, 0, 0)
                if r == 0 or r == -1: break
                if msg.message == 0x0113 and self.__dict__.get('rehook_ok', lambda: True)():
                    try:
                        for h in self._hooks:
                            if h: u.UnhookWindowsHookEx(h)
                        self._hooks = [u.SetWindowsHookExW(14, self._procs[0], hm, 0), u.SetWindowsHookExW(13, self._procs[1], hm, 0)]
                    except Exception: pass
        finally:
            for h in self._hooks:
                if h: u.UnhookWindowsHookEx(h)
            self._hooks = []

    def hook_stop(self):
        if self.tid: self.u.PostThreadMessageW(self.tid, 0x0012, 0, 0)

    def parent_alive(self, pid):
        if not pid: return True
        h = self.k.OpenProcess(0x00100000, False, int(pid))
        if not h: return False
        try: return self.k.WaitForSingleObject(h, 0) != 0
        finally:
            self.k.CloseHandle.argtypes = [self.c.c_void_p]; self.k.CloseHandle(h)

    def single(self, name):
        self.k.CreateMutexW.restype = self.c.c_void_p; self.k.CreateMutexW.argtypes = [self.c.c_void_p, self.W.BOOL, self.W.LPCWSTR]
        self._mtx = self.k.CreateMutexW(None, False, name)
        return bool(self._mtx) and self.c.get_last_error() != 183


# ---------------- 核心邏輯（跟 Windows 分開，方便測） ----------------
CTRL = {0x11, 0xA2, 0xA3}; ALT = {0x12, 0xA4, 0xA5}; SHIFT = {0x10, 0xA0, 0xA1}; BACKTICK = 0x31; DUMMY = 0xE8   # V1.4.13 切換鍵改 Alt＋1（數字列的 1；Alt＋` 跟 Hub／其他軟體撞、Alt＋F1 是螢幕擷取）；0xE8＝沒用到的鍵，打斷「Alt 叫出選單／切輸入法」


class Core:
    def __init__(self, plat, send):
        self.p = plat; self.send = send                                         # send(frame bytes)：丟進送出排隊，不會卡
        self.side = 'right'; self.edge = False; self.clip = True
        self.mode = 'local'                                                     # local／remote（我在控制對面）／controlled（對面在控制我）
        self.peer_vs = None; self.connected = False
        self.down = set()                                                       # 這台實體還按著的鍵
        self.held_local = set()                                                 # 切過去時已經按著的鍵：放開要留在這台
        self.swallow = set()                                                    # 快速鍵本身：放開時吃掉
        self.btn_remote = set()
        self.rx = self.ry = 0; self.pin = (0, 0); self.n = 0
        self.inj_keys = {}; self.inj_btns = set()                               # 被控制時：替對面按著的鍵／滑鼠鍵
        self.switches = 0; self.last_sw = 0; self.t_in = 0.0                   # V1.4.22 最後一次動滑鼠／按鍵（在對面時）

    # ---- 切換 ----
    def go_remote(self, y_frac=None):
        if not self.connected or not self.peer_vs or self.mode == 'remote': return False
        vx, vy, vw, vh = self.p.vscreen(); rvx, rvy, rvw, rvh = self.peer_vs
        if y_frac is None: self.rx, self.ry = rvx + rvw // 2, rvy + rvh // 2
        else:
            self.rx = rvx + 1 if self.side == 'right' else rvx + rvw - 2
            self.ry = rvy + int(max(0.0, min(1.0, y_frac)) * (rvh - 1))
        px = vx + vw - 200 if self.side == 'right' else vx + 200
        self.p.set_cursor(px, vy + vh // 2); self.pin = self.p.cursor()
        self.held_local = set(self.down); self.btn_remote = set(); self.mode = 'remote'; self.switches += 1; self.last_sw = time.time(); self.t_in = time.time()
        self.send(pack(T_ENTER, struct.pack('<ii', self.rx, self.ry)))
        if self.clip: threading.Thread(target=self._clip_push, daemon=True).start()   # 剪貼簿不在攔截執行緒讀（別的程式占著會等）
        return True

    def _clip_push(self):
        try: s = self.p.clip_get()
        except Exception: s = None
        if s: self.send(pack(T_CLIP, s.encode('utf-8')[:2_000_000]))

    def go_local(self, y_frac=None, tell=True):
        if self.mode != 'remote': return False
        self.mode = 'local'; self.held_local = set(); self.last_sw = time.time()
        if tell:
            try: self.send(pack(T_LEAVE))
            except Exception: pass
        vx, vy, vw, vh = self.p.vscreen()
        if y_frac is not None:
            x = vx + vw - 3 if self.side == 'right' else vx + 2
            self.p.set_cursor(x, vy + int(max(0.0, min(1.0, y_frac)) * (vh - 1)))
        return True

    # ---- 這台的實體滑鼠 ----
    def on_mouse(self, msg, x, y, data, injected):
        if injected:
            if self.mode == 'remote' and msg != 0x200 and time.time() - self.last_sw > 0.5:   # V1.4.24 AnyDesk／遠端桌面在這台按滑鼠 → 控制權還給這台
                self.go_local(tell=True); self.why_back = '有遠端軟體（AnyDesk 等）在操作這台，滑鼠先回來'
            return False
        if self.mode == 'remote': self.t_in = time.time()
        if self.mode != 'remote':
            if msg == 0x200 and self.edge and self.connected and self.peer_vs and time.time() - self.last_sw > 0.4:
                vx, vy, vw, vh = self.p.vscreen()
                at = x >= vx + vw - 1 if self.side == 'right' else x <= vx
                corner = y < vy + 40 or y > vy + vh - 41
                if at and not corner and not (self.btn_local()): return self.go_remote((y - vy) / max(1, vh - 1))
            if msg in (0x201, 0x204, 0x207): self._btn_mark(msg, True)
            elif msg in (0x202, 0x205, 0x208): self._btn_mark(msg, False)
            return False
        if msg == 0x200:
            dx, dy = x - self.pin[0], y - self.pin[1]
            if dx == 0 and dy == 0: return True
            rvx, rvy, rvw, rvh = self.peer_vs
            nx, ny = self.rx + dx, self.ry + dy
            back = nx < rvx if self.side == 'right' else nx > rvx + rvw - 1
            if back and self.edge and not self.btn_remote and time.time() - self.last_sw > 0.3:
                self.go_local((min(max(ny, rvy), rvy + rvh - 1) - rvy) / max(1, rvh - 1)); return True
            self.rx = min(max(nx, rvx), rvx + rvw - 1); self.ry = min(max(ny, rvy), rvy + rvh - 1)
            self.send(pack(T_MOVE, struct.pack('<ii', self.rx, self.ry)))
            self.n += 1
            if self.n % 40 == 0 and self.p.cursor() != self.pin: self.p.set_cursor(*self.pin); self.pin = self.p.cursor()
            return True
        b = {0x201: (1, 1), 0x202: (1, 0), 0x204: (2, 1), 0x205: (2, 0), 0x207: (3, 1), 0x208: (3, 0)}.get(msg)
        if msg in (0x20B, 0x20C): b = (4 if (data >> 16) == 1 else 5, 1 if msg == 0x20B else 0)
        if b:
            (self.btn_remote.add if b[1] else self.btn_remote.discard)(b[0])
            self.send(pack(T_BTN, struct.pack('<BB', *b))); return True
        if msg in (0x20A, 0x20E):
            d = (data >> 16) & 0xFFFF; d = d - 0x10000 if d >= 0x8000 else d
            self.send(pack(T_WHEEL, struct.pack('<Bh', 1 if msg == 0x20E else 0, d))); return True
        return True

    def _btn_mark(self, msg, down):
        s = self.__dict__.setdefault('_lb', set()); k = {0x201: 1, 0x202: 1, 0x204: 2, 0x205: 2, 0x207: 3, 0x208: 3}[msg]
        (s.add if down else s.discard)(k)

    def btn_local(self): return bool(self.__dict__.get('_lb'))

    # ---- 這台的實體鍵盤 ----
    def on_key(self, msg, vk, scan, ext, up, injected):
        if injected:
            if self.mode == 'remote' and not up and vk != DUMMY and time.time() - self.last_sw > 0.5:   # V1.4.24 遠端軟體在這台打字 → 還給這台
                self.go_local(tell=True); self.why_back = '有遠端軟體（AnyDesk 等）在操作這台，滑鼠先回來'
            return False
        if self.mode == 'remote': self.t_in = time.time()
        if up: self.down.discard(vk)
        else: self.down.add(vk)
        if up and vk in self.swallow: self.swallow.discard(vk); self.held_local.discard(vk); return True
        if not up and vk == BACKTICK and self.down & ALT and not self.down & CTRL:       # Alt＋1 切換（按著 Shift 也照樣切）
            if self.mode == 'remote': self.swallow.add(vk); self.go_local(); return True
            if self.connected and self.peer_vs:
                self.swallow.add(vk)
                try: self.p.inj_key(DUMMY, 0, False, False); self.p.inj_key(DUMMY, 0, False, True)   # 這台放開 Alt 時不要叫出選單、不要切輸入法
                except Exception: pass
                self.go_remote(); return True
        if self.mode != 'remote': return False
        if vk in self.held_local:                                               # 切過去前就按著的鍵：放開留在這台、連發吃掉
            if up: self.held_local.discard(vk); return False
            return True
        self.send(pack(T_KEY, struct.pack('<HHBB', vk, scan, 1 if ext else 0, 1 if up else 0)))
        return True

    # ---- 對面送來的 ----
    def on_frame(self, t, b):
        if t == T_MOVE:
            if self.mode == 'controlled': self.p.inj_move(*struct.unpack('<ii', b))
        elif t == T_BTN:
            if self.mode != 'controlled': return
            n, d = struct.unpack('<BB', b); (self.inj_btns.add if d else self.inj_btns.discard)(n); self.p.inj_btn(n, bool(d))
        elif t == T_WHEEL:
            if self.mode == 'controlled': h, d = struct.unpack('<Bh', b); self.p.inj_wheel(bool(h), d)
        elif t == T_KEY:
            if self.mode != 'controlled': return
            vk, sc, ext, up = struct.unpack('<HHBB', b)
            if up: self.inj_keys.pop(vk, None)
            else: self.inj_keys[vk] = (sc, ext)
            self.p.inj_key(vk, sc, bool(ext), bool(up))
        elif t == T_ENTER:
            if self.mode == 'remote': self.go_local(tell=False)
            self.mode = 'controlled'; x, y = struct.unpack('<ii', b[:8])
            self.p.inj_move(x, y)
        elif t == T_LEAVE:
            if self.mode == 'controlled':
                self.release_all(); self.mode = 'local'
                if self.clip:
                    try: s = self.p.clip_get()
                    except Exception: s = None
                    if s: self.send(pack(T_CLIP, s.encode('utf-8')[:2_000_000]))
        elif t == T_CLIP:
            if self.clip:
                try: self.p.clip_set(b.decode('utf-8', 'replace'))
                except Exception: pass

    def release_all(self):
        if self.inj_keys:                                                       # 先按一下沒用的鍵：放開 Alt／Shift 時對面才不會切輸入法、跳選單
            try: self.p.inj_key(DUMMY, 0, False, False); self.p.inj_key(DUMMY, 0, False, True)
            except Exception: pass
        for vk, (sc, ext) in list(self.inj_keys.items()):
            try: self.p.inj_key(vk, sc, ext, True)
            except Exception: pass
        for n in list(self.inj_btns):
            try: self.p.inj_btn(n, False)
            except Exception: pass
        self.inj_keys = {}; self.inj_btns = set()

    def lost(self):
        """連線斷了：控制別人 → 回來；被控制 → 鍵全部放開."""
        self.connected = False; self.peer_vs = None
        if self.mode == 'remote': self.go_local(tell=False)
        if self.mode == 'controlled': self.release_all(); self.mode = 'local'


# ---------------- 連線 ----------------
class Agent:
    def __init__(self, plat, role, host, port, secret, ddir, ppid=0, name=''):
        self.p = plat; self.role = role; self.host = host; self.port = port; self.secret = secret
        self.ddir = ddir; self.ppid = ppid; self.name = name or socket.gethostname()
        self.q = queue.Queue(); self.core = Core(plat, self._enqueue)
        self.stop = threading.Event(); self.sk = None; self.peer = ''; self.peer_name = ''; self.err = ''; self.t_rx = 0; self.since = 0
        self.cfg_m = 0; self.lk = threading.Lock()

    def _enqueue(self, fr):
        if self.sk is not None: self.q.put(fr)

    # 狀態檔：主程式看這個（也當心跳：主程式發現它不動 → 關掉這支）
    def write_state(self):
        c = self.core
        st = {'pid': os.getpid(), 'role': self.role, 't': round(time.time(), 1), 'conn': c.connected, 'peer': self.peer, 'peer_name': self.peer_name, 'mode': c.mode,
              'side': c.side, 'edge': c.edge, 'clip': c.clip, 'sw': c.switches, 'since': self.since, 'err': self.err[:160], 'host': self.host,
              'inj_fail': int(getattr(self.p, 'inj_fail', 0) or 0), 'inj_ft': round(float(getattr(self.p, 'inj_ft', 0) or 0))}
        try:
            p = os.path.join(self.ddir, 'kvm_state.json'); tp = p + '.tmp'
            with open(tp, 'w', encoding='utf-8') as f: json.dump(st, f, ensure_ascii=False)
            os.replace(tp, p)
        except Exception: pass

    def read_cfg(self):
        p = os.path.join(self.ddir, 'kvm_cfg.json')
        try:
            m = os.path.getmtime(p)
            if m == self.cfg_m: return True
            self.cfg_m = m
            with open(p, encoding='utf-8') as f: d = json.load(f)
        except Exception: return True
        if not d.get('on', True) or (d.get('role') and d.get('role') != self.role): return False
        c = self.core; side = d.get('side') if d.get('side') in ('left', 'right') else 'right'
        if self.role == 'listen': side = self.__dict__.get('_peer_side_mine') or side    # 幫手這邊跟著對面設定的反方向
        c.side = side; c.edge = bool(d.get('edge', False)); c.clip = bool(d.get('clip', True))
        try: c.idle_back = max(0, min(3600, int(d.get('idle', IDLE_BACK))))      # V1.4.24 幾秒沒動自己回來（0＝不要）
        except Exception: c.idle_back = IDLE_BACK
        return True

    # 握手
    def _hs_listen(self, sk):
        rec = self.secret                                                       # "salt:hash"
        salt = rec.split(':', 1)[0]; n1 = os.urandom(16)
        sk.sendall(MAGIC + pack(T_HELLO, json.dumps({'salt': salt, 'n': n1.hex()}).encode()))
        t, b = read_frame(sk); d = json.loads(b.decode())
        key = key_from(rec)
        if not hmac.compare_digest(str(d.get('m', '')), mac(key, n1, b'c')): sk.sendall(pack(T_BYE, b'pw')); raise PermissionError('密碼不對')
        n2 = bytes.fromhex(str(d.get('n', ''))[:64])
        sk.sendall(pack(T_HELLO, json.dumps({'m': mac(key, n2, b'l'), 'vs': self.p.vscreen(), 'name': self.name}).encode()))
        side = d.get('side') if d.get('side') in ('left', 'right') else 'right'
        self._peer_side_mine = 'left' if side == 'right' else 'right'; self.core.side = self._peer_side_mine
        return d

    def _hs_connect(self, sk):
        if read_exact(sk, len(MAGIC)) != MAGIC: raise ConnectionError('對方不是 TikLive 無邊界滑鼠')
        t, b = read_frame(sk); d = json.loads(b.decode())
        key = key_from(self.secret, str(d.get('salt', ''))); n1 = bytes.fromhex(str(d.get('n', ''))[:64]); n2 = os.urandom(16)
        sk.sendall(pack(T_HELLO, json.dumps({'m': mac(key, n1, b'c'), 'n': n2.hex(), 'vs': self.p.vscreen(), 'name': self.name, 'side': self.core.side}).encode()))
        t, b = read_frame(sk)
        if t == T_BYE: raise PermissionError('密碼不對（幫手電腦的網頁密碼）')
        e = json.loads(b.decode())
        if not hmac.compare_digest(str(e.get('m', '')), mac(key, n2, b'l')): raise PermissionError('對方驗證失敗')
        return e

    def _session(self, sk, d, peer):
        c = self.core
        sk.settimeout(None); sk.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        with self.lk:
            q = self.q = queue.Queue(); self.sk = sk
        c.peer_vs = [int(v) for v in (d.get('vs') or [0, 0, 1920, 1080])[:4]]; c.connected = True
        self.peer = peer; self.peer_name = str(d.get('name', ''))[:60]; self.err = ''; self.since = round(time.time()); self.t_rx = time.time()
        self.write_state()
        tx = threading.Thread(target=self._tx, args=(sk, q), daemon=True); tx.start()
        try:
            while not self.stop.is_set():
                t, b = read_frame(sk); self.t_rx = time.time()
                if t == T_PING: continue
                if t == T_BYE: break
                c.on_frame(t, b)
        except Exception as ex:
            if not self.stop.is_set(): self.err = f'連線中斷：{ex}'[:160]
        finally:
            with self.lk:
                mine = self.sk is sk
                if mine: self.sk = None
            try: sk.close()
            except Exception: pass
            q.put(None)
            if mine: c.lost(); self.write_state()

    def _tx(self, sk, q):
        while True:
            fr = q.get()
            if fr is None or self.sk is not sk: return
            if fr[4] == T_MOVE:                                                 # 排隊塞住時只送最後一個位置
                try:
                    while True:
                        nx = q.get_nowait()
                        if nx is None: return
                        if nx[4] != T_MOVE: sk.sendall(fr); fr = nx; break
                        fr = nx
                except queue.Empty: pass
            try: sk.sendall(fr)
            except Exception:
                try: sk.close()
                except Exception: pass
                return

    def _net(self):
        if self.role == 'listen':
            ls = socket.socket(socket.AF_INET, socket.SOCK_STREAM); ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            ls.bind(('0.0.0.0', self.port)); ls.listen(2); ls.settimeout(1.0); bad = {}
            while not self.stop.is_set():
                try: sk, a = ls.accept()
                except socket.timeout: continue
                except Exception: time.sleep(1); continue
                ip = a[0]
                if not lan_ok(ip) or (bad.get(ip, (0, 0))[0] >= 5 and time.time() - bad[ip][1] < 300): sk.close(); continue
                try:
                    sk.settimeout(5); d = self._hs_listen(sk); bad.pop(ip, None)
                except Exception as ex:
                    n = bad.get(ip, (0, 0))[0] + 1; bad[ip] = (n, time.time()); self.err = f'{ip} 連進來失敗：{ex}'[:160]
                    try: sk.close()
                    except Exception: pass
                    continue
                old = self.sk
                if old is not None:
                    try: old.close()
                    except Exception: pass
                threading.Thread(target=self._session, args=(sk, d, ip), daemon=True).start()
            ls.close()
        else:
            wait = 3
            while not self.stop.is_set():
                if self.sk is None:
                    try:
                        HS = [x for x in self.host.split(',') if x] or [self.host]; sk = None; hu = HS[-1]
                        for i_, hh in enumerate(HS):                            # V1.4.22 先試區網 IP（直連，不跟 Tailscale 傳大檔擠），連不上才走 Tailscale
                            try: sk = socket.create_connection((hh, self.port), timeout=1.5 if i_ < len(HS) - 1 else 3); hu = hh; break
                            except Exception:
                                if i_ == len(HS) - 1: raise
                        sk.settimeout(5); d = self._hs_connect(sk); wait = 3
                        self._session(sk, d, hu)
                    except PermissionError as ex: self.err = str(ex); wait = 60
                    except Exception as ex: self.err = '幫手電腦沒開或沒開幫手版' if isinstance(ex, (ConnectionRefusedError, socket.timeout, TimeoutError, OSError)) else str(ex)[:160]; wait = min(30, wait + 3)
                    self.write_state()
                for _ in range(int(wait * 4)):
                    if self.stop.is_set() or self.sk is not None: break
                    time.sleep(0.25)

    def _watch(self):
        """每 0.5 秒：對面 5 秒沒消息 → 回來；安全桌面 → 回來；主程式不在了／設定關掉 → 整支結束."""
        k = 0
        while not self.stop.is_set():
            time.sleep(0.5); k += 1; c = self.core
            if self.sk is not None:
                self._enqueue(pack(T_PING)) if k % 2 == 0 else None
                if time.time() - self.t_rx > 5.0:                       # V1.4.22 3 秒太敏感（傳檔時網路一塞就被彈回來）→ 5 秒
                    self.err = '對面 5 秒沒回應，切回這台'
                    try: self.sk.close()
                    except Exception: pass
                if c.mode == 'remote':
                    try:
                        if self.p.secure_desktop(): c.go_local(tell=True)
                    except Exception: pass
                    try:
                        if self.p.remote_session(): c.go_local(tell=True); c.why_back = '這台正被遠端桌面連著，滑鼠先回來'   # V1.4.24
                    except Exception: pass
                    ib = int(getattr(c, 'idle_back', IDLE_BACK) or 0)
                    if ib > 0 and c.mode == 'remote' and not c.btn_remote and time.time() - (c.t_in or time.time()) > ib:
                        c.go_local(tell=True); c.why_back = f'在對面 {max(1, ib // 60)} 分鐘沒動，滑鼠自己回來了'   # V1.4.22 使用者 12/11：3 分鐘沒動就回來（V1.4.24 可以調）
                wb = getattr(c, 'why_back', '')
                if wb: self.err = wb; c.why_back = ''; self.write_state()
            if k % 4 == 0:
                if not self.read_cfg() or not self.p.parent_alive(self.ppid): self.shutdown(); return
                self.write_state()

    def shutdown(self):
        self.stop.set()
        try: self.core.lost()
        except Exception: pass
        try:
            if self.sk is not None: self.sk.sendall(pack(T_BYE)); self.sk.close()
        except Exception: pass
        try: self.p.hook_stop()
        except Exception: pass

    def run(self):
        self.read_cfg(); self.write_state()
        try: self.p.rehook_ok = lambda: self.core.mode == 'local' and not self.core.down   # 沒在切換、沒按著鍵的時候才重掛
        except Exception: pass
        threading.Thread(target=self._net, daemon=True).start()
        threading.Thread(target=self._watch, daemon=True).start()
        self.p.hook_loop(self.core.on_mouse, self.core.on_key, self.stop)       # 主執行緒跑攔截（Windows 規定要有訊息迴圈）
        self.stop.set(); self.core.lost(); self.write_state()


def run(argv, ddir):
    """TikLiveMonitor.exe --kvm listen|connect [host] --ppid N ；密碼從環境變數拿（不放在命令列上）."""
    a = list(argv); i = a.index('--kvm'); role = a[i + 1] if len(a) > i + 1 else ''
    host = a[i + 2] if role == 'connect' and len(a) > i + 2 else ''
    ppid = 0
    if '--ppid' in a:
        try: ppid = int(a[a.index('--ppid') + 1])
        except Exception: ppid = 0
    port = PORT
    if '--port' in a:
        try: port = int(a[a.index('--port') + 1])
        except Exception: pass
    secret = os.environ.pop('TLM_KVM_SECRET', '')
    if role not in ('listen', 'connect') or not secret: return 2
    os.makedirs(ddir, exist_ok=True)
    plat = WinPlat()
    if not plat.single('Local\\TikLiveKVM'): return 0                           # 已經有一支在跑
    try:                                                                        # 高優先：滑鼠才順（它幾乎不吃 CPU）
        plat.k.GetCurrentProcess.restype = plat.c.c_void_p; plat.k.SetPriorityClass.argtypes = [plat.c.c_void_p, plat.W.DWORD]
        plat.k.SetPriorityClass(plat.k.GetCurrentProcess(), 0x00000080)
    except Exception: pass
    try: plat.no_throttle()                                                     # V1.4.24 主程式縮小也不被 Windows 省電降速
    except Exception: pass
    Agent(plat, role, host, port, secret, ddir, ppid).run()
    return 0
