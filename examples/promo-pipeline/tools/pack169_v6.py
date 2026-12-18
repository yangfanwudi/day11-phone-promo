"""DAY11 宣传片 v6（16:9）打包：MP4 + 横版预告 GIF + 分镜"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
FFMPEG = r"C:\Users\Zhong Xin\AppData\Local\Programs\Python\Python310\Scripts\ffmpeg.exe"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT))
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({r.returncode}):\n{r.stderr[-1200:]}")


def build_mp4(frames: Path, audio: Path, dst: Path, fps: int, crf: int):
    rel = lambda p: p.relative_to(ROOT).as_posix()
    cmd = [
        FFMPEG, "-y", "-loglevel", "error",
        "-framerate", str(fps), "-start_number", "1", "-i", rel(frames / "%04d.png"),
        "-i", rel(audio),
        "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-strict", "-2",
        "-shortest", "-movflags", "+faststart", rel(dst),
    ]
    run(cmd)


def build_gif(frames: Path, dst: Path, t0: float, t1: float, fps: int, w: int, colors: int) -> dict:
    files = sorted(frames.glob("[0-9]*.png"))
    a = max(0, int(round(t0 * fps)))
    b = min(len(files) - 1, int(round(t1 * fps)))
    sel = files[a:b]
    h = int(round(w * 1080 / 1920))
    picks = [sel[int(round(i * (len(sel) - 1) / 7))] for i in range(8)]
    tw, th = w // 4, h // 4
    mosaic = Image.new("RGB", (tw * 4, th * 2), (255, 255, 255))
    for i, p in enumerate(picks):
        mosaic.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), ((i % 4) * tw, (i // 4) * th))
    pal = mosaic.quantize(colors=colors, method=Image.MEDIANCUT)
    out = []
    for p in sel:
        out.append(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS).quantize(palette=pal, dither=Image.NONE))
    durations = [50 if i % 6 == 0 else 40 for i in range(len(out))]
    out[0].save(dst, save_all=True, append_images=out[1:], duration=durations, loop=0, optimize=True, disposal=2)
    return {"frames": len(out), "ms": sum(durations), "mb": round(dst.stat().st_size / 1e6, 2)}


def build_storyboard(frames: Path, dst: Path, fps: int, times):
    files = sorted(frames.glob("[0-9]*.png"))
    cols = 4
    rows = (len(times) + cols - 1) // cols
    tw, th = 448, 252
    pad, head = 18, 30
    canvas = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + head) + (rows + 1) * pad), (28, 28, 30))
    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(r"C:\Windows\Fonts\NotoSansSC-VF.ttf", 17)
    for i, t in enumerate(times):
        idx = min(len(files) - 1, int(round(t * fps)) - 1)
        im = Image.open(files[idx]).convert("RGB").resize((tw, th), Image.LANCZOS)
        x = pad + (i % cols) * (tw + pad)
        y = pad + (i // cols) * (th + head + pad)
        canvas.paste(im, (x, y + head))
        d.text((x + 2, y + 6), f"{t:.1f}s", fill=(230, 230, 228), font=f)
    canvas.save(dst, "PNG", optimize=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="output/d11-promo/frames169v6")
    ap.add_argument("--audio", default="output/d11-promo/audio169v6.wav")
    ap.add_argument("--outdir", default="output/d11-promo")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--skip-mp4", action="store_true")
    ap.add_argument("--skip-gif", action="store_true")
    args = ap.parse_args()

    frames = ROOT / args.frames
    outdir = ROOT / args.outdir
    print(f"[pack169] {len(list(frames.glob('[0-9]*.png')))} frames", flush=True)

    if not args.skip_mp4:
        mp4 = outdir / "DAY11-电话-宣传片v6-1920x1080.mp4"
        build_mp4(frames, ROOT / args.audio, mp4, args.fps, args.crf)
        print(f"[pack169] mp4 ok  {mp4.stat().st_size/1e6:.1f} MB", flush=True)

    if not args.skip_gif:
        gif = outdir / "DAY11-电话-预告6s-16x9.gif"
        info = build_gif(frames, gif, 9.2, 14.0, args.fps, 560, 34)
        print(f"[pack169] gif ok  {info}", flush=True)

    board = outdir / "storyboard-v6.png"
    build_storyboard(frames, board, args.fps, [0.8, 2.2, 3.8, 5.6, 6.7, 8.4, 10.2, 11.2, 12.8, 14.6, 17.0, 20.6, 22.0, 27.9, 30.5, 33.8])
    print(f"[pack169] storyboard ok  {board}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
