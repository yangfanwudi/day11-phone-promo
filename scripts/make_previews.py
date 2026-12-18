#!/usr/bin/env python3
"""从渲染好的 frames 目录抽 15 张 previews 静帧（1280×720）。

用法：
    python make_previews.py --frames ../frames169v6 --out ../previews --fps 24

默认时间表对应 v6 35s / 24fps 的 15 个关键点。换项目时改 ITEMS /
FPS 即可；只读取源帧，不修改 frames。
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

# (秒, 文件名)
ITEMS = [
    (0.80, "01-点-0.8s.png"),
    (2.00, "02-点变1-2.0s.png"),
    (3.60, "03-号码-3.6s.png"),
    (5.60, "04-按压-5.6s.png"),
    (6.70, "05-hero特写-6.7s.png"),
    (9.60, "06-手机-9.6s.png"),
    (11.30, "07-手拨轮-11.3s.png"),
    (12.95, "08-手按胶囊-12.95s.png"),
    (14.00, "09-通话-14.0s.png"),
    (17.00, "10-计时-17.0s.png"),
    (20.60, "11-挂断特写-20.6s.png"),
    (26.90, "12-通讯录-26.9s.png"),
    (27.90, "13-顾言特写-27.9s.png"),
    (30.50, "14-四屏-30.5s.png"),
    (33.80, "15-尾卡-33.8s.png"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", required=True, help="frames 目录（0001.png 起）")
    ap.add_argument("--out", required=True, help="previews 输出目录")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--size", default="1280x720")
    args = ap.parse_args()

    frames = Path(args.frames)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    w, h = (int(x) for x in args.size.lower().split("x"))

    ok = 0
    for t, name in ITEMS:
        idx = int(round(t * args.fps)) + 1  # 0001.png = t=0
        src = frames / f"{idx:04d}.png"
        if not src.exists():
            print("missing:", src)
            continue
        im = Image.open(src).convert("RGB")
        if im.size != (w, h):
            im = im.resize((w, h), Image.LANCZOS)
        im.save(out / name, "PNG", optimize=True)
        ok += 1
    print(f"previews: {ok}/{len(ITEMS)} -> {out}")
    return 0 if ok == len(ITEMS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
