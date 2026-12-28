"""V1.5.34 AI 看跳舞的加速版（程式跟 tlm_ai.exe V1.0.6 同一份，算出來的數字一樣，只改「怎麼排工作」）。
用 3060 上已經有的 tlm_sing.exe 當執行環境（test 這個入口會執行指定的 .py），模型用 tlm_ai 資料夾裡的，不用重新下載 1.2 GB；以後改 AI 只要熱更新。
改了什麼：① 解影片、找人、關節、CLIP 各自一條線同時做（以前一張一張輪流等）② 聽節拍跟看畫面同時做 ③ 動作段落一段接一段先解好。

原本的說明：TikLive AI 判斷元件（tlm_ai.exe）：在 3060 本機用顯示卡看影片，幫「精華找跳舞」打分數。完全本地、不連任何雲端 AI。

使用者 12/11：「用本地端的 CLIP…3060 效能這麼高…有沒有更全面的配套…現在偵測動作雖然只要 18 秒，可是就是不準」
「要做完整、做詳細、做仔細，我會小規模先測試」

模型（都放在元件資料夾 models\\，ONNX，用 onnxruntime-directml 跑：任何 DX12 顯示卡都行，不用裝 CUDA）：
  person.onnx   YOLOX-m 找人（V1.0.3 起；原本 tiny）（OpenMMLab RTMPose 專案的 ONNX，Apache-2.0）
  pose.onnx     RTMPose-m 17 個關節點（V1.0.3 起；原本 s）（同上）
  clip.onnx     CLIP ViT-B/32 影像（Xenova 轉的 ONNX）；prompts.json＝打包時先算好的文字向量（跳舞／坐著聊天／分割畫面…）
聲音：自己用 numpy 算音量和節拍（不用模型）。

用法（TikLive 幫手版會叫；也可以手動跑來測）：
  tlm_ai.exe scan --ff ffmpeg.exe --src 影片路徑或網址 --out 結果.json [--win 30-90,400-520] [--ctl ctl.json] [--prog prog.json]
  tlm_ai.exe info                        → 印出元件版本、用的是顯示卡還是 CPU
  tlm_ai.exe selftest --ff ffmpeg.exe    → 自己做一支測試影片跑一遍
結果 JSON（v=1）：
  kf：整支影片每個關鍵格（約每 2 秒）的 t、np（幾個人）、st（主角站著 0～1）、h（主角身高佔畫面比例）、clip 各類分數、e10（每 10 秒平均的 CLIP 向量，fp16 base64，給 TikLive 學你的 👍👎）
  dn：--win 指定的段落每秒 4 張的姿勢：t、mv（手腳動多少，用身高當單位）、st、np
  au：每秒 rms（音量）、bt（節拍有多明顯 0～1）、mu（像不像音樂 0～1）
"""
import base64, json, math, os, queue, re, struct, subprocess, sys, threading, time

VER = '1.0.6'                                                                   # 結果格式跟元件 1.0.6 一樣
FAST = '1.0'
HERE = os.environ.get('TLM_AI_HOME') or os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, 'models')
NOWIN = 0x08000000 if os.name == 'nt' else 0
FW, FH = 288, 512                                                               # 抽出來的畫面大小（直的 9:16；橫的影片會補黑邊）

import numpy as np


# ---------------- 小工具 ----------------
def jdump(p, o):
    if not p: return
    tp = p + '.tmp'
    with open(tp, 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False)
    os.replace(tp, p)


class Ctl:
    """TikLive 寫 ctl.json 叫它暫停／取消（3060 玩遊戲、超過上限、ComfyUI 在跑時）；也寫進度給 TikLive 看."""
    def __init__(self, ctl, prog):
        self.ctl = ctl; self.prog = prog; self.t = 0; self.cancel = False; self.stage = ''; self.pct = 0.0

    def check(self):
        if not self.ctl or time.time() - self.t < 1.0: return
        self.t = time.time()
        while True:
            try:
                with open(self.ctl, encoding='utf-8') as f: d = json.load(f)
            except Exception: d = {}
            if d.get('cancel'): self.cancel = True; raise SystemExit(5)
            if not d.get('pause'): return
            self.say(self.stage, self.pct, '暫停中（3060 在忙別的）'); time.sleep(2)

    def say(self, stage, pct, msg=''):
        self.stage = stage; self.pct = pct
        try: jdump(self.prog, {'t': round(time.time(), 1), 'stage': stage, 'pct': round(pct, 1), 'msg': msg})
        except Exception: pass


def ff_dur(ff, src):
    try:
        r = subprocess.run([ff, '-hide_banner', '-i', src], capture_output=True, text=True, errors='replace', timeout=60, creationflags=NOWIN)
        m = re.search(r'Duration:\s*(\d+):(\d+):([\d.]+)', r.stderr)
        if m: return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception: pass
    return 0.0


def ff_keytimes(ff, src):
    """關鍵格的時間（秒）：用「照抄、不解碼」讀一遍封包（很快），封包沒有 F=0x0 的就是關鍵格.
    （本來用 showinfo 拿時間，但 FFmpeg 的 log 會晚到、跟畫面對不起來 → 改這樣.）"""
    r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-i', src, '-map', '0:v:0', '-c', 'copy', '-f', 'framecrc', '-'],
                       capture_output=True, text=True, errors='replace', timeout=3600, creationflags=NOWIN)
    tb = 1 / 90000.0; T = []
    for ln in r.stdout.splitlines():
        m = re.match(r'#tb 0:\s*(\d+)/(\d+)', ln)
        if m: tb = int(m.group(1)) / int(m.group(2)); continue
        if ln.startswith('#') or not ln.strip(): continue
        f = [x.strip() for x in ln.split(',')]
        if len(f) >= 6 and not any(x.startswith('F=0x0') for x in f[6:]):
            try: T.append(int(f[1]) * tb)
            except Exception: pass
    return sorted(T)


def ff_frames(ff, src, args_in, vf, ctl=None):
    """FFmpeg 解碼 → 一張一張 RGB 陣列（FH×FW×3）；時間由呼叫的人自己算（關鍵格用 ff_keytimes，其他用 fps）."""
    sc = f'scale={FW}:{FH}:force_original_aspect_ratio=decrease,pad={FW}:{FH}:(ow-iw)/2:(oh-ih)/2'
    cmd = [ff, '-hide_banner', '-nostats', '-loglevel', 'error'] + args_in + ['-i', src, '-an', '-sn', '-vf', f'{vf},{sc}', '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=NOWIN)
    n = FW * FH * 3
    try:
        while True:
            b = p.stdout.read(n)
            if not b or len(b) < n: break
            if ctl: ctl.check()
            yield np.frombuffer(b, np.uint8).reshape(FH, FW, 3)
    finally:
        try: p.kill()
        except Exception: pass


def stage(it, fn=None, n=8):
    """流水線的一站：另一條執行緒一直做、做好放進小佇列（最多 n 個），下一站拿；順序不變，出錯／取消照樣往後傳."""
    q = queue.Queue(n); stop = threading.Event(); END = object()
    def put(x):
        while not stop.is_set():
            try: q.put(x, timeout=0.5); return True
            except queue.Full: pass
        return False
    def run():
        try:
            for x in it:
                if not put((0, fn(x) if fn else x)): break
            put((1, END))
        except BaseException as e: put((2, e))
        finally:
            try: it.close()
            except Exception: pass
    threading.Thread(target=run, daemon=True).start()
    try:
        while True:
            k, x = q.get()
            if k == 1: return
            if k == 2: raise x
            yield x
    finally: stop.set()


class Bg:
    """背景先做一件事，要用的時候再拿（出錯在拿的時候才丟出來）."""
    def __init__(self, fn, *a):
        self.r = self.e = None
        def run():
            try: self.r = fn(*a)
            except BaseException as e: self.e = e
        self.t = threading.Thread(target=run, daemon=True); self.t.start()
    def get(self):
        self.t.join()
        if self.e is not None: raise self.e
        return self.r


# ---------------- 模型 ----------------
_GL = threading.Lock()


class One:
    """V1.6.32 顯示卡一次只算一個模型（TLM_AI_GL=1）：有的驅動三個模型同時算會整個當掉；排隊算慢一點點，解影片、準備還是同時做."""
    def __init__(self, s): self.s = s
    def __getattr__(self, k): return getattr(self.s, k)
    def run(self, *a):
        with _GL: return self.s.run(*a)


class Models:
    def __init__(self, cpu=False, only=()):
        import onnxruntime as ort
        self.ort = ort
        av = ort.get_available_providers()
        pv = (['DmlExecutionProvider'] if 'DmlExecutionProvider' in av and not cpu else []) + (['CUDAExecutionProvider'] if 'CUDAExecutionProvider' in av and not cpu else []) + ['CPUExecutionProvider']
        dv_ = os.environ.get('TLM_AI_DEV') or ''                                # V1.6.42 兩張顯示卡：指定用哪一張；那張跑不起來要講出來，不要偷偷改用 CPU
        if dv_ and pv[0] == 'DmlExecutionProvider': pv[0] = ('DmlExecutionProvider', {'device_id': int(dv_)})
        so = ort.SessionOptions(); so.log_severity_level = 3
        if only: so.intra_op_num_threads = 2                                    # 大頭照不急：最多用兩條，不跟別的搶
        def S(name):
            p = os.path.join(MD, name)
            if os.path.exists(p) and not only:
                try: p = variant(name)
                except Exception as e: self.opt_err = f'{name}：{type(e).__name__} {e}'[:120]      # V1.6.50 做不出省電版：用原本的
            if not os.path.exists(p) or only and name not in only: return None      # 只找臉的不用載聽聲音、CLIP 那兩個大的
            try:
                z = ort.InferenceSession(p, so, providers=pv)
                if isinstance(pv[0], tuple) and z.get_providers()[0] != 'DmlExecutionProvider': raise RuntimeError('這張顯示卡跑不起來')
                return One(z) if os.environ.get('TLM_AI_GL') else z
            except Exception:
                if isinstance(pv[0], tuple): raise
                return ort.InferenceSession(p, so, providers=['CPUExecutionProvider'])
        self.det = S('person.onnx'); self.pose = S('pose.onnx'); self.clip = S('clip.onnx'); self.aud = S('audio.onnx'); self.lmk = S('face106.onnx')   # V1.0.4 🎤 AST；V1.0.5 臉部 106 點
        try:
            with open(os.path.join(MD, 'audio_labels.json'), encoding='utf-8') as f: self.AL = json.load(f)
        except Exception: self.AL = None
        self.dev = 'GPU' if pv[0] != 'CPUExecutionProvider' else 'CPU'
        try:
            used = (self.clip or self.det).get_providers()[0]
            self.dev = 'CPU' if used == 'CPUExecutionProvider' else ('GPU(' + used.replace('ExecutionProvider', '') + ')')
        except Exception: pass
        self.P = None
        try:
            with open(os.path.join(MD, 'prompts.json'), encoding='utf-8') as f: self.P = json.load(f)
            self.PK = [k for k in self.P['keys']]
            self.PE = np.asarray(self.P['emb'], np.float32)                     # 每一類的平均文字向量（已正規化）
        except Exception: self.P = None
        if self.clip is not None:
            ci = self.clip.get_inputs()[0]; self.clip_in = ci.name; self.clip_f16 = 'float16' in ci.type
            outs = [o.name for o in self.clip.get_outputs()]
            self.clip_out = 'image_embeds' if 'image_embeds' in outs else outs[0]
        if self.det is not None:
            di = self.det.get_inputs()[0]; self.det_in = di.name; self.det_f16 = 'float16' in di.type
            sh = di.shape; self.det_hw = (int(sh[2]) if isinstance(sh[2], int) else 640, int(sh[3]) if isinstance(sh[3], int) else 640)
        if self.pose is not None:
            pi = self.pose.get_inputs()[0]; self.pose_in = pi.name; self.pose_f16 = 'float16' in pi.type
            sh = pi.shape; self.pose_hw = (int(sh[2]) if isinstance(sh[2], int) else 256, int(sh[3]) if isinstance(sh[3], int) else 192)

    # --- 找人（YOLOX，mmdeploy end2end：輸出 dets [x1,y1,x2,y2,分數]、labels）---
    def det_prep(self, img):
        if self.det is None: return None
        H, W = self.det_hw; h, w = img.shape[:2]; r = min(H / h, W / w)
        nh, nw = int(round(h * r)), int(round(w * r))
        x = np.full((H, W, 3), 114, np.uint8)
        x[:nh, :nw] = _resize(img, nw, nh)
        x = x[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float16 if self.det_f16 else np.float32)   # BGR、不正規化（YOLOX 的做法）
        return x, r, h, w

    def persons(self, img, pre=None):
        if self.det is None: return []
        x, r, h, w = pre or self.det_prep(img)
        out = self.det.run(None, {self.det_in: x})
        dets = np.asarray(out[0])[0]; labels = np.asarray(out[1])[0] if len(out) > 1 else np.zeros(len(dets))
        R = []
        for d, l in zip(dets, labels):
            if int(l) != 0 or float(d[4]) < 0.35: continue
            x1, y1, x2, y2 = [float(v) / r for v in d[:4]]
            x1 = max(0.0, x1); y1 = max(0.0, y1); x2 = min(float(w), x2); y2 = min(float(h), y2)
            if (x2 - x1) * (y2 - y1) < 0.01 * w * h: continue                   # 太小的（背景裡的人、海報）不算
            R.append((x1, y1, x2, y2, float(d[4])))
        R.sort(key=lambda b: -(b[2] - b[0]) * (b[3] - b[1]) * b[4])
        return R[:4]

    # --- 關節點（RTMPose，SimCC）---
    def keypoints(self, img, box):
        if self.pose is None: return None
        H, W = self.pose_hw
        x1, y1, x2, y2 = box[:4]; cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        bw, bh = (x2 - x1) * 1.25, (y2 - y1) * 1.25
        if bw / bh > W / H: bh = bw * H / W
        else: bw = bh * W / H
        sx, sy = bw / W, bh / H                                                 # 輸入一格＝原圖幾格
        xs = (np.arange(W) + 0.5) * sx + cx - bw / 2; ys = (np.arange(H) + 0.5) * sy + cy - bh / 2
        xi = np.clip(xs.astype(np.int32), 0, img.shape[1] - 1); yi = np.clip(ys.astype(np.int32), 0, img.shape[0] - 1)
        crop = img[yi][:, xi].astype(np.float32)
        oob = ((xs < 0) | (xs >= img.shape[1]))[None, :] | ((ys < 0) | (ys >= img.shape[0]))[:, None]
        crop[oob] = 0
        crop = (crop - np.array([123.675, 116.28, 103.53], np.float32)) / np.array([58.395, 57.12, 57.375], np.float32)
        x = crop.transpose(2, 0, 1)[None].astype(np.float16 if self.pose_f16 else np.float32)
        out = self.pose.run(None, {self.pose_in: x})
        sxc, syc = np.asarray(out[0], np.float32)[0], np.asarray(out[1], np.float32)[0]   # (K, W*2)、(K, H*2)
        kx = sxc.argmax(1) / (sxc.shape[1] / W); ky = syc.argmax(1) / (syc.shape[1] / H)
        sc = np.minimum(sxc.max(1), syc.max(1))
        px = kx * sx + cx - bw / 2; py = ky * sy + cy - bh / 2
        return np.stack([px, py, sc], 1)                                       # 17×3（原圖座標）

    # --- CLIP ---
    def clip_emb(self, imgs):
        if self.clip is None or not imgs: return None
        X = np.stack([_clip_prep(i) for i in imgs]).astype(np.float16 if self.clip_f16 else np.float32)
        e = np.asarray(self.clip.run([self.clip_out], {self.clip_in: X})[0], np.float32)
        return e / np.maximum(1e-6, np.linalg.norm(e, axis=1, keepdims=True))

    def clip_scores(self, E):
        if E is None or self.P is None: return None
        lg = 100.0 * E @ self.PE.T
        lg -= lg.max(1, keepdims=True); p = np.exp(lg); return p / p.sum(1, keepdims=True)


def _resize(img, nw, nh):
    h, w = img.shape[:2]
    yi = np.clip(((np.arange(nh) + 0.5) * h / nh).astype(np.int32), 0, h - 1); xi = np.clip(((np.arange(nw) + 0.5) * w / nw).astype(np.int32), 0, w - 1)
    return img[yi][:, xi]


def _clip_prep(img):
    """CLIP：補成正方形（直的畫面不要切掉頭腳）→ 224 → 正規化."""
    h, w = img.shape[:2]; s = max(h, w)
    sq = np.zeros((s, s, 3), np.uint8); sq[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = img
    x = _resize(sq, 224, 224).astype(np.float32) / 255.0
    x = (x - np.array([0.48145466, 0.4578275, 0.40821073], np.float32)) / np.array([0.26862954, 0.26130258, 0.27577711], np.float32)
    return x.transpose(2, 0, 1)


# ---------------- 姿勢 → 數字 ----------------
L_SH, R_SH, L_HIP, R_HIP, L_KN, R_KN, L_AN, R_AN, L_WR, R_WR, L_EL, R_EL = 5, 6, 11, 12, 13, 14, 15, 16, 9, 10, 7, 8


def pose_feat(M, img, B=None):
    """一張畫面：幾個人、主角（最大的）站著的程度、主角高度比例、關節點（給算動作用，用主角身高正規化）."""
    if B is None: B = M.persons(img)
    o = {'np': len(B), 'st': 0.0, 'h': 0.0, 'kp': None}
    if not B: return o
    b = B[0]; H = img.shape[0]
    o['h'] = round((b[3] - b[1]) / H, 3)
    kp = M.keypoints(img, b)
    if kp is None: return o
    v = kp[:, 2] > 0.3
    # 站著：看得到膝蓋或腳踝、而且髖到膝的垂直距離夠長（坐著時大腿是橫的）
    st = 0.0
    if v[L_HIP] or v[R_HIP]:
        hip_y = np.mean([kp[i, 1] for i in (L_HIP, R_HIP) if v[i]])
        sh_y = np.mean([kp[i, 1] for i in (L_SH, R_SH) if v[i]]) if (v[L_SH] or v[R_SH]) else hip_y - (b[3] - b[1]) * 0.3
        torso = max(1.0, hip_y - sh_y)
        kn = [kp[i, 1] for i in (L_KN, R_KN) if v[i]]
        if kn: st = float(np.clip((np.mean(kn) - hip_y) / torso / 0.8, 0, 1))  # 大腿直的≈軀幹長的 0.8～1 倍；坐著接近 0
        elif any(v[i] for i in (L_AN, R_AN)): st = 0.8
    o['st'] = round(st, 2)
    hh = max(1.0, b[3] - b[1])
    o['kp'] = np.stack([(kp[:, 0] - (b[0] + b[2]) / 2) / hh, (kp[:, 1] - (b[1] + b[3]) / 2) / hh, kp[:, 2]], 1)   # 以主角中心、身高當單位
    o['c'] = ((b[0] + b[2]) / 2 / hh, (b[1] + b[3]) / 2 / hh)
    return o


def motion(prev, cur):
    """兩張之間手腳和身體動了多少（身高當單位）：手腕、手肘、膝蓋、腳踝、髖加上整個人位移."""
    if prev is None or cur is None or prev.get('kp') is None or cur.get('kp') is None: return None
    a, b = prev['kp'], cur['kp']
    ok = (a[:, 2] > 0.3) & (b[:, 2] > 0.3)
    idx = [i for i in (L_WR, R_WR, L_EL, R_EL, L_KN, R_KN, L_AN, R_AN, L_HIP, R_HIP, L_SH, R_SH) if ok[i]]
    if len(idx) < 4: return None
    d = np.hypot(a[idx, 0] - b[idx, 0], a[idx, 1] - b[idx, 1])
    dc = math.hypot(prev['c'][0] - cur['c'][0], prev['c'][1] - cur['c'][1])
    return float(np.median(d) * 0.6 + np.max(d) * 0.2 + dc * 0.2)


def limb_motion(prev, cur):
    """V1.0.2 手腳「相對身體」動了多少（扣掉整個人一起晃：坐辦公椅左右轉、鏡頭晃都不算）：
    以肩膀＋髖的中心當原點，看手腕、手肘、膝蓋、腳踝；回 (手腳, 身體中心) 兩個數字（身高當單位）."""
    if prev is None or cur is None or prev.get('kp') is None or cur.get('kp') is None: return None, None
    a, b = prev['kp'], cur['kp']
    def ctr(k):
        q = [i for i in (L_SH, R_SH, L_HIP, R_HIP) if k[i, 2] > 0.3]
        return (float(np.mean(k[q, 0])), float(np.mean(k[q, 1]))) if len(q) >= 2 else None
    ca, cb = ctr(a), ctr(b)
    if ca is None or cb is None: return None, None
    ok = (a[:, 2] > 0.3) & (b[:, 2] > 0.3)
    idx = [i for i in (L_WR, R_WR, L_EL, R_EL, L_KN, R_KN, L_AN, R_AN) if ok[i]]
    if len(idx) < 2: return None, None
    d = np.hypot((a[idx, 0] - ca[0]) - (b[idx, 0] - cb[0]), (a[idx, 1] - ca[1]) - (b[idx, 1] - cb[1]))
    return float(np.median(d)), float(math.hypot(ca[0] - cb[0] + prev['c'][0] - cur['c'][0], ca[1] - cb[1] + prev['c'][1] - cur['c'][1]))


def merge_win(W, gap=5.0):
    W = sorted(W); o = []
    for a, b in W:
        if o and a <= o[-1][1] + gap: o[-1] = (o[-1][0], max(o[-1][1], b))
        else: o.append((a, b))
    return o


def auto_windows(kf, dur, max_min=60.0):
    """從關鍵格自己挑「可能在跳舞」的段落：主角站著（1～2 個人）或 CLIP 覺得像跳舞；前後各多 8 秒、隔不到 20 秒的併起來、至少 10 秒；
    總長超過 max_min 分鐘就留分數高的."""
    T = kf.get('t') or []; C = (kf.get('clip') or {}).get('dance') or [0.0] * len(T)
    hits = []
    for i, t in enumerate(T):
        st = kf['st'][i] if 1 <= kf['np'][i] <= 2 else 0.0
        sc = max(st, min(1.0, float(C[i]) * 1.6))
        if sc >= 0.5: hits.append((t, sc))
    W = []
    for t, sc in hits:
        if W and t - 8 <= W[-1][1] + 20: W[-1][1] = t + 8; W[-1][2].append(sc)
        else: W.append([max(0.0, t - 8), t + 8, [sc]])
    W = [(a, min(b, dur or b), sum(s) / len(s)) for a, b, s in W if (min(b, dur or b) - a) >= 10]
    W.sort(key=lambda w: -w[2]); o = []; tot = 0.0
    for a, b, sc in W:
        if tot + (b - a) > max_min * 60: continue
        o.append((round(a, 1), round(b, 1))); tot += b - a
    return sorted(o)


# ---------------- 聲音：音量、節拍、像不像音樂 ----------------
def audio_feat(ff, src, dur, ctl):
    SR = 11025; HOP = 256; WIN = 1024
    cmd = [ff, '-hide_banner', '-nostats', '-loglevel', 'error', '-i', src, '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', 'pipe:1']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=NOWIN)
    rms = []; flux = []; flat = []; prev = None; buf = np.zeros(0, np.float32); hann = np.hanning(WIN).astype(np.float32)
    try:
        while True:
            b = p.stdout.read(SR * 2 * 10)
            if not b: break
            x = np.frombuffer(b[:len(b) // 2 * 2], np.int16).astype(np.float32) / 32768.0
            buf = np.concatenate([buf, x])
            n = (len(buf) - WIN) // HOP + 1
            if n <= 0: continue
            idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
            fr = buf[idx] * hann
            S = np.abs(np.fft.rfft(fr, axis=1)).astype(np.float32)
            lS = np.log1p(S * 10)
            dS = np.maximum(0, lS - np.concatenate([lS[:1] if prev is None else prev[None], lS[:-1]])); prev = lS[-1].copy(); flux.extend(dS.sum(1).tolist())
            rms.extend(np.sqrt((fr ** 2).mean(1)).tolist())
            g = np.exp(np.log(S[:, 4:200] + 1e-6).mean(1)) / (S[:, 4:200].mean(1) + 1e-6)   # 頻譜平坦度（說話、雜音高；音樂低）
            flat.extend(g.tolist())
            buf = buf[n * HOP:]
            if ctl:
                ctl.check()
    finally:
        try: p.kill()
        except Exception: pass
    fps = SR / HOP; N = int(len(rms) / fps)
    R = np.asarray(rms, np.float32); F = np.asarray(flux, np.float32); G = np.asarray(flat, np.float32)
    o_rms = []; o_bt = []; o_mu = []
    for s in range(N):
        a, b = int(s * fps), int((s + 1) * fps)
        o_rms.append(round(float(R[a:b].mean()) if b > a else 0.0, 4))
        # 節拍：前後 4 秒的起音曲線，自我相關在 0.3～1.0 秒（60～200 BPM）有沒有明顯的峰
        a2, b2 = max(0, int((s - 4) * fps)), min(len(F), int((s + 4) * fps))
        e = F[a2:b2] - F[a2:b2].mean() if b2 - a2 > fps * 3 else None
        bt = 0.0
        if e is not None and e.std() > 1e-6:
            ac = np.correlate(e, e, 'full')[len(e) - 1:]; ac = ac / (ac[0] + 1e-9)
            lo, hi = int(0.3 * fps), int(1.0 * fps)
            if hi < len(ac): bt = float(max(0.0, ac[lo:hi].max()))
        o_bt.append(round(bt, 3))
        o_mu.append(round(float(np.clip(1.0 - G[a:b].mean() * 3, 0, 1)) if b > a else 0.0, 3))
    return {'rms': o_rms, 'bt': o_bt, 'mu': o_mu}


# ---------------- V1.0.4 🎤 唱歌：AST 每 5 秒看 10 秒聲音 → 唱歌／講話／音樂 機率 ----------------
_MELB = None
def _kaldi_fbank(x):
    """16kHz 單聲道 → 128 維 log mel（照 torchaudio kaldi.fbank：25ms／10ms、hanning、預強調 0.97、去直流）."""
    global _MELB
    L = len(x); n = 1 + (L - 400) // 160
    if n <= 0: return np.zeros((0, 128), np.float32)
    idx = np.arange(400)[None, :] + 160 * np.arange(n)[:, None]
    fr = x[idx].astype(np.float64); fr = fr - fr.mean(1, keepdims=True)
    fr = np.concatenate([fr[:, :1] * (1 - 0.97), fr[:, 1:] - 0.97 * fr[:, :-1]], 1)
    fr = fr * np.hanning(400)[None, :]
    sp = np.abs(np.fft.rfft(fr, 512, axis=1)) ** 2
    if _MELB is None:
        mel = lambda f: 1127.0 * np.log(1 + f / 700.0)
        lo, hi = mel(20.0), mel(8000.0); c = np.linspace(lo, hi, 130)
        fm = mel(np.arange(257) * 16000.0 / 512)
        B = np.zeros((128, 257))
        for m in range(128):
            l_, ce, r_ = c[m], c[m + 1], c[m + 2]
            up = (fm - l_) / (ce - l_); dn = (r_ - fm) / (r_ - ce)
            B[m] = np.maximum(0, np.minimum(up, dn))
        B[:, 256] = 0; _MELB = B
    return np.log(np.maximum(sp @ _MELB.T, np.finfo(np.float32).eps)).astype(np.float32)

def sing_feat(M, ff, src, dur, ctl, url=False):
    if not M.aud or not M.AL: return None
    SR = 16000; WIN = 163840; HOP = 5 * SR                                       # 10.24 秒一窗、每 5 秒一次
    cmd = [ff, '-hide_banner', '-nostats', '-loglevel', 'error'] + (['-reconnect', '1'] if url else []) + ['-i', src, '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', 'pipe:1']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=NOWIN)
    nm = M.aud.get_inputs()[0].name; buf = np.zeros(0, np.float32); t = 0.0; P = []
    gs, gp, gm = M.AL['sing'], M.AL['speech'], M.AL['music']
    def run(w, t_):
        fb = _kaldi_fbank(w)[:1024]
        if len(fb) < 1024: fb = np.pad(fb, ((0, 1024 - len(fb)), (0, 0)))
        fb = (fb - (-4.2677393)) / (4.5689974 * 2)
        lg = M.aud.run(None, {nm: fb[None].astype(np.float32)})[0][0]
        pr = 1 / (1 + np.exp(-lg))
        P.append([round(t_, 1), round(float(pr[gs].max()), 3), round(float(pr[gp].max()), 3), round(float(pr[gm].max()), 3)])
    try:
        while True:
            b = p.stdout.read(SR * 2 * 20)
            if not b: break
            buf = np.concatenate([buf, np.frombuffer(b[:len(b) // 2 * 2], np.int16).astype(np.float32) / 32768.0])
            while len(buf) >= WIN:
                run(buf[:WIN], t); buf = buf[HOP:]; t += 5.0
                if ctl: ctl.check(); ctl.say('🎤 聽唱歌', min(99, t / max(1, dur) * 100))
        if len(buf) > SR * 3: run(buf, t)
    finally:
        try: p.kill()
        except Exception: pass
    return {'hop': 5, 'w': 10.24, 'p': P}                                       # p：[開始秒, 唱歌, 講話, 音樂]


# ---------------- V1.0.5 🎤 嘴巴有沒有在動（主播自己唱 vs 背景放原唱） ----------------
def mouth_open(M, img):
    """一張畫面 → 主角嘴巴張開程度（嘴唇上下高度 ÷ 臉寬）；看不到臉 → None."""
    if not M.lmk: return None
    B = M.persons(img)
    if not B: return None
    kp = M.keypoints(img, B[0])
    if kp is None: return None
    v = kp[:, 2] > 0.3
    if not (v[0] and (v[1] or v[2])): return None
    pts = [kp[i, :2] for i in (0, 1, 2) if v[i]]; cx, cy = np.mean(pts, 0)
    s = 0.0
    if v[3] and v[4]: s = abs(kp[3, 0] - kp[4, 0]) * 1.1
    if v[1] and v[2]: s = max(s, abs(kp[1, 0] - kp[2, 0]) * 2.4)
    if s < 16: return None
    side = s * 1.5; x0 = int(cx - side / 2); y0 = int(cy + 0.1 * s - side / 2); sd = int(side)
    H, W = img.shape[:2]; pad = np.zeros((sd, sd, 3), np.uint8)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + sd), min(H, y0 + sd)
    if xb <= xa or yb <= ya: return None
    pad[ya - y0:yb - y0, xa - x0:xb - x0] = img[ya:yb, xa:xb]
    x = _resize(pad, 192, 192).astype(np.float32).transpose(2, 0, 1)[None]
    o = M.lmk.run(None, {M.lmk.get_inputs()[0].name: x})[0][0].reshape(-1, 2)[:106]
    o = (o + 1) * 96
    fw = float(o[0:33, 0].max() - o[0:33, 0].min())
    if fw < 20: return None
    lip = o[52:72]
    return round(float((lip[:, 1].max() - lip[:, 1].min()) / fw), 4)

def mouth_feat(M, ff, src, sg, ctl, url=False, thr=0.35, maxs=60.0, fps=2.0):
    """唱歌那幾段（sg 每 5 秒的機率 ≥ thr）每段最多看 60 秒、每秒 2 張的嘴巴張開程度 → [[秒, 張開程度或 -1]]."""
    if not M.lmk or not sg or not sg.get('p'): return None
    W = []
    for t, s_, sp, mu in sg['p']:
        if s_ >= thr and s_ >= sp * 0.6:
            if W and t - W[-1][1] <= 10: W[-1][1] = t + 10.24
            else: W.append([t, t + 10.24])
    out = []
    for a, b in [w for w in W if w[1] - w[0] >= 30][:8]:
        d = min(maxs, b - a); a2 = a + max(0.0, (b - a - d) / 2)
        cmd = [ff, '-hide_banner', '-nostats', '-loglevel', 'error', '-ss', f'{a2:.2f}', '-t', f'{d:.2f}'] + (['-reconnect', '1'] if url else []) + ['-i', src, '-an', '-sn',
               '-vf', f'fps={fps},scale=540:960:force_original_aspect_ratio=decrease,pad=540:960:(ow-iw)/2:(oh-ih)/2', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=NOWIN); n = 540 * 960 * 3; k = 0
        try:
            while True:
                bb = p.stdout.read(n)
                if not bb or len(bb) < n: break
                if ctl: ctl.check(); ctl.say('🎤 看嘴巴', 99)
                try: mo = mouth_open(M, np.frombuffer(bb, np.uint8).reshape(960, 540, 3))
                except Exception: mo = None
                out.append([round(a2 + k / fps, 1), -1 if mo is None else mo]); k += 1
        finally:
            try: p.kill()
            except Exception: pass
    return out


# ---------------- V1.6.50 半精度：把 ONNX 的 FP32 換成 FP16（只用標準函式庫＋numpy；工人的執行環境沒有 onnx 套件） ----------------
def _rv(b, i):
    s = r = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, i


def _wv(n):
    o = bytearray()
    while True:
        c = n & 127; n >>= 7
        if n: o.append(c | 128)
        else: o.append(c); return bytes(o)


def _pp(b):
    i = 0; o = []; n = len(b)
    while i < n:
        k, i = _rv(b, i); f, w = k >> 3, k & 7
        if w == 0: v, i = _rv(b, i)
        elif w == 1: v = b[i:i + 8]; i += 8
        elif w == 2: l, i = _rv(b, i); v = b[i:i + l]; i += l
        elif w == 5: v = b[i:i + 4]; i += 4
        else: raise ValueError('ONNX 格式看不懂')
        o.append((f, w, v))
    return o


def _pw(L):
    o = []
    for f, w, v in L:
        o.append(_wv(f << 3 | w))
        if w == 0: o.append(_wv(v))
        else:
            if w == 2: o.append(_wv(len(v)))
            o.append(bytes(v))
    return b''.join(o)


def _s(v): return bytes(v).decode()


def _t16(b):
    """一個 TensorProto：FP32 → FP16（太大的夾住、太小的不要變成 0）."""
    T = _pp(b)
    if next((v for f, w, v in T if f == 2), 0) != 1: return None
    raw = next((v for f, w, v in T if f == 9), None)
    if raw is not None: a = np.frombuffer(raw, '<f4')
    else: a = np.concatenate([np.frombuffer(v, '<f4') for f, w, v in T if f == 4] or [np.zeros(0, '<f4')])
    if any(f in (13, 14) for f, w, v in T): raise ValueError('權重放在別的檔')
    b_ = np.clip(a, -65504, 65504); m = np.abs(b_); b_ = np.where((m > 0) & (m < 1e-7), np.sign(b_) * 1e-7, b_).astype('<f2')
    return _pw([(f, w, 10 if f == 2 else v) for f, w, v in T if f not in (4, 9)] + [(9, 2, b_.tobytes())])


def to16(src, dst, keep=('Exp',)):
    """keep＝這幾種運算和它後面的都留 FP32（算框的座標、挑框）. 進出的格式也變 FP16（程式本來就會看格式）."""
    M = _pp(memoryview(open(src, 'rb').read())); G = _pp(next(v for f, w, v in M if f == 7)); N = []; TY = {}; INI = {}
    for f, w, v in G:
        if f == 5: t = _pp(v); nm = next(_s(x) for a, _, x in t if a == 8); TY[nm] = next(x for a, _, x in t if a == 2); INI[nm] = v
        if f == 11:
            t = _pp(v); nm = next(_s(x) for a, _, x in t if a == 1)
            if nm not in TY: TY[nm] = next(x for a, _, x in _pp(next(x for a, _, x in _pp(next(x for a, _, x in t if a == 2)) if a == 1)) if a == 1)
    for f, w, v in G:
        if f == 1:
            n = _pp(v); N.append({'i': [_s(x) for a, _, x in n if a == 1], 'o': [_s(x) for a, _, x in n if a == 2], 'op': next(_s(x) for a, _, x in n if a == 4), 'at': {next(_s(y) for q, _, y in _pp(x) if q == 1): x for a, _, x in n if a == 5}, 'r': n})
    low = set()                                                                 # 留 FP32 的運算（連後面的）
    f32 = set()                                                                 # 留 FP32 的資料
    for k, n in enumerate(N):
        op, I, O = n['op'], n['i'], n['o']; t = TY.get(I[0], 1) if I else 1
        if op == 'Shape': t = 7
        elif op in ('Less', 'Equal', 'Greater', 'Not', 'And', 'Or'): t = 9
        elif op == 'Where': t = TY.get(I[1], 1)
        elif op == 'NonMaxSuppression': t = 7
        elif op == 'Cast': t = next(x for a, _, x in _pp(n['at']['to']) if a == 3)
        elif op in ('Constant', 'ConstantOfShape'): t = next(x for a, _, x in _pp(next(x for a, _, x in _pp(n['at']['value']) if a == 5)) if a == 2) if 'value' in n['at'] else 1
        for j, o in enumerate(O): TY[o] = 7 if op == 'TopK' and j else t
        if op in keep or op == 'NonMaxSuppression' or any(i in f32 for i in I):
            low.add(k); f32.update(o for o in O if TY[o] == 1)
    CO = {o for n in N if n['op'] == 'Constant' for o in n['o'] if TY[o] == 1}; need = set(); out = []; C = {}; new = []
    def cast(nm, to):                                                           # 兩邊格式不同的地方補一個轉換
        k = (nm, to)
        if k not in C:
            C[k] = nm + ('__f32' if to == 1 else '__f16')
            new.append((1, 2, _pw([(1, 2, nm.encode()), (2, 2, C[k].encode()), (3, 2, C[k].encode() + b'_c'), (4, 2, b'Cast'), (5, 2, _pw([(1, 2, b'to'), (3, 0, to), (20, 0, 2)]))])))
        return C[k]
    for k, n in enumerate(N):
        new.clear(); I = []
        for j, i in enumerate(n['i']):
            fl = bool(i) and TY.get(i, 1) == 1; w32 = k in low or n['op'] == 'Resize' and j in (1, 2)
            if fl and w32:
                if i in INI: need.add(i); i = i + '__k32'
                elif i not in f32: i = cast(i, 1)
            elif fl and i in f32: i = cast(i, 10)
            I.append(i)
        r = []; ii = iter(I)
        for a, w, x in n['r']:
            if a == 1: x = next(ii).encode()
            elif a == 5 and n['op'] in ('Constant', 'ConstantOfShape') and k not in low:
                A = _pp(x); x = _pw([(q, z, (_t16(y) or y) if q == 5 else y) for q, z, y in A])
            elif a == 5 and n['op'] == 'Cast' and k not in low: A = _pp(x); x = _pw([(q, z, 10 if q == 3 and y == 1 else y) for q, z, y in A])
            r.append((a, w, x))
        out += new; out.append((1, 2, _pw(r)))
    H = []
    for f, w, v in G:
        if f in (1, 13): continue
        if f == 5:
            nm = next(_s(x) for a, _, x in _pp(v) if a == 8)
            if nm in need: H.append((5, 2, _pw([(a, z, (nm + '__k32').encode() if a == 8 else x) for a, z, x in _pp(v)])))
            v = _t16(v) or v
        elif f in (11, 12):
            t = _pp(v); nm = next(_s(x) for a, _, x in t if a == 1)
            if not (f == 12 and nm in f32) and TY.get(nm) == 1:
                q = lambda b, F: _pw([(a, z, F(x) if a == 1 else x) for a, z, x in _pp(b)])
                v = _pw([(a, z, q(x, lambda y: q(y, lambda e: 10)) if a == 2 else x) for a, z, x in t])
        H.append((f, w, v))
    g = _pw(out + H); tp = f'{dst}.{os.getpid()}.tmp'
    with open(tp, 'wb') as h: h.write(_pw([(f, w, g if f == 7 else v) for f, w, v in M]))
    os.replace(tp, dst); return dst


def narrow(src, dst, W=384):
    """找人的模型固定看 640×640；直的影片縮好只有 360×640，右邊 280 格都是補的灰邊 → 裁成 640×384（位置、比例都不變，少算四成）."""
    M = _pp(memoryview(open(src, 'rb').read())); G = _pp(next(v for f, w, v in M if f == 7)); A = {}; hit = 0
    for f, w, v in G:
        if f == 5:
            t = _pp(v); nm = next(_s(x) for a, _, x in t if a == 8); raw = next((x for a, _, x in t if a == 9), None); d = [x for a, _, x in t if a == 1]
            if raw is not None and d in ([8400, 2], [4], [6]): A[nm] = (d, raw, next(x for a, _, x in t if a == 2))
    P = {n: np.frombuffer(r, '<f4').reshape(8400, 2) for n, (d, r, ty) in A.items() if d == [8400, 2] and ty == 1}
    if len(P) != 2: raise ValueError('找人的模型跟想的不一樣')
    st = next(p for p in P.values() if (p > 0).all()); xy = next(p for p in P.values() if not (p > 0).all()); ok = xy[:, 0] < W
    H = []
    for f, w, v in G:
        if f == 13: continue
        if f == 5:
            t = _pp(v); nm = next(_s(x) for a, _, x in t if a == 8)
            if nm in P: r = P[nm][ok]; v = _pw([(8, 2, nm.encode()), (2, 0, 1), (1, 0, len(r)), (1, 0, 2), (9, 2, r.tobytes())]); hit += 1
            elif nm in A and A[nm][2] == 7 and list(np.frombuffer(A[nm][1], '<i8')) == [1, 12, 320, 320]: v = _pw([(8, 2, nm.encode()), (2, 0, 7), (1, 0, 4), (9, 2, np.asarray([1, 12, 320, W // 2], '<i8').tobytes())]); hit += 1
        elif f == 11:
            k = [0]
            def dim(x):
                k[0] += 1; return _pw([(1, 0, W)]) if k[0] == 4 else x
            q = lambda b, i, F: _pw([(a, z, F(x) if a == i else x) for a, z, x in _pp(b)]); v = q(v, 2, lambda y: q(y, 1, lambda e: q(e, 2, lambda s: q(s, 1, dim))))
        H.append((f, w, v))
    if hit != 3 or not len(st): raise ValueError('找人的模型跟想的不一樣')
    g = _pw(H); tp = f'{dst}.{os.getpid()}.tmp'
    with open(tp, 'wb') as h: h.write(_pw([(f, w, g if f == 7 else v) for f, w, v in M]))
    os.replace(tp, dst); return dst


OPT = set((os.environ.get('TLM_AI_OPT') or '').split(',')) - {''}               # f16 半精度、nw 不算灰邊、half 找人隔一張


def variant(name):
    """照 OPT 要用哪個檔；沒有就現場做一份（幾秒，做一次就好），做不出來＝用原本的."""
    p = os.path.join(MD, name); tg = [t for t in (('nw',) if name == 'person.onnx' else ()) + (('f16',) if name in ('person.onnx', 'pose.onnx', 'clip.onnx') else ()) if t in OPT]
    if not tg or not os.path.exists(p): return p
    z = p
    for i, t in enumerate(tg):
        q = os.path.join(MD, 'opt', f"{name[:-5]}.{'.'.join(tg[:i + 1])}.v1.onnx"); os.makedirs(os.path.dirname(q), exist_ok=True)
        if not os.path.exists(q) or os.path.getmtime(q) < os.path.getmtime(p): (narrow if t == 'nw' else to16)(z, q)
        z = q
    return z


def half(it, M):
    """找人隔一張找：中間那張用前後兩張的框平均（人數一樣、兩個框重疊夠多才用；不然照樣找）.  it＝(…, 畫面, 準備好的). 每一段換段的時候重來."""
    def iou(a, b):
        w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1]); i = max(0.0, w) * max(0.0, h); return i / max(1e-6, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)
    A = None; mid = None
    for z in it:
        if A is not None and z[0] != A[0][0]:                                   # 換一段
            if mid is not None: yield mid[:-1] + (M.persons(mid[-2], mid[-1]),); mid = None
            A = None
        if A is None: b = M.persons(z[-2], z[-1]); A = (z, b); yield z[:-1] + (b,); continue
        if mid is None: mid = z; continue
        b = M.persons(z[-2], z[-1]); a = A[1]
        if len(a) == len(b) and all(iou(p, q) > 0.6 for p, q in zip(a, b)): m = [tuple((p + q) / 2 for p, q in zip(x, y)) for x, y in zip(a, b)]
        else: m = M.persons(mid[-2], mid[-1])
        yield mid[:-1] + (m,); yield z[:-1] + (b,); A = (z, b); mid = None
    if mid is not None: yield mid[:-1] + (M.persons(mid[-2], mid[-1]),)


# ---------------- 主流程 ----------------
def scan(a):
    ctl = Ctl(a.ctl, a.prog); t0 = time.time()
    ctl.say('準備', 0)
    M = Models(cpu=a.cpu)
    dur = ff_dur(a.ff, a.src) or float(a.dur or 0)
    out = {'v': 1, 'ver': VER, 'dev': M.dev, 'dur': round(dur, 1), 'src': os.path.basename(a.src) if not re.match(r'https?://', a.src) else 'url'}
    # 1) 整支的關鍵格：找人、站著、CLIP（本機檔：只解關鍵格；網址：整支解、每 kf_step 秒一張，360P 很輕）
    url = bool(re.match(r'https?://', a.src))
    hw = [] if a.cpu else ['-hwaccel', 'auto']
    if url:
        kin = ['-reconnect', '1', '-reconnect_streamed', '1', '-reconnect_delay_max', '10'] + hw; kvf = f'fps=1/{a.kf_step}'; KTS = None
    else:
        ctl.say('找關鍵格', 0); KTS = Bg(ff_keytimes, a.ff, a.src)
        kin = ['-skip_frame', 'nokey'] + hw; kvf = 'null'
    AU = Bg(audio_feat, a.ff, a.src, dur, ctl) if not a.no_audio else None         # 聽節拍：一開始就在旁邊做
    KT, KN, KS, KH, EB = [], [], [], [], []; batch = []; FU = []; CQ = queue.Queue(3); ER = []
    def clip_run():                                                             # CLIP 自己一條線
        while True:
            b = CQ.get()
            if b is None: return
            try:
                if not ER: FU.append(M.clip_emb(b))
            except BaseException as e: ER.append(e)
    ct = threading.Thread(target=clip_run, daemon=True); ct.start()
    def flush():
        if batch: CQ.put(list(batch)); batch.clear()
    def src_kf():
        last = -99.0; kts = KTS.get() if KTS is not None else None
        for i, img in enumerate(ff_frames(a.ff, a.src, kin, kvf, ctl)):
            if kts is None: t = i * a.kf_step + a.kf_step / 2
            elif i < len(kts): t = kts[i]
            else: break
            if t - last < a.kf_step * 0.8: continue                             # 關鍵格太密（有的 1 秒一個）就跳過一些
            last = t; yield t, img
    def line(it, hf=False):                                                               # 解影片 → 準備 → 找人，各自一條線；這邊接著做關節
        x = stage(it, lambda z: z + (M.det_prep(z[-1]),), 12)
        if hf: return stage(half(x, M), None, 12)                               # V1.6.50
        return stage(x, lambda z: z[:-1] + (M.persons(z[-2], z[-1]),), 12)
    for t, img, B in line(src_kf()):
        pf = pose_feat(M, img, B)
        KT.append(round(t, 2)); KN.append(pf['np']); KS.append(pf['st']); KH.append(pf['h'])
        batch.append(img)
        if len(batch) >= 16: flush()
        ctl.say('看關鍵畫面', min(99, t / max(1, dur) * 100))
    flush(); CQ.put(None); ct.join()
    if ER: raise ER[0]
    for E in FU:
        if E is not None: EB.extend(E)
    kf = {'t': KT, 'np': KN, 'st': KS, 'h': KH}
    if EB:
        E = np.asarray(EB, np.float32); P = M.clip_scores(E)
        if P is not None:
            kf['clip'] = {k: [round(float(v), 3) for v in P[:, i]] for i, k in enumerate(M.PK)}
        # 每 10 秒平均一個向量（給 TikLive 學 👍👎）
        bk = {}
        for t, e in zip(KT, E): bk.setdefault(int(t // 10), []).append(e)
        ks = sorted(bk); EM = np.stack([np.mean(bk[k], 0) for k in ks]); EM /= np.maximum(1e-6, np.linalg.norm(EM, axis=1, keepdims=True))
        kf['e10'] = {'k': ks, 'd': base64.b64encode(EM.astype(np.float16).tobytes()).decode()}
    out['kf'] = kf
    # 2) 指定的段落（--win）＋自己從關鍵格挑的（--auto-win：站著、或 CLIP 覺得像跳舞）：每秒 4 張看手腳動作
    W = []
    for s in (a.win or '').split(','):
        m = re.match(r'^\s*([\d.]+)-([\d.]+)\s*$', s)
        if m and float(m.group(2)) > float(m.group(1)): W.append((float(m.group(1)), float(m.group(2))))
    if a.auto_win:
        aw = auto_windows(kf, dur, a.auto_max)
        out['aw'] = aw; W = merge_win(W + aw)
    DN = []; tot = sum(b - a_ for a_, b in W) or 1; done = 0.0
    def src_dn():                                                               # 一段接一段連著解，前一段還在算、下一段已經在解了
        for w, (wa, wb) in enumerate(W):
            din = ['-ss', f'{wa:.2f}'] + hw
            if url: din = ['-reconnect', '1', '-reconnect_streamed', '1'] + din
            for k, img in enumerate(ff_frames(a.ff, a.src, din + ['-t', f'{wb - wa:.2f}'], f'fps={a.dense}', ctl)): yield w, k, img
    DN = [{'a': wa, 'b': wb, 't': [], 'mv': [], 'st': [], 'np': [], 'ml': [], 'mt': []} for wa, wb in W]; DO = [0.0]
    for wa, wb in W: DO.append(DO[-1] + wb - wa)
    prev = None; cw = -1
    for w, k, img, B in line(src_dn(), 'half' in OPT):
        if w != cw: cw = w; prev = None
        o = DN[w]; t = k / a.dense
        pf = pose_feat(M, img, B); mv = motion(prev, pf); ml, mt = limb_motion(prev, pf); prev = pf if pf.get('kp') is not None else prev
        o['t'].append(round(o['a'] + t, 2)); o['mv'].append(None if mv is None else round(mv, 4)); o['st'].append(pf['st']); o['np'].append(pf['np'])
        o['ml'].append(None if ml is None else round(ml, 4)); o['mt'].append(None if mt is None else round(mt, 4))
        ctl.say('看段落動作', min(99, (DO[w] + t) / tot * 100))
    out['dn'] = DN
    # 3) 聲音
    if getattr(a, 'sing', False):                                               # V1.0.4 🎤 有勾唱歌的主播才聽
        try: out['sg'] = sing_feat(M, a.ff, a.src, dur, ctl, url)
        except Exception as e: out['sg_err'] = str(e)[:200]
        try: out['mo'] = mouth_feat(M, a.ff, a.src, out.get('sg'), ctl, url)    # V1.0.5 唱歌那幾段看嘴巴
        except Exception as e: out['mo_err'] = str(e)[:200]
    if not a.no_audio:
        try: out['au'] = AU.get()
        except Exception as ex: out['au_err'] = str(ex)[:200]
    # 4) 小圖（YouTube 那種沒有影片檔的，卡片封面用）
    if a.thumbs:
        TH = {}
        tl = [str(round((wa + wb) / 2, 1)) for wa, wb in W] if a.thumbs == 'auto' else a.thumbs.split(',')   # auto＝每個段落的中間
        for x in tl[:60]:
            try: tt = float(x)
            except Exception: continue
            try:
                r_ = subprocess.run([a.ff, '-hide_banner', '-loglevel', 'error', '-ss', f'{tt:.2f}'] + (['-reconnect', '1'] if url else []) + ['-i', a.src, '-frames:v', '1',
                                     '-vf', 'scale=270:-2', '-q:v', '5', '-f', 'image2', '-c:v', 'mjpeg', 'pipe:1'], capture_output=True, timeout=120, creationflags=NOWIN)
                if r_.stdout[:2] == b'\xff\xd8': TH[str(x)] = base64.b64encode(r_.stdout).decode()
            except Exception: pass
        out['th'] = TH
        if a.thumbs == 'auto' and not url:                                      # V1.5.69 每 30 秒一張小圖（只解關鍵格，一小時的影片幾秒鐘）：搜尋結果看得到畫面
            try:
                r_ = subprocess.run([a.ff, '-hide_banner', '-loglevel', 'error', '-skip_frame', 'nokey', '-i', a.src, '-an', '-sn', '-vf', 'fps=1/30,scale=160:-2', '-q:v', '7', '-frames:v', '1500', '-f', 'image2pipe', '-c:v', 'mjpeg', 'pipe:1'], capture_output=True, timeout=600, creationflags=NOWIN)
                P = [b'\xff\xd8\xff' + x for x in r_.stdout.split(b'\xff\xd8\xff')[1:]]
                if P: out['pv'] = {'s': 30, 'd': [base64.b64encode(x).decode() for x in P]}
            except Exception: pass
    out['secs'] = round(time.time() - t0, 1); out['fast'] = FAST; out['opt'] = '' if getattr(M, 'opt_err', '') else ','.join(sorted(OPT))
    if getattr(M, 'opt_err', ''): out['opt_err'] = M.opt_err
    jdump(a.out, out); ctl.say('做完', 100)
    return 0


# ---------- V1.6.24 🖼 大頭照：從幾場影片裡挑一張五官最清楚的（使用者 12/27：「截五場，比較哪一張臉比較清晰，可以辨別出到底是誰」） ----------
def _grab(ff, src, t, w=0):
    """一格畫面 → RGB 陣列；t＝第幾秒，None＝這是一張圖片（bytes 或檔名）."""
    inp = src if isinstance(src, bytes) else None; vf = "scale='min(1080,iw)':-2"
    r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error'] + (['-ss', f'{t:.2f}'] if t is not None else []) + ['-i', 'pipe:0' if inp is not None else src, '-an', '-sn', '-frames:v', '1', '-vf', vf, '-f', 'image2pipe', '-c:v', 'ppm', 'pipe:1'], **({'input': inp} if inp is not None else {'stdin': subprocess.DEVNULL}), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90, creationflags=NOWIN).stdout
    m = re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s', r[:40])
    if not m: return None
    W, H = int(m.group(1)), int(m.group(2)); b = r[m.end():m.end() + W * H * 3]; return np.frombuffer(b, np.uint8).reshape(H, W, 3) if len(b) == W * H * 3 else None


def _sq(img, cx, cy, sd):
    """以 (cx, cy) 為中心切一塊正方形；超出畫面就往裡面移，還是不夠就縮小（不補黑邊）."""
    H, W = img.shape[:2]; sd = int(min(sd, H, W)); x = int(min(max(0, cx - sd / 2), W - sd)); y = int(min(max(0, cy - sd / 2), H - sd)); return img[y:y + sd, x:x + sd]


def face_score(M, img):
    """這一格裡主角的臉有多清楚 → (分數 0～100, 大頭照那一塊, 細項)；看不到臉、不是正面、臉的位置對不起來 → None."""
    B = M.persons(img)
    if not B: return None
    kp = M.keypoints(img, B[0])
    if kp is None or min(kp[0, 2], kp[1, 2], kp[2, 2]) < 0.45: return None      # 鼻子、兩眼都要看得到
    n, a, b = kp[0, :2], kp[1, :2], kp[2, :2]; mid = (a + b) / 2; e = float(np.hypot(*(a - b)))
    if e < 14: return None                                                      # 臉太小，放大也糊
    fr = 1 - min(1.0, abs(float(n[0] - mid[0])) / e / 0.55); up = float(n[1] - mid[1]) / e
    if fr < 0.25 or not 0.1 < up < 1.3 or abs(float(a[1] - b[1])) / e > 0.55: return None      # 側臉、歪太多
    sd = max(e * 2.4, 16); f = _sq(img, mid[0], mid[1] + 0.45 * e, sd); g = _resize(f, 128, 128).astype(np.float32) @ np.array([.299, .587, .114], np.float32)
    lap = float((g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).var()); br = float(g.mean()); eye = 1.0
    if M.lmk:                                                                   # 臉部 106 點：再確認一次真的是臉、眼睛有張開
        q = sd * 1.5; x0, y0 = mid[0] - q / 2, mid[1] + 0.45 * e - q / 2; H, W = img.shape[:2]; pad = np.zeros((int(q), int(q), 3), np.uint8); X, Y = int(x0), int(y0)
        xa, ya, xb, yb = max(0, X), max(0, Y), min(W, X + int(q)), min(H, Y + int(q)); pad[ya - Y:yb - Y, xa - X:xb - X] = img[ya:yb, xa:xb]
        o = (M.lmk.run(None, {M.lmk.get_inputs()[0].name: _resize(pad, 192, 192).astype(np.float32).transpose(2, 0, 1)[None]})[0][0].reshape(-1, 2)[:106] + 1) * 96 * q / 192 + np.array([X, Y], np.float32)
        L = [o[33:43], o[87:97]]; c = [z.mean(0) for z in L]; d = min(np.hypot(*(c[0] - a)) + np.hypot(*(c[1] - b)), np.hypot(*(c[0] - b)) + np.hypot(*(c[1] - a))) / e
        if d > 0.9: return None                                                 # 兩個模型找到的眼睛不在同一個地方 → 不是真的臉（圖案、貼圖、被擋住）
        eye = min(1.0, min(float((z[:, 1].max() - z[:, 1].min()) / max(1e-3, z[:, 0].max() - z[:, 0].min())) for z in L) / 0.30)
    two = len(B) > 1 and (B[1][2] - B[1][0]) * (B[1][3] - B[1][1]) > 0.5 * (B[0][2] - B[0][0]) * (B[0][3] - B[0][1])      # 畫面上有另一個一樣大的人（連線、PK）：不知道是誰，扣分
    s = 100 * (0.35 * min(1.0, lap / 220) + 0.25 * min(1.0, e / 70) + 0.25 * fr + 0.15 * eye) * (1 - min(0.6, max(0, 60 - br, br - 215) / 60)) * (0.55 if two else 1) * (0.6 + 0.4 * float(min(1, kp[:3, 2].min())))
    return round(s, 1), _sq(img, mid[0], mid[1] + 0.35 * e, e * 5.2), {'e': round(e), 'lap': round(lap), 'fr': round(fr, 2), 'eye': round(eye, 2), 'br': round(br), 'two': int(two)}


def _jpeg(ff, img, n=320):
    h, w = img.shape[:2]; r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-i', 'pipe:0', '-frames:v', '1', '-vf', f'scale={n}:{n}:flags=lanczos', '-q:v', '3', '-f', 'image2pipe', '-c:v', 'mjpeg', 'pipe:1'], input=np.ascontiguousarray(img).tobytes(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, creationflags=NOWIN); return r.stdout


def face(a):
    """--src 清單.json：[{k, f 檔案, t:[第幾秒…]} 或 {k, b 圖片 base64}] → --out：每一個來源最好的一張 [{k, t, s, d, b}]，分數高的在前."""
    with open(a.src, encoding='utf-8') as f: L = json.load(f)
    M = Models(cpu=a.cpu, only=('person.onnx', 'pose.onnx', 'face106.onnx')); out = []; ctl = Ctl(a.ctl, a.prog); N = max(1, sum(len(x.get('t') or [0]) for x in L)); i = 0
    for x in L:
        best = None
        for t in (x.get('t') or [None]):
            i += 1; ctl.check(); ctl.say('找臉', 100 * i / N)
            try: im = _grab(a.ff, base64.b64decode(x['b']) if x.get('b') else x['f'], None if x.get('b') else float(t)); r = face_score(M, im) if im is not None else None
            except Exception: r = None
            if r and (best is None or r[0] > best[0]): best = (r[0], r[1].copy(), r[2], t)
        if best: out.append({'k': x['k'], 't': best[3], 's': best[0], 'd': best[2], 'b': base64.b64encode(_jpeg(a.ff, best[1])).decode()})
    out.sort(key=lambda z: -z['s']); jdump(a.out, {'v': 1, 'L': out, 'n': N}); ctl.say('做完', 100); return 0


class NS:
    def __init__(self, **k): self.__dict__.update(k)


def main(argv):
    """只留 scan（其他用原本的 tlm_ai.exe）；自己拆參數，不用 argparse（執行環境裡不一定有）."""
    a = NS(cmd=argv[0], ff='', src='', out='', win='', ctl='', prog='', kf_step=2.0, dense=4.0, cpu=False, no_audio=False, dur=0.0, sing=False, auto_win=False, auto_max=60.0, thumbs='')
    i = 1
    while i < len(argv):
        k = argv[i].lstrip('-').replace('-', '_')
        if not hasattr(a, k): raise ValueError('不認得 ' + argv[i])
        v = getattr(a, k)
        if isinstance(v, bool): setattr(a, k, True); i += 1
        else: setattr(a, k, float(argv[i + 1]) if isinstance(v, float) else argv[i + 1]); i += 2
    return face(a) if a.cmd == 'face' else scan(a)


def _entry():
    try: rc = main(json.loads(os.environ['TLM_AI_ARGS'])) or 0
    except SystemExit as e: rc = int(e.code or 0) if not isinstance(e.code, str) else 1
    except BaseException as ex:                                                 # V1.6.33 顯示卡元件的中文錯誤不是 UTF-8，Python 會改報「解碼失敗」、真正的原因看不到 → 用這台的編碼解回來
        m = ex.object.decode('mbcs' if os.name == 'nt' else 'utf-8', 'replace') if isinstance(ex, UnicodeDecodeError) and isinstance(ex.object, bytes) else str(ex)
        sys.stderr.write('\n' + json.dumps({'ok': False, 'err': f'{type(ex).__name__}: {m[-260:]}'})); rc = 1
    try: sys.stdout.flush(); sys.stderr.flush()
    except Exception: pass
    os._exit(rc)


if os.environ.get('TLM_AI_ARGS'): _entry()                                      # tlm_sing.exe test aicore.py：載入就執行，做完直接結束
