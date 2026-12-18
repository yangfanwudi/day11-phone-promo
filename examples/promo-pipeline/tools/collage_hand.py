"""程序化复古拼贴手：报纸纹理 + 剪纸轮廓 + 网点阴影 + 套色偏移。

不依赖任何外部素材。返回 (RGBA sprite, tip 锚点)；tip 是手指落点。
坐标归一化，画布 1600×1600，默认手从右下伸入、食指向左上。
"""

from __future__ import annotations

import argparse
import functools
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    from scipy import ndimage
except Exception:  # 保底：没有 scipy 时只做阈值
    ndimage = None

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "output/d11-promo/gen"
MASK_DIR = ROOT / "output/d11-promo/hand_masks"

S = 1600
TIP = (int(0.12 * S), int(0.12 * S))

PAPER = (214, 206, 188)       # 报纸底（压深，和屏幕拉开）
PAPER_HI = (246, 241, 226)    # 剪纸边
INK = (20, 20, 19)
ORANGE = (240, 114, 75)

FONT_SERIF = r"C:\Windows\Fonts\Source Han Serif SC Heavy (TrueType).ttf"
FONT_LTYPE = r"C:\Windows\Fonts\LTYPE.TTF"
FONT_SONG = r"C:\Windows\Fonts\simsun.ttc"


# ---------------------------------------------------------------- 形状
def _strip(d, pts, widths):
    """沿中线画一条两端收窄的条带，末端圆头：手指/前臂共用。"""
    pts = [np.array(p, dtype=np.float32) for p in pts]
    ws = [w / 2.0 for w in widths]
    left, right = [], []
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        n = np.array([-t[1], t[0]], dtype=np.float32)
        n /= max(1e-6, float(np.linalg.norm(n)))
        left.append((p + n * ws[i]) * 1.0)
        right.append((p - n * ws[i]) * 1.0)
    poly = left + right[::-1]
    d.polygon([(float(x), float(y)) for x, y in poly], fill=255)
    for p, w in ((pts[-1], ws[-1]), (pts[0], ws[0])):
        d.ellipse([p[0] - w, p[1] - w, p[0] + w, p[1] + w], fill=255)


def _shape_mask(pose: str) -> Image.Image:
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    P = lambda x, y: (x * S, y * S)

    # 前臂：伸到画外
    _strip(d, [P(0.33, 0.83), P(0.50, 0.92), P(0.70, 1.08)],
           [0.205 * S, 0.212 * S, 0.220 * S])

    # 手掌：窄一些、长一些
    palm = [P(0.22, 0.46), P(0.36, 0.48), P(0.44, 0.54), P(0.47, 0.63),
            P(0.45, 0.74), P(0.39, 0.84), P(0.30, 0.88), P(0.22, 0.83),
            P(0.18, 0.74), P(0.18, 0.63), P(0.21, 0.54), P(0.15, 0.52),
            P(0.16, 0.47)]
    d.polygon(palm, fill=255)

    # 食指：沿指骨中线，向上收窄
    _strip(d, [P(0.30, 0.49), P(0.25, 0.35), P(0.21, 0.22), P(0.18, 0.13)],
           [0.076 * S, 0.066 * S, 0.053 * S, 0.043 * S])

    # 中指：drag 伸直；press 蜷到掌侧
    if pose == "drag":
        _strip(d, [P(0.38, 0.51), P(0.34, 0.37), P(0.31, 0.25), P(0.29, 0.18)],
               [0.073 * S, 0.063 * S, 0.051 * S, 0.043 * S])
    else:
        _strip(d, [P(0.38, 0.53), P(0.46, 0.59), P(0.44, 0.67)],
               [0.076 * S, 0.063 * S, 0.050 * S])

    # 无名指 / 小指：蜷成掌侧的三个圆弧
    _strip(d, [P(0.43, 0.59), P(0.51, 0.64), P(0.49, 0.71)],
           [0.069 * S, 0.059 * S, 0.048 * S])
    _strip(d, [P(0.47, 0.67), P(0.54, 0.71), P(0.52, 0.77)],
           [0.059 * S, 0.051 * S, 0.043 * S])

    # 拇指：从掌左侧伸出
    _strip(d, [P(0.23, 0.56), P(0.15, 0.51), P(0.09, 0.46)],
           [0.092 * S, 0.080 * S, 0.066 * S])

    mask = mask.filter(ImageFilter.GaussianBlur(2.0))
    m = np.asarray(mask, dtype=np.float32) / 255.0
    rng = np.random.default_rng(7 if pose == "drag" else 11)
    n = rng.normal(0, 1, (S // 18, S // 18)).astype(np.float32)
    n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min() + 1e-6) * 255)
                                 .astype(np.uint8)).resize((S, S), Image.BICUBIC),
                 dtype=np.float32) / 255.0
    m = (m + (n - 0.5) * 0.10 > 0.5).astype(np.float32)
    return Image.fromarray((m * 255).astype(np.uint8), "L")


# ---------------------------------------------------------------- 报纸纹理
@functools.lru_cache(maxsize=2)
def _newsprint(seed: int = 3) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = np.array(PAPER, dtype=np.float32)
    n = rng.normal(0, 1, (S // 4, S // 4)).astype(np.float32)
    n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min() + 1e-6) * 255)
                                 .astype(np.uint8)).resize((S, S), Image.BICUBIC),
                 dtype=np.float32)
    arr = base[None, None, :] + (n[..., None] - 128) * 0.045
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

    text = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(text)
    ink = (70, 64, 55, 165)
    # 假文字栏：3 栏，2px 短横线
    for col in range(3):
        x0 = 120 + col * 520
        y = 40 + int(rng.uniform(0, 20))
        while y < S - 30:
            x = x0 + int(rng.uniform(0, 24))
            ln = int(rng.uniform(20, 110))
            d.line([(x, y), (x + ln, y)], fill=ink, width=2)
            if rng.random() < 0.10:
                y += 16
            y += 7
    # 一条粗标题
    try:
        f = ImageFont.truetype(FONT_LTYPE, 128)
    except Exception:
        f = ImageFont.truetype(FONT_SONG, 128)
    head = Image.new("RGBA", (760, 180), (0, 0, 0, 0))
    ImageDraw.Draw(head).text((4, 0), "TEL.", font=f, fill=(40, 38, 34, 210))
    head = head.rotate(-5, expand=True, resample=Image.BICUBIC)
    text.alpha_composite(head, (760, 520))
    # 一小块中文报头
    try:
        f2 = ImageFont.truetype(FONT_SERIF, 118)
    except Exception:
        f2 = ImageFont.truetype(FONT_SONG, 96)
    head2 = Image.new("RGBA", (420, 140), (0, 0, 0, 0))
    ImageDraw.Draw(head2).text((0, 0), "电话", font=f2, fill=(36, 34, 30, 190))
    head2 = head2.rotate(2, expand=True, resample=Image.BICUBIC)
    text.alpha_composite(head2, (420, 760))

    # 半调“照片”块
    ph = 300
    yy, xx = np.mgrid[0:ph, 0:ph].astype(np.float32)
    r = np.sqrt((xx - ph / 2) ** 2 + (yy - ph / 2) ** 2) / (ph / 2)
    tone = np.clip(1 - r, 0, 1) ** 1.4
    pitch = 5.0
    pat = 0.5 + 0.25 * (np.cos(2 * np.pi * (xx + yy) / pitch)
                        + np.cos(2 * np.pi * (xx - yy) / pitch))
    a = (tone * pat * 150).astype(np.uint8)
    photo = Image.new("RGBA", (ph, ph), (30, 28, 25, 255))
    photo.putalpha(Image.fromarray(a, "L"))
    text.alpha_composite(photo, (900, 930))

    # 纤维
    fib = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fib)
    for _ in range(420):
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        ln = rng.uniform(1, 6)
        ang = rng.uniform(0, math.pi)
        fd.line([(x, y), (x + math.cos(ang) * ln, y + math.sin(ang) * ln)],
                fill=(80, 74, 64, int(rng.uniform(10, 28))), width=1)

    im = im.convert("RGBA")
    im.alpha_composite(text)
    im.alpha_composite(fib)
    return im


def _halftone_shade(alpha_mask: Image.Image, strength=0.34) -> Image.Image:
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    light = 0.70 + 0.30 * (1 - (0.60 * x + 0.40 * y))
    dark = np.clip(1 - light, 0, 1) ** 1.35
    pitch = 6.0
    pat = 0.5 + 0.25 * (np.cos(2 * np.pi * (x * S + y * S) / pitch)
                        + np.cos(2 * np.pi * (x * S - y * S) / pitch))
    a = (strength * dark * pat * 255).astype(np.uint8)
    lay = Image.new("RGBA", (S, S), INK + (255,))
    lay.putalpha(Image.fromarray(a, "L"))
    lay.putalpha(Image.fromarray((np.asarray(lay.getchannel("A"), np.float32)
                                  * np.asarray(alpha_mask, np.float32) / 255.0)
                                 .astype(np.uint8), "L"))
    return lay


# ---------------------------------------------------------------- 组装
def _roughen(mask: Image.Image, seed: int = 5) -> Image.Image:
    m = np.asarray(mask, dtype=np.float32) / 255.0
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (S // 18, S // 18)).astype(np.float32)
    n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min() + 1e-6) * 255)
                                 .astype(np.uint8)).resize((S, S), Image.BICUBIC),
                 dtype=np.float32) / 255.0
    m = (m + (n - 0.5) * 0.14 > 0.5).astype(np.float32)
    return Image.fromarray((m * 255).astype(np.uint8), "L")


def _load_mask(pose: str) -> Image.Image:
    p = MASK_DIR / f"{pose}.png"
    if p.exists():
        return _roughen(Image.open(p).convert("L"), 5 if pose == "press" else 9)
    return _shape_mask(pose)


def mask_from_silhouette(src: Path, dst: Path, target_h: int = 1450) -> dict:
    """黑手白底 → 1600 画布 alpha mask；尖端放 (192,192)，手腕补到画外。"""
    im = Image.open(src).convert("L")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    m = arr < 0.5

    if ndimage is not None:
        lab, n = ndimage.label(m)
        if n > 1:
            sizes = np.bincount(lab.ravel())
            sizes[0] = 0
            m = lab == int(sizes.argmax())
        m = ndimage.binary_closing(m, iterations=2)
        m = ndimage.binary_fill_holes(m)
        m = ndimage.gaussian_filter(m.astype(np.float32), 1.2) > 0.5
    else:
        m = np.array(Image.fromarray((m * 255).astype(np.uint8))
                     .filter(ImageFilter.MaxFilter(3))) > 127

    ys, xs = np.where(m)
    if len(xs) == 0:
        raise RuntimeError("empty silhouette: " + str(src))
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = m[y0:y1, x0:x1]
    h = crop.shape[0]
    scale = target_h / max(1, h)
    w = max(1, int(round(crop.shape[1] * scale)))
    crop_im = Image.fromarray((crop * 255).astype(np.uint8), "L")
    crop_im = crop_im.resize((w, target_h), Image.LANCZOS)
    crop_im = crop_im.point(lambda v: 255 if v > 127 else 0)

    ca = np.asarray(crop_im) > 127
    cys, cxs = np.where(ca)
    tip_i = int(np.argmin(cxs + cys))
    tip_x, tip_y = int(cxs[tip_i]), int(cys[tip_i])

    canvas = Image.new("L", (S, S), 0)
    canvas.paste(crop_im, (TIP[0] - tip_x, TIP[1] - tip_y))

    # 手腕补到画布外：取右下极值点，向前臂方向补一条锥形
    a = np.asarray(canvas) > 127
    ays, axs = np.where(a)
    wi = int(np.argmax(axs + ays))
    wx, wy = float(axs[wi]), float(ays[wi])
    d = ImageDraw.Draw(canvas)
    _strip(d, [(wx, wy), (S * 1.06, S * 1.06)], [0.185 * S, 0.205 * S])

    canvas.save(dst, "PNG")
    return {"file": dst.name, "src": src.name, "tip": list(TIP),
            "size": [S, S], "wrist": [int(wx), int(wy)]}


def build_masks(press_raw: str, drag_raw: str) -> int:
    MASK_DIR.mkdir(parents=True, exist_ok=True)
    meta = {}
    for pose, raw in (("press", press_raw), ("drag", drag_raw)):
        src = Path(raw)
        if not src.is_absolute():
            src = ROOT / src
        if not src.exists():
            print("missing raw:", src)
            continue
        dst = MASK_DIR / f"{pose}.png"
        meta[pose] = mask_from_silhouette(src, dst)
        print(f"[mask] {pose} <- {src.name} -> {dst}  tip={meta[pose]['tip']}")
    if meta:
        (MASK_DIR / "hand_masks.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    hand_sprite.cache_clear()
    return 0 if meta else 1


@functools.lru_cache(maxsize=8)
def hand_sprite(pose: str = "press", mirrored: bool = False, seed: int = 3):
    mask = _load_mask(pose)
    rim = mask.filter(ImageFilter.MaxFilter(11))

    # 投影：硬 + 软
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh.paste((18, 18, 16, 100), (0, 0), mask)
    sh = sh.filter(ImageFilter.GaussianBlur(3))
    shadow.alpha_composite(sh, (16, 22))
    soft = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    soft.paste((18, 18, 16, 80), (0, 0), mask)
    soft = soft.filter(ImageFilter.GaussianBlur(28))
    shadow.alpha_composite(soft, (34, 48))

    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.alpha_composite(shadow)

    # 米白剪纸边
    cream = Image.new("RGBA", (S, S), PAPER_HI + (255,))
    cream.putalpha(rim)
    out.alpha_composite(cream)

    # 橙色套色偏移（落在纸边一侧）
    orn = Image.new("RGBA", (S, S), ORANGE + (255,))
    orn.putalpha(rim.point(lambda v: int(v * 46 / 255)))
    out.alpha_composite(orn, (-4, 5))

    # 报纸手
    paper = _newsprint(seed).copy()
    paper.putalpha(mask)
    out.alpha_composite(paper)

    # 网点阴影
    out.alpha_composite(_halftone_shade(mask, 0.36))

    # 下缘一条墨线，像剪纸的厚度
    edge = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    edge.paste((20, 19, 18, 70), (0, 0), mask)
    edge = edge.filter(ImageFilter.GaussianBlur(1.2))
    low = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    low.alpha_composite(edge, (3, 5))
    low.putalpha(Image.composite(low.getchannel("A"),
                                 Image.new("L", (S, S), 0), mask))
    out.alpha_composite(low)

    tip = TIP
    if mirrored:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
        tip = (S - tip[0], tip[1])
        # 镜像后阴影方向不对，但剪纸投影可以接受
    return out, tip


def hand_shadow(sprite: Image.Image, dx=18, dy=26, blur=22, alpha=70):
    sh = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    sh.paste((18, 18, 16, alpha), (0, 0), sprite.getchannel("A"))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    lay = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    lay.alpha_composite(sh, (dx, dy))
    return lay


# ---------------------------------------------------------------- 自检 / 静帧
def _sheet(dst: str):
    bg = Image.new("RGB", (1920, 1080), (228, 225, 216))
    d = ImageDraw.Draw(bg)
    for i in range(6):
        d.line([(0, i * 200), (1920, i * 200)], fill=(210, 206, 196), width=1)
    for pose, mirror, x, y, scale in [
        ("press", False, 300, 220, 0.50),
        ("drag", False, 820, 220, 0.50),
        ("press", True, 1360, 220, 0.50),
    ]:
        sp, tip = hand_sprite(pose, mirror)
        w = int(sp.width * scale)
        h = int(sp.height * scale)
        sp = sp.resize((w, h), Image.LANCZOS)
        tip = (int(tip[0] * scale), int(tip[1] * scale))
        bg_rgba = bg.convert("RGBA")
        bg_rgba.alpha_composite(sp, (x - tip[0], y - tip[1]))
        bg = bg_rgba.convert("RGB")
        d = ImageDraw.Draw(bg)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(240, 114, 75))
    bg.save(dst, "PNG")
    print("hand sheet ->", dst)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-masks", action="store_true")
    ap.add_argument("--press-raw", default="output/d11-promo/gen/hand-raw-p2-press-01.png")
    ap.add_argument("--drag-raw", default="output/d11-promo/gen/hand-raw-d1-drag-02.png")
    ap.add_argument("--sheet", default="output/d11-promo/stills169v6/hand-sheet-1.png")
    args = ap.parse_args()
    if args.build_masks:
        raise SystemExit(build_masks(args.press_raw, args.drag_raw))
    _sheet(args.sheet)
