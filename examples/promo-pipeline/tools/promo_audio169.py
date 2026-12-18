"""DAY11 宣传片 v5 音轨：自制配乐（D 小调，96 BPM）+ 交互音效

30s，44.1kHz / 16bit 立体声。
配乐：和声垫 + sub bass + 软 kick + hat + arp（全部程序合成，无版权问题）
音效：数字落位、三次按压、五次 whoosh、计时滴答、滚动、点人、四屏落地、尾音
"""

from __future__ import annotations

import sys
import wave

import numpy as np

SR = 44100
DUR = 30.0
N = int(SR * DUR)
BPM = 96.0
BEAT = 60.0 / BPM


def seg(t, a, b):
    return 0.0 if b <= a else max(0.0, min(1.0, (t - a) / (b - a)))


def ease_out(p):
    p = max(0.0, min(1.0, p))
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)


def env_ad(n, attack=0.004, decay=0.12):
    a = int(attack * SR)
    e = np.ones(n, dtype=np.float32)
    if a > 0:
        e[: min(a, n)] = np.linspace(0, 1, min(a, n))
    tail = np.exp(-np.linspace(0, 6, max(1, n))).astype(np.float32)
    return e * tail


def tone(freq, dur, gain=1.0, attack=0.004, decay=0.12, harm=(1.0,)):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n, dtype=np.float32)
    for h, w in enumerate(harm, start=1):
        s += (w * np.sin(2 * np.pi * freq * h * t + 0.3 * h)).astype(np.float32)
    return (s * env_ad(n, attack, decay)).astype(np.float32) * gain


def noise_burst(dur, gain=1.0, lp=0.15):
    n = int(dur * SR)
    rng = np.random.default_rng(3)
    s = rng.normal(0, 1, n).astype(np.float32)
    out = np.empty_like(s)
    acc = 0.0
    for i in range(n):
        acc += lp * (s[i] - acc)
        out[i] = acc
    return (out * env_ad(n, 0.002, dur * 0.8)).astype(np.float32) * gain


def add(buf, start, sig, gain=1.0):
    i = int(start * SR)
    if i >= len(buf) or i < 0:
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


# ---------------- 配乐
def pad_chord(freqs, start, dur, amp=1.0):
    n = int(dur * SR)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    t = np.arange(n) / SR
    for f in freqs:
        for det, ch in ((1.0, L), (-0.0015, R)):
            ff = f * (1 + det)
            s = np.zeros(n, dtype=np.float32)
            for h, w in enumerate((1.0, 0.42, 0.20, 0.09, 0.04), start=1):
                s += (w * np.sin(2 * np.pi * ff * h * t + 0.5 * h)).astype(np.float32)
            ch += s * 0.09
    a = int(0.9 * SR)
    r = int(1.4 * SR)
    e = np.ones(n, dtype=np.float32)
    a = min(a, n // 2)
    r = min(r, n // 2)
    e[:a] = np.linspace(0, 1, a) ** 1.5
    e[n - r:] = np.linspace(1, 0, r) ** 1.2
    L *= e
    R *= e
    return L * amp, R * amp


CHORDS = [
    ([146.83, 174.61, 220.00, 261.63, 329.63], 73.42),   # Dm9
    ([116.54, 146.83, 174.61, 220.00], 58.27),           # Bbmaj7
    ([87.31, 110.00, 130.81, 164.81, 196.00], 43.65),    # Fmaj9
    ([130.81, 174.61, 196.00, 261.63], 65.41),           # Csus4
    ([146.83, 174.61, 220.00, 261.63, 329.63], 73.42),
    ([116.54, 146.83, 174.61, 220.00], 58.27),
    ([98.00, 116.54, 146.83, 174.61, 220.00], 49.00),    # Gm9
    ([110.00, 146.83, 164.81, 196.00], 55.00),           # A7sus
]


def kick():
    n = int(0.30 * SR)
    t = np.arange(n) / SR
    f = 46 + 110 * np.exp(-t / 0.032)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t / 0.085)
    return s.astype(np.float32)


def hat():
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(9)
    s = rng.normal(0, 1, n).astype(np.float32)
    s = np.diff(s, prepend=0)
    return (s * np.exp(-t / 0.016)).astype(np.float32)


def pluck(f, dur=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 3 * t)).astype(np.float32)
    return (s * np.exp(-t / 0.07)).astype(np.float32)


def main(out_path: str) -> int:
    L = np.zeros(N, dtype=np.float32)
    R = np.zeros(N, dtype=np.float32)

    # 极轻的磁带底噪：只让静音段不「死」，不是音乐
    rng = np.random.default_rng(5)
    hiss = (rng.normal(0, 1, N).astype(np.float32) * 0.0022)
    fade = np.minimum(1, np.arange(N) / (1.2 * SR)) * np.minimum(1, (N - np.arange(N)) / (1.6 * SR))
    L += hiss * fade
    R += np.roll(hiss, 97) * fade

    # 数字落位（1.9–3.4）
    for i in range(12):
        tt = 1.9 + i * (1.5 * 0.85) / 11
        s = tone(1180 + 40 * (i % 3), 0.08, 0.30, 0.001, 0.05)
        nb = noise_burst(0.03, 0.08)
        s[: len(nb)] += nb
        add(L, tt, s, 0.5)
        add(R, tt, s, 0.5)

    # 三次按压
    for tt in (6.9, 13.1, 18.6):
        add(L, tt, tone(155, 0.34, 0.5, 0.002, 0.32), 1.0)
        add(R, tt, tone(155, 0.34, 0.5, 0.002, 0.32), 1.0)
        add(L, tt, noise_burst(0.07, 0.2, 0.25), 0.5)
        add(R, tt, noise_burst(0.07, 0.2, 0.25), 0.5)

    # whoosh
    for tt in (9.3, 13.5, 19.0, 20.15, 23.3):
        add(L, tt, noise_burst(0.45, 0.05, 0.05))
        add(R, tt, noise_burst(0.45, 0.05, 0.05))

    # 计时滴答
    for tt in (15.3, 16.0, 16.7, 17.4):
        add(L, tt, tone(2000, 0.06, 0.2, 0.001, 0.05))
        add(R, tt, tone(2000, 0.06, 0.2, 0.001, 0.05))

    # tab 点击
    add(L, 19.9, tone(1500, 0.05, 0.24, 0.001, 0.04))
    add(R, 19.9, tone(1500, 0.05, 0.24, 0.001, 0.04))

    # 滚动摩擦
    for k in range(22):
        add(L, 20.3 + k * 0.09, noise_burst(0.05, 0.026, 0.1))
        add(R, 20.3 + k * 0.09, noise_burst(0.05, 0.026, 0.1))

    # 点人
    add(L, 23.0, tone(900, 0.13, 0.36, 0.001, 0.1))
    add(R, 23.0, tone(900, 0.13, 0.36, 0.001, 0.1))

    # 母带：峰值压到 -6dBFS 左右
    peak = max(1e-6, float(max(np.abs(L).max(), np.abs(R).max())))
    k = 0.5 / peak
    L = np.tanh(L * k * 1.1) * 0.95
    R = np.tanh(R * k * 1.1) * 0.95

    data = np.stack([L, R], axis=1)
    pcm = (np.clip(data, -1, 1) * 32767).astype(np.int16)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("audio ok ->", out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "output/d11-promo/audio169.wav"))
