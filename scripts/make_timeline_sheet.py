#!/usr/bin/env python3
"""把一支 mp4 抽成等间隔 contact sheet（默认 1.5s / 5×6），用来读剪辑结构。

用法：
    python make_timeline_sheet.py --video 成品（有背景音乐）.mp4 --out ../assets/重剪版-时间轴-1.5s.png

依赖：opencv-python（只在这个 helper 里用；主渲染管线不需要）。
不修改视频；只写出一张 PNG。
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--step", type=float, default=1.5)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--rows", type=int, default=6)
    ap.add_argument("--tw", type=int, default=320)
    ap.add_argument("--th", type=int, default=180)
    ap.add_argument("--font", default=r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
    args = ap.parse_args()

    cap = cv2.VideoCapture(str(args.video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    dur = n / max(1.0, fps)
    print(f"fps={fps:.2f} frames={n} dur={dur:.2f}s")

    pad, head = 12, 24
    canvas = Image.new(
        "RGB",
        (args.cols * args.tw + (args.cols + 1) * pad,
         args.rows * (args.th + head) + (args.rows + 1) * pad),
        (28, 28, 30),
    )
    d = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(args.font, 16)

    for i in range(args.cols * args.rows):
        t = min(dur - 0.05, i * args.step)
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            continue
        im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).resize(
            (args.tw, args.th), Image.LANCZOS
        )
        x = pad + (i % args.cols) * (args.tw + pad)
        y = pad + (i // args.cols) * (args.th + head + pad)
        canvas.paste(im, (x, y + head))
        d.text((x + 2, y + 3), f"{t:.1f}s", fill=(235, 235, 232), font=font)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    print("saved", out, canvas.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
