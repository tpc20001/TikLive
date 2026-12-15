"""雲端打包 TikLive AI 判斷元件（.github/workflows/ai.yml 叫）：
1) 下載模型（找人 YOLOX-tiny、姿勢 RTMPose-s：OpenMMLab，Apache-2.0；CLIP ViT-B/32：Xenova 轉的 ONNX，fp32；fp16 那版新的 onnxruntime 載不進來）
2) 用 CLIP 文字模型先把「跳舞／坐著聊天／分割畫面…」算成向量 → models/prompts.json（執行時不用文字模型）
3) PyInstaller 打包 tlm_ai.exe（onnxruntime-directml：任何 DX12 顯示卡，不用裝 CUDA）
4) 自我測試：合成影片跑一遍；拿一張有人的照片確認「找人」真的找得到
5) 壓成 out/TikLive_AI_V<版本>.zip

python tools/ai/build_ai.py models   → 下載模型、算文字向量
python tools/ai/build_ai.py test DIST FFMPEG → 測打包好的 exe
python tools/ai/build_ai.py zip DIST → 壓縮
"""
import struct, io, json, os, re, shutil, subprocess, sys, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MD = HERE / 'models'
OMM = 'https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/'
URLS = {
    'person': OMM + 'yolox_m_8xb8-300e_humanart-c2c7a14a.zip',                       # V1.0.3 tiny → m（找人更準；rtmlib balanced 組合）
    'pose': OMM + 'rtmpose-m_simcc-body7_pt-body7_420e-256x192-e48f03d0_20230504.zip',  # V1.0.3 s → m（關節點更準）
    'clip': 'https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/onnx/vision_model.onnx',
    'clip_text': 'https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/onnx/text_model.onnx',
    'tok': 'https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/tokenizer.json',
    # V1.0.4 🎤 聽是不是在唱歌：AST（Audio Spectrogram Transformer，AudioSet 527 類，MIT）
    'audio': 'https://huggingface.co/Xenova/ast-finetuned-audioset-10-10-0.4593/resolve/main/onnx/model.onnx',
    'audio_cfg': 'https://huggingface.co/Xenova/ast-finetuned-audioset-10-10-0.4593/resolve/main/config.json',
    # V1.0.5 🎤 看嘴巴：insightface buffalo_l 裡的 2d106det（臉部 106 點；SortCut 也用 buffalo_l）
    'face': 'https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip',
    # V1.0.6 🧠 中文搜畫面：跟 CLIP ViT-B/32 圖同一個空間的多語言文字模型（Apache-2.0）
    'mtext': 'https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1/resolve/main/onnx/model.onnx',
    'mvocab': 'https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1/resolve/main/vocab.txt',
    'mdense': 'https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1/resolve/main/2_Dense/model.safetensors',
    'mdense_cfg': 'https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1/resolve/main/2_Dense/config.json',
}
# 每一類用好幾句話，平均起來比較穩（CLIP 的老招）
PROMPTS = {
    'dance': ['a photo of a person dancing', 'a woman dancing energetically in front of the camera', 'a livestreamer dancing to music',
              'a person doing a dance routine', 'a girl dancing in her room', 'a person moving their whole body to the beat'],
    'sit': ['a photo of a person sitting and talking to the camera', 'a woman sitting in a chair chatting on a livestream',
            'a person sitting at a desk', 'a close-up of a face talking to the camera', 'a livestreamer sitting and smiling'],
    'stand': ['a photo of a person standing still and talking', 'a woman standing in front of the camera without moving', 'a person standing and posing'],
    'pk': ['a split screen with two people', 'two video streams side by side', 'a screen divided into two halves with different people', 'a video call with two participants'],
    'empty': ['an empty room', 'a black screen', 'a screen with only text', 'a blurry image with no people'],
}


def get(url, dst=None):
    print('下載', url, flush=True)
    rq = urllib.request.Request(url, headers={'User-Agent': 'TikLive-build'})
    with urllib.request.urlopen(rq, timeout=600) as r: b = r.read()
    if dst: Path(dst).write_bytes(b)
    return b


def onnx_from_zip(b, dst):
    z = zipfile.ZipFile(io.BytesIO(b))
    n = [x for x in z.namelist() if x.endswith('end2end.onnx')] or [x for x in z.namelist() if x.endswith('.onnx')]
    if not n: raise SystemExit('zip 裡沒有 onnx：' + ','.join(z.namelist()))
    Path(dst).write_bytes(z.read(n[0])); print('  →', dst, Path(dst).stat().st_size)
    for x in z.namelist():
        if x.endswith('pipeline.json') or x.endswith('detail.json') or x.endswith('deploy.json'):
            print('  ', x, z.read(x).decode('utf-8', 'replace')[:1500])


def models():
    import numpy as np, onnxruntime as ort
    from tokenizers import Tokenizer
    MD.mkdir(exist_ok=True)
    onnx_from_zip(get(URLS['person']), MD / 'person.onnx')
    onnx_from_zip(get(URLS['pose']), MD / 'pose.onnx')
    get(URLS['clip'], MD / 'clip.onnx')
    get(URLS['audio'], MD / 'audio.onnx')                                       # V1.0.4 🎤
    zf = zipfile.ZipFile(io.BytesIO(get(URLS['face']))); fn = [x for x in zf.namelist() if x.endswith('2d106det.onnx')]   # V1.0.5 只拿臉部 106 點
    assert fn, zf.namelist(); (MD / 'face106.onnx').write_bytes(zf.read(fn[0])); print('  → face106.onnx', (MD / 'face106.onnx').stat().st_size)
    cfg = json.loads(get(URLS['audio_cfg']).decode('utf-8')); lab = {int(k): v for k, v in cfg['id2label'].items()}
    G = {'sing': [i for i, v in lab.items() if any(w in v.lower() for w in ('singing', 'choir', 'rapping', 'chant', 'yodel', 'humming', 'a capella', 'vocal music'))],
         'speech': [i for i, v in lab.items() if v in ('Speech', 'Conversation', 'Narration, monologue', 'Male speech, man speaking', 'Female speech, woman speaking', 'Child speech, kid speaking', 'Laughter')],
         'music': [i for i, v in lab.items() if v == 'Music']}
    assert G['sing'] and G['speech'] and G['music'], G
    (MD / 'audio_labels.json').write_text(json.dumps(G), encoding='utf-8'); print('audio labels', {k: len(v) for k, v in G.items()})
    get(URLS['mtext'], MD / 'mtext.onnx'); get(URLS['mvocab'], MD / 'mvocab.txt')   # V1.0.6 🧠
    dc = json.loads(get(URLS['mdense_cfg']).decode('utf-8')); print('dense cfg', dc)
    raw = get(URLS['mdense']); hl = struct.unpack('<Q', raw[:8])[0]; hd = json.loads(raw[8:8 + hl].decode('utf-8'))
    k = [x for x in hd if x != '__metadata__' and x.endswith('weight')][0]; info = hd[k]; o0, o1 = info['data_offsets']
    W = np.frombuffer(raw[8 + hl + o0:8 + hl + o1], dtype={'F32': np.float32, 'F16': np.float16}[info['dtype']]).reshape(info['shape']).astype(np.float32)
    assert W.shape == (512, 768), W.shape; np.save(MD / 'mdense.npy', W); print('dense', W.shape, 'bias' in str(hd.keys()))
    tmp = HERE / '_tmp'; tmp.mkdir(exist_ok=True)
    get(URLS['clip_text'], tmp / 'text.onnx'); get(URLS['tok'], tmp / 'tokenizer.json')
    for n in ('person', 'pose', 'clip'):
        s = ort.InferenceSession(str(MD / f'{n}.onnx'), providers=['CPUExecutionProvider'])
        print(n, [(i.name, i.type, i.shape) for i in s.get_inputs()], [(o.name, o.type, o.shape) for o in s.get_outputs()])
    tk = Tokenizer.from_file(str(tmp / 'tokenizer.json'))
    ts = ort.InferenceSession(str(tmp / 'text.onnx'), providers=['CPUExecutionProvider'])
    ins = [i.name for i in ts.get_inputs()]; outs = [o.name for o in ts.get_outputs()]
    print('text', ins, outs)
    keys = list(PROMPTS); M = []
    for k in keys:
        E = []
        for t in PROMPTS[k]:
            ids = tk.encode(t).ids[:77]
            feed = {}
            if 'input_ids' in ins: feed['input_ids'] = np.array([ids + [0] * (77 - len(ids))], np.int64) if 'attention_mask' in ins else np.array([ids], np.int64)
            if 'attention_mask' in ins: feed['attention_mask'] = np.array([[1] * len(ids) + [0] * (77 - len(ids))], np.int64)
            e = np.asarray(ts.run(['text_embeds' if 'text_embeds' in outs else outs[0]], feed)[0], np.float32)[0]
            E.append(e / np.linalg.norm(e))
        m = np.mean(E, 0); M.append((m / np.linalg.norm(m)).tolist())
    (MD / 'prompts.json').write_text(json.dumps({'keys': keys, 'emb': M, 'prompts': PROMPTS}), encoding='utf-8')
    # V1.0.6 🧠 檢查：中文／英文多語言向量要跟原本 CLIP 英文文字向量對得上（同一個空間）
    sys.path.insert(0, str(HERE)); import importlib; ta = importlib.import_module('tlm_ai'); ta.MD = str(MD)
    def ctext(t):
        ids = tk.encode(t).ids[:77]; feed = {}
        if 'input_ids' in ins: feed['input_ids'] = np.array([ids + [0] * (77 - len(ids))], np.int64) if 'attention_mask' in ins else np.array([ids], np.int64)
        if 'attention_mask' in ins: feed['attention_mask'] = np.array([[1] * len(ids) + [0] * (77 - len(ids))], np.int64)
        e = np.asarray(ts.run(['text_embeds' if 'text_embeds' in outs else outs[0]], feed)[0], np.float32)[0]; return e / np.linalg.norm(e)
    bus = ctext('a photo of a bus'); MV = ta.text_emb(['a photo of a bus', '一輛公車', '一隻貓', '一個女生在跳舞'], cpu=True)
    sims = [float(v @ bus) for v in MV]; print('mclip 對 CLIP「bus」：', [round(x, 3) for x in sims])
    assert sims[0] > 0.6 and sims[1] > sims[2], sims
    shutil.rmtree(tmp, ignore_errors=True)
    print('prompts OK', keys)


def test(dist, ff):
    exe = str(Path(dist) / ('tlm_ai.exe' if os.name == 'nt' else 'tlm_ai'))
    print(subprocess.run([exe, 'info', '--cpu'], capture_output=True, text=True, errors='replace').stdout)
    print(subprocess.run([exe, 'info'], capture_output=True, text=True, errors='replace').stdout)
    r = subprocess.run([exe, 'selftest', '--ff', ff, '--cpu'], capture_output=True, text=True, errors='replace'); print(r.stdout, r.stderr[-2000:])
    if r.returncode != 0: raise SystemExit('selftest 沒過')
    r = subprocess.run([exe, 'text', '--q', '穿白衣服的女生在跳舞', '--cpu'], capture_output=True, text=True, errors='replace'); print('text', r.stdout[:200], r.stderr[-500:])   # V1.0.6 🧠
    if '"ok": true' not in r.stdout: raise SystemExit('🧠 中文文字向量沒過')
    # 有人的照片（公開的測試圖）→ 做成 10 秒影片 → 一定要找到人、要有關節點
    d = HERE / '_t'; d.mkdir(exist_ok=True)
    try: get('https://ultralytics.com/images/bus.jpg', d / 'p.jpg')
    except Exception as ex: print('測試照片抓不到，跳過找人測試：', ex); return
    subprocess.run([ff, '-y', '-hide_banner', '-loglevel', 'error', '-loop', '1', '-i', str(d / 'p.jpg'), '-f', 'lavfi', '-i', 'anullsrc', '-t', '10', '-g', '30',
                    '-vf', 'scale=720:-2,pad=720:1280:(ow-iw)/2:(oh-ih)/2', '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', str(d / 'p.mp4')], check=True)
    o = d / 'o.json'
    r = subprocess.run([exe, 'scan', '--ff', ff, '--src', str(d / 'p.mp4'), '--out', str(o), '--win', '2-5', '--cpu'], capture_output=True, text=True, errors='replace')
    print(r.stdout, r.stderr[-2000:])
    j = json.loads(o.read_text(encoding='utf-8'))
    print('找人', j['kf']['np'], '站著', j['kf']['st'], '高度', j['kf']['h'], 'clip', {k: v[:2] for k, v in (j['kf'].get('clip') or {}).items()})
    print('段落', j['dn'][0]['np'][:6], j['dn'][0]['mv'][:6])
    if max(j['kf']['np']) < 2: raise SystemExit('照片裡有好幾個人，卻找不到 → 找人的前處理有問題')
    if max(j['kf']['st']) <= 0: raise SystemExit('照片裡的人站著，卻判斷不是站著 → 關節點有問題')


def mkzip(dist):
    ver = re.search(r"^VER = '([^']+)'", (HERE / 'tlm_ai.py').read_text(encoding='utf-8'), re.M).group(1)
    out = HERE.parent.parent / 'out'; out.mkdir(exist_ok=True)
    zp = out / f'TikLive_AI_V{ver}.zip'
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in Path(dist).rglob('*'):
            if f.is_file(): z.write(f, 'tlm_ai/' + str(f.relative_to(dist)).replace('\\', '/'))
    print(zp, zp.stat().st_size)
    (out / 'ai_ver.txt').write_text(ver, encoding='utf-8')


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else ''
    if c == 'models': models()
    elif c == 'test': test(sys.argv[2], sys.argv[3])
    elif c == 'zip': mkzip(sys.argv[2])
    elif c == 'ver': print(re.search(r"^VER = '([^']+)'", (HERE / 'tlm_ai.py').read_text(encoding='utf-8'), re.M).group(1))
    else: print(__doc__)
