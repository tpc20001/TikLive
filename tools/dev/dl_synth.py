"""測試用的假音樂／假人聲／假現場（只用 numpy；AAC 來回用 ffmpeg）."""
import numpy as np, subprocess, os, tempfile
SR = 11025


def _env(n, a=0.01, r=0.25, sr=SR):
    t = np.arange(n) / sr; e = np.minimum(1.0, t / a) * np.exp(-t / r); return e.astype(np.float32)


def music(seed, dur, tempo=None, base=None, tim=None, sr=SR):
    """一段有旋律、和弦、貝斯、鼓的假音樂. 同一個 seed 一定一樣. 每一首的速度、調、樂器音色、鼓的聲音都不一樣（跟真的歌一樣）；
    tempo／base／tim 指定成一樣＝「同速度、同調、同樂器」的不同歌（最容易認錯的情況）."""
    g = np.random.default_rng(seed); tempo = tempo or float(g.uniform(88, 152)); beat = 60.0 / tempo; n = int(dur * sr); x = np.zeros(n + sr, np.float32)
    base = base or float(196.0 * 2 ** (int(g.integers(0, 12)) / 12.0)); sc = np.array([0, 2, 4, 5, 7, 9, 11, 12, 14, 16]) if g.random() < 0.6 else np.array([0, 2, 3, 5, 7, 8, 10, 12, 14, 15])
    q = np.random.default_rng(tim if tim is not None else seed + 77777)                                            # 音色
    HM = [(h, float(a)) for h, a in zip(range(1, 7), [1.0] + list(q.uniform(0.05, 0.6, 5) / np.arange(1, 6) ** 0.5))]; HP = [(h, float(a)) for h, a in zip(range(1, 5), [1.0] + list(q.uniform(0.1, 0.7, 3)))]
    rel = float(q.uniform(0.12, 0.4)); kf = float(q.uniform(80, 150)); sn = float(q.uniform(0.03, 0.09)); swing = float(q.uniform(0, 0.08)); dens = float(q.uniform(0.1, 0.35)); vocab = q.permutation(7)[:5]
    nb = int(dur / beat) + 2; prog = g.choice(vocab, size=64); pat = g.random(8)
    for b in range(nb):
        t0 = b * beat; i0 = int(t0 * sr)
        if i0 >= n: break
        ch = int(prog[(b // 4) % 64])
        for sub in range(2):                                                    # 旋律：每半拍一個音（有時休息）
            if g.random() < dens: continue
            j0 = int((t0 + sub * beat / 2 + (swing * beat if sub else 0)) * sr); L = int(beat / 2 * sr * (1.0 + 0.6 * g.random())); L = min(L, len(x) - j0)
            if L <= 0: continue
            f = base * 2 * 2 ** (sc[(ch + int(g.integers(0, 7))) % 10] / 12.0); tt = np.arange(L) / sr; e = _env(L, 0.008, rel * (0.8 + 0.5 * g.random()))
            x[j0:j0 + L] += 0.30 * e * sum(a * np.sin(2 * np.pi * f * h * tt) for h, a in HM)
        if b % 4 == 0:                                                          # 和弦墊底
            L = min(int(4 * beat * sr), len(x) - i0); tt = np.arange(L) / sr; e = _env(L, 0.05, 2.5)
            for k in (0, 2, 4): f = base * 2 ** (sc[(ch + k) % 10] / 12.0); x[i0:i0 + L] += 0.10 * e * sum(a * np.sin(2 * np.pi * f * h * tt) for h, a in HP)
        L = min(int(beat * sr * 0.9), len(x) - i0); tt = np.arange(L) / sr; f = base / 2 * 2 ** (sc[ch % 10] / 12.0)   # 貝斯
        if pat[b % 8] > 0.15: x[i0:i0 + L] += 0.25 * _env(L, 0.01, 0.3) * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2 * f * tt))
        L = min(int(0.12 * sr), len(x) - i0); tt = np.arange(L) / sr                                               # 大鼓
        if pat[(b + 3) % 8] > 0.2: x[i0:i0 + L] += 0.5 * np.exp(-tt / 0.04) * np.sin(2 * np.pi * (kf * np.exp(-tt / 0.03) + 45) * tt)
        j0 = int((t0 + beat / 2) * sr); L = min(int(0.05 * sr), len(x) - j0)                                        # 小鈸
        if L > 0: x[j0:j0 + L] += 0.12 * np.exp(-np.arange(L) / sr / 0.015) * g.standard_normal(L).astype(np.float32)
        if b % 2 == 1:                                                          # 小鼓
            L = min(int(0.15 * sr), len(x) - i0)
            if L > 0: x[i0:i0 + L] += 0.25 * np.exp(-np.arange(L) / sr / sn) * g.standard_normal(L).astype(np.float32)
    return x[:n]


def voice(seed, dur, sr=SR):
    """像人在講話／喊：音高一直滑、一個字一個字，有停頓."""
    g = np.random.default_rng(seed); n = int(dur * sr); x = np.zeros(n, np.float32); i = 0
    while i < n:
        L = int(sr * g.uniform(0.12, 0.38)); gap = int(sr * g.uniform(0.02, 0.5 if g.random() < 0.25 else 0.08)); L = min(L, n - i)
        if L < 200: break
        tt = np.arange(L) / sr; f0 = g.uniform(140, 320); f1 = f0 * g.uniform(0.75, 1.3); f = f0 + (f1 - f0) * tt / tt[-1] + 6 * np.sin(2 * np.pi * 5.5 * tt); ph = 2 * np.pi * np.cumsum(f) / sr
        fm = g.uniform(500, 1100), g.uniform(1300, 2600); s = np.zeros(L, np.float32)
        for h in range(1, 16):
            fh = f0 * h; a = 1.0 / h * (1 + 2.5 * np.exp(-((fh - fm[0]) / 180) ** 2) + 1.8 * np.exp(-((fh - fm[1]) / 260) ** 2)); s += a * np.sin(h * ph)
        e = np.minimum(1, tt / 0.02) * np.minimum(1, (tt[-1] - tt) / 0.04); x[i:i + L] += (s * e).astype(np.float32); i += L + gap
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def room(x, seed, sr=SR):
    """手機喇叭＋房間：帶通＋一點殘響."""
    g = np.random.default_rng(seed); X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); H = 1 / (1 + (250 / np.maximum(f, 1)) ** 4) / (1 + (f / 4300) ** 6); x = np.fft.irfft(X * H, len(x)).astype(np.float32)
    L = int(0.12 * sr); ir = g.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / sr / 0.03) * 0.25; ir[0] = 1.0
    return np.convolve(x, ir)[:len(x)].astype(np.float32)


def rms(x): return float(np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)) + 1e-12)


def take(m, a, b, seed, gain=1.0, snr=12.0, vdb=None, rm=True, sr=SR, frac=True):
    """從音樂 m 的第 a～b 秒「錄」一段：不同的起點（不是整格）、音量、雜音、有人講話、房間."""
    g = np.random.default_rng(seed); i0 = int(a * sr) + (int(g.integers(0, 256)) if frac else 0); x = m[i0:int(b * sr)].astype(np.float32).copy()
    if rm: x = room(x, seed + 7)
    r = rms(x)
    if vdb is not None: x = x + voice(seed + 3, len(x) / sr + 0.05)[:len(x)] * r * 10 ** (vdb / 20.0)
    if snr is not None: x = x + g.standard_normal(len(x)).astype(np.float32) * r * 10 ** (-snr / 20.0)
    x = x * gain / max(1e-9, np.abs(x).max()) * 0.5 if gain else x
    return x * gain if gain else x


def pcm(x): return np.clip(np.asarray(x) * 32767, -32768, 32767).astype(np.int16)


def aac(x, br='64k', sr=SR, ff='ffmpeg', wsr=44100):
    """壓成 AAC 再解回來（跟真的錄影一樣會失真）. 回 int16 @sr."""
    d = tempfile.mkdtemp(); p = os.path.join(d, 'a.m4a')
    up = np.interp(np.arange(int(len(x) * wsr / sr)) * sr / wsr, np.arange(len(x)), x).astype(np.float32)
    subprocess.run([ff, '-loglevel', 'error', '-y', '-f', 's16le', '-ar', str(wsr), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', br, p], input=pcm(up).tobytes(), check=True)
    o = subprocess.run([ff, '-loglevel', 'error', '-i', p, '-vn', '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(o, np.int16), p


def music_fast(seed, dur, sr=SR):
    """很快的短音（每個音 70～110 毫秒）＋鼓：沒有拉長的音."""
    g = np.random.default_rng(seed); n = int(dur * sr); x = np.zeros(n + sr, np.float32); step = 0.11; base = 261.6; sc = np.array([0, 3, 5, 7, 10, 12, 15, 17])
    for b in range(int(dur / step)):
        j0 = int(b * step * sr); L = int(sr * g.uniform(0.07, 0.11)); tt = np.arange(L) / sr; f = base * 2 ** (sc[int(g.integers(0, 8))] / 12.0) * (2 if g.random() < 0.4 else 1)
        x[j0:j0 + L] += 0.35 * np.minimum(1, tt / 0.004) * np.exp(-tt / 0.05) * (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(4 * np.pi * f * tt) + 0.3 * np.sin(6 * np.pi * f * tt))
        if b % 4 == 0: L = int(0.12 * sr); tt = np.arange(L) / sr; x[j0:j0 + L] += 0.5 * np.exp(-tt / 0.04) * np.sin(2 * np.pi * (110 * np.exp(-tt / 0.03) + 45) * tt)
        if b % 4 == 2: L = int(0.12 * sr); x[j0:j0 + L] += 0.25 * np.exp(-np.arange(L) / sr / 0.04) * g.standard_normal(L).astype(np.float32)
    return x[:n]


def music_drum(seed, dur, sr=SR):
    """只有鼓（沒有音高）."""
    g = np.random.default_rng(seed); n = int(dur * sr); x = np.zeros(n + sr, np.float32); step = 60.0 / int(g.integers(100, 140)) / 2; pat = g.random(16)
    for b in range(int(dur / step)):
        j0 = int(b * step * sr); p = pat[b % 16]
        if p < 0.45: L = int(0.14 * sr); tt = np.arange(L) / sr; x[j0:j0 + L] += 0.6 * np.exp(-tt / 0.045) * np.sin(2 * np.pi * (120 * np.exp(-tt / 0.03) + 50) * tt)
        if 0.3 < p < 0.8: L = int(0.16 * sr); tt = np.arange(L) / sr; x[j0:j0 + L] += 0.3 * np.exp(-tt / 0.05) * (g.standard_normal(L).astype(np.float32) + np.sin(2 * np.pi * 190 * tt))
        if p > 0.6: L = int(0.04 * sr); x[j0:j0 + L] += 0.15 * np.exp(-np.arange(L) / sr / 0.012) * g.standard_normal(L).astype(np.float32)
        if b % 8 == 5: L = int(0.25 * sr); tt = np.arange(L) / sr; f = float(g.choice([523.0, 659.0, 784.0])); x[j0:j0 + L] += 0.2 * np.exp(-tt / 0.08) * np.sin(2 * np.pi * f * tt)
    return x[:n]
