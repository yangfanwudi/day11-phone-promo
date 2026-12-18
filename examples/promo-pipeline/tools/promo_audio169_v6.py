"""DAY11 · 电话 · v6 音效 —— 35.0s / 44.1kHz / 16bit 立体声。

无配乐；只有交互音效 + 极轻磁带底噪。事件时间全部来自 promo_timeline_v6。
"""

from __future__ import annotations

import sys
import wave

import numpy as np

import promo_audio169 as a
import promo_timeline_v6 as tl

SR = a.SR
DUR = tl.DUR
N = int(round(SR * DUR))


def click(t, gain=1.0, low=155.0, hi=1600.0, pan=0.0):
    """鼠标/手指的单击：高频 tick + 低频 thump + 一点点噪声。"""
    s1 = a.tone(hi, 0.045, 0.28 * gain, 0.001, 0.04)
    s2 = a.tone(low, 0.30, 0.46 * gain, 0.002, 0.28)
    n = a.noise_burst(0.05, 0.10 * gain, 0.25)
    m = max(len(s1), len(s2))
    s = np.zeros(m, dtype=np.float32)
    s[:len(s1)] += s1
    s[:len(s2)] += s2
    s[:len(n)] += n
    a.add(L, t, s, 1.0)
    a.add(R, t + 0.002 + pan, s, 1.0)


def paper(t, gain=0.05, dur=0.32, pan=0.0):
    n = a.noise_burst(dur, gain, 0.10)
    a.add(L, t, n, 1.0)
    a.add(R, t + 0.003 + pan, n, 1.0)


def whoosh(t, gain=1.0):
    a.add(L, t, a.noise_burst(0.45, 0.05 * gain, 0.05))
    a.add(R, t + 0.004, a.noise_burst(0.45, 0.05 * gain, 0.05))


def detent(t, gain=1.0, pan=0.0):
    s = a.tone(2100, 0.035, 0.16 * gain, 0.001, 0.025)
    n = a.noise_burst(0.022, 0.05 * gain, 0.4)
    a.add(L, t, s, 1.0)
    a.add(R, t + 0.002 + pan, s, 1.0)
    a.add(L, t, n, 1.0)
    a.add(R, t + 0.002 + pan, n, 1.0)


L = np.zeros(N, dtype=np.float32)
R = np.zeros(N, dtype=np.float32)

# 极轻磁带底噪
rng = np.random.default_rng(5)
hiss = rng.normal(0, 1, N).astype(np.float32) * 0.0022
fade = np.minimum(1, np.arange(N) / (1.2 * SR)) * \
    np.minimum(1, (N - np.arange(N)) / (1.6 * SR))
L += hiss * fade
R += np.roll(hiss, 97) * fade

# 数字落位（1.9–3.4）
for i in range(12):
    tt = 1.9 + i * (1.5 * 0.85) / 11
    s = a.tone(1180 + 40 * (i % 3), 0.08, 0.28, 0.001, 0.05)
    nb = a.noise_burst(0.03, 0.08)
    s[:len(nb)] += nb
    a.add(L, tt, s, 0.5)
    a.add(R, tt, s, 0.5)

# 光标特写①：hero 胶囊
click(6.60, 1.0, 150.0, 1700.0)

# 手 A：入画 / 轮子 4 个 detent / 出画
paper(10.60, 0.050, 0.32)
for i, tt in enumerate((11.00, 11.15, 11.30, 11.45)):
    detent(tt, 0.85)
paper(11.66, 0.036, 0.28)

# 手 B：入画 / 按下 / 出画
paper(11.90, 0.050, 0.32)
click(12.70, 1.0, 150.0, 1500.0)
paper(13.06, 0.036, 0.26)

# 通话屏升起
whoosh(13.35)

# 计时滴答
for tt in (16.00, 16.70, 17.40, 18.10):
    a.add(L, tt, a.tone(2000, 0.06, 0.2, 0.001, 0.05))
    a.add(R, tt, a.tone(2000, 0.06, 0.2, 0.001, 0.05))

# 挂断特写
click(20.50, 0.95, 150.0, 1600.0)
whoosh(21.50)

# 通讯录：tab / 推屏 / 滚动
a.add(L, 22.60, a.tone(1500, 0.05, 0.24, 0.001, 0.04))
a.add(R, 22.60, a.tone(1500, 0.05, 0.24, 0.001, 0.04))
whoosh(22.85)
for k in range(22):
    tt = 23.60 + k * 0.10
    if tt < 25.80:
        a.add(L, tt, a.noise_burst(0.05, 0.026, 0.10))
        a.add(R, tt, a.noise_burst(0.05, 0.026, 0.10))

# 点顾言
click(27.80, 0.95, 150.0, 1500.0)

# 通话屏升起 / 四屏
whoosh(28.75)
whoosh(29.90)

# 母带：峰值压到 -6dBFS
peak = max(1e-6, float(max(np.abs(L).max(), np.abs(R).max())))
k = 0.5 / peak
L = np.tanh(L * k * 1.1) * 0.95
R = np.tanh(R * k * 1.1) * 0.95
data = np.stack([L, R], axis=1)
pcm = (np.clip(data, -1, 1) * 32767).astype(np.int16)


def main(out_path: str) -> int:
    with wave.open(out_path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("audio v6 ok ->", out_path, f"{DUR:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "output/d11-promo/audio169v6.wav"))
