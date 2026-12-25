"""🎤 唱歌實驗室：分析核心（在 3060 上由 tlm_sing.exe 執行；1060 把這個檔傳過去，所以改方法不用重新打包）.

跟以前（AST 直接聽整場、看「唱歌」分數）不同的做法：
  1) 先把「人聲」和「伴奏」拆成兩軌（MDX-Net），背景音樂不再干擾判斷；
  2) 只看人聲那一軌：音高有沒有停在一個音上（唱歌）還是一直滑（講話）、AI 聽人聲是唱還是講、一個字拖多長；
  3) 語音辨識聽人聲 → 歌詞 → 拿去對「有時間的歌詞」：好幾句都對在同一個時間差上，才算找到這首歌（也順便知道歌從第幾秒開始）。
每一種工作流＝上面積木的一種組合；每一步都記錄花了幾秒，下次估算會更準。
只用 numpy＋onnxruntime。
"""
import base64, hashlib, html, json, math, os, queue, re, shutil, socket, struct, subprocess, sys, tarfile, threading, time, traceback, urllib.error, urllib.parse, urllib.request, wave
import numpy as np

CORE_VER = '1.2.3'
NOWIN = 0x08000000 if os.name == 'nt' else 0
KS = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/'
UV = 'https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/'

# ---------------- 模型清單（kind：sep 拆人聲／tag 聽是唱還是講／asr 聽歌詞／spk 聲紋）。要加新模型：這裡加一筆，或在網頁「＋ 加模型」貼網址 ----------------
MODELS = {
    'mdx_fast': {'kind': 'sep', 'nm': 'MDX 9482（快）', 'mb': 30, 'url': KS + 'source-separation-models/UVR_MDXNET_9482.onnx', 'comp': 1.035, 'out': 'voc'},
    'mdx_voc': {'kind': 'sep', 'nm': 'MDX Voc_FT（細）', 'mb': 67, 'url': KS + 'source-separation-models/UVR-MDX-NET-Voc_FT.onnx', 'comp': 1.021, 'out': 'voc'},
    'mdx_kara': {'kind': 'sep', 'nm': 'MDX KARA 2（只留主唱，去和聲）', 'mb': 53, 'url': KS + 'source-separation-models/UVR_MDXNET_KARA_2.onnx', 'comp': 1.065, 'out': 'inst'},
    'mdx_hq3': {'kind': 'sep', 'nm': 'MDX Inst HQ 3（伴奏乾淨）', 'mb': 67, 'url': KS + 'source-separation-models/UVR-MDX-NET-Inst_HQ_3.onnx', 'comp': 1.022, 'out': 'inst'},
    'mdx_kim2': {'kind': 'sep', 'nm': 'Kim Vocal 2（人聲乾淨）', 'mb': 67, 'url': UV + 'Kim_Vocal_2.onnx', 'comp': 1.009, 'out': 'voc', 'nfft': 7680, 'dimf': 3072},
    'ced_mini': {'kind': 'tag', 'nm': 'CED mini（快）', 'mb': 48, 'url': KS + 'audio-tagging-models/sherpa-onnx-ced-mini-audio-tagging-2024-04-19.tar.bz2'},
    'ced_small': {'kind': 'tag', 'nm': 'CED small', 'mb': 101, 'url': KS + 'audio-tagging-models/sherpa-onnx-ced-small-audio-tagging-2024-04-19.tar.bz2'},
    'ced_base': {'kind': 'tag', 'nm': 'CED base（大）', 'mb': 387, 'url': KS + 'audio-tagging-models/sherpa-onnx-ced-base-audio-tagging-2024-04-19.tar.bz2'},
    'sv_yue': {'kind': 'asr', 'nm': 'SenseVoice 2025（國語／台語腔／粵語，CPU）', 'mb': 166, 'url': KS + 'asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09.tar.bz2', 'cpu': 1},
    'sv_2024': {'kind': 'asr', 'nm': 'SenseVoice 2024 大檔（顯示卡）', 'mb': 1048, 'url': KS + 'asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17.tar.bz2', 'pick': 'model.onnx'},
    'whisper': {'kind': 'asr', 'nm': 'Whisper large-v3-turbo（TikLive 已裝的那個，顯示卡）', 'mb': 0, 'url': '', 'ext': 'whisper'},
    'campp': {'kind': 'spk', 'nm': 'CAM++ 聲紋', 'mb': 28, 'url': KS + 'speaker-recongition-models/3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx'},
}

# ---------------- 內建工作流（det：pitch 音高｜tagv 聽人聲｜tagm 聽整軌｜rhythm 字拖多長）----------------
FLOWS = [
    {'id': 'w1', 'old': 1, 'nm': '📝 歌詞優先（不拆人聲，最省時間）', 'd': '整場直接聽成文字，看字拖多長、對不對得上歌詞。', 'sep': '', 'tagm': 'ced_mini', 'tagv': '', 'pitch': 0, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 0},
    {'id': 'w2', 'old': 1, 'nm': '🎚 拆人聲＋看音高', 'd': '拆出人聲，看音高有沒有停在一個音上。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': '', 'pitch': 1, 'asr': 'sv_yue', 'whole': 0, 'lyr': 1, 'who': 0},
    {'id': 'w3', 'old': 1, 'nm': '🤖 拆人聲＋AI 聽人聲', 'd': '拆出人聲，AI 只聽人聲判斷是唱還是講。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 0, 'asr': 'sv_yue', 'whole': 0, 'lyr': 1, 'who': 0},
    {'id': 'w4', 'old': 1, 'nm': '🏆 三種一起看（音高＋AI＋字長）', 'd': '拆人聲後三個判斷投票，再對歌詞、比聲紋。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1},
    {'id': 'w5', 'old': 1, 'nm': '⚡ 先篩再細看', 'd': '先快速聽一遍丟掉純聊天，只拆可能有歌的部分。', 'sep': 'mdx_fast', 'pre': 'ced_mini', 'tagm': '', 'tagv': 'ced_mini', 'pitch': 1, 'asr': 'sv_yue', 'whole': 0, 'lyr': 1, 'who': 0},
    {'id': 'w6', 'old': 1, 'nm': '💎 高品質拆人聲＋三種一起看', 'd': '用比較細的拆人聲模型，慢但人聲最乾淨。', 'sep': 'mdx_voc', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1},
    {'id': 'w7', 'old': 1, 'nm': '🎙 拆人聲＋Whisper 聽歌詞', 'd': '找到段落後用 TikLive 已裝的 Whisper 聽人聲，再對歌詞。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'whisper', 'whole': 0, 'lyr': 1, 'who': 0},
    # 使用者 12/23：以「三種一起看」為核心的加速版（判斷方法一樣，做的方式不同）
    {'id': 'f1', 'nm': '⚡ 三種同時做', 'd': '現在用的這組：拆人聲後，音高、AI、字拖多長三種判斷同時跑，再對歌詞查歌名、比聲紋。精彩的 🎤 唱歌也是用它。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1},
    {'id': 'f2', 'old': 1, 'nm': '⚡ 歌詞改用顯示卡聽', 'd': '08 再把聽歌詞從 CPU 換到顯示卡（第一次要下載 1 GB 的模型）。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_2024', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1},
    {'id': 'f3', 'old': 1, 'nm': '⚡ 先丟掉純聊天', 'd': '先快速聽一遍，純聊天的部分不拆人聲、也不聽歌詞。聊天越多越省。', 'sep': 'mdx_fast', 'pre': 'ced_mini', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1},
    {'id': 'f4', 'old': 1, 'nm': '⚡ 聲音加速 1.5 倍', 'd': '聲音先加速 1.5 倍再拆人聲、聽歌詞，時間再換算回來。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1, 'spd': 1.5},
    {'id': 'f5', 'old': 1, 'nm': '⚡ 聲音加速 2 倍', 'd': '更快，但字會糊，歌名可能對不到。用來看加速到哪裡會開始不準。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1, 'spd': 2.0},
    {'id': 'f6', 'old': 1, 'nm': '⚡ 全部加在一起', 'd': '先丟掉純聊天＋聲音加速 1.5 倍＋歌詞用顯示卡＋同時做。應該最快。', 'sep': 'mdx_fast', 'pre': 'ced_mini', 'tagm': '', 'tagv': 'ced_mini', 'pitch': 1, 'asr': 'sv_2024', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1, 'spd': 1.5},
]
# 每一步的第一次估算（每 1 秒聲音要幾秒；RTX 3060 的粗估，跑過一次就換成實際的）；u：a＝整場長度，s＝唱歌的長度，n＝幾首
STEP_NM = {'get': '拿聲音', 'pre': '快速篩選', 'sep': '拆人聲', 'pitch': '看音高', 'tagv': 'AI 聽人聲', 'tagm': 'AI 聽整軌', 'asr': '聽歌詞', 'par': '音高＋AI＋歌詞 同時做', 'seg': '切成一首一首', 'lyr': '查歌名、對歌詞時間', 'who': '比聲紋'}
RATE0 = {'par': 0.02, 'get': 0.008, 'pre': 0.004, 'sep:mdx_fast': 0.03, 'sep': 0.06, 'pitch': 0.003, 'tagv:ced_mini': 0.004, 'tagv': 0.008, 'tagm': 0.004, 'asr:sv_yue': 0.035, 'asr:sv_2024': 0.02, 'asr:whisper': 0.06, 'asr': 0.05, 'seg': 0.0002, 'lyr': 9.0, 'who': 0.25}
UNIT = {'lyr': 'n', 'who': 'n'}


def flow_steps(w):
    """這個工作流有哪幾步：[(步驟, 模型, 單位)]."""
    o = [('get', '', 'a')]
    if w.get('pre'): o.append(('pre', w['pre'], 'a'))
    sp = f"@{w['spd']}" if w.get('spd') else ''
    if w.get('sep'): o.append(('sep', w['sep'] + sp, 'f' if w.get('pre') else 'a'))
    if w.get('par') and w.get('sep') and w.get('pitch') and w.get('tagv') and w.get('asr') and w.get('whole'):      # 三種判斷同時做：算一步
        o.append(('par', f"{w['tagv']}+{w['asr']}{sp}", 'f' if w.get('pre') else 'a')); o.append(('seg', '', 'a'))
        if w.get('lyr'): o.append(('lyr', 'x3', 'n'))
        if w.get('who'): o.append(('who', 'campp', 'n'))
        return o
    if w.get('pitch'): o.append(('pitch', '', 'f' if w.get('pre') else 'a'))
    if w.get('tagv') and w.get('sep'): o.append(('tagv', w['tagv'], 'f' if w.get('pre') else 'a'))
    if w.get('tagm'): o.append(('tagm', w['tagm'], 'a'))
    if w.get('asr') and w.get('whole'): o.append(('asr', w['asr'], 'a'))
    o.append(('seg', '', 'a'))
    if w.get('asr') and not w.get('whole'): o.append(('asr', w['asr'], 's'))
    if w.get('asr') and w.get('lyr'): o.append(('lyr', '', 'n'))
    if w.get('who'): o.append(('who', 'campp', 'n'))
    return o


class Cancel(Exception): pass


def yield_why():
    """這台現在該不該讓路：小幫手開著就看它寫的小檔；沒開就自己看 ComfyUI 有沒有在跑. 回原因（空＝不用）."""
    try:
        z = json.load(open(os.path.join(os.environ.get('ProgramData') or r'C:\ProgramData', 'TikLive', 'sing_ctl.json'), encoding='utf-8'))
        if time.time() - float(z.get('t') or 0) < 40: return str(z.get('why') or '先等') if z.get('pause') else ''
        return 'TikLive 小幫手關著'                                                # V1.5.80 使用者 12/25：「我已經關掉 3060 的程式，為什麼還有在跑」→ 小幫手關掉，自動的就停；打開自己接著做
    except Exception: pass
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:8188/queue', timeout=1) as r: q = json.loads(r.read().decode('utf-8', 'replace') or '{}')
        return 'ComfyUI 在跑' if (q.get('queue_running') or q.get('queue_pending')) else ''
    except Exception: return ''


LIM = {'t': 0.0, 'cap': 100, 'job': None, 'ok': None}


def _job_types():
    """Windows「工作」的 CPU 上限用的格式（只做一次）."""
    import ctypes
    class CR(ctypes.Structure): _fields_ = [('f', ctypes.c_ulong), ('r', ctypes.c_ulong)]
    return CR


def cpu_cap(p):
    """把自己（含自己開的 ffmpeg…）的 CPU 壓在整台的 p% 以內：Windows 自己擋，不會超過. 回 True＝有壓住."""
    if os.name != 'nt': return False
    try:
        import ctypes
        k = ctypes.WinDLL('kernel32', use_last_error=True); J = getattr(sys, '_tlm_job', None)
        if J is None:
            k.CreateJobObjectW.restype = ctypes.c_void_p; k.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]; k.GetCurrentProcess.restype = ctypes.c_void_p
            k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]; k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
            h = k.CreateJobObjectW(None, None)
            if not h or not k.AssignProcessToJobObject(h, k.GetCurrentProcess()): sys._tlm_job = (0, None, None); return False
            J = sys._tlm_job = (h, k, _job_types())
        if not J[0]: return False
        c = J[2](5 if p < 100 else 0, int(max(5, min(100, p)) * 100) if p < 100 else 0)      # 5＝開啟＋不准超過；15＝CPU 上限
        return bool(J[1].SetInformationJobObject(J[0], 15, ctypes.byref(c), ctypes.sizeof(c)))
    except Exception: return False


def limit():
    """V1.5.44 照 3060 拉桿的上限跑（3 秒看一次）：小幫手開著＝現在的上限（SortCut 也在跑會減半、玩遊戲、太熱都算）；關著＝最多 40%（V1.5.80：以前用最後一次拉桿設的，拉桿早就拿掉了＝沒有上限，一個程式吃到 80% 以上）. 回 %."""
    n = time.time()
    if n - LIM['t'] < 3: return LIM['cap']
    LIM['t'] = n; p = LIM['cap']
    try:
        z = json.load(open(os.path.join(os.environ.get('ProgramData') or r'C:\ProgramData', 'TikLive', 'sing_ctl.json'), encoding='utf-8'))
        p = int(z.get('cap') or 100) if n - float(z.get('t') or 0) < 40 else min(40, int(z.get('set') or 100))
    except (OSError, ValueError, TypeError): pass
    p = max(5, min(100, p))
    if p != LIM['cap'] or LIM['ok'] is None: LIM['cap'] = p; LIM['ok'] = cpu_cap(p)
    return p


def rest(dt, p=None):
    """顯示卡算了 dt 秒 → 休息一下，平均下來不超過上限."""
    p = limit() if p is None else p
    if p < 100 and dt > 0: time.sleep(min(20.0, dt * (100.0 / p - 1)))


# ================= 小工具 =================
def jdump(p, o):
    tp = str(p) + '.tmp'
    with open(tp, 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False)
    os.replace(tp, p)


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except Exception: return d


def melfb(sr, nfft, nm, lo, hi, kaldi=False):
    if kaldi: m = lambda f: 1127 * np.log(1 + np.asarray(f, float) / 700)
    else: m = lambda f: 2595 * np.log10(1 + np.asarray(f, float) / 700)
    pts = np.linspace(m(lo), m(hi), nm + 2); fr = np.arange(nfft // 2 + 1) * sr / nfft
    if kaldi: x = m(fr)[None]
    else: pts = 700 * (10 ** (pts / 2595) - 1); x = fr[None]
    a, b, c = pts[:-2, None], pts[1:-1, None], pts[2:, None]
    return np.maximum(0, np.minimum((x - a) / (b - a), (c - x) / (c - b))).astype(np.float32)


def sig(x): return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


def make_sess(path, cpu=False, th=0):
    """開模型：先試顯示卡（DirectML），開不起來用 CPU. 回 (session, 裝置)."""
    import onnxruntime as ort
    av = ort.get_available_providers(); so = ort.SessionOptions(); so.log_severity_level = 3
    gp = next((p for p in ('CUDAExecutionProvider', 'DmlExecutionProvider') if p in av), None)
    if gp and not cpu:
        try:
            if gp.startswith('Dml'): so.enable_mem_pattern = False; so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            s = ort.InferenceSession(path, so, providers=[gp, 'CPUExecutionProvider'])
            if s.get_providers()[0] == gp: return s, 'GPU'
        except Exception: pass
    so = ort.SessionOptions(); so.log_severity_level = 3; so.intra_op_num_threads = th or max(1, min(12, (os.cpu_count() or 4) - 2))
    return ort.InferenceSession(path, so, providers=['CPUExecutionProvider']), 'CPU'


class Net:
    """跑模型；顯示卡跑到一半出錯就換 CPU 再跑一次（記下來，畫面會寫）."""
    def __init__(s, path, cpu=False, th=0): s.path = path; s.s, s.dev = make_sess(path, cpu, th); s.meta = s.s.get_modelmeta().custom_metadata_map or {}; s.ins = [i.name for i in s.s.get_inputs()]
    def __call__(s, feed):
        t = time.time()
        try:
            r = s.s.run(None, feed)[0]
            if s.dev == 'GPU': rest(time.time() - t)
            return r
        except Exception:
            if s.dev == 'CPU': raise
            s.s, s.dev = make_sess(s.path, True); return s.s.run(None, feed)[0]


def pmap(fn, items, n):
    """同時做 n 件，結果照原本順序；有一件出錯就停、把錯誤丟出來."""
    items = list(items); o = [None] * len(items); it = iter(range(len(items))); lk = threading.Lock(); er = []
    def run(w):
        while not er:
            with lk: i = next(it, None)
            if i is None: return
            try: o[i] = fn(w, items[i])
            except BaseException as e: er.append(e); return
    T = [threading.Thread(target=run, args=(w,), daemon=True) for w in range(max(1, min(n, len(items))))]
    for t in T: t.start()
    for t in T: t.join()
    if er: raise er[0]
    return o


def wav_open(p, sr=16000):
    w = wave.open(str(p), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); return w


def wav_mem(p):
    """16k 單聲道 WAV → 記憶體對映（不會一次整場載入）."""
    with open(p, 'rb') as f: h = f.read(4096)
    k = h.find(b'data'); n = (os.path.getsize(p) - k - 8) // 2
    return np.memmap(p, np.int16, 'r', k + 8, (max(0, n),))


def f32(m, a, b): return np.asarray(m[max(0, a):max(0, b)], np.float32) / 32768.0


# ================= 模型：拆人聲（MDX-Net，邊讀邊拆，長片不吃記憶體） =================
class MDX:
    def __init__(s, path, M):
        s.net = Net(path); m = s.net.meta
        s.nf = int(M.get('nfft') or m.get('n_fft') or 6144); s.df = int(M.get('dimf') or m.get('dim_f') or 3072); s.T = int(m.get('dim_t') or M.get('dimt') or 256)
        s.hop = 1024; s.comp = float(M.get('comp') or 1.0); s.inst = M.get('out') == 'inst'; s.win = np.hanning(s.nf + 1)[:-1].astype(np.float32)
        s.chunk = s.hop * (s.T - 1); s.trim = s.nf // 2; s.gen = s.chunk - 2 * s.trim; s.idx = np.arange(s.T)[:, None] * s.hop + np.arange(s.nf)[None]
        s.nh = s.nf // 2; s.hh = s.hop // 2; s.wh = np.hanning(s.nh + 1)[:-1].astype(np.float32)              # 反轉換只做到 11 kHz、單聲道（22050 Hz）：聽人聲夠了，快 4 倍
        env = np.zeros(s.chunk // 2 + s.nh, np.float32)
        for i in range(s.T): env[i * s.hh:i * s.hh + s.nh] += s.wh ** 2
        s.env = np.maximum(env, 1e-6)

    def fwd(s, c):
        c = np.pad(c, ((0, 0), (s.trim, s.trim)), mode='reflect'); F = np.fft.rfft(c[:, s.idx] * s.win, axis=-1)
        I = np.stack([F[0].real, F[0].imag, F[1].real, F[1].imag]).transpose(0, 2, 1)[:, :s.df].astype(np.float32); I[:, :3] = 0
        return F, I

    def inv(s, F, O):
        O = O.transpose(0, 2, 1); V = np.stack([O[0] + 1j * O[1], O[2] + 1j * O[3]]) * s.comp; X = F[:, :, :s.df]
        if s.inst: V = X - V
        R = X - V
        ie = (np.abs(R[:, :, 3:]) ** 2).sum((0, 2))
        k = min(s.df, s.nh // 2 + 1); G = np.zeros((s.T, s.nh // 2 + 1), np.complex64); G[:, :k] = V.mean(0)[:, :k]
        fr = np.fft.irfft(G, s.nh, axis=-1).astype(np.float32) * s.wh * (s.nh / s.nf); y = np.zeros(s.chunk // 2 + s.nh, np.float32)
        for i in range(s.T): y[i * s.hh:i * s.hh + s.nh] += fr[i]
        y = (y / s.env)[s.nh // 2:s.nh // 2 + s.chunk // 2]
        return y[s.trim // 2:-(s.trim // 2)], ie

    def run(s, ff, src, out, dur, prog, ranges=None, bs=4, spd=1.0):
        """src → out（人聲 16k WAV）；回每 0.1 秒的 人聲／伴奏 音量（dB）. ranges：只拆這幾段（其他填靜音）. spd：聲音先加速幾倍（dur、ranges、out 都是加速後的時間）."""
        N = int(math.ceil(dur * 10)) + 20; EV = np.full(N, 1e-12); EI = np.full(N, 1e-12); norm = (s.nf * float((s.win ** 2).sum()) / 2) * 2
        o = subprocess.Popen([ff, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'f32le', '-ar', '22050', '-ac', '1', '-i', 'pipe:0', '-ar', '16000', '-c:a', 'pcm_s16le', str(out)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
        done = 0.0; tot = sum(b - a for a, b in ranges) if ranges is not None else dur
        try:
            pos = 0
            for ra, rb in (ranges if ranges is not None else [(0, dur + 5)]):
                n0 = int(round(ra * 22050)) - pos
                while n0 > 0: k = min(n0, 22050 * 30); o.stdin.write(np.zeros(k, np.float32).tobytes()); n0 -= k; pos += k
                p = subprocess.Popen([ff, '-hide_banner', '-loglevel', 'error'] + (['-ss', f'{ra * spd:.3f}', '-t', f'{(rb - ra) * spd:.3f}'] if ranges is not None else []) + ['-i', str(src), '-vn'] + (['-af', f'atempo={spd}'] if spd != 1 else []) + [ '-ac', '2', '-ar', '44100', '-f', 'f32le', 'pipe:1'], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
                Q1, Q2 = queue.Queue(6), queue.Queue(6); er = []
                def put(q_, v):
                    while not er:
                        try: q_.put(v, timeout=1); return
                        except queue.Full: pass
                def rd():
                    try:
                        buf = np.zeros((2, s.trim), np.float32); end = False; B = []; nr = 0
                        while not end:
                            need = s.chunk - buf.shape[1]
                            b = p.stdout.read(need * 8) if need > 0 else b''
                            nw = np.frombuffer(b[:len(b) // 8 * 8], np.float32).reshape(-1, 2).T; nr += nw.shape[1]; buf = np.concatenate([buf, nw], 1); real = s.gen
                            if buf.shape[1] < s.chunk: end = True; real = max(0, min(s.gen, buf.shape[1] - s.trim)); buf = np.pad(buf, ((0, 0), (0, s.chunk - buf.shape[1])))
                            if real > 0: B.append((s.fwd(buf), real))
                            buf = buf[:, s.gen:]
                            if len(B) >= bs or (end and B): put(Q1, B); B = []
                    except Exception as e: er.append(e)
                    put(Q1, None)
                def wr():
                    try:
                        g = 0
                        while True:
                            v = Q2.get()
                            if v is None: return
                            for (F, O, real) in v:
                                y, ie = s.inv(F, O); y = y[:real // 2]; o.stdin.write(y.tobytes())
                                ty = np.minimum(((ra + (g + 2 * np.arange(0, len(y), 441)) / 44100) * 10).astype(int), N - 1); np.add.at(EV, ty, np.add.reduceat(y * y, np.arange(0, len(y), 441)) / 2205)   # 人聲音量用拆出來的聲音算（頻譜裡有會互相抵消的雜訊，算出來底噪太高）
                                fr = np.arange(s.T) * s.hop - s.trim; ok = (fr >= 0) & (fr < real); t = ((ra + (g + fr[ok]) / 44100) * 10).astype(int); t = np.minimum(t, N - 1)
                                np.add.at(EI, t, ie[ok] / norm / 4.3); g += real
                            wr.g = g
                    except Exception as e: er.append(e)
                wr.g = 0; tr, tw = threading.Thread(target=rd, daemon=True), threading.Thread(target=wr, daemon=True); tr.start(); tw.start()
                try:
                    while not er:
                        B = Q1.get()
                        if B is None: break
                        X = np.stack([b[0][1] for b in B]); n = len(B)
                        if n < bs and s.net.dev == 'GPU': X = np.concatenate([X, np.zeros((bs - n,) + X.shape[1:], np.float32)])      # 顯示卡：固定大小比較快
                        O = s.net({s.net.ins[0]: X})[:n]; put(Q2, [(b[0][0], O[i], b[1]) for i, b in enumerate(B)]); done += sum(b[1] for b in B) / 44100; prog(min(1.0, done / max(1, tot)))
                    put(Q2, None); tw.join()
                    if er: raise er[0]
                    pos += wr.g // 2
                except BaseException:
                    er.append(Cancel()); raise
                finally:
                    try: p.kill()
                    except Exception: pass
        finally:
            try: o.stdin.close(); o.wait(60)
            except Exception: o.kill()
        return (10 * np.log10(np.maximum(EV, 1e-12))).astype(np.float32), (10 * np.log10(np.maximum(EI, 1e-12))).astype(np.float32)


# ================= 模型：聽聲音是什麼（CED，AudioSet 527 類） =================
class Tagger:
    SING = ('Singing', 'A capella', 'Vocal music', 'Male singing', 'Female singing', 'Child singing', 'Song', 'Choir', 'Rapping', 'Yodeling', 'Humming')
    fb = None
    def __init__(s, d, cpu=False):
        p = next((os.path.join(d, x) for x in ('model.onnx', 'model.int8.onnx') if os.path.exists(os.path.join(d, x))), None); s.net = Net(p, cpu)
        import csv
        with open(os.path.join(d, 'class_labels_indices.csv'), encoding='utf-8') as f: L = [r[2] for r in list(csv.reader(f))[1:]]
        s.isg = [i for i, x in enumerate(L) if x in s.SING]; s.isp = [i for i, x in enumerate(L) if x in ('Speech', 'Conversation', 'Narration, monologue')]; s.imu = L.index('Music')
        if Tagger.fb is None: Tagger.fb = melfb(16000, 512, 64, 0, 8000)
        s.w = np.hanning(513)[:-1].astype(np.float32)
    def feat(s, x):
        x = np.pad(x, 256, mode='reflect'); fr = np.lib.stride_tricks.sliding_window_view(x, 512)[::160]
        M = (np.abs(np.fft.rfft(fr * s.w, axis=-1)) ** 2 @ Tagger.fb.T).T; M = 10 * np.log10(np.maximum(M, 1e-10)); return np.maximum(M, M.max() - 120).astype(np.float32)
    def run(s, W, dur, prog, hop=5.0, win=10.0, bs=8, act=None):
        """→ (每窗中間的秒數, 唱歌分數, 講話, 音樂)；act(a,b)＝False 的窗不用聽."""
        T, P = [], []; todo = [t for t in np.arange(0, max(0.1, dur - win / 2), hop) if act is None or act(t, t + win)]; n = int(win * 16000)
        for i in range(0, len(todo), bs):
            B = []
            for t in todo[i:i + bs]: x = f32(W, int(t * 16000), int(t * 16000) + n); B.append(s.feat(np.pad(x, (0, n - len(x)))))
            k = len(B)
            while len(B) < bs: B.append(B[-1])
            r = np.asarray(s.net({s.net.ins[0]: np.stack(B)}))[:k]
            for t, q in zip(todo[i:i + bs], r): T.append(t + win / 2); P.append((1 - float(np.prod(1 - q[s.isg])), float(q[s.isp].max()), float(q[s.imu])))
            prog((i + k) / max(1, len(todo)))
        P = np.asarray(P, np.float32).reshape(-1, 3); return np.asarray(T, np.float32), P[:, 0], P[:, 1], P[:, 2]


# ================= 音高：唱歌會停在一個音上，講話一直滑 =================
def pitch_track(x, sr=16000, hop=320, win=1024, fmin=75, fmax=1000):
    n = (len(x) - win) // hop + 1
    if n <= 0: return np.zeros(0, np.float32), np.zeros(0, np.float32), np.zeros(0, np.float32)
    lo, hi = int(sr / fmax), int(sr / fmin); w = np.hanning(win).astype(np.float32); aw = np.fft.irfft(np.abs(np.fft.rfft(w, 2048)) ** 2)[:hi + 2]; aw = aw / aw[0]
    fr = np.lib.stride_tricks.sliding_window_view(x, win)[::hop][:n]; en = 10 * np.log10((fr ** 2).mean(1) + 1e-10)
    R = np.fft.irfft(np.abs(np.fft.rfft(fr * w, 2048, axis=-1)) ** 2, 2048, axis=-1)[:, :hi + 2]; R = R / (R[:, :1] + 1e-6) / aw
    S0 = R[:, lo:hi]; S = np.where((S0 > R[:, lo - 1:hi - 1]) & (S0 >= R[:, lo + 1:hi + 1]), S0, -1.0); mx = S.max(1); k = (S >= mx[:, None] * 0.9).argmax(1) + lo; i = np.arange(n)
    y0, y1, y2 = R[i, k - 1], R[i, k], R[i, k + 1]; d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-9)
    return (12 * np.log2(sr / (k + np.clip(d, -.5, .5)) / 440) + 69).astype(np.float32), np.where(mx > 0, mx, 0).astype(np.float32), en.astype(np.float32)


def sustain(F, C, en, thr=0.6, tol=0.45, mn=8):
    """有聲音的格子裡，連續 ≥ 160 毫秒停在同一個音（±0.45 半音）的是哪些."""
    v = (C > thr) & (en > -50); n = len(F); m = np.zeros(n, bool); i = 0; V = v.tolist(); L = F.tolist()
    while i < n:
        if not V[i]: i += 1; continue
        j = i; lo = hi = L[i]
        while j + 1 < n and V[j + 1] and max(hi, L[j + 1]) - min(lo, L[j + 1]) <= 2 * tol: j += 1; lo = min(lo, L[j]); hi = max(hi, L[j])
        if j - i + 1 >= mn: m[i:j + 1] = True; i = j + 1
        else: i += 1
    return v, m


# ================= 語音辨識（SenseVoice：每個字都有時間） =================
class SenseVoice:
    def __init__(s, d, M, th=0):
        c = [M.get('pick')] if M.get('pick') else []; p = next((os.path.join(d, x) for x in c + ['model.int8.onnx', 'model.onnx'] if x and os.path.exists(os.path.join(d, x))), None)
        s.net = Net(p, cpu=bool(M.get('cpu')), th=th); m = s.net.meta; V = lambda k: np.array([float(x) for x in m[k].split(',')], np.float32); s.nm, s.iv = V('neg_mean'), V('inv_stddev'); s.tok = {}
        with open(os.path.join(d, 'tokens.txt'), encoding='utf-8') as f:
            for l in f.read().splitlines():
                if ' ' in l: a, b = l.rsplit(' ', 1); s.tok[int(b)] = a
        s.fb = melfb(16000, 512, 80, 20, 8000, True); s.w = (0.54 - 0.46 * np.cos(2 * np.pi * np.arange(400) / 399)).astype(np.float32)
    def feat(s, x):
        x = x * 32768; n = 1 + (len(x) - 400) // 160; fr = np.lib.stride_tricks.sliding_window_view(x, 400)[::160].astype(np.float32); fr = fr - fr.mean(1, keepdims=True)
        fr = np.concatenate([fr[:, :1] * 0.03, fr[:, 1:] - 0.97 * fr[:, :-1]], 1) * s.w; M = np.log(np.maximum(np.abs(np.fft.rfft(fr, 512, axis=-1)) ** 2 @ s.fb.T, 1.1920929e-07)).astype(np.float32)
        P = np.concatenate([np.repeat(M[:1], 3, 0), M, np.repeat(M[-1:], 7, 0)]); T = (n + 5) // 6; ix = np.minimum(np.arange(T)[:, None] * 6 + np.arange(7)[None], len(P) - 1)
        return ((P[ix].reshape(T, -1) + s.nm) * s.iv).astype(np.float32)
    def run(s, x):
        """→ [(秒, 字, 信心)]."""
        if len(x) < 4800: return []
        f = s.feat(x); o = np.asarray(s.net({'x': f[None], 'x_length': np.array([len(f)], np.int32), 'language': np.array([0], np.int32), 'text_norm': np.array([15], np.int32)}))[0]
        return s.dec(o)
    def run_b(s, X, bs=4, pad=25):
        """好幾段一起聽，補到一樣長（顯示卡大小固定才快）."""
        F = [s.feat(x) if len(x) >= 4800 else None for x in X]; L = max([int(pad * 1000 / 60) + 2] + [len(f) for f in F if f is not None]); A = np.zeros((bs, L, 560), np.float32); n = np.full(bs, L, np.int32)
        for i, f in enumerate(F):
            if f is not None: A[i, :len(f)] = f; n[i] = len(f)
        O = np.asarray(s.net({'x': A, 'x_length': n, 'language': np.zeros(bs, np.int32), 'text_norm': np.full(bs, 15, np.int32)}))
        return [s.dec(O[i][:len(f) + 4]) if f is not None else [] for i, f in enumerate(F)]
    def dec(s, o):
        k = o.argmax(-1); mx = o.max(-1, keepdims=True); p = 1 / np.exp(o - mx).sum(-1); r = []; pv = -1
        for i, t in enumerate(k.tolist()):
            if t != pv and t != 0 and i >= 4:
                w = s.tok.get(t, '')
                if w and not w.startswith('<'): r.append((round((i - 4) * 0.06, 2), w, round(float(p[i]), 2)))
            pv = t
        return r


class WhisperExe:
    """TikLive 已經裝在 3060 的 whisper.cpp（顯示卡版）."""
    def __init__(s, exe, model, tmp):
        if not exe or not os.path.exists(exe) or not model or not os.path.exists(model): raise RuntimeError('這台找不到 TikLive 的 Whisper（先在小幫手的「語音轉字幕」裝好）')
        s.exe, s.model, s.tmp = exe, model, tmp; s.dev = 'GPU'
    def run(s, x):
        b = os.path.join(s.tmp, 'wh'); w = wav_open(b + '.wav'); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close(); sr = b + '.srt'
        try: os.remove(sr)
        except OSError: pass
        subprocess.run([s.exe, '-m', s.model, '-f', b + '.wav', '-l', 'zh', '-t', '4', '-mc', '0', '-osrt', '-of', b], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN, timeout=1800, cwd=os.path.dirname(s.exe) or None)
        o = []
        try: t = open(sr, encoding='utf-8', errors='replace').read()
        except OSError: return o
        for m in re.finditer(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)\s*\n(.*?)(?:\n\s*\n|\Z)', t, re.S):
            g = [int(v) for v in m.groups()[:8]]; a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000; e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000; tk = split_units(m.group(9))
            for i, c in enumerate(tk): o.append((round(a + (e - a) * i / max(1, len(tk)), 2), c, 0.8))
        return o


def split_units(t): return re.findall(r"[A-Za-z']+|[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", str(t or ''))


# ================= 聲紋（CAM++） =================
class Voice:
    def __init__(s, p): s.net = Net(p); s.fb = melfb(16000, 512, 80, 20, 8000, True); s.w = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(400) / 399)).astype(np.float32) ** 0.85
    def emb(s, x):
        if len(x) < 16000: return None
        fr = np.lib.stride_tricks.sliding_window_view(x, 400)[::160].astype(np.float32); fr = fr - fr.mean(1, keepdims=True); fr = np.concatenate([fr[:, :1] * 0.03, fr[:, 1:] - 0.97 * fr[:, :-1]], 1) * s.w
        M = np.log(np.maximum(np.abs(np.fft.rfft(fr, 512, axis=-1)) ** 2 @ s.fb.T, 1.19e-07)).astype(np.float32); e = np.asarray(s.net({s.net.ins[0]: (M - M.mean(0))[None]}))[0]; return e / (np.linalg.norm(e) + 1e-9)


# ================= 判斷 → 每 0.5 秒是不是在唱 → 一首一首 =================
def viterbi(p, pen=5.0):
    """兩種狀態（在唱／沒在唱），切換要付代價 → 不會跳來跳去."""
    lg = np.log(np.clip(np.stack([1 - p, p], 1), 1e-4, 1)); n = len(p); D = np.zeros((n, 2)); B = np.zeros((n, 2), int)
    if n == 0: return np.zeros(0, bool)
    D[0] = lg[0]
    for i in range(1, n):
        for s in (0, 1):
            st, sw = D[i - 1, s], D[i - 1, 1 - s] - pen
            B[i, s] = s if st >= sw else 1 - s; D[i, s] = max(st, sw) + lg[i, s]
    o = np.zeros(n, int); o[-1] = int(D[-1, 1] > D[-1, 0])
    for i in range(n - 1, 0, -1): o[i - 1] = B[i, o[i]]
    return o.astype(bool)


def runs(m):
    d = np.diff(np.concatenate([[0], np.asarray(m, int), [0]])); return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))


def fuse(dets, act, n):
    """幾種判斷（每 0.5 秒 0～1，NaN＝沒意見）加權平均；沒有人聲的地方＝沒在唱."""
    L = np.zeros(n); W = np.zeros(n)
    for p, w in dets:
        q = np.clip(np.nan_to_num(p, nan=0.5), 0.02, 0.98); ww = np.where(np.isnan(p), 0, w); L += ww * np.log(q / (1 - q)); W += ww
    P = np.where(W > 0, sig(1.25 * L / np.maximum(W, 1e-6)), 0.0)
    return np.where(act, P, np.minimum(P, 0.12)) if act is not None else P


def cut_songs(P, act, ie, dur, o):
    """P：每 0.5 秒在唱的機率；act：有沒有人聲；ie：每 0.1 秒伴奏音量（沒有就 None）→ [{a,b,sg,p}]."""
    on = viterbi(P, 4.0); R = [[a / 2, b / 2] for a, b in runs(on) if (b - a) / 2 >= 4]
    if not R: return []
    ivl = lambda a, b: float(np.median(ie[int(a * 10):max(int(a * 10) + 1, int(b * 10))])) if ie is not None and b > a else None
    def talk(a, b):
        s = slice(int(a * 2), max(int(a * 2) + 1, int(b * 2))); v = act[s] if act is not None else np.ones(len(P[s]), bool); return float(((P[s] < 0.35) & v).mean()) * (b - a) if len(P[s]) else 0.0
    G = [R[0]]
    for a, b in R[1:]:
        pa, pb = G[-1]; gap = a - pb; j = gap <= 8
        if not j and gap <= o.get('gap', 45):
            tk = talk(pb, a); base = ivl(max(pa, pb - 60), pb)
            if ie is None: j = gap <= 20 and tk < 8
            else:
                g = ie[int(pb * 10):int(a * 10)]; quiet = max([(y - x) / 10 for x, y in runs(g < base - 18)] or [0]); j = tk < 7 and quiet < 1.5 and float(np.median(g)) > base - 12      # 間奏：伴奏一直在、沒在講話
        if j: G[-1][1] = b
        else: G.append([a, b])
    out = []; mn = o.get('min', 40)
    for k, (a, b) in enumerate(G):
        sg = float(on[int(a * 2):int(b * 2)].sum()) / 2
        if b - a < mn or sg < mn * 0.55: continue
        prev = out[-1]['b'] if out else 0.0; st = a
        if ie is not None:                                                      # 前奏：往前找伴奏開始的地方（最多 25 秒，中間有講話就停）
            base = ivl(a, b); i = int(a * 10); lim = max(int(prev * 10), i - 250); q = 0
            while i > lim:
                i -= 1; q = q + 1 if ie[i] < base - 16 else 0
                if q >= 8 or talk(i / 10, a) > 3.0: break
            st = max(prev, min(a, i / 10 + q / 10))
        st = max(prev, min(st, a - 1.5)); nx = G[k + 1][0] if k + 1 < len(G) else dur; en = min(dur, nx, b + 3)
        out.append({'a': round(max(0, st), 1), 'v': round(a, 1), 'b': round(en, 1), 'sg': round(sg, 1), 'p': round(float(P[int(a * 2):int(b * 2)].mean()), 2)})
    return out


# ================= 歌詞：查歌＋對時間 =================
class Lyr:
    UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'
    FZ = (('zh', 'z'), ('ch', 'c'), ('sh', 's'), ('ing', 'in'), ('eng', 'en'), ('ang', 'an'))
    def __init__(s, tab, lib, log=None):
        s.log = log or (lambda *_: None); s.lib = lib; s.py = {}; s.t2s = {}; s.st = {}; s.last = {}; s.bad = {}; s.lk = threading.Lock()
        for k, v in (tab or {}).get('py', {}).items():
            z = k
            for a, b in s.FZ: z = z.replace(a, b)
            if z[:1] == 'l' and len(z) > 1: z = 'n' + z[1:]                                 # ㄋ／ㄌ 不分、ㄓ／ㄗ 不分、ㄣ／ㄥ 不分
            for c in v: s.py[c] = z
        if tab: s.t2s = dict(zip(tab['t'], tab['s'])); s.st = dict(zip(tab['sk'], tab['sv']))
        s.db = jload(lib, {}) or {}                                                          # 對過的歌存起來（主播常唱同幾首，下次不用上網）
    def u(s, w):
        w = s.t2s.get(w, w); return s.py.get(w, w.lower())
    def tw(s, t): return ''.join(s.st.get(c, c) for c in str(t or ''))
    def simp(s, t): return ''.join(s.t2s.get(c, c) for c in str(t or ''))

    def http(s, src, url, data=None, h=None, js=False, tmo=12):
        with s.lk: n = time.time(); w = max(0.0, s.last.get(src, 0) + 0.35 - n); s.last[src] = n + w                 # 同一個網站最多 0.35 秒一次（同時查好幾首也一樣）
        if w > 0: time.sleep(w)
        H = {'User-Agent': s.UA, 'Accept': '*/*'}; H.update(h or {})
        if js: data = json.dumps(data).encode(); H['Content-Type'] = 'application/json'
        elif data is not None: data = urllib.parse.urlencode(data).encode()
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=H), timeout=tmo) as r: return r.read().decode('utf-8', 'replace')

    # --- 每個來源：search(歌詞) → [{src,id,nm,art,d}]；get(候選) → LRC 文字
    def s_ne(s, q):
        J = json.loads(s.http('ne', 'https://music.163.com/api/cloudsearch/pc', {'s': q, 'type': 1006, 'limit': 6, 'offset': 0}, {'Referer': 'https://music.163.com/'}))
        L = ((J or {}).get('result') or {}).get('songs') or []
        if not L: L = ((json.loads(s.http('ne', 'https://music.163.com/api/search/get/web', {'s': q, 'type': 1006, 'limit': 6, 'offset': 0}, {'Referer': 'https://music.163.com/'})) or {}).get('result') or {}).get('songs') or []
        return [{'src': 'ne', 'id': str(x.get('id')), 'nm': x.get('name') or '', 'art': '、'.join(a.get('name') or '' for a in (x.get('ar') or x.get('artists') or [])[:2]), 'd': (x.get('dt') or x.get('duration') or 0) / 1000} for x in L if x.get('id')]
    def g_ne(s, c): J = json.loads(s.http('ne', f"https://music.163.com/api/song/lyric?id={c['id']}&lv=1&kv=1&tv=-1", None, {'Referer': 'https://music.163.com/'})); return ((J.get('lrc') or {}).get('lyric')) or ''
    def s_qq(s, q):
        J = json.loads(s.http('qq', 'https://u.y.qq.com/cgi-bin/musicu.fcg', {'comm': {'ct': '19', 'cv': '1859', 'uin': '0'}, 'req': {'method': 'DoSearchForQQMusicDesktop', 'module': 'music.search.SearchCgiService', 'param': {'grp': 1, 'num_per_page': 6, 'page_num': 1, 'query': q, 'search_type': 7}}}, {'Referer': 'https://y.qq.com/'}, js=True)); o = []
        def walk(v):
            if isinstance(v, dict):
                mid = v.get('songmid') or v.get('mid'); nm = v.get('songname') or v.get('title') or v.get('name')
                if mid and nm and isinstance(v.get('singer'), (list, str)): sg = v['singer']; o.append({'src': 'qq', 'id': str(mid), 'nm': re.sub(r'<[^>]+>', '', str(nm)), 'art': sg if isinstance(sg, str) else '、'.join(str(a.get('name') or '') for a in sg[:2] if isinstance(a, dict)), 'd': float(v.get('interval') or 0)}); return
                for z in v.values(): walk(z)
            elif isinstance(v, list):
                for z in v: walk(z)
        walk(J); return o[:6]
    def g_qq(s, c):
        J = json.loads(s.http('qq', f"https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?songmid={urllib.parse.quote(c['id'])}&format=json&nobase64=1", None, {'Referer': 'https://y.qq.com/'})); return html.unescape(J.get('lyric') or '')
    def s_kg(s, q):
        J = json.loads(s.http('kg', 'http://mobileservice.kugou.com/api/v3/lyric/search?' + urllib.parse.urlencode({'version': 9108, 'keyword': q, 'highlight': 1, 'pagesize': 6, 'plat': 0, 'page': 1}))); D = (J or {}).get('data') or {}
        L = D if isinstance(D, list) else (D.get('info') or D.get('lists') or []); o = []
        for x in L:
            fn = re.sub(r'<[^>]+>', '', str(x.get('filename') or x.get('FileName') or '')); ar, _, nm = fn.partition(' - '); h_ = x.get('hash') or x.get('FileHash')
            if h_: o.append({'src': 'kg', 'id': str(h_), 'nm': re.sub(r'<[^>]+>', '', str(x.get('songname') or x.get('SongName') or nm or fn)), 'art': re.sub(r'<[^>]+>', '', str(x.get('singername') or x.get('SingerName') or ar)), 'd': float(x.get('duration') or x.get('Duration') or 0)})
        return o[:6]
    def g_kg(s, c):
        J = json.loads(s.http('kg', f"http://krcs.kugou.com/search?ver=1&man=yes&client=mobi&hash={urllib.parse.quote(c['id'])}")); K = (J.get('candidates') or [None])[0]
        if not K: return ''
        J = json.loads(s.http('kg', f"http://lyrics.kugou.com/download?ver=1&client=pc&id={K['id']}&accesskey={K['accesskey']}&fmt=lrc&charset=utf8")); return base64.b64decode(J.get('content') or '').decode('utf-8', 'replace')
    def g_lrclib(s, nm, art):
        L = json.loads(s.http('lrclib', 'https://lrclib.net/api/search?' + urllib.parse.urlencode({'track_name': nm, 'artist_name': art}))); return next((x['syncedLyrics'] for x in L or [] if x.get('syncedLyrics')), '')

    SRC = ('ne', 'qq', 'kg')
    def search(s, src, q):
        if s.bad.get(src, 0) >= 4: return []
        try: r = getattr(s, 's_' + src)(q); s.bad[src] = 0; return r
        except Exception as e: s.bad[src] = s.bad.get(src, 0) + 1; s.log(f'{src} 查歌失敗：{type(e).__name__} {str(e)[:80]}'); return []
    def fetch(s, c):
        try: return getattr(s, 'g_' + c['src'])(c)
        except Exception as e: s.log(f"{c['src']} 拿歌詞失敗：{type(e).__name__} {str(e)[:80]}"); return ''

    def lines(s, lrc):
        """LRC → [(秒, 字串, 拼音們)]；沒有時間的歌詞 秒＝None. 作詞作曲那幾行拿掉."""
        o = []
        for ln in str(lrc or '').splitlines():
            tg = re.findall(r'\[(\d+):(\d+(?:[.:]\d+)?)\]', ln); tx = re.sub(r'\[[^\]]*\]', '', ln).strip()
            if not tx or (re.match(r'^[^：:]{1,14}[：:]', tx) and not re.search(r'[，,。？?！!]', tx) and len(tx) < 40): continue
            U = [s.u(w) for w in split_units(tx)]
            if len(U) < 3: continue
            for m, sec in (tg or [(None, None)]): o.append((int(m) * 60 + float(sec.replace(':', '.')) if m is not None else None, tx, U))
        return sorted(o, key=lambda x: (x[0] is None, x[0] or 0))

    def align(s, A, LY):
        """A＝聽到的 [(秒, 拼音)]；LY＝歌詞行. 每行找聽到的哪裡最像 → 大家的時間差要一致. 回 {n 對上幾行, m 應該有幾行, r 比例, off 歌曲第 0 秒＝直播第幾秒}."""
        if not A or not LY: return None
        SQ = [x[1] for x in A]; ix = {}
        for i in range(len(SQ) - 1): ix.setdefault((SQ[i], SQ[i + 1]), []).append(i)
        H = []
        for li, (t, tx, U) in enumerate(LY):
            v = {}
            for j in range(len(U) - 1):
                for i in ix.get((U[j], U[j + 1]), ()): v[i - j] = v.get(i - j, 0) + 1
            best = {}
            for k, c in v.items(): z = c + v.get(k - 1, 0) + v.get(k + 1, 0) + 0.5 * (v.get(k - 2, 0) + v.get(k + 2, 0)); best[k] = z
            for k, z in sorted(best.items(), key=lambda kv: -kv[1])[:6]:
                if z / (len(U) - 1) >= 0.5: H.append((li, max(0, min(len(A) - 1, k)), min(1.0, z / (len(U) - 1)), tx))
        if not H: return {'n': 0, 'm': len(LY), 'r': 0.0, 'off': None}
        if LY[0][0] is None: n = len({tx for _, _, _, tx in H}); m = len({x[1] for x in LY}); return {'n': n, 'm': m, 'r': n / max(1, m), 'off': None}
        D = sorted((A[i][0] - LY[li][0], li, c) for li, i, c, _ in H if LY[li][0] is not None); bst = (0, 0)
        if not D: return {'n': 0, 'm': len(LY), 'r': 0.0, 'off': None}
        for d, _, _ in D:
            g = {}
            for e, li, c in D:
                if d - 0.3 <= e <= d + 3.2: g[li] = max(g.get(li, 0), c)                    # 3.5 秒內算同一個時間差
            z = sum(g.values())
            if z > bst[0]: bst = (z, d)
        ok = [(e, li, c) for e, li, c in D if bst[1] - 0.3 <= e <= bst[1] + 3.2]; off = float(np.median([e for e, _, _ in ok])); n = len({li for _, li, _ in ok}); a0, a1 = A[0][0] - 3, A[-1][0] + 3
        LT = [z for z in LY if z[0] is not None]                                # 有的歌詞夾著幾句沒有時間的：不算進頭尾
        m = sum(1 for t, _, _ in LT if a0 <= t + off <= a1); return {'n': n, 'm': max(1, m), 'r': min(1.0, n / max(1, m)), 'off': round(off, 2), 'l0': LT[0][0] + off, 'l1': LT[-1][0] + off}

    def score(s, r): return 0 if not r else r['n'] * (0.35 + r['r']) * (1.0 if r.get('off') is not None else 0.6)
    def good(s, r): return bool(r) and ((r['n'] >= 5 and r['r'] >= 0.3) or (r['n'] >= 3 and r['r'] >= 0.6))

    def find(s, W, budget=40):
        """W＝這一段聽到的 [(秒, 字, 信心)] → {nm, art, n, m, r, off, src, ok}（ok：2 確定、1 可能）或 None."""
        A = [(t, s.u(w)) for t, w, _ in W if split_units(w)]
        if len(A) < 8: return None
        best = None; t0 = time.time()
        def tryc(c, ly):
            nonlocal best
            LY = s.lines(ly); r = s.align(A, LY); z = s.score(r)
            if r and (best is None or z > best[0]): best = (z, c, r, ly)
        own = {x for _, x in A}
        for k, c in list(s.db.items()):                                                            # 先對自己存過的歌
            if len(own & set(c.get('k') or [])) >= 0.35 * max(1, len(c.get('k') or [])): tryc(c, c['ly'])
        if not (best and s.good(best[2])):
            best = None; ph = []; cur = []                                                     # 一句一句（停 0.7 秒以上算換句）
            for t, w, p in W:
                if cur and (t - cur[-1][0] > 1.6 or len(cur) >= 16): ph.append(cur); cur = []
                cur.append((t, w, p))
            if cur: ph.append(cur)
            for i in range(len(ph) - 1):
                if len(ph[i]) + len(ph[i + 1]) <= 18: ph.append(ph[i] + ph[i + 1])
            sc = lambda q: float(np.mean([x[2] for x in q])) * min(len(q), 14) - 0.1 * max(0, len(q) - 18); ph = sorted([q for q in ph if len(q) >= 6], key=sc, reverse=True); seen = set(); used = []
            for q in ph:
                if len(used) >= 5 or time.time() - t0 > budget or (best and s.good(best[2]) and best[2]['r'] > 0.45): break
                if any(abs(q[0][0] - x) < 12 for x in used): continue
                used.append(q[0][0]); tx = s.simp(join_units([x[1] for x in q]))
                for src in s.SRC:
                    if best and s.good(best[2]) and best[2]['r'] > 0.45: break
                    for c in s.search(src, tx)[:4]:
                        k = c['src'] + c['id']
                        if k in seen or time.time() - t0 > budget: continue
                        seen.add(k); ly = s.fetch(c)
                        if ly: tryc(c, ly)
                        if best and s.good(best[2]) and best[2]['r'] > 0.6: break
        if not best or best[2]['n'] < 2: return None
        z, c, r, ly = best; g = s.good(r)
        if g:
            k = c['src'] + c['id']
            with s.lk: new = k not in s.db
            if new:
              with s.lk: s.db[k] = {'src': c['src'], 'id': c['id'], 'nm': c['nm'], 'art': c['art'], 'd': c.get('d', 0), 'ly': ly, 'k': sorted({u for _, _, U in s.lines(ly) for u in U})}; jdump(s.lib, s.db)
        return {'nm': s.tw(c['nm']), 'art': s.tw(c['art']), 'n': r['n'], 'm': r['m'], 'r': round(r['r'], 2), 'off': r.get('off'), 'l0': r.get('l0'), 'l1': r.get('l1'), 'd': c.get('d') or 0, 'src': c['src'], 'ok': 2 if g else 1}

    def check(s):
        """每個來源試一次（網頁「🔎 檢查歌詞來源」）."""
        o = []
        for src, nm in (('ne', '網易雲'), ('qq', 'QQ 音樂'), ('kg', '酷狗')):
            t = time.time()
            try: R = getattr(s, 's_' + src)('看着天边似在眼前也甘愿赴汤蹈火去走它一遍'); ly = getattr(s, 'g_' + src)(R[0]) if R else ''; o.append({'nm': nm, 'ok': bool(R and ly), 'n': len(R), 'top': (R[0]['nm'] + ' / ' + R[0]['art']) if R else '', 'ly': len(s.lines(ly)), 'sec': round(time.time() - t, 1), 'err': '' if R and ly else ('查得到歌、拿不到歌詞' if R else '沒有查到')})
            except Exception as e: o.append({'nm': nm, 'ok': False, 'n': 0, 'top': '', 'ly': 0, 'sec': round(time.time() - t, 1), 'err': f'{type(e).__name__}: {str(e)[:100]}'})
        return o


def join_units(L):
    """一個一個字（英文已經是整個單字）接成一句."""
    o = ''
    for w in L: o += (' ' if o and re.match(r"[A-Za-z']", w) and re.match(r"[A-Za-z']", o[-1]) else '') + w
    return o


def fix_words(W):
    """SenseVoice 的英文是一小塊一小塊（▁ 開頭＝新的字）→ 併回一個字."""
    o = []
    for t, w, p in W:
        if w.startswith('▁'): w = w[1:]; new = True
        else: new = not (re.match(r"^[A-Za-z']+$", w) and o and re.match(r"^[A-Za-z']+$", o[-1][1]))
        if not w: continue
        if new or not o: o.append([t, w, p])
        else: o[-1][1] += w
    return [tuple(x) for x in o]


# ================= 跑一個工作流 =================
class Runner:
    """job＝{run,sid,wf{…},parts[{i,a,dur,path 或 url}],dur,o{…}}；cb(步驟第幾個, 進度 0～1, 說明)；停：stop() 回 True 就丟 Cancel."""
    def __init__(s, job, data, ff, models, tab, cb=None, stop=None, log=None, wh=None, get=None):
        s.j = job; s.w = job['wf']; s.data = data; s.ff = ff; s.M = models; s.cb = cb or (lambda *a: None); s.stop = stop or (lambda: False); s.log = log or print; s.wh = wh or {}; s.get = get
        s.dur = float(job.get('dur') or 0); s.parts = job['parts']; s.o = job.get('o') or {}; s.dir = os.path.join(data, 'cache', str(job.get('ck') or job['sid'])); os.makedirs(s.dir, exist_ok=True); s.tmp = os.path.join(data, 'tmp'); os.makedirs(s.tmp, exist_ok=True)
        s.steps = flow_steps(s.w); s.tm = []; s.k = -1; s.lyr = None; s.tab = tab; s.dev = {}; s.t_dl = 0.0; s.ctx = {}; s.pzc = 0.0; s.pzl = threading.Lock()

    def prog(s, f, msg=''):
        if s.stop(): raise Cancel()
        c = limit()
        if s.__dict__.get('lc') != c: s.lc = c; s.log(f"上限 {c}%（CPU {'Windows 擋住' if LIM['ok'] else '沒設成'}、顯示卡算一下休息一下）")
        s.cb(s.k, float(f), msg)
        if s.j.get('auto') and time.time() - s.pzc > 3:                            # 自動的：玩遊戲、太熱、ComfyUI 在跑就先停
            with s.pzl:
                t0 = time.time()
                while time.time() - s.pzc > 3:
                    w = yield_why()
                    if not w: s.pzc = time.time(); break
                    if s.stop(): raise Cancel()
                    s.cb(s.k, float(f), f'⏸ 讓路中（{w}）'); time.sleep(3)
                if time.time() - t0 > 2.5: s.t_dl += time.time() - t0                   # 停的時間不算進速度

    def model(s, mid):
        """沒有就下載（GitHub／網址），可以續傳；回檔案或資料夾路徑."""
        m = s.M.get(mid) or MODELS.get(mid)
        if not m: raise RuntimeError(f'不認得的模型：{mid}')
        if m.get('ext'): return ''
        d = os.path.join(s.data, 'models', mid); ok = os.path.join(d, '.ok')
        if not os.path.exists(ok):
            t0 = time.time(); os.makedirs(d, exist_ok=True); fn = os.path.join(d, re.sub(r'[^\w.\-]', '_', m['url'].split('?')[0].rsplit('/', 1)[-1])); download(m['url'], fn + '.part', lambda f, sp: s.prog(0, f"下載模型 {m['nm']} {f * 100:.0f}%（{sp / 1e6:.1f} MB/s，只要一次）"))
            os.replace(fn + '.part', fn)
            if fn.endswith(('.tar.bz2', '.tar.gz', '.tgz', '.tar')):
                s.prog(0, f"解開模型 {m['nm']}…"); x = os.path.join(d, '_x'); shutil.rmtree(x, ignore_errors=True)
                with tarfile.open(fn) as t:
                    for mb in t:
                        b = os.path.basename(mb.name)
                        if mb.isfile() and re.search(r'\.(onnx|txt|csv|json|yaml|data)$', b) and 'test_wavs' not in mb.name: os.makedirs(x, exist_ok=True); shutil.copyfileobj(t.extractfile(mb), open(os.path.join(x, b), 'wb'))
                for b in os.listdir(x): os.replace(os.path.join(x, b), os.path.join(d, b))
                shutil.rmtree(x, ignore_errors=True); os.remove(fn)
            open(ok, 'w').close(); s.t_dl += time.time() - t0
        fs = [f for f in os.listdir(d) if f.endswith('.onnx')]
        return d if m['kind'] in ('tag', 'asr') else os.path.join(d, fs[0])

    def p(s, *a): return os.path.join(s.dir, '_'.join(str(x) for x in a))

    def step(s, name):
        """下一步：開始計時."""
        s.k += 1; assert s.steps[s.k][0] == name, (s.steps, s.k, name); s.t0 = time.time(); s.t_dl = 0.0; s.prog(0, STEP_NM[name]); return s.steps[s.k][1]

    def endstep(s, units, cached=None, dev=''):
        """記時間：sec＝這次真的花的；full＝單獨跑要花的（用到上一種工作流留下的結果時，兩個會不一樣）."""
        n, m, u = s.steps[s.k]; sec = time.time() - s.t0 - s.t_dl; s.tm.append({'s': n, 'm': m, 'u': u, 'n': round(float(units), 1), 'sec': round(sec, 2), 'full': round(float(cached if cached is not None else sec), 2), 'c': int(cached is not None), 'dev': dev}); s.prog(1, STEP_NM[n] + ' ✔')

    def run(s):
        w = s.w; dur = s.dur; n2 = int(dur * 2) + 2; n10 = int(dur * 10) + 10; o = s.o
        # ① 拿聲音（1060 把聲音抽出來，不用傳整支影片）→ 16k 單聲道
        s.step('get'); cs = 0.0; allc = True
        for k, q in enumerate(s.parts):
            src = q.get('path') or ''; mx = s.p('mix', q['i'], '16k.wav'); q['mix'] = mx; meta = jload(mx + '.json')
            if not src: src = s.p('src', q['i'], 'a.m4a'); q['path'] = src
            if meta and int(meta.get('v') or 0) < 2 and s.get:                                    # V1.5.30 以前拿的：那時 1060 抽聲音卡住 → 時間不對，重拿一次
                meta = None
                for z in (src, mx):
                    try: os.remove(z)
                    except OSError: pass
            if meta and os.path.exists(mx) and os.path.exists(src): cs += meta['sec']; q['dur'] = meta['dur']; continue
            allc = False; t = time.time()
            ex = 0.0
            if not os.path.exists(src): ex = float(s.get(q, src, lambda f, m: s.prog((k + f * 0.7) / len(s.parts), m)) or 0)      # ex：1060 早就抽好了 → 那次花的秒數也算進「單獨跑」
            subprocess.run([s.ff, '-y', '-hide_banner', '-loglevel', 'error', '-i', src, '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', mx], stdin=subprocess.DEVNULL, creationflags=NOWIN)
            if not os.path.exists(mx) or os.path.getsize(mx) < 40000: raise RuntimeError('聲音拿到了但是空的（影片沒有聲音？）')
            q['dur'] = len(wav_mem(mx)) / 16000; jdump(mx + '.json', {'sec': time.time() - t + ex, 'dur': q['dur'], 'v': 2}); cs += time.time() - t + ex; s.prog((k + 1) / len(s.parts), '拿聲音')
        s.endstep(sum(q['dur'] for q in s.parts), cs if allc else None); s.tm[-1]['full'] = round(cs, 2); tot = sum(q['dur'] for q in s.parts)
        glob = lambda fill, hz: np.full(int(dur * hz) + 10, fill, np.float32)
        # ② 先篩：整軌快速聽，丟掉純聊天／沒聲音的部分
        rng = {q['i']: None for q in s.parts}; ftot = tot
        if w.get('pre'):
            m = s.step('pre'); T = Tagger(s.model(m)); s.dev['pre'] = T.net.dev; ftot = 0; acc = 0
            for q in s.parts:
                W = wav_mem(q['mix']); tt, sg, sp, mu = T.run(W, q['dur'], lambda f, a=acc, d=q['dur']: s.prog((a + f * d) / tot, '快速篩選')); acc += q['dur']
                keep = np.zeros(int(q['dur']) + 2, bool)
                for t, a, b, c in zip(tt, sg, sp, mu):
                    if a >= 0.06 or (c >= 0.35 and b <= 0.6): keep[max(0, int(t) - 20):int(t) + 21] = True
                R = [(float(a), float(min(b, q['dur']))) for a, b in runs(keep) if b - a > 20]; rng[q['i']] = R; ftot += sum(b - a for a, b in R)
            s.ctx['keep'] = round(ftot / max(1, tot), 2); s.endstep(tot, None, T.net.dev)
        # ③ 拆人聲
        act = ie = ve = None
        if w.get('sep'):
            s.step('sep'); m = w['sep']; spd = float(w.get('spd') or 1); mp = s.model(m); S = None; ve, ie = glob(-90, 10), glob(-90, 10); cs = 0.0; allc = True; acc = 0; tag = (('pre' + w['pre']) if w.get('pre') else '') + (f'x{spd}' if spd != 1 else ''); dv = ''
            for q in s.parts:
                v = s.p('voc', m, tag, q['i'], '16k.wav'); full = s.p('voc', m, '', q['i'], '16k.wav'); q['voc'] = v; fv = v[:-4] + '_fast.wav' if spd != 1 else v; q['fv'] = fv
                if tag and os.path.exists(full + '.npz'): pass                                   # 有完整拆過的也不拿來用：這個工作流要量自己的時間
                if os.path.exists(v + '.npz') and os.path.exists(v) and os.path.exists(fv): z = np.load(v + '.npz'); EV, EI = z['v'], z['i']; cs += float(z['sec']); dv = str(z['dev'])
                else:
                    allc = False; t = time.time()
                    if S is None: S = MDX(mp, s.M.get(m) or MODELS[m])
                    R = rng[q['i']]; ql = sum(b - a for a, b in R) if R is not None else q['dur']
                    EV, EI = S.run(s.ff, q['path'], fv, q['dur'] / spd, lambda f, a=acc, d=ql: s.prog((a + f * d) / max(1, ftot), f'拆人聲（{S.net.dev}）'), [(a / spd, b / spd) for a, b in R] if R is not None else None, bs=4 if S.net.dev == 'GPU' else 1, spd=spd)
                    if spd != 1:                                                      # 放慢回原本的速度給看音高、AI 用；聽歌詞直接用加速的
                        subprocess.run([s.ff, '-y', '-hide_banner', '-loglevel', 'error', '-i', fv, '-af', f'atempo={1 / spd:.6f}', '-c:a', 'pcm_s16le', v], stdin=subprocess.DEVNULL, creationflags=NOWIN); g_ = np.arange(int(q['dur'] * 10) + 20) / 10
                        EV, EI = (np.interp(g_, np.arange(len(e)) / 10 * spd, e).astype(np.float32) for e in (EV, EI))
                    np.savez(v + '.npz', v=EV, i=EI, sec=time.time() - t - s.t_dl, dev=S.net.dev); cs += time.time() - t; dv = S.net.dev
                acc += (sum(b - a for a, b in rng[q['i']]) if rng[q['i']] is not None else q['dur']); a = int(q['a'] * 10); k = min(len(EV), len(ve) - a)
                if k > 0: ve[a:a + k] = EV[:k]; ie[a:a + k] = EI[:k]
            s.dev['sep'] = dv; s.endstep(ftot, cs if allc else None, dv); del S
            # 有沒有人聲：夠大聲、而且不是拆不乾淨漏過來的伴奏
            vs = np.convolve(10 ** (ve / 10), np.ones(5) / 5, 'same'); vs = 10 * np.log10(vs + 1e-12); loud = float(np.percentile(vs[vs > -75], 85)) if (vs > -75).any() else -30.0
            act10 = (vs > max(-55, loud - 28)) & (vs > ie - 24); act = np.zeros(n2, bool); q_ = act10[:n2 * 5]; q_ = np.pad(q_, (0, n2 * 5 - len(q_))).reshape(n2, 5); act = q_.mean(1) >= 0.4
            act = np.convolve(act.astype(float), np.ones(5) / 5, 'same') > 0.15; s.ctx['act'] = round(float(act.mean()), 2)
        dets = []; cur = {}; aud = 'voc' if w.get('sep') else 'mix'
        def lay(q, tt, v, arr):
            """把一支影片的分數放到整場時間軸（每 0.5 秒）."""
            if len(tt) == 0: return
            g = np.arange(int(q['dur'] * 2)) / 2; a = int(q['a'] * 2); y = np.interp(g, tt, v); k = min(len(y), len(arr) - a)
            if k > 0: arr[a:a + k] = y[:k]
        # ④⑤⑥ 三種判斷：看音高、AI 聽、聽成文字。平常一個一個做；「同時做」的工作流三個一起跑（音高、歌詞用 CPU，AI 用顯示卡，不會搶）
        def f_pitch(pg):
            P = np.full(n2, np.nan, np.float32); acc = 0
            for q in s.parts:
                W = wav_mem(q[aud]); L = len(W) / 16000; NN = int(L * 50) + 60; V = np.zeros(NN); U = np.zeros(NN)
                for c in np.arange(0, L, 60.0):
                    if rng[q['i']] is not None and not any(a < c + 60 and b > c for a, b in rng[q['i']]): continue
                    F, C, en = pitch_track(f32(W, int(c * 16000), int((c + 60) * 16000) + 1024)); v, m = sustain(F, C, en); i = int(c * 50); V[i:i + len(v)] = v[:NN - i]; U[i:i + len(m)] = m[:NN - i]; pg((acc + c) / max(1, tot), '看音高')
                acc += q['dur']; cv, cu = np.concatenate([[0], np.cumsum(V)]), np.concatenate([[0], np.cumsum(U)]); g = np.arange(0, L, 0.5); a = np.clip(((g - 4) * 50).astype(int), 0, NN); b = np.clip(((g + 4) * 50).astype(int), 0, NN)
                vv, uu = cv[b] - cv[a], cu[b] - cu[a]; r = uu / np.maximum(vv, 1); p_ = np.where(vv >= 40, sig((r - 0.31) * 16), np.nan); a = int(q['a'] * 2); k = min(len(p_), n2 - a)
                if k > 0: P[a:a + k] = p_[:k]
            pg(1, '看音高'); return P
        def f_tag(nm, au, pg):
            T = Tagger(s.model(w[nm])); P = np.full(n2, np.nan, np.float32); acc = 0
            for q in s.parts:
                W = wav_mem(q[au]); aa = q['a']
                fn = (lambda x, y, aa=aa: bool(act[int((x + aa) * 2):int((y + aa) * 2) + 1].any())) if act is not None and nm == 'tagv' else None
                tt, sg, sp, mu = T.run(W, q['dur'], lambda f, a=acc, d=q['dur']: pg((a + f * d) / tot, STEP_NM[nm]), act=fn); acc += q['dur']
                if nm == 'tagv': v = sig(3.2 * (2.2 * sg - sp + 0.30))
                else: v = sig(3.2 * (3.0 * sg + 0.25 * mu - 1.3 * sp + 0.05))
                lay(q, tt, v, P)
            s.dev[nm] = T.net.dev; pg(1, STEP_NM[nm]); return P
        def hear(ranges, pg, par=0):
            """聽這幾段 → [(秒, 字, 信心)]. par＝同時做：CPU 的開好幾份一起聽，顯示卡的一次聽 4 段；加速過的聲音聽完把時間換算回來."""
            mid = w['asr']; M = s.M.get(mid) or MODELS[mid]; ext = bool(M.get('ext')); mp = None if ext else s.model(mid); sp = float(w.get('spd') or 1) if aud == 'voc' else 1.0; al = sum(b - a for _, a, b in ranges); dn = [0.0]; nc = os.cpu_count() or 4
            K = [(q, x, y) for q, a, b in ranges for x, y in chunks(wav_mem(q[aud]), a, b, 240 if ext else 25 * sp)]; WM = {q['i']: wav_mem(q['fv'] if sp != 1 else q[aud]) for q, _, _ in ranges}
            def snd(k): q, x, y = k; z = f32(WM[q['i']], int(x / sp * 16000), int(y / sp * 16000)); return z if len(z) and np.sqrt((z ** 2).mean()) > 0.0015 else z[:0]
            if ext: A = [WhisperExe(s.wh.get('exe'), s.wh.get('model'), s.tmp)]; dv = A[0].dev
            else:
                n = max(1, min(4, nc // 4)) if par and M.get('cpu') else 1; A = [SenseVoice(mp, M, th=max(2, (nc - 2) // n) if n > 1 else 0) for _ in range(n)]; dv = A[0].net.dev
            s.dev['asr'] = dv; bs = 4 if par and dv == 'GPU' and not ext else 1; J = [K[i:i + bs] for i in range(0, len(K), bs)]
            def one(i, ks):
                X = [snd(k) for k in ks]; r = A[i].run_b(X, bs) if bs > 1 else [A[i].run(X[0]) if len(X[0]) else []]; dn[0] += sum(k[2] - k[1] for k in ks); pg(dn[0] / max(1, al), f'聽歌詞（{dv}）')
                return [(round(k[0]['a'] + k[1] + t * sp, 2), c, p_) for k, z in zip(ks, r) for t, c, p_ in fix_words(z)]
            return sorted(x for r in pmap(one, J, len(A)) for x in r), al, dv
        def whole_r():
            R = []
            for q in s.parts:
                if act is None: R.append((q, 0.0, q['dur'])); continue
                a0 = int(q['a'] * 2); m = act[a0:a0 + int(q['dur'] * 2)]
                for a, b in merge([(a / 2, b / 2) for a, b in runs(m)], 3.0): R.append((q, max(0.0, a - 0.5), min(q['dur'], b + 0.5)))
            return R
        W_ = []; done3 = s.steps[s.k + 1][0] == 'par'
        if done3:
            s.step('par'); pr = {'pitch': 0.0, 'tagv': 0.0, 'asr': 0.0}; sec = {}; WT = {'pitch': 0.1, 'tagv': 0.25, 'asr': 0.65}; ab = []
            for k_ in (w['tagv'], w['asr']): s.model(k_)                             # 要下載的先一個一個下載
            def pg(nm):
                def f(x, msg=''):
                    if ab: raise Cancel()
                    pr[nm] = x; s.prog(sum(WT[k] * v for k, v in pr.items()), '、'.join(z for k, z in (('pitch', '音高'), ('tagv', 'AI'), ('asr', '歌詞')) if pr[k] < 1) + ' 一起跑')
                return f
            def go(_, nm):
                t = time.time()
                try: r = f_pitch(pg(nm)) if nm == 'pitch' else f_tag(nm, 'voc', pg(nm)) if nm == 'tagv' else hear(whole_r(), pg(nm), 1)
                except BaseException: ab.append(1); raise
                pr[nm] = 1.0; sec[nm] = round(time.time() - t, 1); return r
            t_dl = s.t_dl; Pp, Pt, (W_, al, dv) = pmap(go, ('pitch', 'tagv', 'asr'), 3); Pr = rhythm(W_, n2, False)
            dets += [(Pp, 1.2), (Pt, 1.2), (Pr, 0.8)]; cur.update(pitch=Pp, tagv=Pt, rhythm=Pr); s.ctx['par'] = sec; s.endstep(ftot, None, f"{s.dev.get('tagv')}／{dv}")
        else:
            if w.get('pitch'): s.step('pitch'); P = f_pitch(s.prog); dets.append((P, 1.2)); cur['pitch'] = P; s.endstep(ftot, None, 'CPU')
            for nm, au in (('tagv', 'voc'), ('tagm', 'mix')):
                if not w.get(nm) or (nm == 'tagv' and not w.get('sep')): continue
                s.step(nm); P = f_tag(nm, au, s.prog); dets.append((P, 1.2 if nm == 'tagv' else 0.9)); cur[nm] = P; s.endstep(ftot if nm == 'tagv' else tot, None, s.dev[nm])
            if w.get('asr') and w.get('whole'):
                s.step('asr'); W_, al, dv = hear(whole_r(), s.prog); P = rhythm(W_, n2, act is None); dets.append((P, 0.8)); cur['rhythm'] = P; s.endstep(tot, None, dv)
        # ⑦ 切成一首一首
        s.step('seg'); P = fuse(dets, act, n2) if dets else np.zeros(n2); G = cut_songs(P, act, ie, dur, o); s.endstep(tot)
        # ⑧ 只聽唱歌的段落
        if w.get('asr') and not w.get('whole'):
            s.step('asr'); R = []
            for g in G:
                for q in s.parts:
                    a, b = max(g['a'] - 1, q['a']), min(g['b'] + 1, q['a'] + q['dur'])
                    if b - a > 2: R.append((q, a - q['a'], b - q['a']))
            W_, al, dv = hear(R, s.prog) if R else ([], 0, ''); s.endstep(max(1, al), None, dv)
        # ⑨ 查歌名＋對時間（順便把黏在一起的兩首切開）
        if w.get('asr') and w.get('lyr'):
            s.step('lyr'); L = s.lyrics(); todo = list(G); out = []; k = 0; pre = {}
            wds = lambda g: [x for x in W_ if g['v'] - 2 <= x[0] <= g['b'] + 1]
            if done3 and G:                                                      # 同時查 3 首（同一個網站還是照規矩隔 0.35 秒）
                c_ = [0]
                def fd(_, g): ww = wds(g); r = L.find(ww) if ww else None; c_[0] += 1; s.prog(0.9 * c_[0] / len(G), f'查歌名 {c_[0]}/{len(G)}'); return (g['v'], g['b']), r
                pre = dict(pmap(fd, G, 3))
            while todo:
                g = todo.pop(0); k += 1; s.prog(k / (k + len(todo) + 1), f'查歌名 {k}/{k + len(todo)}'); ww = wds(g); ky = (g['v'], g['b'])
                g['w'] = ww; f = pre[ky] if ky in pre else (L.find(ww) if ww else None); g['f'] = f
                if f and f['ok'] == 2 and f.get('off') is not None:
                    on = lambda a, b: float((P[int(max(0, a) * 2):int(max(0, b) * 2)] > 0.5).sum()) / 2
                    if g['b'] - f['l1'] > 55 and on(f['l1'] + 10, g['b']) > 32: h = dict(g); h.update(a=round(f['l1'] + 7, 1), v=round(f['l1'] + 10, 1)); g['b'] = round(f['l1'] + 7, 1); h.pop('f', 0); todo.insert(0, h)
                    if f['l0'] - g['v'] > 55 and on(g['v'], f['l0'] - 8) > 32 and not g.get('sp'):
                        x = round(max(g['v'], min(f['l0'] - 3, max(f['off'], f['l0'] - 30))), 1); h = dict(g); h.update(b=x, sp=1); h.pop('f', 0); todo.append(h); g['a'] = x; g['v'] = round(f['l0'], 1)
                    elif out and 0 <= f['off'] <= g['v'] and g['v'] - f['off'] < 60: g['a'] = round(max(out[-1]['b'] if out[-1]['a'] < g['a'] else 0, f['off'], g['v'] - 45), 1)
                    elif 0 <= f['off'] <= g['v'] and g['v'] - f['off'] < 60: g['a'] = round(max(f['off'], g['v'] - 45), 1)
                i = int(g['v'] * 2); lim = int(g['a'] * 2); tk = 0                                    # 前奏那段如果其實在講話，就從講完的地方開始
                while i > lim and tk < 6:
                    i -= 1; tk += 1 if i < len(P) and P[i] < 0.35 and (act is None or (i < len(act) and act[i])) else 0
                if tk >= 6: g['a'] = round(min(g['v'] - 0.5, i / 2 + 3), 1) if i / 2 + 3 < g['v'] else round(max(0, g['v'] - 1.5), 1)
                out.append(g); s.cb(s.k, k / (k + len(todo) + 1), f"查歌名：{(f or {}).get('nm') or '查不到'}")
            out.sort(key=lambda g: g['a']); G = []
            for g in out:                                                       # 同一首被切成兩段（時間差一樣）→ 併回去
                h = G[-1] if G else None
                if h and h.get('f') and g.get('f') and h['f']['nm'] == g['f']['nm'] and (g['a'] - h['b'] < 4 or (h['f'].get('off') is not None and g['f'].get('off') is not None and abs(h['f']['off'] - g['f']['off']) < 8)): h['b'] = g['b']; h['w'] = h['w'] + g['w']; h['sg'] = round(h['sg'] + g['sg'], 1); continue
                G.append(g)
            s.ctx['src'] = {k: v for k, v in L.bad.items() if v}; s.endstep(max(1, k))
        else:
            for g in G: g['w'] = [x for x in W_ if g['v'] - 2 <= x[0] <= g['b'] + 1]
        # ⑩ 聲紋：跟她講話的聲音像不像
        if w.get('who'):
            m = s.step('who'); V = Voice(s.model(m)); W = {q['i']: wav_mem(q[aud]) for q in s.parts}
            def cl(t, n):
                for q in s.parts:
                    if q['a'] <= t and t + n <= q['a'] + q['dur']: return V.emb(f32(W[q['i']], int((t - q['a']) * 16000), int((t - q['a'] + n) * 16000)))
            tk = [(a / 2, b / 2) for a, b in runs((P < 0.15) & (act if act is not None else True)) if b - a >= 14]; tk = tk[::max(1, len(tk) // 12)][:12]; E = [e for e in (cl(a + 0.5, min(8, b - a - 0.5)) for a, b in tk) if e is not None]
            if len(E) >= 2:
                c = np.mean(E, 0); c /= np.linalg.norm(c) + 1e-9
                for k, g in enumerate(G):
                    x = [e for e in (cl(t, 8) for t in np.linspace(g['v'] + 5, max(g['v'] + 6, g['b'] - 12), 5)) if e is not None]
                    if x: z = np.mean(x, 0); g['who'] = round(float(z @ c / (np.linalg.norm(z) + 1e-9)), 2)
                    s.prog((k + 1) / max(1, len(G)), '比聲紋')
                ws = sorted(g['who'] for g in G if 'who' in g); md = ws[len(ws) // 2] if ws else 0
                for g in G:
                    if 'who' in g and len(ws) >= 4 and g['who'] < md - 0.22 and g['who'] < 0.2: g['bg'] = 1
            s.dev['who'] = V.net.dev; s.endstep(max(1, len(G)), None, V.net.dev)
        S = []; ZT = dict(zip((s.tab or {}).get('sk', ''), (s.tab or {}).get('sv', '')))         # 聽出來是簡體 → 顯示成繁體
        for g in G:
            f = g.get('f') or {}; S.append({'a': g['a'], 'b': g['b'], 'v': g['v'], 'sg': g['sg'], 'p': g['p'], 'nm': f.get('nm', ''), 'art': f.get('art', ''), 'ok': f.get('ok', 0), 'n': f.get('n', 0), 'm': f.get('m', 0), 'src': f.get('src', ''), 'off': f.get('off'), 'who': g.get('who'), 'bg': g.get('bg', 0), 'tx': [[t, ''.join(ZT.get(c, c) for c in x)] for t, x in lines_of(g.get('w') or [])]})
        z = lambda a: [int(round(100 * float(np.nanmean(a[i:i + 8]))) if np.isfinite(a[i:i + 8]).any() else -1) for i in range(0, n2, 8)]
        return {'songs': S, 'tm': s.tm, 'cur': {'p': z(P), **{k: z(v) for k, v in cur.items()}}, 'hz': 0.25, 'dev': s.dev, 'ctx': s.ctx, 'ver': CORE_VER, 'dur': round(dur, 1), 'aud': round(tot, 1)}

    def lyrics(s):
        if s.lyr is None: s.lyr = Lyr(s.tab, os.path.join(s.data, 'lyrics.json'), s.log)
        return s.lyr


def merge(R, gap):
    o = []
    for a, b in R:
        if o and a - o[-1][1] <= gap: o[-1][1] = b
        elif b - a >= 0.5: o.append([a, b])
    return o


def chunks(W, a, b, mx):
    """[a,b] 切成 ≤ mx 秒，從最安靜的地方切."""
    while b - a > mx:
        x = f32(W, int((a + mx * 0.6) * 16000), int((a + mx) * 16000)); n = len(x) // 3200
        k = int(np.argmin((x[:n * 3200].reshape(n, 3200) ** 2).mean(1))) if n else 0; c = a + mx * 0.6 + (k + 0.5) * 0.2; yield a, c; a = c
    if b - a > 0.3: yield a, b


def rhythm(W, n2, mix):
    """一個字拖多長：講話約 0.2 秒一個字，唱歌 0.3 秒以上、常有拖長音."""
    P = np.full(n2, np.nan, np.float32)
    if len(W) < 3: return P if not mix else np.full(n2, 0.1, np.float32)
    T = np.array([x[0] for x in W]); G = np.diff(T, append=T[-1] + 9)
    for i in range(n2):
        t = i / 2; a, b = np.searchsorted(T, (t - 7, t + 7)); g = G[a:b]; g = g[g < 2.0]
        if len(g) >= 5: md = float(np.median(g)); lg = float((g >= 0.42).mean()); P[i] = sig((md - 0.285) * 24 + (lg - 0.27) * 5)
        elif mix: P[i] = 0.12
    return P


def lines_of(W, cap=80):
    o = []; c = []
    for x in W:
        if c and (x[0] - c[-1][0] > 1.6 or len(c) >= 18): o.append([round(c[0][0], 1), join_units([z[1] for z in c])]); c = []
        c.append(x)
    if c: o.append([round(c[0][0], 1), join_units([z[1] for z in c])])
    return o[:cap]


def download(url, dst, prog=None):
    """續傳下載."""
    er = None
    for k in range(5):
        try:
            have = os.path.getsize(dst) if os.path.exists(dst) else 0; H = {'User-Agent': 'TikLive'}
            if have: H['Range'] = f'bytes={have}-'
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=60) as r:
                if have and r.status != 206: have = 0
                tot = have + int(r.headers.get('Content-Length') or 0); t = time.time(); g = 0
                with open(dst, 'ab' if have else 'wb') as f:
                    while True:
                        b = r.read(1 << 19)
                        if not b: break
                        f.write(b); g += len(b)
                        if prog: prog((have + g) / max(1, tot), g / max(0.1, time.time() - t))
            if tot and os.path.getsize(dst) < tot: raise IOError('下載不完整')
            return dst
        except Cancel: raise
        except urllib.error.HTTPError as e:
            if e.code == 416: return dst
            er = e
        except Exception as e: er = e
        time.sleep(2 + 3 * k)
    raise RuntimeError(f'下載不了（{er}）：{url[:90]}')


# ================= 3060 工人：一直問 1060「有沒有工作」（小幫手關掉，自動的就先停） =================
class Hub:
    def __init__(s, base, key): s.b = base.rstrip('/'); s.key = key
    def req(s, path, data=None, tmo=20, raw=False):
        h = {'X-Lab-Key': s.key, 'User-Agent': 'TikLive-Lab'}; b = None
        if data is not None: b = json.dumps(data, ensure_ascii=False).encode('utf-8'); h['Content-Type'] = 'application/json'
        op = urllib.request.build_opener(urllib.request.ProxyHandler({})); r = op.open(urllib.request.Request(s.b + '/api/pc/lab/w/' + path, data=b, headers=h, method='POST' if b is not None else 'GET'), timeout=tmo)
        if raw: return r
        with r: return json.loads(r.read().decode('utf-8', 'replace') or '{}')


def share_gpu(busy):
    """告訴 SortCut：3060 的顯示卡 TikLive 在用（沿用兩邊講好的檔案），它就會讓路."""
    if os.name != 'nt': return
    t = round(time.time(), 3); pd = os.environ.get('ProgramData') or r'C:\ProgramData'
    for d, n, o in (('TikLive', 'singlab.json', {'t': t, 'busy': bool(busy)}), ('SharedBudget', 'tiklive.json', {'v': 1, 't': t, 'want': bool(busy), 'kinds': ['ai'] if busy else [], 'use': min(90, limit()) if busy else 0}),
                    ('TikLive', 'gpu_share.json', {'v': 1, 't': round(t), 'busy': bool(busy), 'kinds': ['ai'] if busy else [], 'cap': min(90, limit()), 'want': 'tiklive', 'app': 'TikLive', 'ver': 'lab'})):
        try: os.makedirs(os.path.join(pd, d), exist_ok=True); jdump(os.path.join(pd, d, n), o)
        except Exception: pass


def agent_main(ctx):
    """ctx：{hub, cfg, data, sha, ver, quit()}；回 'reload'＝1060 有新版核心、'lost'＝連不到 1060、'quit'＝叫我結束."""
    hub, cfg, data = ctx['hub'], ctx['cfg'], ctx['data']; ff = cfg.get('ff') or 'ffmpeg'; st = {'idle': 1}; lk = threading.Lock(); stop = {'run': ''}; logs = []; miss = 0; tab = None; quit_ = False
    try: import onnxruntime as ort; gpu = [p.replace('ExecutionProvider', '') for p in ort.get_available_providers()]
    except Exception as e: gpu = [f'壞了：{e}']
    outd = os.path.join(data, 'out'); os.makedirs(outd, exist_ok=True); shutil.rmtree(os.path.join(data, 'tmp'), ignore_errors=True)
    def log(*a):
        m = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a); logs.append(m); del logs[:-60]
        try:
            with open(os.path.join(data, 'agent.log'), 'a', encoding='utf-8') as f: f.write(m + '\n')
        except Exception: pass
    def have():
        try: return [m for m in os.listdir(os.path.join(data, 'models')) if os.path.exists(os.path.join(data, 'models', m, '.ok'))]
        except OSError: return []
    def tidy():
        """暫存（人聲、整軌聲音）只留最近 6 場."""
        d = os.path.join(data, 'cache')
        try:
            for x in sorted((os.path.join(d, x) for x in os.listdir(d)), key=os.path.getmtime, reverse=True)[6:]: shutil.rmtree(x, ignore_errors=True)
        except OSError: pass
    def get_audio(sid):
        def f(q, dst, prog):
            t = time.time(); wt = 0
            while True:
                r = hub.req(f"aud?sid={sid}&i={q['i']}", tmo=30)
                if r.get('ok'): break
                if r.get('err'): raise RuntimeError(r['err'])
                wt = 1; prog(0.02, r.get('msg') or '1060 在抽聲音'); time.sleep(0.7)
                if time.time() - t > 3600: raise RuntimeError('等 1060 抽聲音等太久')
            tp = dst + '.part'
            if r.get('url'):
                p = subprocess.Popen([ff, '-y', '-hide_banner', '-loglevel', 'error'] + (['-ss', str(q['off']), '-t', str(q['dur'])] if 'off' in q else []) + ['-i', r['url'], '-vn', '-c', 'copy', '-f', 'mp4', tp], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
                try:
                    while p.poll() is None: prog(0.3, f'從 YouTube 拿聲音（{(os.path.getsize(tp) if os.path.exists(tp) else 0) / 1e6:.0f} MB）'); time.sleep(1)
                finally: p.poll() is None and p.kill()
                if p.returncode: raise RuntimeError('YouTube 的聲音拿不到')
            else:
                with hub.req(f"audf?sid={sid}&i={q['i']}", tmo=60, raw=True) as h, open(tp, 'wb') as o:
                    g = 0; n = int(h.headers.get('Content-Length') or 0)
                    while True:
                        b = h.read(1 << 18)
                        if not b: break
                        o.write(b); g += len(b); prog(g / max(1, n), f'從 1060 拿聲音 {g / 1e6:.0f}／{n / 1e6:.0f} MB')
                    if n and g < n: raise RuntimeError('聲音傳到一半斷了')
            os.replace(tp, dst); return 0 if wt else float(r.get('sec') or 0)
        return f
    def work(job):
        nonlocal tab
        t = time.time(); M = dict(MODELS); M.update(job.get('models') or {}); es = None; out = {'run': job['run'], 'ok': False}
        if os.name == 'nt':
            try: import ctypes; es = ctypes.windll.kernel32; es.SetThreadExecutionState(0x80000001)
            except Exception: es = None
        if job.get('ck'): shutil.rmtree(os.path.join(data, 'cache', str(job['ck'])), ignore_errors=True)
        try:
            if tab is None: tab = hub.req('tab', tmo=60)
            def cb(k, f, m):
                with lk: st.update(run=job['run'], k=k, f=round(max(0, min(1, f)), 3), msg=m, t=round(time.time(), 1))
            R = Runner(job, data, ff, M, tab, cb, lambda: stop['run'] in (job['run'], '*'), log, cfg.get('wh') or {}, get_audio(job['sid'])); os.utime(R.dir)
            log('開始', job['sid'], job['wf'].get('nm')); res = R.run(); res['sec'] = round(time.time() - t, 1); out.update(ok=True, res=res); log('做完', len(res['songs']), '首', res['sec'], '秒')
        except Cancel: out['err'] = '停掉了'; out['stopped'] = 1; log('停掉了')
        except Exception as e: out['err'] = f'{type(e).__name__}: {e}'[:400]; out['tb'] = traceback.format_exc()[-1500:]; log('失敗', out['err'])
        finally:
            if es is not None:
                try: es.SetThreadExecutionState(0x80000000)
                except Exception: pass
        out['tm'] = locals()['R'].tm if 'R' in locals() else []
        if job.get('ck'): shutil.rmtree(os.path.join(data, 'cache', str(job['ck'])), ignore_errors=True)       # 自動的：做完就清（整場的聲音很大）
        jdump(os.path.join(outd, job['run'] + '.json'), out); share_gpu(False); tidy()
        with lk: st.clear(); st['idle'] = 1
    tg = 0.0; rep = {}; me = sys._tlm_guard = object()
    def guard():                                                                # V1.5.80 上限變了 3 秒內就套上去；以前要等到下一次報進度，用 CPU 認字的那一段會拖很久
        while getattr(sys, '_tlm_guard', None) is me: limit(); time.sleep(3)
    threading.Thread(target=guard, name='cap', daemon=True).start()
    while not ctx['quit']():
        for f in os.listdir(outd):                                              # 做好的結果送回去；沒送成就留著等一下再送
            if not f.endswith('.json'): continue
            try:
                if hub.req('result', jload(os.path.join(outd, f)) or {}, tmo=60).get('ok'): os.remove(os.path.join(outd, f))
            except Exception as e: log('結果還沒送成', e); break
        with lk: S = dict(st)
        busy = not S.get('idle')
        if time.time() - tg > 8 and (busy or tg): share_gpu(busy); tg = time.time() if busy else 0
        if busy and not tg: tg = 1.0
        try:
            r = hub.req('poll', dict({'v': CORE_VER, 'rt': ctx.get('ver'), 'sha': ctx['sha'], 'host': socket.gethostname(), 'gpu': gpu, 'free': shutil.disk_usage(data).free, 'models': have(), 'wh': bool((cfg.get('wh') or {}).get('exe')), 'st': S, 'log': logs[-12:]}, **rep), tmo=15); miss = 0; rep = {}
        except Exception as e:
            miss += 1
            if miss == 5: log('連不到 1060：', e)
            if miss >= 10 and not busy: return 'lost'
            time.sleep(3); continue
        stop['run'] = r.get('stop') or ''
        c = r.get('cmd') or {}
        if c.get('op') == 'quit' and not busy: hub.req('poll', {'bye': 1}); return 'quit'
        if c.get('op') == 'lyr':
            if tab is None: tab = hub.req('tab', tmo=60)
            rep = {'lyr': Lyr(tab, os.path.join(data, 'lyrics.json'), log).check()}; continue
        if c.get('op') == 'rmm' and not busy:                                     # 刪掉用不到的模型（只刪自己下載的資料夾）
            for m in c.get('ids') or []:
                if re.fullmatch(r'[\w\-]{1,40}', str(m)): shutil.rmtree(os.path.join(data, 'models', str(m)), ignore_errors=True); log('刪掉模型', m)
        if c.get('op') == 'clean': shutil.rmtree(os.path.join(data, 'cache'), ignore_errors=True); log('暫存清掉了')
        if not busy:
            if r.get('core') and r['core'] != ctx['sha']: return 'reload'
            j = r.get('job')
            if j:
                with lk: st.clear(); st.update(run=j['run'], k=0, f=0, msg='準備')
                threading.Thread(target=work, args=(j,), daemon=True).start()
        time.sleep(1.2 if busy or r.get('job') else (3 if r.get('fast') else 8))
    return 'quit'
