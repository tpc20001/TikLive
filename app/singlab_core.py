"""🎤 唱歌實驗室：分析核心（在 3060 上由 tlm_sing.exe 執行；1060 把這個檔傳過去，所以改方法不用重新打包）.

跟以前（AST 直接聽整場、看「唱歌」分數）不同的做法：
  1) 先把「人聲」和「伴奏」拆成兩軌（MDX-Net），背景音樂不再干擾判斷；
  2) 只看人聲那一軌：音高有沒有停在一個音上（唱歌）還是一直滑（講話）、AI 聽人聲是唱還是講、一個字拖多長；
  3) 語音辨識聽人聲 → 歌詞 → 拿去對「有時間的歌詞」：好幾句都對在同一個時間差上，才算找到這首歌（也順便知道歌從第幾秒開始）。
每一種工作流＝上面積木的一種組合；每一步都記錄花了幾秒，下次估算會更準。
只用 numpy＋onnxruntime。
"""
import base64, gc, hashlib, html, json, math, os, queue, re, shutil, socket, struct, subprocess, sys, tarfile, threading, time, traceback, urllib.error, urllib.parse, urllib.request, wave, http.client, zlib
import numpy as np

CORE_VER = '1.4.1'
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
    {'id': 'f7', 'nm': '🎮 歌詞用顯示卡聽（Whisper）', 'd': '跟現在用的一樣三種同時做，只是聽歌詞改用顯示卡的 Whisper。CPU 會輕很多；看歌名和開頭結尾有沒有一樣準。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'whisper', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1},
    {'id': 'f8', 'nm': '🍃 省 CPU（一次只聽一段）', 'd': '跟現在用的完全一樣的判斷，聽歌詞從同時四份改成一份。比較慢，但是 CPU 不會衝高，結果一樣。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1, 'lite': 1},
    {'id': 'f3', 'old': 1, 'nm': '⚡ 先丟掉純聊天', 'd': '先快速聽一遍，純聊天的部分不拆人聲、也不聽歌詞。聊天越多越省。', 'sep': 'mdx_fast', 'pre': 'ced_mini', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1},
    {'id': 'f4', 'old': 1, 'nm': '⚡ 聲音加速 1.5 倍', 'd': '聲音先加速 1.5 倍再拆人聲、聽歌詞，時間再換算回來。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1, 'spd': 1.5},
    {'id': 'f5', 'old': 1, 'nm': '⚡ 聲音加速 2 倍', 'd': '更快，但字會糊，歌名可能對不到。用來看加速到哪裡會開始不準。', 'sep': 'mdx_fast', 'tagm': '', 'tagv': 'ced_small', 'pitch': 1, 'asr': 'sv_yue', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1, 'spd': 2.0},
    {'id': 'f6', 'old': 1, 'nm': '⚡ 全部加在一起', 'd': '先丟掉純聊天＋聲音加速 1.5 倍＋歌詞用顯示卡＋同時做。應該最快。', 'sep': 'mdx_fast', 'pre': 'ced_mini', 'tagm': '', 'tagv': 'ced_mini', 'pitch': 1, 'asr': 'sv_2024', 'whole': 1, 'lyr': 1, 'who': 1, 'par': 1, 'spd': 1.5},
]
# 每一步的第一次估算（每 1 秒聲音要幾秒；RTX 3060 的粗估，跑過一次就換成實際的）；u：a＝整場長度，s＝唱歌的長度，n＝幾首
STEP_NM = {'get': '拿聲音', 'pre': '快速篩選', 'sep': '拆人聲', 'pitch': '看音高', 'tagv': 'AI 聽人聲', 'tagm': 'AI 聽整軌', 'asr': '聽歌詞', 'par': '音高＋AI＋歌詞 同時做', 'seg': '切成一首一首', 'lyr': '查歌名、對歌詞時間', 'who': '比聲紋', 'dfp': '算聲音指紋', 'dgrp': '同一段音樂歸一組'}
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
        if DEV['i'] is not None and DEV['i'] in (z.get('off') or []): return '這張顯示卡調成 0%，等你調回來'      # V1.6.43 一台兩張卡
        if time.time() - float(z.get('t') or 0) < 40: return str(z.get('why') or '先等') if z.get('pause') else ''
        return 'TikLive 小幫手關著'                                                # V1.5.80 使用者 12/25：「我已經關掉 3060 的程式，為什麼還有在跑」→ 小幫手關掉，自動的就停；打開自己接著做
    except Exception: pass
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:8188/queue', timeout=1) as r: q = json.loads(r.read().decode('utf-8', 'replace') or '{}')
        return 'ComfyUI 在跑' if (q.get('queue_running') or q.get('queue_pending')) else ''
    except Exception: return ''


DEV = {'i': None}                                                                # V1.6.43 一台兩張卡：現在的模型開在哪張（None＝只有一張，照原本的）


def dev_pick():
    try: v = sg_ctl().get('dev'); DEV['i'] = int(v) if v is not None else None
    except Exception: DEV['i'] = None
    return DEV['i']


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
            dv = dev_pick() if gp.startswith('Dml') else None
            s = ort.InferenceSession(path, so, providers=[(gp, {'device_id': dv}) if dv is not None else gp, 'CPUExecutionProvider'])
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
        o = subprocess.Popen([ff, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'f32le', '-ar', '22050', '-ac', '1', '-i', 'pipe:0', '-ar', '16000', '-c:a', 'pcm_s16le', str(out)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NOWIN)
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
                            try: v = Q2.get(timeout=1)
                            except queue.Empty:                                  # V1.6.30 別條出錯了就跟著結束（以前會永遠等在這裡，模型和檔案都放不掉）
                                if er: return
                                continue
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
                        try: B = Q1.get(timeout=1)
                        except queue.Empty: continue                             # V1.6.30 出錯的時候不會有人再放東西進來：一秒看一次有沒有出錯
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
        except OSError as e:                                                    # V1.6.30 存檔的那個 FFmpeg 自己先結束了（硬碟滿、檔還鎖著…；Windows 只會說 Errno 22）→ 寫出它說的原因
            try: o.stdin.close()
            except Exception: pass
            try: o.wait(5); w_ = o.stderr.read().decode('utf-8', 'replace').strip().splitlines()
            except Exception: w_ = []
            raise RuntimeError('存人聲沒成功：' + (w_[-1].rsplit(': ', 1)[-1][:60] if w_ else f'{type(e).__name__} {e.errno or ""}')) from None
        finally:
            try: o.stdin.close(); o.wait(60)
            except Exception: o.kill()
            try: o.stderr.close()
            except Exception: pass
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
        c0_ = time.process_time(); t0_ = time.time(); s.cpu = lambda: round(100 * (time.process_time() - c0_) / max(1, time.time() - t0_) / (os.cpu_count() or 1))      # V1.6.45 這一次平均用了整台幾 % 的 CPU（B01 比較用）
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
            try: os.remove(mx)                                                    # V1.6.30 舊的先刪掉：以前上一場的檔還鎖著、蓋不過去，就會拿上一場的聲音來聽
            except FileNotFoundError: pass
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
                n = max(1, min(4, nc // 4)) if par and M.get('cpu') and not w.get('lite') else 1; A = [SenseVoice(mp, M, th=max(2, (nc - 2) // n) if n > 1 else 3 if w.get('lite') else 0) for _ in range(n)]; dv = A[0].net.dev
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
        s.ctx['cpu'] = s.cpu()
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


# ================= 💃 跳舞實驗室（B03）：聲音指紋 → 同一段音樂的歸一組。只用 numpy、只用 CPU =================
# 想法（使用者 12/26）：她跳舞放的都是同一份短音樂 → 不用知道歌名，比「是不是同一段聲音」就好。
# 做法跟聽歌辨識一樣：只記音樂裡最明顯的那些點、點跟點配成對（指紋）；兩段有很多指紋「差同樣的時間」＝同一段音樂，順便知道差幾秒。
DFP_VER = 1                                                                     # 指紋算法的版本：改了算法才加一（1060 看到不一樣會請 3060 重算）
DGR_VER = 1                                                                     # 分組算法的版本
DFP_SR, DFP_N, DFP_HOP = 11025, 1024, 256                                       # 取樣固定一種；一格 = 256/11025 秒 ≈ 23 毫秒
DFP_LO, DFP_HI = 28, 412                                                        # 只看 300～4400 Hz（手機喇叭放出來、再被直播壓過還留得住的範圍）
DFP_BANDS = (0, 48, 112, 208, 384)                                              # 分四個頻帶各自挑最明顯的點：有人講話蓋掉一帶，別帶還在
DFP_BLK, DFP_TOP, DFP_FAN, DFP_DTMAX, DFP_DF = 43, (3, 2), (4, 3), 63, 96       # 每秒每帶挑幾個點、每個點往後配幾個（兩層）→ 一秒大約 65 個指紋（30 秒 ≈ 12 KB）
DFP_RT, DFP_RF, DFP_ER = 6, 4, 3                                                # 一個點要比前後 6 格、上下 4 個頻率都大；「停住」那一層：要連續 7 格（0.16 秒）都在
DFP_FPS = DFP_SR / DFP_HOP
DGR_LV = {1: {'v': 24, 'hi': 45, 'dh': 2.0, 'pair': 0, 'dp': 9.9, 'span': 6.0, 'occ': 0.5, 'long': 12.0, 'cov': 0.6},         # 嚴／普通／鬆.  v＝至少對到幾個點才算「有點像」；hi、dh＝幾個點、每秒幾個才算「很確定」
          2: {'v': 16, 'hi': 36, 'dh': 2.0, 'pair': 1, 'dp': 3.0, 'span': 4.5, 'occ': 0.4, 'long': 10.0, 'cov': 0.5},         # span＝至少連續幾秒；occ＝那幾秒裡有幾成的秒數對得到；long／cov＝對到的夠長，或佔兩段重疊的幾成（擋掉「剛好有幾秒很像」）
          3: {'v': 12, 'hi': 24, 'dh': 1.2, 'pair': 1, 'dp': 2.0, 'span': 3.5, 'occ': 0.3, 'long': 8.0, 'cov': 0.4}}          # pair、dp＝兩段都還沒有組的時候，「有點像」能不能湊成一組（每秒要幾個點）
DGR_EMAX = 3000000                                                              # 一段一次最多比這麼多筆（同一首幾千段的時候抽樣，不會把記憶體吃光）
DGR_TOP = 40                                                                    # 一段最多連到最像的 40 段（同一組的大家還是會連在一起）


def _maxf(S, r, ax):
    M = S.copy()
    for k in range(1, r + 1):
        if ax == 0: np.maximum(M[k:], S[:-k], out=M[k:]); np.maximum(M[:-k], S[k:], out=M[:-k])
        else: np.maximum(M[:, k:], S[:, :-k], out=M[:, k:]); np.maximum(M[:, :-k], S[:, k:], out=M[:, :-k])
    return M


def dfp_spec(x):
    """float32 單聲道 → 每一格每個頻率有多大聲（dB）."""
    nf = 1 + (len(x) - DFP_N) // DFP_HOP; w = np.hanning(DFP_N).astype(np.float32); S = np.empty((nf, DFP_HI - DFP_LO), np.float32); ar = np.arange(DFP_N)[None, :]
    for a in range(0, nf, 1024):
        b = min(nf, a + 1024); X = np.fft.rfft(x[np.arange(a, b)[:, None] * DFP_HOP + ar] * w, axis=1)[:, DFP_LO:DFP_HI]; S[a:b] = 20.0 * np.log10(np.abs(X) + 1e-7)
    return S


def _dfp_layer(R, fm, top, fan, bit):
    """一層：挑最明顯的點（每秒每個頻帶 top 個）→ 每個點往後配 fan 個 → (指紋, 時間, 每個點比四周高幾 dB)."""
    pk = (R >= _maxf(_maxf(R, DFP_RT, 0), DFP_RF, 1)) & (R > fm + 6.0) & (R > float(R.max()) - 55.0); pk[1:] &= R[1:] > R[:-1]      # 一樣高的連續好幾格：只算第一格
    T, Fq = np.nonzero(pk); z = np.zeros(0, np.uint32)
    if len(T) < 4: return z, z, np.zeros(0, np.float32)
    mg = R[T, Fq]; pr = mg - fm[T, 0]; g = (T // DFP_BLK) * 4 + (np.searchsorted(np.asarray(DFP_BANDS), Fq, 'right') - 1); od = np.lexsort((-mg, g)); g2 = g[od]
    first = np.r_[True, g2[1:] != g2[:-1]]; st = np.maximum.accumulate(np.where(first, np.arange(len(g2)), 0)); keep = od[(np.arange(len(g2)) - st) < top]
    keep = keep[np.lexsort((Fq[keep], T[keep]))]; T, Fq, pr = T[keep].astype(np.int32), Fq[keep].astype(np.int32), pr[keep]; n = len(T); H = []; TT = []; cnt = np.zeros(n, np.int32)
    for s in range(1, 48):
        if s >= n: break
        dt = T[s:] - T[:-s]; ok = (dt >= 2) & (dt <= DFP_DTMAX) & (np.abs(Fq[s:] - Fq[:-s]) <= DFP_DF) & (cnt[:-s] < fan)
        if not ok.any():
            if int(dt.min()) > DFP_DTMAX: break
            continue
        i = np.nonzero(ok)[0]; cnt[i] += 1; H.append((Fq[i].astype(np.uint32) << 15) | (Fq[i + s].astype(np.uint32) << 6) | np.uint32(bit << 5) | (dt[i] >> 1).astype(np.uint32)); TT.append(T[i].astype(np.uint32))
    if not H: return z, z, pr
    return np.concatenate(H), np.concatenate(TT), pr


def dfp_make(x):
    """一段聲音（int16 或 float，單聲道 11025）→ {n 幾個指紋, dur, db 音量, q 音樂清不清楚 0～100, fl 記號, h, t}.
    不怕音量大小、有人講話、現場雜音. 兩層：①停在同一個音高一陣子的（音樂的長音；講話的音高一直滑，會被濾掉）②原本最大聲的（鼓、很快的短音）.
    fl：short 不到 2 秒／silent 沒聲音／few 幾乎沒有指紋（不參加分組）／low 音樂很小聲或很糊（參加，但不拿來當標準版）."""
    x = np.asarray(x); x = x.astype(np.float32) / (32768.0 if x.dtype.kind == 'i' else 1.0); dur = len(x) / DFP_SR; o = {'n': 0, 'dur': round(dur, 2), 'db': -99.0, 'q': 0, 'fl': '', 'h': np.zeros(0, np.uint32), 't': np.zeros(0, np.uint16)}
    if dur < 2.0: o['fl'] = 'short'; return o
    x = x[:int(1500 * DFP_SR)]; x = x - float(x.mean()); r = float(np.sqrt(np.mean(x.astype(np.float64) ** 2))); o['db'] = round(20 * math.log10(r + 1e-9), 1)
    if o['db'] < -62: o['fl'] = 'silent'; return o
    x = x * np.float32(0.1 / r)                                                 # 先放大到一樣的大小再算
    S = dfp_spec(x); fm = S.mean(axis=1, keepdims=True)
    h1, t1, p1 = _dfp_layer(-_maxf(-S, DFP_ER, 0), fm, DFP_TOP[0], DFP_FAN[0], 0); h2, t2, p2 = _dfp_layer(S, fm, DFP_TOP[1], DFP_FAN[1], 1)
    h = np.concatenate([h1, h2]); t = np.concatenate([t1, t2]); pr = np.concatenate([p1, p2])
    if not len(h): o['fl'] = 'few'; return o
    od = np.lexsort((t, h)); h, t = h[od], t[od]
    o.update(n=int(len(h)), h=h.astype(np.uint32), t=np.minimum(t, 65535).astype(np.uint16), q=int(round(100 * min(1.0, max(0.0, (float(np.median(pr)) - 10.0) / 20.0)))) if len(pr) else 0)
    o['fl'] = 'few' if o['n'] < 30 else 'low' if (o['q'] < 25 or o['db'] < -48) else ''
    return o


def dfp_pack(h, t): return base64.b64encode(np.asarray(h, '<u4').tobytes() + np.asarray(t, '<u2').tobytes()).decode('ascii')


def dfp_unpack(s):
    b = base64.b64decode(s); n = len(b) // 6; return np.frombuffer(b, '<u4', n), np.frombuffer(b, '<u2', n, 4 * n)


def _dq(i, h, t, GH, GC, GT, P, top=DGR_TOP):
    """第 i 段對全部的段：回 [(j, 差幾格, 對到幾個點, 我這段對到的頭, 尾)]（差幾格＝同一個音在我這段的時間 − 在 j 的時間）."""
    l = np.searchsorted(GH, h, 'left'); c = np.searchsorted(GH, h, 'right') - l; E = int(c.sum()); sub = 1
    while E // sub > DGR_EMAX: sub *= 2
    if sub > 1: k = ((h * np.uint32(2654435761)) >> np.uint32(16)) % np.uint32(sub) == 0; h, t, l, c = h[k], t[k], l[k], c[k]; E = int(c.sum())      # 太多：照指紋的值固定抽樣（每一段抽到的是同一批，比例不變）
    if not E: return []
    idx = np.repeat(l - (np.cumsum(c) - c), c) + np.arange(E); cj = GC[idx]; tq = np.repeat(t, c).astype(np.int32); dt = tq - GT[idx].astype(np.int32); m = cj != i
    if not m.any(): return []
    cj, tq, dt = cj[m], tq[m], dt[m]; key = cj.astype(np.int64) * 262144 + (dt + 131072)
    k2 = key * 16777216 + np.repeat(h, c)[m].astype(np.int64); od = np.argsort(k2, kind='stable'); k2 = k2[od]; od = od[np.r_[True, k2[1:] != k2[:-1]]]; key, tq = key[od], tq[od]      # 同一個指紋在同一個時間差只算一票：一直重複的節奏、和弦不會灌票
    uk, s0, cn = np.unique(key, return_index=True, return_counts=True); s3 = cn.copy()
    if len(uk) > 1: a = (uk[1:] - uk[:-1]) == 1; s3[1:][a] += cn[:-1][a]; s3[:-1][a] += cn[1:][a]      # 差一格的算在一起（兩段的格子不會剛好對齊）
    cd = np.nonzero(s3 >= float(P['v']))[0]                                       # 抽樣的時候門檻不跟著降（寧可少連幾條，不要連錯）
    if not len(cd): return []
    cd = cd[np.argsort(-s3[cd], kind='stable')][:6000]; out = []; used = {}; got = set()
    for b in cd.tolist():
        j = int(uk[b] >> 18); d0 = int(uk[b] & 262143) - 131072
        if len(got) >= top and j not in got: continue
        U = used.setdefault(j, [])
        if len(U) >= 4 or any(abs(d0 - z) <= 3 for z in U): continue               # 同一對最多 4 個不同的時間差（一段裡連跳兩首、同一首放兩次）
        U.append(d0); lo = b - 1 if b > 0 and uk[b] - uk[b - 1] == 1 else b; hi = b + 1 if b + 1 < len(uk) and uk[b + 1] - uk[b] == 1 else b
        tt = np.sort(tq[s0[lo]:s0[hi] + cn[hi]]); v = len(tt); e = int(0.03 * v); a0, a1 = int(tt[e]), int(tt[v - 1 - e]); sp = (a1 - a0) / DFP_FPS
        if sp < P['span'] or len(np.unique(tt // DFP_BLK)) * sub < P['occ'] * sp: continue
        w = cn[lo:hi + 1].astype(np.float64); out.append((j, float((w * ((uk[lo:hi + 1] & 262143) - 131072)).sum() / w.sum()), v * sub, a0, a1)); got.add(j)
    return out


def dgroup(F, lv=2, prog=None, stop=None):
    """F：[{k, h, t, pre, q, dur}]（h 由小到大排好）. 回 {groups:[{ref, n, len, M:[[k, off, a, b, v]]}], single:[k], maybe:[[組, 組, 票]], stat}.
    off＝這一段的第 0 秒，是「標準版」的第幾秒；a、b＝這一段裡對到這首音樂的那一截（秒）.
    兩種把握：「很確定」的才會把兩段連成一組；「有點像」的只能讓還沒有組的那一段加進已經有的組，不能把兩組併起來（併錯比漏掉麻煩）→ 列在 maybe 給人看."""
    P = DGR_LV.get(int(lv), DGR_LV[2]); N = len(F); t0 = time.time(); FR = DFP_HOP / DFP_SR
    if N < 2: return {'groups': [], 'single': [f['k'] for f in F], 'maybe': [], 'stat': {'n': N, 'pairs': 0, 'used': 0, 'sec': 0.0, 'lv': int(lv), 'ver': DGR_VER}}
    GH = np.concatenate([f['h'] for f in F]); GC = np.concatenate([np.full(len(f['h']), i, np.int32) for i, f in enumerate(F)]); GT = np.concatenate([f['t'] for f in F]); od = np.argsort(GH, kind='stable'); GH, GC, GT = GH[od], GC[od], GT[od]
    ED = {}
    for i in range(N):
        if stop and stop(): raise Cancel()
        if prog and i % 20 == 0: prog(0.9 * i / N, f'比到第 {i + 1}／{N} 段')
        if not len(F[i]['h']): continue
        for j, dt, v, a0, a1 in _dq(i, F[i]['h'], F[i]['t'], GH, GC, GT, P):
            e = (i, j, dt, v, a0, a1) if i < j else (j, i, -dt, v, int(round(a0 - dt)), int(round(a1 - dt))); L = ED.setdefault((e[0], e[1]), [])
            for n_, z in enumerate(L):
                if abs(z[2] - e[2]) <= 3:
                    if e[3] > z[3]: L[n_] = e
                    break
            else: L.append(e)
    DU = [float(f.get('dur') or 0) / FR or 65535.0 for f in F]; den = lambda e: e[3] / max(1.0, (e[5] - e[4]) * FR)
    def real(e):                                                                # 是真的同一段音樂，還是剛好有幾秒很像：對到的那一截夠長，或是兩段疊在一起的地方大部分都對得到
        sp = e[5] - e[4]; ov = min(DU[e[0]], DU[e[1]] + e[2]) - max(0.0, e[2]); return sp * FR >= P['long'] or sp >= P['cov'] * max(1.0, ov)
    sure = lambda e: e[3] >= P['hi'] and den(e) >= P['dh']
    E = [e for L in ED.values() for e in L if real(e)]; E.sort(key=lambda e: (0 if sure(e) else 1, -e[3], e[0], e[1], e[2]))
    # 一段影片裡「對到的那一截」疊到一半以上的＝同一塊；一段連跳兩首 → 兩塊，各自歸各自的組
    PC = []; byc = {}; par = []; cl = []                                           # 塊：[clip, a, b, votes, 還在嗎]；par＝組的並查集；cl＝每一組有哪幾段影片
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    def uni(x, y):
        x, y = find(x), find(y)
        if x == y: return x
        if x > y: x, y = y, x
        par[y] = x; cl[x] |= cl[y]; cl[y] = set(); return x
    def hits(c, a, b): return [p for p in byc.get(c, []) if PC[p][4] and min(b, PC[p][2]) - max(a, PC[p][1]) >= 0.5 * min(b - a, PC[p][2] - PC[p][1])]
    def put(c, a, b, v, H):
        if not H: PC.append([c, a, b, v, 1]); par.append(len(PC) - 1); cl.append({c}); byc.setdefault(c, []).append(len(PC) - 1); return len(PC) - 1
        p = H[0]
        for q in H[1:]: PC[p][1] = min(PC[p][1], PC[q][1]); PC[p][2] = max(PC[p][2], PC[q][2]); PC[p][3] += PC[q][3]; PC[q][4] = 0; PC[q].append(p); uni(p, q)
        PC[p][1] = min(PC[p][1], a); PC[p][2] = max(PC[p][2], b); PC[p][3] += v; return p
    def live(p):
        while not PC[p][4]: p = PC[p][5]
        return p
    AE = []; MB = {}
    for e in E:
        i, j, dt, v, a0, a1 = e; Hi = hits(i, a0, a1); Hj = hits(j, a0 - dt, a1 - dt)
        if not sure(e):
            ci = {find(p) for p in Hi}; cj = {find(p) for p in Hj}; bi = any(len(cl[c]) >= 2 for c in ci); bj = any(len(cl[c]) >= 2 for c in cj)
            if ci & cj: pass                                                    # 本來就同一組：多一條邊
            elif bi and bj:                                                     # 兩邊都已經有組了：不併，記下來「可能是同一組」
                x, y = min(ci | cj), max(ci | cj); MB[(x, y)] = max(MB.get((x, y), 0), v); continue
            elif not bi and not bj and (not P['pair'] or den(e) < P['dp']): continue  # 兩段都還沒有組、又只是有點像：不成組
        p = put(i, a0, a1, v, Hi); q = put(j, a0 - dt, a1 - dt, v, Hj); uni(p, q); AE.append((p, q, dt, v))
    comp = {}
    for p in range(len(PC)):
        if PC[p][4]: comp.setdefault(find(p), []).append(p)
    G = []; ing = set(); gi = {}; adjs = {}; tp = list(range(len(PC)))
    def tf(x):
        while tp[x] != x: tp[x] = tp[tp[x]]; x = tp[x]
        return x
    for p, q, dt, v in sorted(AE, key=lambda z: -z[3]):                           # 先用對得最準的邊把大家連起來（照這棵樹算每一段差幾秒）
        p, q = live(p), live(q)
        if tf(p) != tf(q): tp[tf(p)] = tf(q); adjs.setdefault(p, []).append((q, dt)); adjs.setdefault(q, []).append((p, -dt))
    for root_, L in sorted(comp.items()):
        if len(cl[root_]) < 2: continue
        okq = [p for p in L if int(F[PC[p][0]].get('q') or 0) >= 25] or L; ref = max(okq, key=lambda p: (PC[p][3], PC[p][2] - PC[p][1], -PC[p][0], -p))     # 標準版：音樂清楚、對到最多的那一塊
        pos = {ref: 0.0}; Q = [ref]
        while Q:
            p = Q.pop(0)
            for q_, dt in adjs.get(p, []):
                if q_ not in pos: pos[q_] = pos[p] + dt; Q.append(q_)
        pr = float(F[PC[ref][0]].get('pre') or 0); M = []; lo, hi = 1e18, -1e18
        for p in L:
            f = F[PC[p][0]]; pe = float(f.get('pre') or 0); off = pos.get(p, 0.0) * FR + pe - pr; a, b = PC[p][1] * FR - pe, PC[p][2] * FR - pe; lo = min(lo, off + a); hi = max(hi, off + b)
            M.append([f['k'], round(off, 3), round(max(0.0, a), 2), round(b, 2), int(PC[p][3]), 1 if p == ref else 0]); ing.add(PC[p][0])
        M.sort(key=lambda z: (-z[5], z[1], z[0])); gi[root_] = len(G); G.append({'ref': F[PC[ref][0]]['k'], 'n': len(cl[root_]), 'len': round(hi - lo, 1), 'M': [z[:5] for z in M]})
    od = sorted(range(len(G)), key=lambda n_: (-G[n_]['n'], -G[n_]['len'], G[n_]['ref'])); rk = {n_: r for r, n_ in enumerate(od)}; G = [G[n_] for n_ in od]; mb = {}
    for (x, y), v in MB.items():
        x, y = gi.get(find(x)), gi.get(find(y))
        if x is not None and y is not None and x != y: k_ = (min(rk[x], rk[y]), max(rk[x], rk[y])); mb[k_] = max(mb.get(k_, 0), v)
    if prog: prog(1.0, f'分好了：{len(G)} 組')
    return {'groups': G, 'single': [f['k'] for i, f in enumerate(F) if i not in ing], 'maybe': [[x, y, v] for (x, y), v in sorted(mb.items(), key=lambda z: (-z[1], z[0]))][:200],
            'stat': {'n': N, 'pairs': len(E), 'used': len(AE), 'sec': round(time.time() - t0, 2), 'lv': int(lv), 'ver': DGR_VER}}


def dfp_pair(A, B, lv=2):
    """兩段直接比（測試、之後對齊用）：回 [(差幾秒, 對到幾個點, a 開始秒, a 結束秒)]，差幾秒＝同一個音在 A 的時間 − 在 B 的時間."""
    P = DGR_LV.get(int(lv), DGR_LV[2]); od = np.argsort(B['h'], kind='stable'); FR = DFP_HOP / DFP_SR
    return [(round(dt * FR, 3), v, round(a0 * FR, 2), round(a1 * FR, 2)) for j, dt, v, a0, a1 in _dq(-1, A['h'], A['t'], B['h'][od], np.zeros(len(od), np.int32), B['t'][od], P)]


# ---- 對到同一拍（V1.6.19）：一小段一小段（4 秒）直接比聲音的波形，準到幾毫秒；順便看有沒有越差越多（音樂被變速）----
DAL_VER = 1


DAL_H = 64                                                                      # 一格 5.8 毫秒


def dal_feat(x):
    """聲音 → 每一格（5.8 毫秒）、24 個頻帶「突然變大聲」多少. 同一首歌在不同房間、有人講話，這個形狀還是一樣."""
    n, h = 512, DAL_H; nf = 1 + (len(x) - n) // h
    if nf < 60: return np.zeros((0, 24), np.float32)
    f = np.fft.rfftfreq(n, 1 / DFP_SR); e = np.unique(np.searchsorted(f, np.geomspace(90, 4700, 34))); e = e[:25] if len(e) > 25 else e; w = np.hanning(n).astype(np.float32); ar = np.arange(n)[None, :]; Z = np.empty((nf, len(e) - 1), np.float32)
    for a in range(0, nf, 2048): b = min(nf, a + 2048); Z[a:b] = np.add.reduceat(np.abs(np.fft.rfft(x[np.arange(a, b)[:, None] * h + ar] * w, axis=1)) ** 2, e[:-1], axis=1)[:, :]
    Z = 10 * np.log10(Z + 1e-7 * float(Z.max()) + 1e-12); D = np.maximum(0, Z[2:] - Z[:-2]); D = np.vstack([D[:1], D, D[-1:]]); k = int(DFP_SR / h); c = np.cumsum(np.vstack([np.zeros((1, D.shape[1])), D]), axis=0); lo = np.maximum(0, np.arange(nf) - k // 2); hi = np.minimum(nf, lo + k); D = D - ((c[hi] - c[lo]) / (hi - lo)[:, None]).astype(np.float32)
    return (D / (D.std(axis=0) + 1e-6)).astype(np.float32)


def _dal_c(A, B, L, r):
    """A 的第 i 格對 B 的第 i−L 格：L 附近前後 r 格，每一種差法有多像（−1～1）."""
    o = np.zeros(2 * r + 1)
    for n, l in enumerate(range(L - r, L + r + 1)):
        a, b = max(0, l), min(len(A), l + len(B))
        if b - a >= 170: P, Q = A[a:b], B[a - l:b - l]; o[n] = float((P * Q).sum()) / (float(np.sqrt((P * P).sum() * (Q * Q).sum())) + 1e-9)
    return o


def _dal_p(c, w):
    """中間前後 w 格裡最高的 → (位置, 多像, 比別的地方突出幾倍)."""
    m = len(c) // 2; a, b = max(0, m - w), min(len(c), m + w + 1); i = a + int(np.argmax(c[a:b])); far = np.r_[c[:max(0, i - 4)], c[i + 5:]]; z = (c[i] - far.mean()) / (far.std() + 1e-9) if len(far) > 20 else 0.0; d = 0.0
    if 0 < i < len(c) - 1: p, q, s = c[i - 1], c[i], c[i + 1]; k = p - 2 * q + s; d = max(-.5, min(.5, 0.5 * (p - s) / k)) if abs(k) > 1e-12 else 0.0
    return i - m + d, float(c[i]), float(z)


def dal_pair(A, B, off, rng=0.09):
    """A、B：dal_feat 的結果；B 的第 0 秒＝A 的第 off 秒（大概）→ (準的 off, 把握 0～100, 每 10 秒多差幾毫秒, 重疊幾秒). 對不到 → 把握 0."""
    fr = DFP_SR / DAL_H; L = int(round(off * fr)); w = int(round(rng * fr)); a, b = max(0, L), min(len(A), L + len(B)); n = b - a; sl = 0.0
    if n < 170: return off, 0, 0.0, round(max(0, n) / fr, 1)
    d, r, z = _dal_p(_dal_c(A, B, L, 130), w); q = int(max(0, min(100, round(min((z - 4.0) * 12.5, (r - 0.05) * 500)))))
    if q and n > 9 * fr:                                                        # 前三分之一、後三分之一各找一次：差得不一樣＝音樂被變速、越差越多
        t = n // 3; M = int(round(L + d))
        def part(s):
            b0 = max(0, s - M - 60); c = _dal_c(A[s:s + t], B[b0:s - M + t + 60], b0 + M - s, 60); return _dal_p(c, 14)
        (d0, r0, z0), (d1, r1, z1) = part(a), part(b - t)
        if min(z0, z1) > 4.5 and abs(d1 - d0) > 1.0: q = max(q, int(min(100, round((min(z0, z1) - 4.0) * 12.5)))); sl = (d1 - d0) / fr / ((n - t) / fr); d = (d0 + d1) / 2 + (M - L)
    return float((L + d) / fr) if q else off, q, round(float(sl) * 10000, 1), round(n / fr, 1)


def dl_beats(x):
    """拍子：→ (一分鐘幾拍, 把握 0～100, [每一拍在第幾秒])；找不到規律 → (0, 0, [])."""
    n, h = 512, 64; nf = 1 + (len(x) - n) // h
    if nf < 700: return 0.0, 0, []
    w = np.hanning(n).astype(np.float32); ar = np.arange(n)[None, :]; E = np.empty(nf, np.float32); pv = None
    for a in range(0, nf, 2048):
        b = min(nf, a + 2048); S = np.log1p(20 * np.abs(np.fft.rfft(x[np.arange(a, b)[:, None] * h + ar] * w, axis=1)[:, 6:210])); Z = np.vstack([S[:1] if pv is None else pv, S]); E[a:b] = np.maximum(0, np.diff(Z, axis=0)).mean(axis=1); pv = S[-1:]
    fr = DFP_SR / h; k = int(fr); mv = np.convolve(E, np.ones(k) / k, 'same'); E = np.maximum(0, E - mv); E = E / (E.std() + 1e-9); F = np.fft.rfft(E - E.mean(), 2 * nf); ac = np.fft.irfft(np.abs(F) ** 2)[:nf]; ac = ac / (ac[0] + 1e-9)
    L = np.arange(int(fr * 60 / 190), int(fr * 60 / 62)); sc = np.array([ac[l] + 0.5 * ac[2 * l] + 0.25 * ac[min(nf - 1, 4 * l)] for l in L]) * np.exp(-0.5 * (np.log2(60 * fr / L / 118) / 0.9) ** 2); l0 = int(L[int(np.argmax(sc))]); cf = int(max(0, min(100, round(100 * float(ac[l0]) / 0.35))))
    if cf < 20: return 0.0, cf, []
    V = np.convolve(E, np.hanning(9) / 4, 'same'); P = V.copy(); B = np.full(nf, -1, np.int32); lo, hi = int(l0 * .6), int(l0 * 1.6); pen = -6.0 * np.log(np.arange(lo, hi + 1) / l0) ** 2      # 動態規劃：間隔接近一拍、又落在聲音變化大的地方
    for i in range(lo, nf):
        a = max(0, i - hi); J = P[a:i - lo + 1] + pen[::-1][-(i - lo + 1 - a):]; j = int(np.argmax(J))
        if J[j] > 0: P[i] = V[i] + J[j]; B[i] = a + j
    i = int(np.argmax(P[-hi:])) + nf - hi; T = []
    while i >= 0: T.append(i); i = int(B[i])
    T = np.array(T[::-1], float) * h / DFP_SR + n / 2 / DFP_SR
    if len(T) < 6: return 0.0, cf, []
    iv = float(np.median(np.diff(T)))
    if 60 / iv < 85: T = np.sort(np.r_[T, (T[:-1] + T[1:]) / 2]); iv /= 2         # 抓到一半速度的：中間補一拍（剪換裝的時候可以切得比較細）
    return round(60 / iv, 1), cf, [round(float(t), 3) for t in T]


def os_end():
    try: import ctypes; return os.name == 'nt' and bool(ctypes.windll.user32.GetSystemMetrics(0x2000))
    except Exception: return False


def dl_why():
    """跳舞實驗室的工作現在要不要先停（只用 CPU：顯示卡太熱、ComfyUI 在跑都不用讓）. 小幫手寫的小檔裡 dl＝原因；小幫手關著＝停（跟自動聽唱歌一樣）."""
    try:
        z = json.load(open(os.path.join(os.environ.get('ProgramData') or r'C:\ProgramData', 'TikLive', 'sing_ctl.json'), encoding='utf-8'))
        return str(z.get('dl') or '') if time.time() - float(z.get('t') or 0) < 40 else 'TikLive 小幫手關著'
    except Exception: return ''


def dl_mark(busy):
    """告訴小幫手（→ 效能調度）：跳舞實驗室正在這台算（只用 CPU，不占顯示卡）."""
    pd = os.environ.get('ProgramData') or (r'C:\ProgramData' if os.name == 'nt' else '')
    if not pd: return
    try: os.makedirs(os.path.join(pd, 'TikLive'), exist_ok=True); jdump(os.path.join(pd, 'TikLive', 'dlab.json'), {'t': round(time.time(), 1), 'busy': bool(busy)})
    except Exception: pass


def dl_pcm(hub, ff, k, tmp, stop, say):
    """跟 1060 要這一段的聲音 → 單聲道 11025 的 int16. 回 (x, 前面多拿了幾秒, 來源). 出錯的訊息不帶網址、檔名."""
    t = time.time(); q = urllib.parse.quote(str(k))
    while True:
        r = hub.req('dl/aud?k=' + q, tmo=30)
        if r.get('ok'): break
        if r.get('err'): raise RuntimeError(str(r['err'])[:120])
        if stop(): raise Cancel()
        say(str(r.get('msg') or '1060 在抽聲音')); time.sleep(0.5)
        if time.time() - t > 240: raise RuntimeError('等 1060 抽聲音等太久')
    cut = []
    if str(r.get('url') or '').startswith('yt:'): r = dict(r, url=yt_urls(r['url'][3:], True)[-1])
    if r.get('url'): src = str(r['url']); cut = ['-ss', f"{float(r.get('off') or 0):.3f}", '-t', f"{max(2.0, min(1500.0, float(r.get('dur') or 60))):.3f}"]
    else:
        src = os.path.join(tmp, 'a.m4a')
        with hub.req('dl/audf?k=' + q, tmo=60, raw=True) as h, open(src, 'wb') as o: shutil.copyfileobj(h, o, 1 << 18)
    try: p = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin'] + cut + ['-i', src, '-vn', '-ac', '1', '-ar', str(DFP_SR), '-t', '1500', '-f', 's16le', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=300, creationflags=NOWIN)
    except subprocess.TimeoutExpired: raise RuntimeError('解聲音太久')
    except OSError: raise RuntimeError('3060 的 FFmpeg 開不起來')
    if p.returncode or len(p.stdout) < 2000: raise RuntimeError('YouTube 的聲音拿不到' if r.get('url') else '聲音解不出來')
    return np.frombuffer(p.stdout[:len(p.stdout) // 2 * 2], np.int16), float(r.get('pre') or 0), str(r.get('src') or '')


def dlab_fp(job, hub, ff, cb, stop, log, data):
    """一批片段：一段一段拿聲音、算指紋. 按停／被叫先停超過半分鐘 → 做好的先交回去（位子讓出來，唱歌的工作才排得進來），剩下的下次接著."""
    C = job.get('clips') or []; R = []; why = ''; t0 = time.time(); tmp = os.path.join(data, 'tmp', 'dlab'); os.makedirs(tmp, exist_ok=True); sd = os.path.join(data, 'dlab'); os.makedirs(sd, exist_ok=True)
    uh = str(job.get('uh') or ''); uh = uh if re.fullmatch(r'[0-9a-f]{6,40}', uh) else 'x'
    for n, c in enumerate(C):
        k = str(c.get('k')); f = n / max(1, len(C)); hd = f'第 {n + 1}／{len(C)} 段'
        if stop(): why = 'stop'; break
        w = dl_why(); tw = time.time()
        while w and not stop() and time.time() - tw < 30: cb(0, f, f'⏸ 先停著：{w}'); time.sleep(2); w = dl_why()
        if stop(): why = 'stop'; break
        if w: why = w; break
        cb(0, f, hd + '：拿聲音'); t1 = time.time()
        try:
            x, pre, src = dl_pcm(hub, ff, k, tmp, stop, lambda m: cb(0, f, hd + '：' + m)); cb(0, f, hd + '：算指紋')
            r = dfp_make(x); r.update(k=k, pre=round(pre, 3), src=src, v=DFP_VER); dl_keep(data, uh, k, x, pre); r['fp'] = dfp_pack(r.pop('h'), r.pop('t')); r['sec'] = round(time.time() - t1, 2)
            try:
                with open(os.path.join(sd, uh + '.jsonl'), 'a', encoding='utf-8') as o: o.write(json.dumps({z: r[z] for z in ('k', 'v', 'pre', 'dur', 'q', 'fp')}) + '\n')      # 3060 自己也留一份（分組的時候不用再跟 1060 拿）
            except OSError: pass
        except Cancel: why = 'stop'; break
        except RuntimeError as e: r = {'k': k, 'err': str(e)[:120], 'v': DFP_VER}
        except Exception as e: r = {'k': k, 'err': type(e).__name__, 'v': DFP_VER}      # 只留錯誤的種類（訊息裡可能有網址）
        R.append(r); limit()
    shutil.rmtree(tmp, ignore_errors=True); sec = round(time.time() - t0, 1); log('💃 指紋', len(R), '段', sec, '秒', '（沒做完）' if why else '')
    return {'clips': R, 'why': why, 'n': len(C), 'sec': sec, 'ver': CORE_VER}


def _pcmp(data, uh, k): return os.path.join(data, 'dlab', 'pcm', uh, k + '.pcm')


def dl_keep(data, uh, k, x, pre):
    """聲音留一份在 3060（一段不到 1 MB，最多 5 GB，滿了清最舊的）：對拍子的時候不用再跟 1060 拿."""
    try:
        if shutil.disk_usage(data).free < 60e9: return
        p = _pcmp(data, uh, k); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(struct.pack('<4sif', b'TLD1', len(x), float(pre)) + np.asarray(x, '<i2').tobytes())
        if random_tick(): 
            L = [(e.stat().st_mtime, e.stat().st_size, e.path) for d in os.scandir(os.path.join(data, 'dlab', 'pcm')) if d.is_dir() for e in os.scandir(d.path)]; tot = sum(z[1] for z in L)
            for t, z, q in sorted(L):
                if tot < 5e9: break
                os.remove(q); tot -= z
    except OSError: pass


def random_tick(): DAL_T[0] += 1; return DAL_T[0] % 100 == 0
DAL_T = [0]


def dl_get(hub, ff, data, uh, k, tmp, stop, say):
    try:
        b = open(_pcmp(data, uh, k), 'rb').read(); m, n, pre = struct.unpack('<4sif', b[:12])
        if m == b'TLD1' and len(b) == 12 + 2 * n: return np.frombuffer(b, '<i2', n, 12), pre
    except (OSError, struct.error): pass
    x, pre, _s = dl_pcm(hub, ff, k, tmp, stop, say); dl_keep(data, uh, k, x, pre); return x, pre


def dlab_aln(job, hub, ff, cb, stop, log, data):
    """幾組音樂：每一段對「標準版」對到同一拍. job['G']：[{g, ref, M:[[k, 大概差幾秒（不知道＝None）]]}]."""
    uh = str(job.get('uh') or ''); uh = uh if re.fullmatch(r'[0-9a-f]{6,40}', uh) else 'x'; tmp = os.path.join(data, 'tmp', 'dlab'); os.makedirs(tmp, exist_ok=True); tot = max(1, sum(len(g['M']) + 1 for g in job['G'])); n = 0; R = []; why = ''; t0 = time.time(); fl = lambda x: x.astype(np.float32) / 32768.0
    for g in job['G']:
        o = {'g': g['g'], 'ref': g['ref'], 'M': []}
        try:
            cb(0, n / tot, f"第 {g['g']} 號音樂：找拍子"); r, rp = dl_get(hub, ff, data, uh, g['ref'], tmp, stop, lambda m: cb(0, n / tot, m)); r = fl(r); bpm, cf, bt = dl_beats(r); o.update(bpm=bpm, bc=cf, bt=[round(t - rp, 3) for t in bt]); rf = None; ra = dal_feat(r)
        except Cancel: why = 'stop'; break
        except Exception as e: o['err'] = str(e)[:100] if isinstance(e, RuntimeError) else type(e).__name__; R.append(o); n += len(g['M']) + 1; continue
        n += 1
        for k, off in g['M']:
            w = dl_why()
            if stop() or w: why = w or 'stop'; break
            cb(0, n / tot, f"第 {g['g']} 號音樂：對拍子 {len(o['M']) + 1}／{len(g['M'])}"); n += 1
            try:
                x, pre = dl_get(hub, ff, data, uh, k, tmp, stop, lambda m: cb(0, n / tot, m)); x = fl(x)
                if off is None:                                                  # 你自己併進來的：先用指紋找大概差幾秒
                    if rf is None: rf = dfp_make(r)
                    z = dfp_pair(rf, dfp_make(x), 3)
                    if not z: o['M'].append([k, None, 0, 0.0]); continue
                    raw = z[0][0]
                else: raw = float(off) + rp - pre                                # 換成兩個聲音檔開頭的差
                v, q, dr, nw = dal_pair(ra, dal_feat(x), raw); o['M'].append([k, round(v - rp + pre, 4), q, dr])
            except Cancel: why = 'stop'; break
            except Exception as e: o['M'].append([k, None, -1, 0.0]); log('💃 對拍', type(e).__name__)
            limit()
        R.append(o)
        if why: o['part'] = 1; break
    shutil.rmtree(tmp, ignore_errors=True); log('💃 對拍', sum(len(o['M']) for o in R), '段', round(time.time() - t0, 1), '秒'); return {'G': R, 'why': why, 'sec': round(time.time() - t0, 1), 'v': DAL_VER, 'ver': CORE_VER}


# ================= ✂ 唱歌剪輯（V1.6.25）：同一首歌的幾場 → 用伴奏對到同一個時間 =================
SGA_VER = 1


def sg_lag(A, B, mn=18.0, top=60):
    """A、B：dal_feat. 不知道差幾秒 → 每一種差法都比（FFT 一次算完）. 回前幾名 [(差幾秒, 有多像, 突出幾倍)]. B 的第 0 秒＝A 的第幾秒."""
    fr = DFP_SR / DAL_H; na, nb = len(A), len(B); mo = int(min(mn * fr, 0.6 * na, 0.6 * nb))
    if mo < 400: return []
    n = 1
    while n < na + nb: n *= 2
    c = np.zeros(n)
    for k in range(A.shape[1]): c += np.fft.irfft(np.fft.rfft(A[:, k], n) * np.conj(np.fft.rfft(B[:, k], n)), n)
    L = np.arange(-nb + mo, na - mo); v = c[L % n]; ea = np.r_[0, np.cumsum((A.astype(np.float64) ** 2).sum(1))]; eb = np.r_[0, np.cumsum((B.astype(np.float64) ** 2).sum(1))]; a0 = np.maximum(0, L); a1 = np.minimum(na, L + nb)
    d = np.sqrt((ea[a1] - ea[a0]) * (eb[a1 - L] - eb[a0 - L])) + 1e-9; r = v / d * np.sqrt(np.minimum(1.0, (a1 - a0) / (40 * fr))); m, sd = float(r.mean()), float(r.std()) + 1e-9; w = int(0.05 * fr); o = []; r = r.copy()      # 疊得太短的不要因為剛好很像就贏
    for _ in range(top):
        i = int(np.argmax(r))
        if r[i] < m + 3 * sd: break
        o.append((float(L[i] / fr), float(r[i]), float((r[i] - m) / sd))); r[max(0, i - w):i + w + 1] = -9
    return o


def sg_ver(a, b, off, K=9, N=65536, rng=0.05):
    """是不是「同一份伴奏的錄音」：這個差法之下，切九小塊（每塊 6 秒）直接比波形. 同一份伴奏 → 每一塊都在同一個地方出現很尖的一根. 回 (幾成的塊對得上, 平均多尖, 要再修幾秒, 每 10 秒多差幾毫秒)."""
    lo = max(0.0, off) + 0.1; hi = min(len(a) / DFP_SR, off + len(b) / DFP_SR) - 0.1; d = N / DFP_SR
    if hi - lo < d + 1: return 0.0, 0.0, 0.0, 0.0
    w = np.hanning(N).astype(np.float32); R = int(rng * DFP_SR); Z = []; T = np.linspace(lo, hi - d, min(K, max(2, int((hi - lo) / d * 1.5))))
    for t in T:
        i = int(t * DFP_SR); q = int(round((t - off) * DFP_SR)); x, y = a[i:i + N], b[q:q + N]
        if len(x) < N or len(y) < N or q < 0 or float(np.abs(x).max()) < 1e-4 or float(np.abs(y).max()) < 1e-4: continue
        X = np.fft.rfft(x * w) * np.conj(np.fft.rfft(y * w)); X = X / (np.abs(X) ** 0.85 + 1e-9); X[:int(90 * N / DFP_SR)] = 0; c = np.fft.irfft(X, N); c = np.r_[c[-R:], c[:R + 1]]; e = float(np.sqrt((np.abs(X) ** 2).sum() * 2) / N) + 1e-12; k = int(np.argmax(c)); f = 0.0      # e＝完全不像的時候大概多高
        if 0 < k < 2 * R: p, m, s = c[k - 1], c[k], c[k + 1]; z = p - 2 * m + s; f = max(-.5, min(.5, 0.5 * (p - s) / z)) if abs(z) > 1e-15 else 0.0
        Z.append((t, (k + f - R) / DFP_SR, float(c[k] / e)))
    if len(Z) < 2: return 0.0, 0.0, 0.0, 0.0
    Z = np.array(Z); g = Z[:, 2] >= 5.5; best = None
    for t0, l0, z0 in Z[g]:                                                       # 找一條大家都在上面的線（允許越差越多：兩台機器的時鐘差一點點）
        for sl in (0.0,) + tuple((l1 - l0) / (t1 - t0) for t1, l1, _ in Z[g] if t1 - t0 > 15 and abs(l1 - l0) / (t1 - t0) < 0.0008):
            h = g & (np.abs(Z[:, 1] - l0 - sl * (Z[:, 0] - t0)) < 0.0025); k = (int(h.sum()), -abs(sl), float(Z[h, 2].mean()) if h.any() else 0)
            if sl and k[0] < max(4, 0.5 * len(Z)): continue                    # 斜的線：隨便兩點都連得起來，要多一點才算
            if best is None or k > best[0]: best = (k, h, sl)
    if best is None or best[0][0] < min(3, len(Z)): return 0.0, 0.0, 0.0, 0.0
    h = best[1]; sl = best[2]; P = np.polyfit(Z[h, 0], Z[h, 1], 1) if sl and h.sum() >= 3 else (0.0, float(np.median(Z[h, 1]))); return float(h.sum() / len(Z)), float(Z[h, 2].mean()), float(P[1] + P[0] * (lo + hi) / 2), float(P[0] * 10000)


def sg_chroma(x, sr=DFP_SR):
    """每 0.19 秒的 12 個音各有多大聲（看升降 key 用）."""
    n, h = 4096, 2048; nf = 1 + (len(x) - n) // h
    if nf < 8: return np.zeros((0, 12), np.float32)
    f = np.fft.rfftfreq(n, 1 / sr); ok = (f > 110) & (f < 2000); pc = np.round(12 * np.log2(np.maximum(f, 1) / 440.0)).astype(int) % 12; w = np.hanning(n); C = np.zeros((nf, 12), np.float32); ar = np.arange(n)[None, :]
    for a in range(0, nf, 256):
        b = min(nf, a + 256); S = np.log1p(50 * np.abs(np.fft.rfft(x[np.arange(a, b)[:, None] * h + ar] * w, axis=1)))
        for k in range(12): C[a:b, k] = S[:, ok & (pc == k)].sum(1)
    for k in range(12): C[:, k] /= max(1, int((ok & (pc == k)).sum()))           # 每個音佔的頻率格子不一樣多
    C -= C.mean(1, keepdims=True); C -= C.mean(0, keepdims=True); return C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-6)      # 鼓聲每一拍都一樣：把固定的那一份拿掉，只看和弦怎麼變


def sg_key(A, B, off):
    """對好以後比音高（A、B：sg_chroma）：b 比 a 高幾個半音（−5～6）、和弦有多像、有多確定."""
    fr = DFP_SR / 2048; l = int(round(off * fr)); a0 = max(0, l); m = min(len(A), l + len(B)) - a0
    if m < 10 * fr: return 0, 0.0, 0.0
    P, Q = A[a0:a0 + m], B[a0 - l:a0 - l + m]; v = [float((P * np.roll(Q, -k, axis=1)).sum() / m) for k in range(12)]; k = int(np.argmax(v)); s = sorted(v, reverse=True); return k if k <= 6 else k - 12, s[0], s[0] - s[1]


def sg_prep(x): return {'x': x, 'f': dal_feat(x), 'c': sg_chroma(x), 'h': dfp_make(x)}


def sg_pair(a, b, hint=None):
    """兩段唱同一首（sg_prep 的結果）→ {o 差幾秒, q 把握 0～100, dr 每 10 秒多差幾毫秒, key 差幾個半音, ov 疊幾秒, how}.
    how：same＝同一份伴奏（波形對得上，準到 1 毫秒）／like＝伴奏不同份、升降 key，只能靠節拍和和弦對（把握不會給高，請人聽一下）／''＝對不起來（q=0）."""
    x, y = a['x'], b['x']; C = sg_lag(a['f'], b['f']); D = ([float(hint)] if hint is not None else []) + [z[0] for z in C]
    try: D += [r[0] for r in dfp_pair(a['h'], b['h'], 3)[:4]]
    except Exception: pass
    mx = max(1.0, min(len(x), len(y)) / DFP_SR); ovl = lambda o: max(0.0, min(len(x) / DFP_SR, o + len(y) / DFP_SR) - max(0.0, o)); best = None
    for o in dict.fromkeys(round(d, 3) for d in D):                              # ① 同一份伴奏：波形直接對得上
        r, z, d, sl = sg_ver(x, y, o); s = r * min(z, 20) * (ovl(o) / mx) ** 0.5       # 副歌重複的地方也會很像：疊得越久、每一塊都對的才是真的
        if r >= 0.34 and (best is None or s > best[0]) and sg_key(a['c'], b['c'], o + d)[1] >= 0.2: best = (s, o + d, r, z, sl)      # 只有鼓一樣、和弦不一樣＝別首歌
        if best and best[2] >= 0.85 and best[3] >= 9 and ovl(best[1]) >= 0.8 * mx: break
    def ky(o): k, h, e = sg_key(a['c'], b['c'], o); return int(k) if e >= 0.06 and h >= 0.15 else 0
    if best:
        s, o, r, z, sl = best; r2, z2, d2, sl2 = sg_ver(x, y, o, K=14)
        if r2 >= 0.34: o, r, z, sl = o + d2, r2, z2, sl2
        q = int(max(20, min(100, round(100 * min(1.0, r / 0.8) * min(1.0, z / 9))))); return {'o': round(o, 4), 'q': q, 'dr': round(sl, 1), 'key': ky(o), 'ov': round(ovl(o), 1), 'how': 'same'}
    T = []
    for o, r, z in C[:40]:                                                       # ② 不同份的（升降 key、別的伴奏、收音很差）：節拍像、和弦也像的那一個
        k, h, e = sg_key(a['c'], b['c'], o); T.append((r / max(1e-6, C[0][1]) + 1.6 * h, o, k, h, e, z))
    if not T: return {'o': 0.0, 'q': 0, 'dr': 0.0, 'key': 0, 'ov': 0.0, 'how': ''}
    T.sort(reverse=True); s, o, k, h, e, z = T[0]; s2 = next((t[0] for t in T[1:] if abs(t[1] - o) > 0.2), 0.0)
    if z < 6 or h < 0.2 or e < 0.06: return {'o': 0.0, 'q': 0, 'dr': 0.0, 'key': 0, 'ov': 0.0, 'how': ''}
    o1, q1, dr, _v = dal_pair(a['f'], b['f'], o, 0.05); return {'o': round(o1 if q1 else o, 4), 'q': int(max(5, min(45, round(12 + 120 * (s - s2))))), 'dr': dr, 'key': int(k), 'ov': round(ovl(o), 1), 'how': 'like'}


# ---- 影片：拿那一小段、做預覽用的小檔、輸出成品（V1.6.25）----
def sg_dir(data, k): d = os.path.join(data, 'songcut', re.sub(r'[^0-9a-f]', '', str(k))[:12] or 'x'); os.makedirs(d, exist_ok=True); return d


def sg_ff(ff, a, cb, dur, stop, tmo=1800, cwd=None):
    """跑 FFmpeg、報進度、可以停. 回 (成不成功, 最後一行錯誤)."""
    p = subprocess.Popen([ff, '-hide_banner', '-loglevel', 'error', '-nostats', '-nostdin', '-y', '-progress', 'pipe:1'] + a, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=NOWIN, cwd=cwd); er = []; t0 = time.time()
    th = threading.Thread(target=lambda: er.extend(p.stderr.read().decode('utf-8', 'replace').strip().splitlines()[-3:]), daemon=True); th.start()
    try:
        for ln in p.stdout:
            m = re.match(rb'out_time_(?:us|ms)=(\d+)', ln)
            if m: cb(min(0.99, int(m.group(1)) / 1e6 / max(1.0, dur)))
            if stop(): raise Cancel()
            if time.time() - t0 > tmo: return False, '做太久'
        p.wait(30); th.join(5); return p.returncode == 0, re.sub(r'https?://\S+', '', er[-1] if er else '')[:80]
    finally:
        if p.poll() is None: p.kill(); p.wait(10)


_SGF = {}
def sg_fco(ff):
    """V1.6.52 濾鏡寫在檔案裡的那個選項：FFmpeg 9 拿掉了 -filter_complex_script，7 以後改叫 -/filter_complex（使用者 12/29 01:26：輸出沒成功，Option not found）."""
    if ff not in _SGF:
        v = 9
        try:
            m = re.search(rb'ffmpeg version n?(\d+)\.', subprocess.run([ff, '-hide_banner', '-version'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, creationflags=NOWIN).stdout or b''); v = int(m.group(1)) if m else 9
        except Exception: pass
        _SGF[ff] = '-/filter_complex' if v >= 7 else '-filter_complex_script'
    return _SGF[ff]


_SGE = {}
def sg_enc(ff, br=0, cq=20):
    """用顯示卡壓；沒有就用 CPU."""
    if ff not in _SGE:
        try: _SGE[ff] = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=black:s=320x240:d=0.2:r=30', '-c:v', 'h264_nvenc', '-f', 'null', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, creationflags=NOWIN).returncode == 0
        except Exception: _SGE[ff] = False
    b = ['-b:v', f'{br}k', '-maxrate', f'{int(br * 1.6)}k', '-bufsize', f'{br * 2}k'] if br else []
    return (['-c:v', 'h264_nvenc', '-preset', 'p4', '-rc', 'vbr'] + (b or ['-cq', str(cq), '-b:v', '0']) if _SGE[ff] else ['-c:v', 'libx264', '-preset', 'veryfast'] + (b or ['-crf', str(cq)])) + ['-pix_fmt', 'yuv420p']


def sg_send(hub, w, k, path, say, stop, v=''):
    """一塊一塊傳回 1060（一塊 16 MB）."""
    z = os.path.getsize(path); n = max(1, -(-z // 16000000))
    for tr in range(3):
        ok = True
        with open(path, 'rb') as f:
            for i in range(n):
                if stop(): raise Cancel()
                say(i / n); b = f.read(16000000); r = urllib.request.Request(f"{hub.b}/api/pc/lab/w/sg/up?w={w}&k={k}&v={v}&i={i}&n={n}&z={z}", data=b, headers={'X-Lab-Key': hub.key, 'User-Agent': 'TikLive-Lab', 'Content-Type': 'application/octet-stream'}, method='POST')
                try:
                    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=180) as h: ok = bool(json.loads(h.read().decode('utf-8', 'replace') or '{}').get('ok'))
                except OSError: ok = False
                if not ok: break
        if ok: return
        time.sleep(3)
    raise RuntimeError('傳回 1060 沒成功')


def yt_urls(vid, aud=False):
    """V1.6.36 這台自己跟 YouTube 要影片網址（幫手的 yt-dlp＋Deno 就放在 TikLive 的 tools\\ytdlp，舊帳號、4080 看舊場次用的同一份）."""
    if not re.fullmatch(r'[\w-]{11}', str(vid)): raise RuntimeError('YouTube 編號不對')
    x = '.exe' if os.name == 'nt' else ''; d = os.path.dirname(os.path.abspath(sys.executable)); y = dn = ''
    for _ in range(5):
        for q in (os.path.join(d, 'ytdlp'), os.path.join(d, 'tools', 'ytdlp')):
            if os.path.exists(os.path.join(q, 'yt-dlp' + x)) and os.path.exists(os.path.join(q, 'deno' + x)): y, dn = os.path.join(q, 'yt-dlp' + x), os.path.join(q, 'deno' + x)
        if y: break
        d = os.path.dirname(d)
    if not y: raise RuntimeError('這台和 1060 都還沒裝 YouTube 剪輯工具')
    try: r = subprocess.run([y, '--no-playlist', '--js-runtimes', 'deno:' + dn] + (['-f', 'ba[ext=m4a]/18/b'] if aud else ['-f', 'bv*[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/bv*+ba/b', '-S', 'res:1080']) + ['-j', 'https://www.youtube.com/watch?v=' + vid], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180, creationflags=NOWIN)
    except subprocess.TimeoutExpired: raise RuntimeError('YouTube 太久沒有回應')
    except OSError: raise RuntimeError('YouTube 剪輯工具開不起來')
    try: j = json.loads(r.stdout.decode('utf-8', 'replace').strip().splitlines()[-1]); return [str(f['url']) for f in j.get('requested_formats') or [j]][:2]
    except Exception:
        e = r.stderr.decode('utf-8', 'replace'); raise RuntimeError('被 YouTube 擋下來，晚一點再試' if re.search(r'not a bot|403|429', e) else 'YouTube 上的影片不見了' if re.search(r'Private video|unavailable|removed', e) else 'YouTube 沒有給影片（剛傳的還在處理，或今天擋住了）')


def sg_get(u, a, b, stop, tmo=30):
    """拿檔案的第 a～b 個位元組（含 b）；斷線再試三次."""
    for n in range(4):
        if stop(): raise Cancel()
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'Range': f'bytes={a}-{b}', 'User-Agent': 'Mozilla/5.0'}), timeout=tmo) as h:
                if h.status != 206 and a: raise RuntimeError('不給拿一部分')
                x = h.read(b - a + 1)
            if len(x) == b - a + 1 or not a: return x
            raise OSError('短少')
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404, 410, 416, 429): raise RuntimeError(f'YouTube 回 {e.code}')
        except OSError: pass
        time.sleep(.5 * 2 ** n)
    raise RuntimeError('一直斷線')


def sg_sidx(x):
    """影片開頭的目錄 → (開頭要留幾個位元組, [(第幾秒, 多久, 從第幾個位元組, 幾個)])；開頭拿得不夠長 → 還要幾個位元組；沒有目錄 → None."""
    i = 0; n = len(x)
    while i + 8 <= n:
        z = int.from_bytes(x[i:i + 4], 'big'); t = x[i + 4:i + 8]; h = 8
        if z == 1: z = int.from_bytes(x[i + 8:i + 16], 'big'); h = 16
        if z < h: return None
        if t == b'sidx':
            if i + z > n: return i + z
            q = i + h; v = x[q]; ts = int.from_bytes(x[q + 8:q + 12], 'big'); w = 8 if v else 4; e = int.from_bytes(x[q + 12:q + 12 + w], 'big'); f = int.from_bytes(x[q + 12 + w:q + 12 + 2 * w], 'big'); q += 12 + 2 * w; c = int.from_bytes(x[q + 2:q + 4], 'big'); q += 4; o = i + z + f; L = []
            for _ in range(c):
                g = int.from_bytes(x[q:q + 4], 'big'); du = int.from_bytes(x[q + 4:q + 8], 'big'); q += 12
                if g >> 31 or not ts: return None
                L.append((e / ts, du / ts, o, g)); o += g; e += du
            return i, L
        if t in (b'moof', b'mdat'): return None
        if i + z > n: return i + z + 65536
        i += z
    return n + 262144


def sg_part(u, off, dur, out, prog, stop, w=3):
    """V1.6.51 使用者 12/29 00:35：「去載 YouTube 好像會有點太久」→ 先看影片開頭的目錄，知道要的那幾分鐘在檔案的哪裡，只拿那幾塊、三條一起拿（以前一條線從頭串，YouTube 會壓速度）.
    → 這個小檔的第 0 秒是整支的第幾秒；這支沒有目錄 → None（照以前的拿法）."""
    n = 262144; r = None
    for _ in range(4):
        x = sg_get(u, 0, n - 1, stop); r = sg_sidx(x)
        if isinstance(r, tuple) or r is None or r > 12e6: break
        n = int(r)
    if not isinstance(r, tuple): return None
    hd, L = r; L = [z for z in L if z[0] + z[1] > off - .1 and z[0] < off + dur + .1]
    if not L: return None
    a, b = L[0][2], L[-1][2] + L[-1][3] - 1; Q = [(p, min(b, p + 4194304 - 1)) for p in range(a, b + 1, 4194304)]; D = [0]; er = []; lk = threading.Lock(); it = iter(Q)
    with open(out, 'wb') as h:
        h.write(x[:hd])
        def run():
            while not er:
                with lk: q = next(it, None)
                if q is None: return
                try: y = sg_get(u, q[0], q[1], lambda: bool(er) or stop(), 60)
                except BaseException as e: er.append(e); return
                with lk: h.seek(hd + q[0] - a); h.write(y); D[0] += len(y); prog(D[0], b - a + 1)
        T = [threading.Thread(target=run, daemon=True) for _ in range(min(w, len(Q)))]; [t.start() for t in T]; [t.join() for t in T]
    if er: raise er[0]
    return L[0][0]


def sg_ytpart(ff, U, r, d, cb, stop, log):
    """影片、聲音各拿需要的那幾塊 → FFmpeg 的輸入參數；不行 → None."""
    try:
        t0 = time.time(); P = [0, 0]; N = [1, 1]; A = []; F = []; off, du = float(r['off']), float(r['dur'])
        for i, u in enumerate(U):
            f = os.path.join(d, f'yt{i}.mp4'); F.append(f)
            def pg(g, n, i=i): P[i] = g; N[i] = n; cb(.6 * sum(P) / max(1, sum(N) if i or len(U) < 2 else N[0] * 1.1), f'從 YouTube 拿那一段 {sum(P) / 1e6:.0f} MB')
            s0 = sg_part(u, off, du, f, pg, stop)
            if s0 is None: return None, F
            A += ['-ss', f'{max(0.0, off - s0):.3f}', '-t', f'{du:.3f}', '-i', f]
        z = sum(os.path.getsize(f) for f in F); log('✂ YouTube 那一段：', round(z / 1e6, 1), 'MB，', round(time.time() - t0, 1), '秒，每秒', round(z / 1e6 / max(.1, time.time() - t0), 1), 'MB'); return A, F
    except Cancel: raise
    except Exception as e: log('✂ 一塊一塊拿不行，照以前的拿：', type(e).__name__, str(e)[:60]); return None, F


SG_KEEP, SG_HOME, SG_FREE = 500e9, 30e9, 60e9
def sg_room(data, d, log=lambda *a: None, free=None):
    """V1.6.53 使用者 12/29 01:49：「去 YouTube 下載的高畫質片段盡可能保留下來…超過五百 G 開始從最舊的刪」. 從 YouTube 抓的留到 500 GB（照抓的日期，最舊的先刪）；1060 家裡就有原檔的只是暫存，留 30 GB.
    硬碟剩不到 60 GB 也先清最舊的（先清暫存的），不然別的工作會停掉."""
    root_ = os.path.join(data, 'songcut'); L = []
    for x in os.listdir(root_):
        q = os.path.join(root_, x)
        if not re.fullmatch(r'[0-9a-f]{4,12}', x) or not os.path.isdir(q): continue
        z = sum(e.stat().st_size for e in os.scandir(q) if e.is_file()); f = os.path.join(q, 'full.mp4'); m = jload(os.path.join(q, 'from.json'), {}) or {}; L.append((float(m.get('t') or (os.path.getmtime(f) if os.path.exists(f) else 0)), z, q, bool(m.get('home')), os.path.exists(f)))
    L.sort(reverse=True); fr = shutil.disk_usage(data).free if free is None else free; n = g = 0
    for home, cap in ((True, SG_HOME), (False, SG_KEEP)):
        G = [y for y in L if y[3] == home]; tot = sum(y[1] for y in G)
        while G and (tot > cap or fr < SG_FREE):
            t, z, q, _h, _f = G.pop()
            if q == d or time.time() - max(t, os.path.getmtime(os.path.join(q, 'full.mp4')) if _f else 0) < 6 * 3600: continue                    # 剛抓的（正在用的）不清
            shutil.rmtree(q, ignore_errors=True); tot -= z; fr += z; n += 1; g += z
    if n: log('✂ 片段清掉最舊的', n, '支，', round(g / 1e9, 1), 'GB')
    return n


def sg_full(hub, ff, data, k, cb, stop, log=lambda *a: None):
    """這台有沒有這一段的原畫質 → 沒有就拿：1060 有檔的直接拿；只剩 YouTube 的自己抓那幾分鐘."""
    d = sg_dir(data, k); f = os.path.join(d, 'full.mp4')
    if os.path.exists(f): os.utime(f); return f
    if shutil.disk_usage(data).free < 8e9: raise RuntimeError('這台的硬碟快滿了')
    sg_room(data, d, log)
    t0 = time.time()
    while True:
        r = hub.ask('sg/src?k=' + k + '&p=' + str(PID[0]), stop, lambda m: cb(0.01, m))
        if r.get('ok') or r.get('err'): break
        if stop(): raise Cancel()
        cb(0.01, str(r.get('msg') or '等 1060')); time.sleep(1)
        if time.time() - t0 > 300: raise RuntimeError('等 1060 等太久')
    if r.get('err'): raise RuntimeError(str(r['err'])[:100])
    t = f + '.part'
    if r.get('file'):
        hub.get('sg/vid?k=' + k + '&p=' + str(PID[0]), t, stop, lambda g, n, w: cb(g / max(1, n), f'從 1060 拿影片 {g / 1e6:.0f}／{n / 1e6:.0f} MB' + ('（1060 在忙，等一下會接著拿）' if w else '')))
    else:
        if r.get('vid'): cb(0.01, '跟 YouTube 要影片')
        U = yt_urls(r['vid']) if r.get('vid') else [str(u) for u in r['url']][:2]; du = max(5.0, min(1500.0, float(r['dur']))); a = []
        a, tmp_ = sg_ytpart(ff, U, r, d, cb, stop, log); c0 = .6 if a else 0.0; a = a or []
        for u in U if not a else []: a += ['-ss', f"{float(r['off']):.3f}", '-t', f'{du:.3f}', '-rw_timeout', '30000000', '-reconnect', '1', '-reconnect_streamed', '1', '-reconnect_delay_max', '5', '-i', u]
        ok, er = sg_ff(ff, a + ['-map', '0:v:0', '-map', f'{len(U) - 1}:a:0', '-vf', "scale='min(iw,1920)':'min(ih,1920)':force_original_aspect_ratio=decrease:force_divisible_by=2,fps=30"] + sg_enc(ff, cq=19) + ['-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-f', 'mp4', t], lambda x: cb(c0 + (1 - c0) * x, f'整理那一段 {100 * x:.0f}%' if c0 else f'從 YouTube 拿那一段 {100 * x:.0f}%'), du, stop)
        for q_ in tmp_:
            try: os.remove(q_)
            except OSError: pass
        if not ok or not os.path.exists(t) or os.path.getsize(t) < 50000: raise RuntimeError('YouTube 的影片拿不到')
    pre = float(r.get('pre') or 0.0)
    if r.get('at') is not None: pre = max(0.0, float(r['at']) - sg_info4(ff, t)[4])      # 從整場照抄切出來的：會從前面的關鍵格開始，算出多拿了幾秒
    jdump(os.path.join(d, 'pre.json'), {'pre': round(pre, 3)}); jdump(os.path.join(d, 'from.json'), {'t': round(time.time()), 'home': int(bool(r.get('file')))}); os.replace(t, f); return f


PID = ['']                                                                      # 現在做的是哪個專案（跳舞的片段要從專案裡才知道是整場的哪裡）


def sg_info(ff, f):
    """→ (長度, 寬, 高, 有沒有聲音)."""
    return sg_info4(ff, f)[:4]


def sg_info4(ff, f):
    """多回一個：這個檔的第 0 秒，本來是第幾秒（從整場切出來的才有）."""
    p = subprocess.run([ff, '-hide_banner', '-i', f], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60, creationflags=NOWIN); s = p.stderr.decode('utf-8', 'replace'); m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', s); w = re.search(r'Video:.*?\b(\d{2,5})x(\d{2,5})\b', s); rt = re.search(r'rotation of (-?[\d.]+)', s); W, H = (int(w.group(1)), int(w.group(2))) if w else (0, 0); st = re.search(r'start: (-?[\d.]+)', s); st = float(st.group(1)) if st else 0.0
    if rt and abs(int(float(rt.group(1)))) in (90, 270): W, H = H, W
    du = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0; return du - st if 'matroska' in s[:600] and du > st else du, W, H, ' Audio:' in s, st


def sg_make(job, hub, ff, cb, stop, log, data):
    """準備一段：拿影片 → 做小檔（手機預覽用）→ 抽比對用的聲音 → 傳回 1060."""
    k = str(job['k']); t0 = time.time(); d = sg_dir(data, k); w = dl_why(); PID[0] = str(job.get('pid') or '')
    if w: cb(0, 0, '⏸ 先停著：' + w); time.sleep(3); return {'why': w}
    f = sg_full(hub, ff, data, k, lambda x, m: cb(0, 0.5 * x, m), stop, log); du, W, H, au = sg_info(ff, f)
    if not au: raise RuntimeError('這一段沒有聲音')
    if du < 5 or not W: raise RuntimeError('這一段的影片壞掉了')
    p, a = os.path.join(d, 'px.mp4'), os.path.join(d, 'a.pcm')
    ok, er = sg_ff(ff, ['-i', f, '-map', '0:v:0', '-map', '0:a:0', '-vf', "scale='if(gt(iw,ih),-2,360)':'if(gt(iw,ih),360,-2)',fps=30:start_time=0", '-g', '15'] + sg_enc(ff, br=650) + ['-c:a', 'aac', '-b:a', '112k', '-ac', '2', '-af', 'aresample=async=1:first_pts=0', '-movflags', '+faststart', '-f', 'mp4', p], lambda x: cb(0, 0.5 + 0.3 * x, '做小檔'), du, stop)
    if not ok: raise RuntimeError('做小檔沒成功：' + er)
    ok, er = sg_ff(ff, ['-i', f, '-vn', '-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0', '-ac', '1', '-ar', str(DFP_SR), '-f', 's16le', a], lambda x: None, du, stop)      # 跟小檔用同一種算法：第 0 秒是同一個地方
    if not ok or os.path.getsize(a) < 4000: raise RuntimeError('聲音解不出來')
    m = os.path.join(d, 'mix.m4a')
    ok, er = sg_ff(ff, ['-i', f, '-vn', '-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0', '-ac', '1', '-ar', '24000', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', '-f', 'mp4', m], lambda x: None, du, stop)      # 預覽聽的：小小的
    if not ok: raise RuntimeError('聲音解不出來')
    x = np.fromfile(a, '<i2').astype(np.float32) / 32768; lv = sg_loud(x, DFP_SR)
    sg_send(hub, 'px', k, p, lambda x: cb(0, 0.8 + 0.13 * x, '傳回 1060'), stop); sg_send(hub, 'mix', k, m, lambda x: cb(0, 0.94, '傳回 1060'), stop); sg_send(hub, 'pcm', k, a, lambda x: cb(0, 0.97, '傳回 1060'), stop)
    log('✂ 準備好一段', round(time.time() - t0, 1), '秒'); return {'k': k, 'dur': round(du, 2), 'w': W, 'h': H, 'pre': float((jload(os.path.join(d, 'pre.json'), {}) or {}).get('pre') or 0), 'lv': lv, 'sec': round(time.time() - t0, 1)}


def sg_loud(x, sr):
    """有聲音的地方平均多大聲（dB）：好幾段要調到差不多大."""
    x = x if x.ndim == 1 else x.mean(0); n = sr // 2; m = len(x) // n
    if not m: return -60.0
    e = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-9; q = e[e >= np.percentile(e, 50)]; return round(20 * math.log10(float(np.sqrt((q ** 2).mean()))), 1)


def sg_align(job, hub, ff, cb, stop, log, data):
    """幾段對到同一個時間：先都跟主唱那段比；對不起來的，再跟已經對好的比一次."""
    K = [str(k) for k in job['K']]; ref = str(job.get('ref') or K[0]); HT = {str(k): float(v) for k, v in (job.get('hint') or {}).items()}; D = {}; t0 = time.time(); w = dl_why()
    if w: cb(0, 0, '⏸ 先停著：' + w); time.sleep(3); return {'why': w}
    for n, k in enumerate(K):
        if stop(): raise Cancel()
        cb(0, 0.4 * n / len(K), f'讀第 {n + 1} 段的聲音'); p = os.path.join(sg_dir(data, k), 'a.pcm')
        if not os.path.exists(p):
            hub.get('sg/pcm?k=' + k, p + '.t', stop)
            os.replace(p + '.t', p)
        x = np.fromfile(p, '<i2'); D[k] = sg_prep(x.astype(np.float32) / 32768.0); limit()
    R = {ref: {'o': 0.0, 'q': 100, 'dr': 0.0, 'key': 0, 'how': 'ref'}}; T = [k for k in K if k != ref]; n = 0
    for k in T: cb(0, 0.4 + 0.45 * n / len(T), f'比對第 {n + 1}／{len(T)} 段'); n += 1; R[k] = sg_pair(D[ref], D[k], HT[k] - HT[ref] if k in HT and ref in HT else None); limit()
    for _ in range(2):
        for k in T:
            if R[k]['q'] >= 60: continue
            for b in sorted((b for b in T if b != k and R[b]['q'] >= 60), key=lambda b: -R[b]['q']):
                if stop(): raise Cancel()
                z = sg_pair(D[b], D[k])
                if z['q'] > R[k]['q']: R[k] = dict(z, o=round(z['o'] + R[b]['o'], 4), key=(z['key'] + R[b]['key'] + 5) % 12 - 5, q=min(z['q'], R[b]['q']))
                if R[k]['q'] >= 60: break
    cb(0, 0.9, '找拍子'); bpm, cf, bt = dl_beats(D[ref]['x']); log('✂ 對齊', len(K), '段', round(time.time() - t0, 1), '秒', [R[k]['q'] for k in K])
    return {'ref': ref, 'M': {k: {q: R[k].get(q) for q in ('o', 'q', 'dr', 'key', 'how')} for k in K}, 'bpm': bpm if cf >= 20 else 0, 'bt': bt, 'sec': round(time.time() - t0, 1)}


# ---- 找人、找臉、找姿勢（V1.6.27）：切的那一下臉要在同一個位置、挑兩段姿勢最像的那一拍 ----
SGL_VER = 1


def sg_ctl():
    try: return json.load(open(os.path.join(os.environ.get('ProgramData') or r'C:\ProgramData', 'TikLive', 'sing_ctl.json'), encoding='utf-8'))
    except Exception: return {}


class Look:
    """找人（YOLOX）＋關節（RTMPose）：用幫手已經裝好的 AI 判斷元件的模型，只用 CPU."""
    def __init__(s, d):
        th = max(2, min(6, (os.cpu_count() or 4) // 3)); s.det = Net(os.path.join(d, 'person.onnx'), cpu=True, th=th); s.pose = Net(os.path.join(d, 'pose.onnx'), cpu=True, th=th); f = lambda n: n.s.get_inputs()[0]
        a, b = f(s.det), f(s.pose); g = lambda i, h, w: (int(i.shape[2]) if isinstance(i.shape[2], int) else h, int(i.shape[3]) if isinstance(i.shape[3], int) else w); s.dh, s.dw = g(a, 640, 640); s.ph, s.pw = g(b, 256, 192); s.df = np.float16 if 'float16' in a.type else np.float32; s.pf = np.float16 if 'float16' in b.type else np.float32
    def persons(s, img):
        h, w = img.shape[:2]; r = min(s.dh / h, s.dw / w); nh, nw = int(round(h * r)), int(round(w * r)); yi = np.clip(((np.arange(nh) + .5) / r).astype(int), 0, h - 1); xi = np.clip(((np.arange(nw) + .5) / r).astype(int), 0, w - 1); x = np.full((s.dh, s.dw, 3), 114, np.uint8); x[:nh, :nw] = img[yi][:, xi]
        o = s.det.s.run(None, {s.det.ins[0]: x[:, :, ::-1].transpose(2, 0, 1)[None].astype(s.df)}); D = np.asarray(o[0])[0]; L = np.asarray(o[1])[0] if len(o) > 1 else np.zeros(len(D)); R = []
        for d, l in zip(D, L):
            if int(l) != 0 or float(d[4]) < 0.35: continue
            a, b, c, e = [float(v) / r for v in d[:4]]; a, b, c, e = max(0., a), max(0., b), min(float(w), c), min(float(h), e)
            if (c - a) * (e - b) >= 0.01 * w * h: R.append((a, b, c, e, float(d[4])))
        return R
    def points(s, img, box):
        H, W = s.ph, s.pw; x1, y1, x2, y2 = box[:4]; cx, cy = (x1 + x2) / 2, (y1 + y2) / 2; bw, bh = (x2 - x1) * 1.25, (y2 - y1) * 1.25
        if bw / max(1e-6, bh) > W / H: bh = bw * H / W
        else: bw = bh * W / H
        sx, sy = bw / W, bh / H; xs = (np.arange(W) + .5) * sx + cx - bw / 2; ys = (np.arange(H) + .5) * sy + cy - bh / 2; xi = np.clip(xs.astype(int), 0, img.shape[1] - 1); yi = np.clip(ys.astype(int), 0, img.shape[0] - 1); c = img[yi][:, xi].astype(np.float32)
        c[((xs < 0) | (xs >= img.shape[1]))[None, :] | ((ys < 0) | (ys >= img.shape[0]))[:, None]] = 0; c = (c - np.array([123.675, 116.28, 103.53], np.float32)) / np.array([58.395, 57.12, 57.375], np.float32)
        o = s.pose.s.run(None, {s.pose.ins[0]: c.transpose(2, 0, 1)[None].astype(s.pf)}); a, b = np.asarray(o[0], np.float32)[0], np.asarray(o[1], np.float32)[0]
        return np.stack([a.argmax(1) / (a.shape[1] / W) * sx + cx - bw / 2, b.argmax(1) / (b.shape[1] / H) * sy + cy - bh / 2, np.minimum(a.max(1), b.max(1))], 1)


def sg_skin(img, P):
    """臉中間那一塊的膚色（中間值）和整張多亮. 看不到臉 → None."""
    E = P[:3][P[:3, 2] > 0.35]; S = P[5:7]
    if len(E) < 2: return None
    c = E[:, :2].mean(0); r = max(4.0, 0.16 * float(np.hypot(*(S[0, :2] - S[1, :2]))) if (S[:, 2] > 0.3).all() else 1.2 * float(np.abs(E[:, 0] - c[0]).max())); h, w = img.shape[:2]; y0, y1, x0, x1 = int(max(0, c[1] - r)), int(min(h, c[1] + r)), int(max(0, c[0] - r)), int(min(w, c[0] + r)); z = img[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32)
    if len(z) < 30: return None
    ok = (z[:, 0] > z[:, 2]) & (z.max(1) > 40) & (z.min(1) < 250) & (z[:, 0] >= z[:, 1] * 0.95); z = z[ok]; return np.median(z, 0) if len(z) >= 30 else None


def sg_look(job, hub, ff, cb, stop, log, data):
    """一段影片：每秒看幾格，記下人在哪、臉在哪、關節在哪、膚色. 結果只有數字（0～1000＝畫面的幾分之幾）."""
    k = str(job['k']); t0 = time.time(); w = dl_why()
    if w: cb(0, 0, '⏸ 先停著：' + w); time.sleep(3); return {'why': w}
    md = str(sg_ctl().get('ai') or '')
    if not md or not all(os.path.exists(os.path.join(md, x)) for x in ('person.onnx', 'pose.onnx')): return {'k': k, 'noai': 1}
    p = sg_px(hub, data, k); du, W, H, _a = sg_info(ff, p); fps = max(4.0, min(12.0, 2400 / max(1.0, du))) if job.get('mo') else 4.0 if du <= 50 else 2.0 if du <= 130 else 1.0; N = int(du * fps); h = 640 if H >= W else 480; wd = int(round(W * h / max(1, H) / 2)) * 2
    if N < 2 or not W: raise RuntimeError('小檔讀不出來')
    M = Look(md); pr = subprocess.Popen([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-i', p, '-an', '-vf', f'fps={fps}:start_time=0,scale={wd}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NOWIN); R = []; SK = []; LU = []; last = None; age = 9; n = 0
    try:
        while True:
            b = pr.stdout.read(wd * h * 3)
            if len(b) < wd * h * 3: break
            if stop(): raise Cancel()
            img = np.frombuffer(b, np.uint8).reshape(h, wd, 3); LU.append(float(img[::8, ::8].mean())); box = None
            if last is not None and age < 4: box = last; age += 1                 # 找人比較慢：四格找一次，中間用上一格的關節框起來的範圍
            else:
                B = M.persons(img); age = 0
                if B:
                    cx = (last[0] + last[2]) / 2 if last is not None else wd / 2; box = max(B, key=lambda z: (z[2] - z[0]) * (z[3] - z[1]) * z[4] * (1.0 - 0.8 * min(1.0, abs((z[0] + z[2]) / 2 - cx) / wd)))      # 兩個人：挑大的、中間的（或上一格那一位）
            if box is None: R.append(None); last = None
            else:
                q = M.points(img, box); ok = q[:, 2] > 0.3
                if ok.sum() < 5:
                    if age: last = None
                    R.append(None)
                else:
                    z = q[ok]; x0, y0, x1, y1 = z[:, 0].min(), z[:, 1].min(), z[:, 0].max(), z[:, 1].max(); gx, gy = 0.12 * (x1 - x0) + 6, 0.10 * (y1 - y0) + 6; last = (max(0, x0 - gx), max(0, y0 - gy * 2), min(wd, x1 + gx), min(h, y1 + gy)); R.append([int(round(v)) for r in q for v in (1000 * r[0] / wd, 1000 * r[1] / h, 100 * min(1.0, float(r[2])))])
                    c = sg_skin(img, q)
                    if c is not None: SK.append(c)
            n += 1
            if n % 8 == 0: cb(0, n / N, f'看第 {n / fps:.0f}／{du:.0f} 秒'); limit()
    finally:
        pr.kill()
        try: pr.wait(5)
        except Exception: pass
    ok = sum(1 for r in R if r); log('✂ 看姿勢', len(R), '格，看得到人', ok, '格', round(time.time() - t0, 1), '秒'); return {'k': k, 'v': SGL_VER, 'fps': fps, 'w': W, 'h': H, 'P': R, 'sk': [int(v) for v in np.median(np.array(SK), 0)] if len(SK) >= 3 else None, 'lu': round(float(np.median(LU)), 1) if LU else 0, 'n': ok, 'sec': round(time.time() - t0, 1)}


def sg_px(hub, data, k):
    p = os.path.join(sg_dir(data, k), 'px.mp4')
    if not os.path.exists(p):
        hub.get('sg/pxf?k=' + k, p + '.t')
        os.replace(p + '.t', p)
    return p


# ---- 拆人聲（V1.6.27）：伴奏只留一份、每個人的聲音各自調大小，疊起來才不會吵 ----
def sg_model(data, mid, say):
    """模型：3060 聽唱歌本來就有的那幾個；沒有就下載一次."""
    s = type('Q', (), {})(); s.M = MODELS; s.data = data; s.prog = lambda f, m='': say(m); s.t_dl = 0.0; return Runner.model(s, mid)


def sg_split(net, M, x, prog=lambda f: None, stop=lambda: False):
    """x：2×N、44.1 kHz → 人聲（2×N，全頻）. 伴奏＝x − 人聲. 一塊一塊做、中間重疊著接起來."""
    m = net.meta; nf = int(M.get('nfft') or m.get('n_fft') or 6144); df = int(M.get('dimf') or m.get('dim_f') or 3072); T = int(m.get('dim_t') or M.get('dimt') or 256); hop = 1024; ck = hop * (T - 1); tr = nf // 2; gen = ck - 2 * tr; w = np.hanning(nf + 1)[:-1].astype(np.float32); ix = np.arange(T)[:, None] * hop + np.arange(nf)[None]
    N = x.shape[1]; Y = np.zeros((2, N + ck), np.float32); G = np.zeros(N + ck, np.float32); st = int(gen * 0.75); X = np.pad(x, ((0, 0), (tr, ck + tr))); env = np.zeros(ck + nf, np.float32); fd = np.ones(gen, np.float32); q = gen - st; fd[:q] = np.linspace(0.02, 1, q); fd[-q:] = np.linspace(1, 0.02, q)
    for i in range(T): env[i * hop:i * hop + nf] += w ** 2
    env = np.maximum(env, 1e-6); n = 0; tot = max(1, -(-N // st))
    for a in range(0, N, st):
        if stop(): raise Cancel()
        c = np.pad(X[:, a:a + ck], ((0, 0), (tr, tr)), mode='reflect'); F = np.fft.rfft(c[:, ix] * w, axis=-1); I = np.stack([F[0].real, F[0].imag, F[1].real, F[1].imag]).transpose(0, 2, 1)[:, :df].astype(np.float32); I[:, :3] = 0
        O = net({net.ins[0]: I[None]})[0].transpose(0, 2, 1); V = np.stack([O[0] + 1j * O[1], O[2] + 1j * O[3]]) * float(M.get('comp') or 1.0); Z = np.zeros_like(F); Z[:, :, :df] = (F[:, :, :df] - V) if M.get('out') == 'inst' else V; fr = np.fft.irfft(Z, nf, axis=-1).astype(np.float32) * w; y = np.zeros((2, ck + nf), np.float32)
        for i in range(T): y[:, i * hop:i * hop + nf] += fr[:, i]
        y = (y / env)[:, tr:tr + ck][:, tr:tr + gen]; Y[:, a:a + gen] += y * fd; G[a:a + gen] += fd; n += 1; prog(n / tot); limit()
    return Y[:, :N] / np.maximum(G[:N], 1e-6)


def sg_wav(ff, src, sr=44100, ch=2):
    p = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-i', src, '-vn', '-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0', '-ac', str(ch), '-ar', str(sr), '-f', 'f32le', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=600, creationflags=NOWIN); return np.frombuffer(p.stdout[:len(p.stdout) // (4 * ch) * 4 * ch], np.float32).reshape(-1, ch).T


def sg_put_wav(ff, x, sr, out, a):
    p = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', str(x.shape[0]), '-i', '-'] + a + [out], input=np.ascontiguousarray(x.T).astype(np.float32).tobytes(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600, creationflags=NOWIN)
    if p.returncode or not os.path.exists(out): raise RuntimeError('存聲音沒成功')


def sg_ve(y, sr):
    """V1.6.61 拆好的人聲每 0.25 秒多大聲（0～100，跟自己最大聲的比）：1060 用來挑「真的在唱」的那幾秒. 只是加總，不用 AI."""
    m = np.asarray(y, np.float32); m = m.mean(0) if m.ndim > 1 and m.shape[0] < 8 else m.mean(1) if m.ndim > 1 else m; n = sr // 4; k = len(m) // n
    if k < 4: return None
    r = np.sqrt((m[:k * n].reshape(k, n) ** 2).mean(1)); return [int(v) for v in np.clip(100 * r / max(1e-5, float(np.percentile(r, 95))), 0, 100)]


def sg_mask(path, w, h, P, ring=0):
    """V1.6.61 斜的、圓的格子：做一張遮罩（白＝看得到，邊邊柔順）；ring＞0＝只要那一圈白邊（透明 PNG）. P＝[x,y,x,y…]."""
    s = 2 if w * h > 6e5 else 3; Q = [(P[i] * s, P[i + 1] * s) for i in range(0, len(P), 2)]; sg = 1.0 if sum(Q[i - 1][0] * Q[i][1] - Q[i][0] * Q[i - 1][1] for i in range(len(Q))) > 0 else -1.0
    ys, xs = (np.arange(h * s, dtype=np.float32) + .5)[:, None], (np.arange(w * s, dtype=np.float32) + .5)[None, :]; D = np.full((h * s, w * s), 1e6, np.float32)
    for i in range(len(Q)):
        (x0, y0), (x1, y1) = Q[i - 1], Q[i]; L = math.hypot(x1 - x0, y1 - y0)
        if L < .5: continue
        np.minimum(D, ((x1 - x0) * (ys - y0) - (y1 - y0) * (xs - x0)) * (sg / L), out=D)      # 離這條邊多遠（裡面是正的）
    a = lambda M: M.reshape(h, s, w, s).mean((1, 3)); m = a((D >= 0).astype(np.float32))
    if ring: m = np.maximum(0, m - a((D >= ring * s).astype(np.float32)))
    m = np.round(m * 255).astype(np.uint8)
    if not ring:
        with open(path, 'wb') as f: f.write(b'P5 %d %d 255\n' % (w, h) + m.tobytes())
        return
    X = np.full((h, w, 4), 255, np.uint8); X[:, :, 3] = m; X = np.concatenate([np.zeros((h, 1), np.uint8), X.reshape(h, w * 4)], 1); ck = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n' + ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ck(b'IDAT', zlib.compress(X.tobytes(), 6)) + ck(b'IEND', b''))


def sg_stems(job, hub, ff, cb, stop, log, data):
    """一段：拆成人聲、伴奏. 好的留在這台（輸出用）；小的傳回 1060（預覽用）."""
    k = str(job['k']); t0 = time.time(); d = sg_dir(data, k); w = dl_why(); PID[0] = str(job.get('pid') or '')
    if w: cb(0, 0, '⏸ 先停著：' + w); time.sleep(3); return {'why': w}
    v, i = os.path.join(d, 'voc.flac'), os.path.join(d, 'ins.flac'); F = lambda n: os.path.join(d, n)
    if not (os.path.exists(v) and os.path.exists(i)):
        mp = sg_model(data, 'mdx_fast', lambda m: cb(0, 0.01, m)); x = sg_wav(ff, sg_full(hub, ff, data, k, lambda f, m: cb(0, 0.3 * f, m), stop))
        if x.shape[1] < 44100: raise RuntimeError('聲音解不出來')
        N = Net(mp, cpu=True, th=max(2, min(8, (os.cpu_count() or 4) // 2))); y = sg_split(N, MODELS['mdx_fast'], x, lambda f: cb(0, 0.3 + 0.55 * f, '拆人聲和伴奏'), stop); sg_put_wav(ff, y, 44100, v + '.t.flac', ['-c:a', 'flac']); sg_put_wav(ff, x - y, 44100, i + '.t.flac', ['-c:a', 'flac']); os.replace(v + '.t.flac', v); os.replace(i + '.t.flac', i); jdump(F('lv.json'), {'lv': sg_loud(y, 44100), 've': sg_ve(y, 44100)})
    for n, s_, g in (('voc', v, .9), ('ins', i, .95)):
        ok, er = sg_ff(ff, ['-i', s_, '-ac', '1', '-ar', '24000', '-c:a', 'aac', '-b:a', '56k', '-movflags', '+faststart', '-f', 'mp4', F(n + '.m4a')], lambda x: None, 1, stop)
        if not ok: raise RuntimeError('存聲音沒成功')
        sg_send(hub, n, k, F(n + '.m4a'), lambda x: cb(0, g, '傳回 1060'), stop)
    log('✂ 拆人聲', round(time.time() - t0, 1), '秒'); z = jload(F('lv.json'), {}) or {}; return {'k': k, 'lv': z.get('lv'), 've': z.get('ve'), 'sec': round(time.time() - t0, 1)}


# ---- 歌詞（V1.6.27）：每個字唱在第幾秒（卡拉 OK 字幕用）----
def sg_words(job, hub, ff, cb, stop, log, data):
    """聽這一段唱了什麼 → 對上歌詞庫的歌詞 → 每一句、每個字的時間. 找不到歌詞就用聽到的字."""
    k = str(job['k']); t0 = time.time(); d = sg_dir(data, k); w = dl_why()
    if w: cb(0, 0, '⏸ 先停著：' + w); time.sleep(3); return {'why': w}
    mp = sg_model(data, 'sv_yue', lambda m: cb(0, 0.01, m)); src = os.path.join(d, 'voc.flac'); src = src if os.path.exists(src) else sg_px(hub, data, k); cb(0, 0.1, '聽歌詞'); x = sg_wav(ff, src, 16000, 1)[0]; mm = np.clip(x * 32768, -32768, 32767).astype(np.int16)
    A = SenseVoice(mp, MODELS['sv_yue'], th=max(2, min(8, (os.cpu_count() or 4) // 2))); W = []; C = list(chunks(mm, 0.0, len(mm) / 16000, 25))
    for n, (a, b) in enumerate(C):
        if stop(): raise Cancel()
        z = f32(mm, int(a * 16000), int(b * 16000))
        if len(z) > 4800 and float(np.sqrt((z ** 2).mean())) > 0.0015: W += [(round(a + t, 2), c, p) for t, c, p in fix_words(A.run(z))]
        cb(0, 0.1 + 0.6 * (n + 1) / len(C), '聽歌詞'); limit()
    tab = hub.req('tab', tmo=60); L = Lyr(tab, os.path.join(data, 'lyrics.json'), log); cb(0, 0.75, '對歌詞'); U = [(t, L.u(c)) for t, c, _p in W if split_units(c)]; best = None; want = L.simp(str(job.get('nm') or '')).lower().replace(' ', '')
    def scan_():
        nonlocal best
        for c in list(L.db.values()):
            LY = L.lines(c.get('ly')); r = L.align(U, LY); z = L.score(r) * (1.5 if want and want in L.simp(str(c.get('nm') or '')).lower().replace(' ', '') else 1.0)
            if r and L.good(r) and r.get('off') is not None and (best is None or z > best[0]): best = (z, c, LY, r)
    scan_()
    if best is None and len(U) >= 8:
        try: L.find(W, 25); scan_()
        except Exception as e: log('✂ 查歌詞', type(e).__name__)
    if best is None and job.get('nm'):                                            # 字聽得不清楚：直接用歌名查
        for src_ in L.SRC:
            for c in L.search(src_, (str(job.get('nm') or '') + ' ' + str(job.get('art') or '')).strip())[:3]:
                ly = L.fetch(c)
                if not ly: continue
                LY = L.lines(ly); r = L.align(U, LY)
                if r and r.get('off') is not None and r['n'] >= 3 and (best is None or L.score(r) > best[0]): best = (L.score(r), dict(c, ly=ly), LY, r)
            if best: break
    O = sg_karaoke(W, L, best, len(mm) / 16000) if W or best else []; log('✂ 歌詞', len(O), '句', '對到歌詞庫' if best else '用聽到的', round(time.time() - t0, 1), '秒'); return {'k': k, 'L': O, 'lib': int(best is not None), 'sec': round(time.time() - t0, 1)}


def sg_karaoke(W, L, best, dur):
    """→ [[開始, 結束, [字…], [每個字開始的時間…]]]（繁體）."""
    H = [(t, L.u(c), c) for t, c, _p in W if split_units(c)]; O = []
    def fill(T, a, b):
        """中間沒聽到的字：前後聽到的平均分."""
        n = len(T); K = [i for i in range(n) if T[i] is not None]
        if not K: return [a + (b - a) * i / n for i in range(n)]
        av = max(0.12, min(0.6, (T[K[-1]] - T[K[0]]) / max(1, K[-1] - K[0]))) if len(K) > 1 else 0.3
        for i in range(K[0] - 1, -1, -1): T[i] = max(a, T[i + 1] - av)
        for i in range(K[-1] + 1, n): T[i] = min(b, T[i - 1] + av)
        for p, q in zip(K, K[1:]):
            for i in range(p + 1, q): T[i] = T[p] + (T[q] - T[p]) * (i - p) / (q - p)
        return T
    if best:
        _z, _c, LY, r = best; off = float(r['off']); Y = [z for z in LY if z[0] is not None and -2 < z[0] + off < dur]
        for n, (t, tx, _u) in enumerate(Y):
            a = t + off; nx = Y[n + 1][0] + off if n + 1 < len(Y) else min(dur, a + 8); nx = min(nx, a + 12); un = split_units(tx); V = [L.u(c) for c in un]; Q = [(q, u) for q, u, _c2 in H if a - 1.6 <= q <= nx + 1.2]
            m = len(V); h = len(Q); D = np.zeros((m + 1, h + 1), int)             # 最長共同字：這一句的字跟這段時間聽到的字，照順序對
            for i in range(m - 1, -1, -1):
                for j in range(h - 1, -1, -1): D[i, j] = max(D[i + 1, j], D[i, j + 1], D[i + 1, j + 1] + 1 if V[i] == Q[j][1] else 0)
            T = [None] * m; i = j = 0
            while i < m and j < h:
                if V[i] == Q[j][1] and D[i, j] == D[i + 1, j + 1] + 1: T[i] = Q[j][0]; i += 1; j += 1
                elif D[i + 1, j] >= D[i, j + 1]: i += 1
                else: j += 1
            K = [q for q in T if q is not None]
            if len(K) >= 2:                                                       # 離太遠的一兩個字是別句的，拿掉
                md = float(np.median(K)); T = [q if q is not None and abs(q - md) < 6 else None for q in T]
            if sum(q is not None for q in T) < max(1, 0.25 * m): T = [None] * m
            e = max(a + 0.5, min(nx - 0.05, a + max(1.5, 0.42 * m))); T = fill(T, max(0.0, a - 0.8), nx - 0.1 if any(q is not None for q in T) else e)
            for i in range(1, m): T[i] = max(T[i], T[i - 1] + 0.04)
            en = min(nx - 0.02 if nx - T[-1] < 1.2 else T[-1] + 1.0, T[-1] + 2.5, dur); O.append([round(max(0.0, T[0]), 2), round(max(en, T[-1] + 0.2), 2), [L.tw(c) for c in un], [round(max(0.0, q), 2) for q in T]])
    else:
        c = []
        for z in H + [(1e9, '', '')]:
            if c and (z[0] - c[-1][0] > 1.2 or len(c) >= 14):
                if len(c) >= 2: O.append([c[0][0], round(min(dur, c[-1][0] + 0.6), 2), [L.tw(q[2]) for q in c], [q[0] for q in c]])
                c = []
            if z[1]: c.append(z)
    for p, q in zip(O, O[1:]):
        if p[1] > q[0]: p[1] = round(max(p[3][-1] + 0.05, q[0] - 0.02), 2)
    return O


def sg_follow(ff, F, Q, a, D, out, cb, stop):
    """V1.6.30 畫面換到誰就誰唱：每一條聲音照切換的時間大小聲（換人那一下 0.08 秒接過去），一秒一秒混成一條（不用一次放進記憶體）.
    F＝[(檔, 從歌的第幾秒開始, 在畫面上多大聲, 不在的時候多大聲, 哪一段或 None＝伴奏)]；Q＝[(第幾秒換, 換成哪一段, …)]."""
    SR = 48000; L = []; N = int(D * SR); i = 0
    try:
        for f, o, on, of, k in F:
            if isinstance(on, list): X, Y = [e[0] for e in on], [e[1] * of for e in on]      # V1.6.51 你拉的曲線：[[第幾秒, 幾倍]]
            else: v = lambda n: on if k is None or Q[n][1] == k else of; X, Y = [a - 1.0], [v(0) if Q else on]
            for n in range(1, len(Q) if not isinstance(on, list) else 0):
                if v(n) != v(n - 1): X += [Q[n][0] - .04, Q[n][0] + .04]; Y += [v(n - 1), v(n)]
            if max(Y) <= 0: continue
            ld = max(0.0, o - a); p = subprocess.Popen([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', f'{max(0.0, a - o):.3f}', '-t', f'{max(0.1, D - ld):.3f}', '-i', f, '-vn', '-map', '0:a:0', '-af', 'aresample=48000:async=1:first_pts=0', '-ac', '2', '-ar', str(SR), '-f', 's16le', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NOWIN); L.append((p, int(round(ld * SR)), np.array(X), np.array(Y)))
        if not L: raise RuntimeError('全部都沒有聲音')
        with open(out, 'wb') as h:
            while i < N:
                if stop(): raise Cancel()
                m = min(SR, N - i); t = a + np.arange(i, i + m) / SR; s = np.zeros((m, 2), np.float32)
                for p, ld, X, Y in L:
                    q = max(0, ld - i)
                    if q >= m: continue
                    b = p.stdout.read((m - q) * 4); x = np.frombuffer(b[:len(b) // 4 * 4], '<i2').reshape(-1, 2)
                    if len(x): s[q:q + len(x)] += x.astype(np.float32) * (np.interp(t[q:q + len(x)], X, Y) / 32768.0).astype(np.float32)[:, None]
                h.write(s.tobytes()); i += m; cb(i / N)
    finally:
        for p, *_r in L:
            try: p.kill(); p.stdout.close(); p.wait(10)
            except Exception: pass


def sg_fontk(name):
    """字型的「行高」是字的幾倍（ASS 的字級是行高，不是字的大小）→ (倍數, 往下修多少). 讀不到就用正黑的."""
    F = {'Microsoft JhengHei': ('msjhbd.ttc', 'msjh.ttc'), 'DFKai-SB': ('kaiu.ttf',), 'PMingLiU': ('mingliu.ttc',), 'Consolas': ('consolab.ttf', 'consola.ttf'), 'Microsoft YaHei': ('msyhbd.ttc', 'msyh.ttc')}.get(name) or (); d = os.path.join(os.environ.get('WINDIR') or r'C:\Windows', 'Fonts')
    for f in F:
        try:
            with open(os.path.join(d, f), 'rb') as h: b = h.read()
            o = struct.unpack('>I', b[12:16])[0] if b[:4] == b'ttcf' else 0; n = struct.unpack('>H', b[o + 4:o + 6])[0]; T = {b[o + 12 + 16 * i:o + 16 + 16 * i]: struct.unpack('>I', b[o + 20 + 16 * i:o + 24 + 16 * i])[0] for i in range(n)}; u = struct.unpack('>H', b[T[b'head'] + 18:T[b'head'] + 20])[0]; q = T[b'OS/2']; a_, d_ = struct.unpack('>HH', b[q + 74:q + 78])
            if not a_ + d_: q = T[b'hhea']; a_, d_ = struct.unpack('>hh', b[q + 4:q + 8]); d_ = -d_
            if u and .8 < (a_ + d_) / u < 2.5: return (a_ + d_) / u, (a_ - d_) / u / 2 - .38
        except Exception: continue
    return 1.33, .025


def sg_kass(K, a, b, fk=None):
    """V1.6.40 動態歌詞 → ASS. K＝{f 字型, L 每一個字（格式在 kinetic.py）}. 進出的動作跟頁面預覽（kdraw）同一套數字."""
    f = str(K.get('f') or 'Microsoft JhengHei'); k_, dy = fk or sg_fontk(f); bd = -1 if f in ('Microsoft JhengHei', 'Microsoft YaHei') else 0; IN = {'pop': .20, 'fade': .25, 'up': .26, 'drop': .30, 'blur': .38, 'left': .30, 'right': .30, 'zoom': .22}; OUT = {'fade': .18, 'blur': .28}
    H = f"[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: K,{f},100,&H00FFFFFF,&H00FFFFFF,&H00101010,&H00000000,{bd},0,0,0,100,100,0,0,1,0,0,5,0,0,0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    ts = lambda t: f'{int(t // 3600)}:{int(t // 60) % 60:02d}:{t % 60:05.2f}'; bg = lambda c: f'&H{c[5:7]}{c[3:5]}{c[1:3]}&'.upper().replace('&HX', '&H'); O = []; lt = lambda c: '#' + ''.join(f'{int(int(c[n:n + 2], 16) * .35 + 166):02x}' for n in (1, 3, 5))      # 霓虹：唱過的字用淡一點的，不跟光暈糊在一起
    am = max(0.0, min(1.0, float(K['m'] if K.get('m') is not None else 1)))      # V1.6.61 動多大（跟頁面的 kdraw 同一套數字）
    for t0, t1, s, x, y, em, c, i, o, rot, ed, th, cc in K.get('L') or []:
        t0, t1 = max(t0, a) - a, min(t1, b) - a; D = int(round((t1 - t0) * 1000)); s = re.sub(r'[{}\\\n\r]', '', str(s)); di = int(1000 * IN.get(i, 0)); do = int(1000 * OUT.get(o, 0))
        if D < 40 or not s: continue
        di, do = min(di, int(D * .6)), min(do, int(D * .35)); y2 = y - 0 + dy * em; mv = {'up': (0, .6 * em * am), 'drop': (0, -1.1 * em * am), 'left': (-170 * am, 0), 'right': (170 * am, 0)}.get(i); P = f'\\an5\\fs{em * k_:.1f}' + (f'\\move({x + mv[0]:.0f},{y2 + mv[1]:.0f},{x:.0f},{y2:.0f},0,{di})' if mv else f'\\pos({x:.0f},{y2:.0f})') + (f'\\frz{-rot:.1f}' if rot else ''); fi = 0 if i == 'type' or i == 'pop' and am > .5 else di
        P += f'\\fad({fi},{do})'; sc = ''
        if i == 'pop': s0, s1 = round(100 - 70 * am), round(100 + 15 * am); sc = f'\\fscx{s0}\\fscy{s0}\\t(0,{int(di * .6)},\\fscx{s1}\\fscy{s1})\\t({int(di * .6)},{di},\\fscx100\\fscy100)'
        elif i == 'zoom': sc = f'\\fscx{round(100 + 130 * am)}\\fscy{round(100 + 130 * am)}\\t(0,{di},\\fscx100\\fscy100)'
        hl = f'\\t({max(0, int((th - a - t0) * 1000) - 20)},{max(1, int((th - a - t0) * 1000) + 120)},\\1c{bg(lt(cc) if ed == 2 else cc)})' if th and cc else ''; bl = (f'\\blur{em * .22:.1f}\\t(0,{di},\\blur0.4)' if i == 'blur' else '\\blur0.4') + (f'\\t({D - do},{D},\\blur{em * .22:.1f})' if o == 'blur' else ''); W = f',{ts(t0)},{ts(t1)},K,,0,0,0,,'
        if ed == 0: O.append(f'Dialogue: 1{W}{{{P}{sc}\\1c{bg(c)}\\3c&H101010&\\bord{em * .07:.1f}\\blur0.6{hl}}}{s}')
        else:
            if ed == 1: O.append(f'Dialogue: 0{W}{{{P}{sc}\\1a&HFF&\\3c&H000000&\\3a&H50&\\bord{em * .10:.1f}\\blur{em * .12:.1f}}}{s}')
            elif ed == 2: O.append(f'Dialogue: 0{W}{{{P}{sc}\\1a&HFF&\\3c{bg(cc or c)}\\3a&H18&\\bord{em * .09:.1f}\\blur{em * .16:.1f}}}{s}')
            O.append(f'Dialogue: 1{W}{{{P}{sc}\\1c{bg(c)}\\bord0{bl}{hl}}}{s}')
    return H + '\n'.join(O) + '\n'


def sg_dass(ass, dt, a, b):
    """V1.6.57 日期跟著畫面：加進字幕檔（沒有字幕就做一份）. 每一個 [開始, 結束, x, y, 字多大, 字]；樣子跟頁面的 .sgDt 同一套."""
    ass = ass or sg_kass({'L': []}, a, b); st = int(dt.get('st') or 1); f = 'Consolas' if st == 3 else 'Microsoft JhengHei'; k_, dy = sg_fontk(f); box = st in (2, 5); i = ass.index('[Events]'); O = []
    ass = ass[:i].rstrip('\n') + f"\nStyle: DT,{f},60,&H00FFFFFF,&H00FFFFFF,&H00101010,&H00000000,-1,0,0,0,100,100,0,0,{3 if box else 1},0,0,5,0,0,0,1\n\n" + ass[i:]
    ts = lambda t: f'{int(t // 3600)}:{int(t // 60) % 60:02d}:{t % 60:05.2f}'
    for t0, t1, x, y, em, s in dt.get('L') or []:
        t0, t1 = max(t0, a) - a, min(t1, b) - a; s = re.sub(r'[{}\\\n\r]', '', str(s))
        if t1 - t0 < .05 or not s: continue
        W = f',{ts(t0)},{ts(t1)},DT,,0,0,0,,'; P = f'\\an5\\fs{em * k_:.1f}\\pos({x:.0f},{y + dy * em:.0f})\\fad({120 if t0 > .05 else 0},0)'
        if st == 2: O.append(f'Dialogue: 6{W}{{{P}\\3c&H000000&\\3a&H70&\\bord{em * .20:.1f}\\shad0}}{s}')
        elif st == 5: O.append(f'Dialogue: 6{W}{{{P}\\3c&HAE5FFF&\\3a&H10&\\bord{em * .20:.1f}\\shad0}}{s}')
        elif st == 3: O.append(f'Dialogue: 6{W}{{{P}\\1a&HFF&\\3c&H1450FF&\\3a&H50&\\bord{em * .06:.1f}\\blur{em * .14:.1f}}}{s}'); O.append(f'Dialogue: 7{W}{{{P}\\1c&H46A0FF&\\bord0\\blur0.6}}{s}')
        elif st == 4: O.append(f'Dialogue: 6{W}{{{P}\\1a&HFF&\\3c&H000000&\\3a&H50&\\bord{em * .08:.1f}\\blur{em * .12:.1f}}}{s}'); O.append(f'Dialogue: 7{W}{{{P}\\b0\\bord0\\blur0.4}}{s}')
        else: O.append(f'Dialogue: 6{W}{{{P}\\3c&H101010&\\bord{em * .07:.1f}\\blur0.6}}{s}')
    return ass.rstrip('\n') + '\n' + '\n'.join(O) + '\n'


def sg_tlines(q, nm, W, H, t0, r=1.0):
    """V1.6.39 畫面跟著臉走：路線 → (先放大到多大, 一開始在哪, sendcmd 的內容). t0＝這一小段第 0 秒是歌的第幾秒. 一格一個位置."""
    P = q['P']; n = len(P) // 2; SW, SH = int(round(W / q['w'] / 2)) * 2, int(round(H / q['h'] / 2)) * 2
    def at(t):
        x = max(0.0, min(n - 1.0, (t - q['t']) * q['hz'])); i = min(max(0, n - 2), int(x)); j = min(n - 1, i + 1); u = x - i; v = [(P[2 * i + d] + (P[2 * j + d] - P[2 * i + d]) * u) / 10000 for d in (0, 1)]; return max(0, min(SW - W, int(round(v[0] * SW)))), max(0, min(SH - H, int(round(v[1] * SH))))
    return SW, SH, at


XF = {'fade': 'fade', 'face': 'fade', 'zoom': 'fade', 'spin': 'fade', 'blur': 'fade', 'left': 'slideleft', 'right': 'slideright', 'up': 'slideup', 'down': 'slidedown', 'wipe': 'wipeleft', 'soft': 'smoothleft', 'circle': 'circleopen', 'open': 'horzopen', 'clock': 'radial', 'squeeze': 'squeezeh', 'shake': 'fade'}      # 兩段疊在一起的過場 → FFmpeg xfade 的名字


def sg_trf(kind, d, side, ty):
    """過場的時候，這一段自己還要怎麼動（前一段 side=0、後一段 1；d 秒）→ 濾鏡. 跟頁面預覽同一個算法（webphone_page 的 trFx）. ty＝臉在畫面多高的地方."""
    u = f'min(1,t/{d:.4f})'; c = lambda z: f",scale=w='2*trunc(540*({z}))':h='2*trunc(960*({z}))':eval=frame:flags=bilinear,crop=1080:1920:(iw-1080)/2:(ih-1920)*{ty:.3f}"
    if kind == 'zoom': return c(f'1+0.8*pow({u},2)' if not side else f'1+0.5*pow(1-{u},2)')
    if kind == 'face': return c(f'1+0.10*sin(PI*{u})')
    if kind == 'spin': return c(f'1+0.95*pow({u},2)' if not side else f'1+0.95*pow(1-{u},2)') + (f",rotate=a='0.36*pow({u},2)':c=black" if not side else f",rotate=a='-0.36*pow(1-{u},2)':c=black")
    if kind == 'blur': return ',' + ','.join(f"gblur=sigma={g}:enable='between(t,{a * d / 5:.4f},{(a + 1) * d / 5 - .0005:.4f})'" for a, g in (enumerate((4, 10, 18, 28, 36)) if not side else enumerate((36, 28, 18, 10, 4))))
    if kind == 'shake': return ",scale=1188:2112,crop=1080:1920:x='54+50*sin(t*95)':y='96+70*sin(t*71)'"
    return ''


def sg_render(job, hub, ff, cb, stop, log, data):
    """輸出成品（V1.6.27 重寫）：畫面一小批一小批做好再接起來（不會有上百個檔同時開）、聲音另外混一條從頭到尾連續的、最後合起來.
    grid：幾格一起（每一格切哪一塊、放在哪，1060 算好了）；cut：照表直接切，每一刀都有自己的放大和位置."""
    s = job['spec']; K = s['K']; t0 = time.time(); a, b = float(s['t0']), float(s['t1']); D = round(b - a, 3); w = dl_why(); PID[0] = str(job.get('pid') or ''); M = {z['k']: z for z in K}; f3 = lambda v: f'{v:.3f}'
    if w: cb(0, 0, '⏸ 先停著：' + w); time.sleep(3); return {'why': w}
    if D < 3: raise RuntimeError('太短了')
    FL = {z['k']: sg_full(hub, ff, data, z['k'], lambda x, m, n=n: cb(0, 0.25 * (n + x) / len(K), m), stop) for n, z in enumerate(K)}; od = os.path.join(data, 'songcut', '_out'); os.makedirs(od, exist_ok=True); nm = f"{re.sub(r'[^0-9a-f]', '', str(job['pid']))}_{int(job['rv'])}"; P = lambda e: os.path.join(od, nm + e); TMP = [P('.mp4'), P('.m4a'), P('.ass'), P('.lst'), P('.f32')]; enc = sg_enc(ff, cq=20) + ['-r', '30', '-g', '60', '-video_track_timescale', '30000']
    sp_ = lambda r: f'setpts=(PTS-STARTPTS)/{r:.6f},' if abs(r - 1) > 1e-5 else ''      # V1.6.37 這一場的音樂比較快／慢：畫面也快一點／慢一點
    def cr(c, W, H, tone=None, flip=0):
        """切哪一塊 → 放大到這一格 → 膚色."""
        c = c or [0, 0, 1, 1]; o = ('hflip,' if flip else '') + f"crop=w='max(16,trunc(iw*{c[2]:.4f}/2)*2)':h='max(16,trunc(ih*{c[3]:.4f}/2)*2)':x='iw*{c[0]:.4f}':y='ih*{c[1]:.4f}',scale={W}:{H}:flags=bicubic:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"; return o + (f',colorchannelmixer=rr={tone[0]:.3f}:gg={tone[1]:.3f}:bb={tone[2]:.3f}' if tone else '')
    def view_(z, W, H, c, t0, tag):
        """這一小段的畫面：切哪一塊（或跟著臉走）→ 放到 W×H → 膚色. t0＝第 0 格是歌的第幾秒."""
        q = z.get('tp')
        if not q or not q.get('P'): return cr(c, W, H, z.get('tone'), z.get('flip'))
        SW, SH, at = sg_tlines(q, tag, W, H, t0); x0, y0 = at(t0); f = P(f'_{tag}.cmd'); TMP.append(f); L = []; pv = (x0, y0)
        for i in range(1, 30 * 1200):
            t = t0 + i / 30
            if t > q['t'] + len(q['P']) / 2 / q['hz'] or i > CM_[0]: break
            v = at(t)
            if v != pv: L.append(f'{i / 30 - .008:.4f} crop@{tag} x {v[0]}, crop@{tag} y {v[1]};'); pv = v
        with open(f, 'w', encoding='utf-8') as h: h.write('\n'.join(L) or f'99999 crop@{tag} x 0;')
        tn = z.get('tone'); return ('hflip,' if z.get('flip') else '') + f'scale={SW}:{SH}:flags=bicubic:force_original_aspect_ratio=increase,crop={SW}:{SH},setsar=1,format=yuv444p,sendcmd=f={os.path.basename(f)},crop@{tag}={W}:{H}:{x0}:{y0},format=yuv420p' + (f',colorchannelmixer=rr={tn[0]:.3f}:gg={tn[1]:.3f}:bb={tn[2]:.3f}' if tn else '')
    CM_ = [int(D * 30) + 60]
    sub = ''
    if s.get('kit') and s['kit'].get('L'): s['ass'] = sg_kass(s['kit'], a, b)
    if (s.get('dt') or {}).get('L'): s['ass'] = sg_dass(s.get('ass'), s['dt'], a, b)
    if s.get('ass'):
        with open(P('.ass'), 'w', encoding='utf-8-sig') as h: h.write(str(s['ass']))
        sub = os.path.basename(P('.ass'))
    try:
        V = []; N = int(round(D * 30))
        if s['lay'] == 'grid':
            I = []; F = [f'color=black:s=1080x1920:r=30:d={f3(D)}[b0]']; pv = 'b0'; ce = s['cells']
            for n, (k, x, y, W, H) in enumerate(ce):
                z = M[k]; ld = max(0.0, z['o'] - a); r_ = float(z.get('r') or 1); I += ['-ss', f3(max(0.0, (a - z['o']) * r_)), '-t', f3(max(0.1, (D - ld) * r_ + (0.2 if r_ != 1 else 0))), '-i', FL[k]]; F.append(f"[{n}:v]{sp_(r_)}fps=30:start_time=0,{view_(z, W, H, z.get('c'), a + ld, f'g{n}')},tpad=start_duration={f3(ld)}:stop=-1:color=black,trim=end_frame={N},setpts=PTS-STARTPTS[v{n}]"); F.append(f'[{pv}][v{n}]overlay={x}:{y}:shortest=0:eof_action=repeat[b{n + 1}]'); pv = f'b{n + 1}'
            F.append(f'[{pv}]' + (f'ass={sub},' if sub else '') + f'trim=end_frame={N}[vo]'); V = [(I, F, D)]
        else:
            Q = s['seq']; TR = s.get('tr') or [['flash', .1] if s.get('fl') and i else None for i in range(len(Q))]; fr = lambda t: int(round((t - a) * 30)); n_ = len(Q); CU = [0] + [min(N, fr(q[0])) for q in Q[1:]] + [N]; IT = []
            ov = lambda i: XF.get(TR[i][0]) if 0 < i < n_ and TR[i] and TR[i][1] >= .1 else None; hf = lambda i: int(round(TR[i][1] * 15)) if ov(i) else 0      # 疊在一起的過場：前後各拿一半的時間
            sd = lambda i, k: TR[i][1] if 0 < i < n_ and TR[i] and TR[i][0] in k else 0      # 黑一下、白一下、閃光：不用疊，自己淡出淡入
            for i in range(n_):
                p, q = CU[i] + hf(i), CU[i + 1] - hf(i + 1)
                if ov(i): IT.append(('x', CU[i] - hf(i), p, i))
                if q > p: IT.append(('s', p, q, i))
            MX = s.get('mx') or [None] * n_; MB = s.get('mb') or [0] * n_; nin = lambda i: len(MX[i]) + int(MB[i] == 3) if MX[i] else 1; BT = [[]]; MK = {}
            def mask(c, ring=0):
                q = json.dumps([c[3], c[4], c[6], ring])
                if q not in MK: f = P(f"_m{len(MK)}.{'png' if ring else 'pgm'}"); TMP.append(f); sg_mask(f, c[3], c[4], c[6] or [0, 0, c[3], 0, c[3], c[4], 0, c[4]], ring); MK[q] = os.path.basename(f)
                return MK[q]
            for z in IT:                                                         # 一批最多開 24 個檔
                w_ = nin(z[3]) + (nin(z[3] - 1) if z[0] == 'x' else 0)
                if BT[-1] and sum(q[1] for q in BT[-1]) + w_ > 24: BT.append([])
                BT[-1].append((z, w_))
            for c0, Bt in enumerate(BT):
                I = []; F = []; ns = []; Bt = [z for z, _w in Bt]; t_ = Bt[0][1] / 30; ix = 0
                def src(f0, m, i, tag, more=''):
                    """第 i 刀的那一段，從第 f0 格開始 m 格."""
                    nonlocal ix
                    if MX[i]:                                                    # 好幾支排在一起
                        nm = []; fancy = MB[i] or any(len(c_) > 5 for c_ in MX[i])
                        for j, (k, x, y, w, h) in enumerate(c_[:5] for c_ in MX[i]):
                            z = M[k]; r_ = float(z.get('r') or 1); ss = a + f0 / 30 - z['o']; ld = max(0.0, -ss); CM_[0] = m + 6; z2 = dict(z, tp=(s.get('tps') or {}).get(f"{k}|{MX[i][j][8] if len(MX[i][j]) > 8 else f'{w}x{h}'}")); I.extend(['-ss', f3(max(0.0, ss * r_)), '-t', f3((m / 30 + 0.25) * r_), '-i', FL[k]])
                            F.append(f"[{ix}:v]{sp_(r_)}fps=30:start_time=0,{view_(z2, w, h, None, a + f0 / 30 + ld, f'{tag}m{j}')},tpad=start_duration={f3(ld)}:stop_mode=clone:stop_duration=3,trim=end_frame={m + 3},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[{tag}m{j}]"); nm.append(f'[{tag}m{j}]'); ix += 1
                        if fancy:                                                # V1.6.61 斜的、圓的、疊在一起的：背景 → 一格一格疊上去（畫的順序跟頁面一樣）
                            if MB[i] == 3:
                                k = Q[i][1]; z = M[k]; r_ = float(z.get('r') or 1); ss = a + f0 / 30 - z['o']; ld = max(0.0, -ss); I.extend(['-ss', f3(max(0.0, ss * r_)), '-t', f3((m / 30 + 0.25) * r_), '-i', FL[k]])
                                F.append(f"[{ix}:v]{sp_(r_)}fps=30:start_time=0,scale=54:96:force_original_aspect_ratio=increase:flags=area,crop=54:96,gblur=sigma=1.2,scale=1080:1920:flags=bicubic,lutyuv=y='16+(val-16)*0.6',tpad=start_duration={f3(ld)}:stop_mode=clone:stop_duration=3,trim=end_frame={m + 3},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[{tag}b0]"); ix += 1
                            else: F.append(f"color={'white' if MB[i] == 2 else 'black'}:s=1080x1920:r=30,trim=end_frame={m + 3},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[{tag}b0]")
                            pv = f'{tag}b0'                                      # 背景多給 3 格：疊的時候最後一格會被吃掉，最後再剪到剛好
                            for j, c_ in enumerate(MX[i]):
                                x, y = c_[1], c_[2]; po = c_[6] if len(c_) > 6 else None; rg_ = c_[7] if len(c_) > 7 else 0; tp_ = nm[j]
                                if po: I.extend(['-f', 'image2', '-loop', '1', '-framerate', '30', '-t', f3(m / 30 + 0.2), '-i', mask(c_)]); F.append(f'[{ix}:v]format=gray,trim=end_frame={m},setpts=PTS-STARTPTS[{tag}k{j}];{nm[j]}[{tag}k{j}]alphamerge[{tag}a{j}]'); tp_ = f'[{tag}a{j}]'; ix += 1
                                F.append(f'[{pv}]{tp_}overlay={x}:{y}:eof_action=repeat[{tag}o{j}]'); pv = f'{tag}o{j}'
                                if rg_: I.extend(['-f', 'image2', '-loop', '1', '-framerate', '30', '-t', f3(m / 30 + 0.2), '-i', mask(c_, rg_)]); F.append(f'[{ix}:v]trim=end_frame={m},setpts=PTS-STARTPTS[{tag}q{j}];[{pv}][{tag}q{j}]overlay={x}:{y}:eof_action=repeat[{tag}r{j}]'); pv = f'{tag}r{j}'; ix += 1
                            return f"[{pv}]trim=end_frame={m},setpts=PTS-STARTPTS,settb=1/30,fps=30{more},format=yuv420p,setsar=1"
                        return ''.join(nm) + f"xstack=inputs={len(nm)}:layout={'|'.join(f'{z[1]}_{z[2]}' for z in MX[i])}:fill=black,trim=end_frame={m},setpts=PTS-STARTPTS,settb=1/30,fps=30{more},format=yuv420p,setsar=1"
                    k = Q[i][1]; z = M[k]; r_ = float(z.get('r') or 1); ss = a + f0 / 30 - z['o']; ld = max(0.0, -ss); CM_[0] = m + 6
                    I.extend(['-ss', f3(max(0.0, ss * r_)), '-t', f3((m / 30 + 0.25) * r_), '-i', FL[k]]); o = f"[{ix}:v]{sp_(r_)}fps=30:start_time=0,{view_(z, 1080, 1920, Q[i][2], a + f0 / 30 + ld, tag)},tpad=start_duration={f3(ld)}:stop_mode=clone:stop_duration=3,trim=end_frame={m},setpts=PTS-STARTPTS,settb=1/30,fps=30{more},format=yuv420p,setsar=1"; ix += 1; return o
                for n, (ty, f0, f1, i) in enumerate(Bt):
                    m = f1 - f0; tag = f'c{c0}n{n}'
                    if ty == 's':
                        mo = ''; d = sd(i, ('black', 'white')); e = sd(i + 1, ('black', 'white')); g = sd(i, ('flash',)); cl = lambda j: TR[j][0]
                        if d: mo += f',fade=t=in:s=0:n={max(1, int(round(d * 15)))}:c={cl(i)}'
                        if g: mo += f',fade=t=in:s=0:n={max(2, int(round(min(g, .8) * 30)))}:c=white'
                        if e: h_ = max(1, int(round(e * 15))); mo += f',fade=t=out:s={max(0, m - h_)}:n={h_}:c={cl(i + 1)}'
                        F.append(src(f0, m, i, tag, mo) + f'[v{len(ns)}]')
                    else:
                        d = m / 30; k = TR[i][0]; ty_ = float(s.get('ty') or .36)
                        if k == 'shake': F.append(src(f0, m // 2, i - 1, tag + 'a', sg_trf(k, d, 0, ty_)) + f'[{tag}a]'); F.append(src(f0 + m // 2, m - m // 2, i, tag + 'b', sg_trf(k, d, 1, ty_)) + f'[{tag}b]'); F.append(f'[{tag}a][{tag}b]concat=n=2:v=1:a=0[v{len(ns)}]')
                        else: F.append(src(f0, m, i - 1, tag + 'a', sg_trf(k, d, 0, ty_)) + f'[{tag}a]'); F.append(src(f0, m, i, tag + 'b', sg_trf(k, d, 1, ty_)) + f'[{tag}b]'); F.append(f'[{tag}a][{tag}b]xfade=transition={XF[k]}:duration={d:.5f}:offset=0,trim=end_frame={m},setpts=PTS-STARTPTS[v{len(ns)}]')
                    ns.append(m)
                F.append(''.join(f'[v{i}]' for i in range(len(ns))) + f'concat=n={len(ns)}:v=1:a=0' + (f',setpts=PTS+{t_:.4f}/TB,ass={sub},setpts=PTS-{t_:.4f}/TB' if sub else '') + '[vo]'); V.append((I, F, sum(ns) / 30))
        done = 0.0; L = []
        for n, (I, F, du) in enumerate(V):
            sc = P(f'_{n}.txt'); o = P(f'_{n}.mp4'); TMP += [sc, o]; L.append(o)
            with open(sc, 'w', encoding='utf-8') as h: h.write(';\n'.join(F))
            ok, er = sg_ff(ff, I + [sg_fco(ff), sc, '-map', '[vo]', '-an'] + enc + ['-f', 'mp4', o], lambda x, d0=done, du=du: cb(0, 0.25 + 0.55 * (d0 + x * du) / D, f'做畫面 {100 * (d0 + x * du) / D:.0f}%'), du, stop, 3600, od)
            if not ok: raise RuntimeError('輸出沒成功：' + er)
            done += du
        cb(0, 0.81, '混聲音'); I = []; F = []; au = []
        def put(f, o, vol, r=1.0):
            st = max(0.0, a - o) * r; ld = max(0.0, o - a); n = len(au); I.extend(['-ss', f3(st), '-t', f3(max(0.1, (D - ld) * r)), '-i', f]); F.append(f'[{n}:a]aresample=48000:async=1:first_pts=0,' + (f'asetrate={48000 * r:.0f},aresample=48000,' if abs(r - 1) > 1e-5 else '') + f'aformat=channel_layouts=stereo,adelay={int(round(ld * 1000))}:all=1,volume={vol:.3f},apad,atrim=duration={f3(D)}[a{n}]'); au.append(f'[a{n}]')
        ev = any(z.get('ev') for z in K); fo = ev or bool(s.get('vf') and s['lay'] == 'cut'); FO = []; ON = {q[1] for q in s.get('seq') or []}
        for z in K:
            g_ = 10 ** (float(z.get('gain') or 0) / 20); vol = float(z['vol']) / 100 * g_; bk = float(s.get('bk') if s.get('bk') is not None else 100) / 100
            if ev: vol = max([e[1] for e in z.get('ev') or []] or [0.0]) * g_
            elif fo:                                                             # 畫面換到誰就誰唱
                vol = max(float(z['on']) if z['k'] in ON else 0.0, float(z['of'])) / 100 * g_
            if s.get('stem'):
                d = sg_dir(data, z['k'])
                if (vol > 0 or z['k'] == s.get('main')) and not (os.path.exists(os.path.join(d, 'voc.flac')) and os.path.exists(os.path.join(d, 'ins.flac'))): sg_stems({'k': z['k'], 'pid': job.get('pid')}, hub, ff, lambda _k, x, m: cb(0, 0.81, m), stop, log, data)
                if fo:
                    if vol > 0: FO.append((os.path.join(d, 'voc.flac'), z['o'], z['ev'], g_, z['k']) if ev else (os.path.join(d, 'voc.flac'), z['o'], float(z['on']) / 100 * g_, float(z['of']) / 100 * g_, z['k']))
                    if z['k'] == s.get('main') and bk > 0: FO.append((os.path.join(d, 'ins.flac'), z['o'], bk, bk, None))
                    continue
                if vol > 0: put(os.path.join(d, 'voc.flac'), z['o'], vol)
                if z['k'] == s.get('main') and bk > 0: put(os.path.join(d, 'ins.flac'), z['o'], bk)
            elif fo:
                if vol > 0: FO.append((FL[z['k']], z['o'], z['ev'], g_, z['k']) if ev else (FL[z['k']], z['o'], float(z['on']) / 100 * g_, float(z['of']) / 100 * g_, z['k']))
            elif vol > 0: put(FL[z['k']], z['o'], vol, float(z.get('r') or 1))
        if fo: sg_follow(ff, FO, s.get('seq') or [], a, D, P('.f32'), lambda x: cb(0, 0.81 + 0.02 * x, '混聲音'), stop); I = ['-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', P('.f32')]; au = ['[0:a]']
        if not au: raise RuntimeError('全部都沒有聲音')
        F.append((''.join(au) + f'amix=inputs={len(au)}:normalize=0:duration=longest,' if len(au) > 1 else au[0]) + f'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,afade=t=in:d=0.12,afade=t=out:st={f3(max(0, D - 0.7))}:d=0.7[ao]')
        ok, er = sg_ff(ff, I + ['-filter_complex', ';'.join(F), '-map', '[ao]', '-c:a', 'aac', '-b:a', '192k', '-f', 'mp4', P('.m4a')], lambda x: cb(0, 0.81 + 0.04 * x, '混聲音'), D, stop, 1200)
        if not ok: raise RuntimeError('混聲音沒成功：' + er)
        with open(P('.lst'), 'w', encoding='utf-8') as h: h.write(''.join(f"file '{os.path.basename(o)}'\n" for o in L))
        ok, er = sg_ff(ff, ['-f', 'concat', '-safe', '0', '-i', os.path.basename(P('.lst')), '-i', os.path.basename(P('.m4a')), '-map', '0:v', '-map', '1:a', '-c', 'copy', '-t', f3(D), '-movflags', '+faststart', '-f', 'mp4', P('.mp4')], lambda x: None, D, stop, 900, od)
        if not ok: raise RuntimeError('接起來沒成功：' + er)
        sg_send(hub, 'out', job['pid'], P('.mp4'), lambda x: cb(0, 0.86 + 0.13 * x, f'傳回 1060 {100 * x:.0f}%'), stop, job['rv'])
    finally:
        for q in TMP:
            try: os.remove(q)
            except OSError: pass
    log('✂ 輸出', round(D), '秒的成品，花', round(time.time() - t0, 1), '秒'); return {'sec': round(time.time() - t0, 1), 'dur': D}


LAB = {'dfp': 'dfp', 'dgrp': 'dgrp', 'dal': 'dal', 'sgp': 'sgp', 'sga': 'sga', 'sgr': 'sgr', 'sgl': 'sgl', 'sgw': 'sgw', 'sgv': 'sgv'}      # 實驗室的工作種類（之後別的實驗室也加在這裡）


def dlab_grp(job, hub, cb, stop, log, data):
    """這一位全部的指紋 → 分組. 指紋先用這台留的那一份；少的才跟 1060 拿."""
    uh = str(job.get('uh') or ''); uh = uh if re.fullmatch(r'[0-9a-f]{6,40}', uh) else 'x'; keys = [str(k) for k in job.get('keys') or []]; want = set(keys); D = {}; sd = os.path.join(data, 'dlab'); os.makedirs(sd, exist_ok=True); p = os.path.join(sd, uh + '.jsonl')
    def load(path):
        try:
            with open(path, encoding='utf-8') as f:
                for ln in f:
                    try: z = json.loads(ln)
                    except ValueError: continue
                    if isinstance(z, dict) and z.get('k') in want and int(z.get('v') or 0) == DFP_VER and z.get('fp'): D[z['k']] = z
        except OSError: pass
    cb(0, 0.01, '讀指紋'); load(p)
    if len(D) < len(want):
        cb(0, 0.02, '跟 1060 拿指紋'); have = set(D); tp = p + '.dl'
        with hub.req('dl/fps?uh=' + uh, tmo=120, raw=True) as h, open(tp, 'wb') as o: shutil.copyfileobj(h, o, 1 << 18)
        load(tp)
        try:
            with open(p, 'a', encoding='utf-8') as o:
                for k in keys:
                    if k in D and k not in have: o.write(json.dumps({z: D[k].get(z) for z in ('k', 'v', 'pre', 'dur', 'q', 'fp')}) + '\n')
            os.remove(tp)
        except OSError: pass
    F = []
    for k in keys:
        z = D.get(k)
        if not z: continue
        try: h, t = dfp_unpack(z['fp'])
        except Exception: continue
        if len(h) >= 30: F.append({'k': k, 'h': h, 't': t, 'pre': float(z.get('pre') or 0), 'q': int(z.get('q') or 0), 'dur': float(z.get('dur') or 0)})
    R = dgroup(F, int(job.get('lv') or 2), lambda f, m: cb(0, 0.03 + 0.97 * f, m), stop); R['miss'] = len(want) - len(F); R['ver'] = CORE_VER
    log('💃 分組', len(F), '段 →', len(R['groups']), '組', R['stat']['sec'], '秒'); return R


# ================= 3060 工人：一直問 1060「有沒有工作」（小幫手關掉，自動的就先停） =================
class Hub:
    def __init__(s, base, key): s.b = base.rstrip('/'); s.key = key
    def req(s, path, data=None, tmo=20, raw=False):
        h = {'X-Lab-Key': s.key, 'User-Agent': 'TikLive-Lab'}; b = None
        if data is not None: b = json.dumps(data, ensure_ascii=False).encode('utf-8'); h['Content-Type'] = 'application/json'
        op = urllib.request.build_opener(urllib.request.ProxyHandler({})); r = op.open(urllib.request.Request(s.b + '/api/pc/lab/w/' + path, data=b, headers=h, method='POST' if b is not None else 'GET'), timeout=tmo)
        if raw: return r
        with r: return json.loads(r.read().decode('utf-8', 'replace') or '{}')
    def ask(s, path, stop=None, say=None, tmo=30, wait=600):
        """V1.6.35 問 1060 一件事；它在忙、沒回就等一下再問（以前逾時一次整段就算失敗、從頭來）."""
        t0 = time.time()
        while True:
            try: return s.req(path, tmo=tmo)
            except urllib.error.HTTPError: raise RuntimeError('1060 不給這個')
            except (OSError, ValueError, http.client.HTTPException):
                if time.time() - t0 > wait: raise RuntimeError(SLOW60)
                if say: say('1060 在忙，等它回應')
                for _ in range(6):
                    if stop and stop(): raise Cancel()
                    time.sleep(0.5)
    def get(s, path, dst, stop=None, say=None, tmo=60, wait=600):
        """V1.6.35 從 1060 拿一個檔：中間停住、斷線就從斷掉的地方接著拿；整整 wait 秒一點都沒進來才放棄. say(拿到幾 bytes, 全部, 在等嗎)."""
        g = n = 0; t0 = time.time()
        with open(dst, 'wb') as o:
            while True:
                try:
                    h = urllib.request.Request(s.b + '/api/pc/lab/w/' + path, headers=dict({'X-Lab-Key': s.key, 'User-Agent': 'TikLive-Lab'}, **({'Range': f'bytes={g}-'} if g else {})))
                    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(h, timeout=tmo) as r:
                        z = int(r.headers.get('Content-Length') or 0)
                        if g and r.status != 206: g = 0; o.seek(0); o.truncate()      # 對方不會接著傳：從頭
                        if n and z and g + z != n: raise RuntimeError('1060 上的檔案換過了，重來')
                        n = n or g + z
                        while True:
                            b = r.read(1 << 18)
                            if not b: break
                            o.write(b); g += len(b); t0 = time.time()
                            if say: say(g, n, 0)
                            if stop and stop(): raise Cancel()
                    if g and g >= n: return g
                except urllib.error.HTTPError as e: raise RuntimeError('1060 上沒有這個檔了' if e.code == 404 else f'1060 不給這個檔（{e.code}）')
                except (OSError, http.client.HTTPException): pass
                if time.time() - t0 > wait: raise RuntimeError(SLOW60)
                if say: say(g, n, 1)
                for _ in range(4):
                    if stop and stop(): raise Cancel()
                    time.sleep(0.5)


SLOW60 = '1060 太久沒有回應'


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
    if any(re.search(r'\((wr|rd)\)$', t.name) for t in threading.enumerate()): return 'quit'      # V1.6.30 舊的分析程式留下來、永遠等在那裡的線（模型、檔案都還佔著；這時候手上沒有工作）→ 整個結束，1060 一兩分鐘後會請小幫手重新開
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
    lst = {'idle': 1}; lstop = {'run': ''}; lon = [1]                             # 🧪 V1.6.26 實驗室自己一條線（使用者 12/27 04:35：「一個小時了還在排在後面」）：只用 CPU，跟聽唱歌同時跑，不用等、也不用停它
    def dwork(job, st=st, stop=stop):
        """💃 跳舞實驗室的工作（算指紋／分組）：只用 CPU，不碰顯示卡、不載模型；按停、被叫先停都會把做好的先交回去."""
        out = {'run': job['run'], 'ok': False, 'kind': job.get('kind')}; es = None
        if os.name == 'nt':
            try: import ctypes; es = ctypes.windll.kernel32; es.SetThreadExecutionState(0x80000001)
            except Exception: es = None
        def cb(k, f, m):
            with lk: st.update(run=job['run'], k=k, f=round(max(0, min(1, f)), 3), msg=m, t=round(time.time(), 1), cpu=1)
        sp = lambda: stop['run'] in (job['run'], '*')
        try:
            dl_mark(True); SG = {'sgp': sg_make, 'sga': sg_align, 'sgr': sg_render, 'sgl': sg_look, 'sgw': sg_words, 'sgv': sg_stems}.get(job.get('kind')); res = SG(job, hub, ff, cb, sp, log, data) if SG else dlab_fp(job, hub, ff, cb, sp, log, data) if job.get('kind') == 'dfp' else dlab_aln(job, hub, ff, cb, sp, log, data) if job.get('kind') == 'dal' else dlab_grp(job, hub, cb, sp, log, data); out.update(ok=True, res=res)
            if res.get('why'): out['stopped'] = 1
        except Cancel: out['err'] = '停掉了'; out['stopped'] = 1
        except Exception as e:                                                  # 訊息裡可能有網址：只留錯誤的種類和第幾行
            tb = traceback.extract_tb(e.__traceback__); out['err'] = (str(e)[:160] if isinstance(e, RuntimeError) else type(e).__name__) + (f'（第 {tb[-1].lineno} 行）' if tb else ''); log('💃 失敗', out['err'])
        finally:
            dl_mark(False)
            if es is not None:
                try: es.SetThreadExecutionState(0x80000000)
                except Exception: pass
        jdump(os.path.join(outd, job['run'] + '.json'), out)
        with lk: st.clear(); st['idle'] = 1
    def lane():
        while lon[0]:
            with lk: S = dict(lst)
            try: r = hub.req('poll', {'lane': 'lab', 'v': CORE_VER, 'sha': ctx['sha'], 'host': socket.gethostname(), 'st': S}, tmo=15)
            except Exception: time.sleep(4); continue
            lstop['run'] = r.get('stop') or ''; j = r.get('job')
            if j and S.get('idle') and j.get('kind') in LAB:
                with lk: lst.clear(); lst.update(run=j['run'], k=0, f=0, msg='準備', cpu=1)
                threading.Thread(target=dwork, args=(j, lst, lstop), daemon=True).start()
            time.sleep(1.2 if j or not S.get('idle') else 3 if r.get('fast') else 8)
    threading.Thread(target=lane, name='lab', daemon=True).start()
    def bye(w):
        lon[0] = 0; return w
    def work(job):
        nonlocal tab
        if job.get('kind') in LAB: return dwork(job)                                    # 💃 B03、✂ 唱歌剪輯
        t = time.time(); M = dict(MODELS); M.update(job.get('models') or {}); es = None; out = {'run': job['run'], 'ok': False}
        if os.name == 'nt':
            try: import ctypes; es = ctypes.windll.kernel32; es.SetThreadExecutionState(0x80000001)
            except Exception: es = None
        if job.get('ck'):                                                       # V1.6.30 自動的：每一場用自己的資料夾. 以前大家共用一個，上一場做到一半被停掉、檔還開著 → 刪不掉也蓋不過去，後面每一場都失敗（12/26 22:52 起連續 15 次 Errno 22），還可能聽到上一場的聲音
            gc.collect(); cd_ = os.path.join(data, 'cache'); b_ = re.sub(r'\W', '', str(job['ck'])) or 'auto'
            for q_ in (os.listdir(cd_) if os.path.isdir(cd_) else []):
                if q_ == b_ or q_.startswith(b_ + '_'): shutil.rmtree(os.path.join(cd_, q_), ignore_errors=True)
            job['ck'] = b_ + '_' + (re.sub(r'\W', '', str(job['run']))[-14:] or '0')
        try:
            if job.get('auto'):                                                  # 放聲音的硬碟快滿了：先不做（不算這一場失敗），清出來再說
                nd = float(job.get('dur') or 0) * 32000 * 3.2 + 1.5e9; fr = shutil.disk_usage(data).free
                if fr < nd: out['stopped'] = 1; out['low'] = round(fr / 1e9, 1); raise RuntimeError(f'放聲音的硬碟只剩 {fr / 1e9:.1f} GB，這一場要 {nd / 1e9:.1f} GB')
            if tab is None: tab = hub.req('tab', tmo=60)
            def cb(k, f, m):
                with lk: st.update(run=job['run'], k=k, f=round(max(0, min(1, f)), 3), msg=m, t=round(time.time(), 1))
            R = Runner(job, data, ff, M, tab, cb, lambda: stop['run'] in (job['run'], '*'), log, cfg.get('wh') or {}, get_audio(job['sid'])); os.utime(R.dir)
            log('開始', job['sid'], job['wf'].get('nm')); res = R.run(); res['sec'] = round(time.time() - t, 1); out.update(ok=True, res=res); log('做完', len(res['songs']), '首', res['sec'], '秒')
        except Cancel: out['err'] = '停掉了'; out['stopped'] = 1; log('停掉了')
        except Exception as e:                                                  # V1.6.30 做到哪一步、第幾行也寫（下次看紀錄就知道是哪裡）
            R_ = locals().get('R'); nm_ = STEP_NM.get(R_.steps[R_.k][0], '') if R_ is not None and 0 <= R_.k < len(R_.steps) else ''; tb_ = traceback.extract_tb(e.__traceback__)
            out['err'] = (f'{type(e).__name__}: {e}'[:300] + (f"（做到「{nm_}」{'，第 ' + str(tb_[-1].lineno) + ' 行' if tb_ else ''}）" if nm_ else ''))[:400]; out['tb'] = traceback.format_exc()[-1500:]; log('失敗', out['err'])
        finally:
            if es is not None:
                try: es.SetThreadExecutionState(0x80000000)
                except Exception: pass
        out['tm'] = locals()['R'].tm if 'R' in locals() else []
        R = R_ = tb_ = None; gc.collect()                                        # 把還開著的檔放掉，不然 Windows 刪不掉
        if job.get('ck'): shutil.rmtree(os.path.join(data, 'cache', str(job['ck'])), ignore_errors=True)       # 自動的：做完就清（整場的聲音很大）
        jdump(os.path.join(outd, job['run'] + '.json'), out); share_gpu(False); tidy()
        with lk: st.clear(); st['idle'] = 1
    tg = 0.0; td = 0.0; rep = {}; me = sys._tlm_guard = object()
    def guard():                                                                # V1.5.80 上限變了 3 秒內就套上去；以前要等到下一次報進度，用 CPU 認字的那一段會拖很久
        while getattr(sys, '_tlm_guard', None) is me: limit(); time.sleep(3)
    threading.Thread(target=guard, name='cap', daemon=True).start()
    if os.name == 'nt':                                                          # V1.6.46 關機的時候開不起來也不要跳框
        try: import ctypes; ctypes.windll.kernel32.SetErrorMode(1)
        except Exception: pass
    while not ctx['quit']():
        if os_end(): stop['run'] = lstop['run'] = '*'; time.sleep(1); continue      # Windows 正在關機：手上的停下來，不再開新的
        for f in os.listdir(outd):                                              # 做好的結果送回去；沒送成就留著等一下再送
            if not f.endswith('.json'): continue
            try:
                if hub.req('result', jload(os.path.join(outd, f)) or {}, tmo=60).get('ok'): os.remove(os.path.join(outd, f))
            except Exception as e: log('結果還沒送成', e); break
        with lk: S = dict(st)
        busy = not S.get('idle'); gb = busy and not S.get('cpu')                 # 💃 跳舞實驗室的工作只用 CPU：不跟 SortCut 說「顯示卡我在用」
        if time.time() - tg > 8 and (gb or tg): share_gpu(gb); tg = time.time() if gb else 0
        if gb and not tg: tg = 1.0
        if busy and not gb and time.time() - td > 8: dl_mark(True); td = time.time()
        try:
            r = hub.req('poll', dict({'v': CORE_VER, 'rt': ctx.get('ver'), 'sha': ctx['sha'], 'host': socket.gethostname(), 'gpu': gpu, 'free': shutil.disk_usage(data).free, 'models': have(), 'wh': bool((cfg.get('wh') or {}).get('exe')), 'st': S, 'log': logs[-12:]}, **rep), tmo=15); miss = 0; rep = {}
        except Exception as e:
            miss += 1
            if miss == 5: log('連不到 1060：', e)
            if miss >= 10 and not busy: return bye('lost')
            time.sleep(3); continue
        stop['run'] = r.get('stop') or ''
        c = r.get('cmd') or {}
        if c.get('op') == 'quit' and not busy: hub.req('poll', {'bye': 1}); return bye('quit')
        if c.get('op') == 'lyr':
            if tab is None: tab = hub.req('tab', tmo=60)
            rep = {'lyr': Lyr(tab, os.path.join(data, 'lyrics.json'), log).check()}; continue
        if c.get('op') == 'rmm' and not busy:                                     # 刪掉用不到的模型（只刪自己下載的資料夾）
            for m in c.get('ids') or []:
                if re.fullmatch(r'[\w\-]{1,40}', str(m)): shutil.rmtree(os.path.join(data, 'models', str(m)), ignore_errors=True); log('刪掉模型', m)
        if c.get('op') == 'clean': shutil.rmtree(os.path.join(data, 'cache'), ignore_errors=True); log('暫存清掉了')
        if not busy:
            if r.get('core') and r['core'] != ctx['sha']:                          # 換新版：實驗室那條線手上的先做完
                with lk: li = bool(lst.get('idle'))
                if li: return bye('reload')
                time.sleep(2); continue
            j = r.get('job')
            if j:
                with lk: st.clear(); st.update(run=j['run'], k=0, f=0, msg='準備', **({'cpu': 1} if j.get('kind') in LAB else {}))
                threading.Thread(target=work, args=(j,), daemon=True).start()
        time.sleep(1.2 if busy or r.get('job') else (3 if r.get('fast') else 8))
    return bye('quit')
