"""DAY11 · 电话 · 宣传片 v5 —— 1920×1080 / 30s

相对竖版 v4：
1. 画幅改 16:9，叙事重新排布（号码横贯画面、按压横排、四屏一排）
2. 中文改「程序化点阵」：宋体 16px 转 1-bit，再逐点放大，像针式打印机
3. 界面装进深石墨样机框（机身/侧键/灵动岛/玻璃高光）
4. 每个段落镜头都在缓慢推近，纸面有光扫
"""

from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parent.parent
L = ROOT / "output/d11-promo/layers"
SRC = ROOT / "output/d09-四屏/layers2"

W, H = 1920, 1080
FPS = 24
DUR = 30.0

PAPER = (239, 237, 231)
PAPER_DARK = (228, 225, 216)
INK = (20, 20, 19)
MUTED = (110, 108, 102)
BODY_TOP = (48, 48, 45)
BODY_BOT = (22, 22, 21)

FONT_SONG = r"C:\Windows\Fonts\simsun.ttc"

T_MATRIX = (1.2, 2.4)
T_PRESS = (5.6, 9.2)
T_OPEN = (9.2, 12.2)
T_CALLPRESS = (12.2, 14.8)
T_TALK = (14.8, 18.0)
T_ENDPRESS = (18.0, 19.6)
T_CONTACTS = (19.6, 24.8)
T_FOUR = (24.8, 27.6)
T_END = (27.6, 30.0)

ACTS = [0.0, T_PRESS[0], T_OPEN[0], T_CALLPRESS[0], T_TALK[0], T_ENDPRESS[0],
        T_CONTACTS[0], T_FOUR[0], T_END[0], DUR]

CELL = 26.0
GAP = CELL * 1.9
NUM = "147 9704 0414"
SCREEN_SH = 930


# ---------------- 基础
def seg(t, a, b):
    return 0.0 if b <= a else max(0.0, min(1.0, (t - a) / (b - a)))


def ease_out(p):
    p = max(0.0, min(1.0, p))
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)


def ease_io(p):
    p = max(0.0, min(1.0, p))
    return 0.5 - 0.5 * math.cos(math.pi * p)


def smoother(p):
    p = max(0.0, min(1.0, p))
    return p * p * p * (p * (p * 6 - 15) + 10)


def load(p: Path, size=None):
    im = Image.open(p).convert("RGBA")
    return im.resize(size, Image.LANCZOS) if size else im


@functools.lru_cache(maxsize=4)
def paper() -> Image.Image:
    top = np.array(PAPER, dtype=np.float32)
    bot = np.array(PAPER_DARK, dtype=np.float32)
    ramp = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    arr = (top[None, None, :] * (1 - ramp) + bot[None, None, :] * ramp).astype(np.uint8)
    arr = np.repeat(arr, W, axis=1)
    im = Image.fromarray(arr, "RGB")
    n = np.random.default_rng(7).normal(0, 1, (H // 3, W // 3)).astype(np.float32)
    n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min() + 1e-6) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), dtype=np.float32)
    a = np.asarray(im, dtype=np.float32) * 0.99 + (n[..., None] - 128) * 0.022
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def light_sweep(im, t):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx + 0.55 * yy) / (W + 0.55 * H)
    band = ((t / 9.0) % 1.0) * 1.5 - 0.25
    amp = np.exp(-((u - band) / 0.16) ** 2).astype(np.float32) * 0.045
    arr = np.asarray(im, dtype=np.float32)
    arr = arr + (255 - arr) * amp[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), im.mode)


def vignette(im, strength=0.13):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    mask = np.clip(1 - strength * (r ** 2.2), 0, 1)[..., None]
    return Image.fromarray(np.clip(np.asarray(im, dtype=np.float32) * mask, 0, 255).astype(np.uint8), "RGB")


_G = []


def grain(im, amount=0.024, seed=0):
    if not _G or _G[0].size != (W, H):
        rng = np.random.default_rng(11)
        _G.clear()
        for _ in range(4):
            n = rng.normal(0, 1, (H, W)).astype(np.float32)
            _G.append(Image.fromarray(np.clip(128 + n * 26, 0, 255).astype(np.uint8), "L"))
    g = np.asarray(_G[seed % len(_G)], dtype=np.float32) - 128
    arr = np.asarray(im, dtype=np.float32) + g[..., None] * (amount * 255 / 26)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def shadowed(im, box, radius=40, blur=30, alpha=0.25, dy=24):
    x0, y0, x1, y1 = [int(v) for v in box]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([x0, y0 + dy, x1, y1 + dy], radius=radius, fill=(20, 20, 18, int(255 * alpha)))
    lay = lay.filter(ImageFilter.GaussianBlur(blur))
    im.alpha_composite(lay)


def paste_rounded(im, sprite, box, radius=48):
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    sp = sprite.resize((w, h), Image.LANCZOS)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    sp.putalpha(Image.composite(sp.getchannel("A"), Image.new("L", (w, h), 0), m))
    im.alpha_composite(sp, (x0, y0))


def paste_cover(im, sprite, box, radius=48):
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    sw, sh = sprite.size
    s = max(w / sw, h / sh)
    cw, ch = w / s, h / s
    l, t = (sw - cw) / 2, (sh - ch) / 2
    sp = sprite.crop((int(l), int(t), int(l + cw), int(t + ch))).resize((w, h), Image.LANCZOS)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    sp.putalpha(Image.composite(sp.getchannel("A"), Image.new("L", (w, h), 0), m))
    im.alpha_composite(sp, (x0, y0))


def clip_layer(lay, box, radius):
    x0, y0, x1, y1 = [int(v) for v in box]
    m = Image.new("L", lay.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=255)
    lay.putalpha(Image.composite(lay.getchannel("A"), Image.new("L", lay.size, 0), m))
    return lay


# ---------------- 点阵数字
DIGITS = {
    "0": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    " ": ["00000"] * 7,
}


def draw_cells(rows, x, y, cell, a):
    r = cell * 0.34
    for ry, row in enumerate(rows):
        for rx, bit in enumerate(row):
            if bit != "1":
                continue
            yield (x + rx * cell, y + ry * cell, cell - 1.9, r, INK + (int(255 * a),))


def number_layout(text, cell, gap_ch):
    return len(text) * 5 * cell + (len(text) - 1) * gap_ch


def draw_number(im, text, cx, cy, cell, alpha=1.0, progress=1.0, gap_ch=None):
    gap_ch = cell * 1.9 if gap_ch is None else gap_ch
    total = number_layout(text, cell, gap_ch)
    x0 = cx - total / 2
    y0 = cy - 3.5 * cell
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    shown = progress * len(text)
    for i, ch in enumerate(text):
        p = min(1.0, max(0.0, shown - i))
        if p <= 0:
            continue
        s = 1.0 + 0.16 * (1 - ease_out(p))
        gx = x0 + i * (5 * cell + gap_ch)
        for (dx, dy, w_, r_, fill_a) in draw_cells(DIGITS[ch], gx, y0, cell * s, min(1.0, p * 3)):
            d.rounded_rectangle([dx, dy, dx + w_, dy + w_], radius=r_ * s, fill=fill_a)
    if alpha < 1:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    im.alpha_composite(layer)
    return total


# ---------------- 程序化点阵字
@functools.lru_cache(maxsize=96)
def _bitmap(text, px=20):
    f = ImageFont.truetype(FONT_SONG, px)
    tmp = Image.new("L", (px * (len(text) + 3), px * 3), 0)
    ImageDraw.Draw(tmp).text((px // 2, px // 2), text, font=f, fill=255)
    bb = tmp.getbbox()
    return tmp.crop(bb) if bb else Image.new("L", (1, 1), 0)


@functools.lru_cache(maxsize=96)
def dot_sprite(text, px=20, k=4, color=INK):
    bm = _bitmap(text, px)
    lay = Image.new("RGBA", (int(bm.width * k) + 2, int(bm.height * k) + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = max(0.65, k * 0.45)
    for j in range(bm.height):
        for i in range(bm.width):
            if bm.getpixel((i, j)) > 105:
                cx = i * k + k / 2
                cy = j * k + k / 2
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (255,))
    return lay


def dot_text(im, text, xy, px=20, k=4, color=INK, alpha=1.0, anchor="lt"):
    sp = dot_sprite(text, px, k, color)
    x, y = xy
    if anchor == "ct":
        x -= sp.width / 2
    elif anchor == "rt":
        x -= sp.width
    if alpha < 1:
        lay = sp.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
        im.alpha_composite(lay, (int(x), int(y)))
    else:
        im.alpha_composite(sp, (int(x), int(y)))
    return sp.size


# ---------------- 样机
def phone_geo(sh):
    """一套几何算到底：屏幕/机身/圆角同心，所有地方共用"""
    sw = int(round(sh * 808 / 1748))
    bez = int(round(sw * 0.050))
    body_r = int(round(sw * 0.195))
    screen_r = body_r - bez
    bw, bh = sw + 2 * bez, sh + 2 * bez
    return sw, sh, bez, bw, bh, body_r, screen_r


@functools.lru_cache(maxsize=6)
def phone_sprite(sh):
    """返回 (sprite, screen_rect_in_sprite, screen_radius)"""
    sw, shh, bez, bw, bh, rad, sr = phone_geo(sh)
    pad = 6
    lay = Image.new("RGBA", (bw + 2 * pad, bh + 2 * pad), (0, 0, 0, 0))
    grad = Image.new("RGB", (1, bh))
    gd = ImageDraw.Draw(grad)
    for y in range(bh):
        p = y / max(1, bh - 1)
        c = tuple(int(BODY_TOP[i] * (1 - p) + BODY_BOT[i] * p) for i in range(3))
        gd.line([(0, y), (0, y)], fill=c)
    grad = grad.resize((bw, bh))
    body = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    m = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=rad, fill=255)
    body.paste(grad, (0, 0), m)
    bd = ImageDraw.Draw(body)
    bd.rounded_rectangle([1, 1, bw - 2, bh - 2], radius=rad - 1, outline=(255, 255, 255, 40), width=2)
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=rad, outline=(0, 0, 0, 110), width=1)
    sx, sy = bez, bez
    # 屏幕底 + 胶圈（沿机身同心圆内缩）
    bd.rounded_rectangle([sx, sy, sx + sw - 1, sy + shh - 1], radius=sr, fill=(7, 7, 8, 255))
    bd.rounded_rectangle([sx - 2, sy - 2, sx + sw + 1, sy + shh + 1], radius=sr + 2, outline=(0, 0, 0, 190), width=2)
    btn = (9, 9, 8, 255)
    bd.rounded_rectangle([bw - 2, int(bh * 0.235), bw + 1, int(bh * 0.315)], radius=2, fill=btn)
    bd.rounded_rectangle([bw - 2, int(bh * 0.345), bw + 1, int(bh * 0.415)], radius=2, fill=btn)
    bd.rounded_rectangle([-2, int(bh * 0.19), 1, int(bh * 0.26)], radius=2, fill=btn)
    bd.rounded_rectangle([-2, int(bh * 0.28), 1, int(bh * 0.35)], radius=2, fill=btn)
    lay.alpha_composite(body, (pad, pad))
    return lay, (pad + sx, pad + sy, pad + sx + sw, pad + sy + shh), sr


def _island(card, rect, sr):
    sw, shh = rect[2] - rect[0], rect[3] - rect[1]
    iw, ih = int(sw * 0.22), int(shh * 0.022)
    ix = rect[0] + (sw - iw) // 2
    iy = rect[1] + int(shh * 0.012)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([ix, iy, ix + iw, iy + ih], radius=ih // 2, fill=(4, 4, 5, 255))
    d.ellipse([ix + iw - ih + 3, iy + 3, ix + iw - 3, iy + ih - 3], fill=(15, 15, 17, 255))


def phone_card(screen, sh):
    sp, rect, sr = phone_sprite(sh)
    card = sp.copy()
    sw, shh = rect[2] - rect[0], rect[3] - rect[1]
    scr = screen.resize((sw, shh), Image.LANCZOS) if screen.size != (sw, shh) else screen.copy()
    m = Image.new("L", (sw, shh), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, sw - 1, shh - 1], radius=sr, fill=255)
    scr.putalpha(Image.composite(scr.getchannel("A"), Image.new("L", (sw, shh), 0), m))
    card.alpha_composite(scr, (rect[0], rect[1]))
    _island(card, rect, sr)
    return card, rect, sr


@functools.lru_cache(maxsize=6)
def phone_overlay(sh):
    """只有机身+灵动岛、屏幕区透明：盖在已经长好的屏幕上"""
    sp, rect, sr = phone_sprite(sh)
    ov = sp.copy()
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([rect[0], rect[1], rect[2], rect[3]], radius=sr, fill=(0, 0, 0, 0))
    _island(ov, rect, sr)
    return ov


def paste_phone(im, screen, cx, cy, sh, alpha=1.0, shadow=True):
    card, rect, sr = phone_card(screen, sh)
    x = int(cx - card.width / 2)
    y = int(cy - card.height / 2)
    if shadow:
        body_box = [x + 6, y + 6, x + card.width - 6, y + card.height - 6]
        shadowed(im, body_box, radius=sr + 21, blur=34, alpha=0.24, dy=26)
    if alpha < 1:
        lay = card.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
        im.alpha_composite(lay, (x, y))
    else:
        im.alpha_composite(card, (x, y))


def device_box():
    _, rect, sr = phone_sprite(SCREEN_SH)
    sw, sh = rect[2] - rect[0], rect[3] - rect[1]
    return [960 - sw / 2, 540 - sh / 2, 960 + sw / 2, 540 + sh / 2], sr


def draw_island(im):
    box, sr = device_box()
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _island(card, [int(box[0]), int(box[1]), int(box[2]), int(box[3])], sr)
    im.alpha_composite(card)


def phone_shadow(im, alpha=0.24):
    box, sr = device_box()
    shadowed(im, [box[0] - 24, box[1] - 16, box[2] + 24, box[3] + 16], radius=sr + 22, blur=34, alpha=alpha, dy=26)


def paste_screen(im, img, box, sr, alpha=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paste_rounded(lay, img, box, sr)
    if alpha < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    im.alpha_composite(lay)


# ---------------- 列表屏
def list_screen(chrome_path, rows_path, box, scroll=0.0):
    x0, y0, x1, y1 = [int(v) for v in box]
    bw, bh = x1 - x0, y1 - y0
    k = bw / 808.0
    canvas = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    canvas.alpha_composite(load(chrome_path).resize((bw, bh), Image.LANCZOS))
    rows = load(rows_path)
    rw = max(1, int(round(720 * k)))
    rh = max(1, int(round(rows.height * k)))
    rows = rows.resize((rw, rh), Image.LANCZOS)
    vp = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    vp.alpha_composite(rows, (int(44 * k), int(822 * k - scroll * k)))
    clip = [int(44 * k), int(232 * k), int((44 + 720) * k), int((232 + 1320) * k)]
    m = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(m).rectangle(clip, fill=255)
    vp.putalpha(Image.composite(vp.getchannel("A"), Image.new("L", (bw, bh), 0), m))
    canvas.alpha_composite(vp)
    fade_p = SRC / "list_fade.png"
    if fade_p.exists():
        canvas.alpha_composite(load(fade_p).resize((bw, bh), Image.LANCZOS))
    return canvas


def touch(im, cx, cy, p, scale=1.0, clip=None, clip_r=0):
    if p <= 0 or p >= 1:
        return
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    appear = ease_out(min(1.0, p / 0.4))
    press = seg(p, 0.48, 0.72)
    fade = 1 - seg(p, 0.84, 1.0)
    r0 = 13 * scale
    hr = r0 * 2.6
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=(20, 20, 19, int(30 * appear * fade)))
    r = r0 * (1 - 0.10 * press)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 248, 242, int(240 * appear * fade)))
    for kk, a0, w in ((1.0, 190, 2.8), (0.62, 120, 2.0)):
        rr = (r0 * 1.5 + 54 * ease_out(press) * kk) * scale
        ra = int(a0 * (1 - press) * fade)
        if ra > 0:
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(250, 248, 242, ra), width=max(2, int(w * scale)))
    if clip is not None:
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([int(v) for v in clip], radius=int(clip_r), fill=255)
        lay.putalpha(Image.composite(lay.getchannel("A"), Image.new("L", im.size, 0), m))
    im.alpha_composite(lay)


# ---------------- 场景
def scene_point(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = seg(t, 0.1, 0.55)
    breathe = 1 + 0.05 * math.sin(t * math.pi * 1.1)
    cell = CELL * (0.72 + 0.28 * ease_io(seg(t, 0.0, 1.15))) * breathe
    cx, cy = 700, 540
    d.rounded_rectangle([cx - cell / 2, cy - cell / 2, cx + cell / 2, cy + cell / 2],
                        radius=cell * 0.34, fill=INK + (int(255 * min(1.0, p * 2)),))
    return im


def scene_matrix(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    total = number_layout(NUM, CELL, GAP)
    pad = 680
    wide = Image.new("RGBA", (int(total + pad * 2), H), (0, 0, 0, 0))
    d = ImageDraw.Draw(wide)
    x0 = pad
    y0 = 540 - 3.5 * CELL

    grow = seg(t, T_MATRIX[0], T_MATRIX[0] + 0.75)
    cells = [(rx, ry) for ry, row in enumerate(DIGITS["1"]) for rx, b in enumerate(row) if b == "1"]
    cells.sort(key=lambda c: ((c[0] - 2) ** 2 + (c[1] - 3) ** 2, c[1], c[0]))
    n = len(cells)
    for i, (rx, ry) in enumerate(cells):
        if i == 0:
            s, a = CELL, 1.0
        else:
            st = i / max(1, n) * 0.42
            p = seg(grow, st, min(1.0, st + 0.3))
            if p <= 0:
                continue
            s, a = CELL * (0.55 + 0.45 * ease_out(p)), p
        cx = x0 + rx * CELL + CELL / 2
        cy = y0 + ry * CELL + CELL / 2
        d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], radius=s * 0.34, fill=INK + (int(255 * a),))

    land0, land1 = 1.9, 3.4
    span = land1 - land0
    for ci in range(1, len(NUM)):
        st = land0 + (ci - 1) / (len(NUM) - 1) * (span * 0.85)
        p = seg(t, st, st + span * 0.15)
        if p <= 0:
            continue
        gx = x0 + ci * (5 * CELL + GAP)
        s = 1.0 + 0.18 * (1 - ease_out(p))
        for (dx, dy, w_, r_, fill_a) in draw_cells(DIGITS[NUM[ci]], gx, y0, CELL * s, min(1.0, p * 3)):
            d.rounded_rectangle([dx, dy, dx + w_, dy + w_], radius=r_ * s, fill=fill_a)

    q = smoother(seg(t, 2.4, 5.2))
    startx = 45
    endx = pad + total - 1780
    cx0 = startx + (endx - startx) * q
    im.alpha_composite(wide.crop((int(cx0), 0, int(cx0) + W, H)))
    return im


def _pill_crops():
    rest = load(L / "dial_full.png")
    press = load(L / "dial_callpressed.png")
    k = rest.width / 804.0
    box = (int(253 * k), int(1371 * k), int((253 + 500) * k), int((1371 + 102) * k))
    return rest.crop(box), press.crop(box)


def scene_press(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rest, press = _pill_crops()
    out = 1 - seg(t, 8.78, 9.16)

    k = ease_io(seg(t, T_PRESS[0], T_PRESS[0] + 0.7))
    cell = 20 - 3 * k
    if out > 0:
        draw_number(im, "147 9704", 680, 430, cell, alpha=out)
        draw_number(im, "0414", 680, 592, cell, alpha=out)

    cap_w = 620
    cap_h = cap_w * rest.height / rest.width
    cx, cy = 1560, 700
    press_at = T_PRESS[0] + 1.3
    held = press_at <= t < press_at + 0.5
    sh = 0.965 if held else 1.0
    box = [cx - cap_w * sh / 2, cy - cap_h * sh / 2, cx + cap_w * sh / 2, cy + cap_h * sh / 2]
    shadowed(im, box, radius=int(cap_h / 2), blur=30 if not held else 12,
             alpha=0.26 if not held else 0.10, dy=26 if not held else 3)
    paste_rounded(im, press if held else rest, box, radius=int(cap_h / 2))
    touch(im, box[0] + cap_w * 0.78, cy, seg(t, press_at - 0.6, press_at + 0.85))

    a = min(1.0, seg(t, T_PRESS[0] + 0.6, T_PRESS[0] + 1.2)) * out
    if a > 0:
        dot_text(im, "按下去，会陷", (1260, 460), px=20, k=3.6, color=INK, alpha=a)
    return im


def scene_open(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rest, _ = _pill_crops()
    dial = load(L / "dial_full.png")
    dbox, sr = device_box()
    cap_w = 620
    cap_h = cap_w * rest.height / rest.width
    start = [1560 - cap_w / 2, 700 - cap_h / 2, 1560 + cap_w / 2, 700 + cap_h / 2]
    p = ease_io(seg(t, T_OPEN[0], T_OPEN[0] + 0.9))
    box = [start[i] + (dbox[i] - start[i]) * p for i in range(4)]

    b = 1 - seg(t, T_OPEN[0] + 0.12, T_OPEN[0] + 0.34)
    if b > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        paste_cover(lay, rest, box, radius=int((box[3] - box[1]) / 2))
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * b)))
        im.alpha_composite(lay)
    a = seg(t, T_OPEN[0] + 0.18, T_OPEN[0] + 0.46)
    if a > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rad = int((box[3] - box[1]) / 2 * (1 - p) + sr * p)
        paste_cover(lay, dial, box, radius=rad)
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        im.alpha_composite(lay)

    # 长好之后，只把机身+灵动岛盖上去（屏幕区透明）
    ba = seg(t, T_OPEN[0] + 0.86, T_OPEN[0] + 1.1)
    if ba > 0:
        ov = phone_overlay(SCREEN_SH)
        if ba < 1:
            ov = ov.copy()
            ov.putalpha(ov.getchannel("A").point(lambda v: int(v * ba)))
        shadowed(im, [dbox[0] - 30, dbox[1] - 22, dbox[2] + 30, dbox[3] + 22],
                 radius=90, blur=34, alpha=0.22 * ba, dy=26)
        im.alpha_composite(ov, (int(960 - ov.width / 2), int(540 - ov.height / 2)))
    return im


def scene_callpress(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dial = load(L / "dial_full.png")
    dialp = load(L / "dial_callpressed.png")
    call = load(L / "call_full.png")
    box, sr = device_box()
    bw = box[2] - box[0]
    k = bw / 804.0
    press_at = T_CALLPRESS[0] + 0.9
    slide0 = press_at + 0.4
    paste_phone(im, dial, 960, 540, SCREEN_SH)
    if t < slide0 + 0.4:
        a = seg(t, press_at, press_at + 0.12)
        if a > 0:
            paste_screen(im, dialp, box, sr, a)
    sp = ease_out(seg(t, slide0, slide0 + 0.62))
    tp = min(1.0, seg(t, press_at - 0.6, press_at + 0.8) + sp * 1.5)
    touch(im, box[0] + (253 + 420) * k, box[1] + (1371 + 51) * k, tp,
          clip=[box[0] + 253 * k, box[1] + 1371 * k, box[0] + 753 * k, box[1] + 1473 * k], clip_r=51 * k)
    if sp > 0:
        w, h = int(box[2] - box[0]), int(box[3] - box[1])
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        lay.alpha_composite(call.resize((w, h), Image.LANCZOS), (0, int((1 - sp) * h)))
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=sr, fill=255)
        lay.putalpha(Image.composite(lay.getchannel("A"), Image.new("L", (w, h), 0), m))
        im.alpha_composite(lay, (int(box[0]), int(box[1])))
    draw_island(im)
    return im


def scene_talk(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    idx = 0
    for i, tt in enumerate([15.3, 16.0, 16.7, 17.4]):
        if t >= tt:
            idx = i + 1
    img = load(L / ("call_full.png" if idx == 0 else f"tt{idx}.png"))
    paste_phone(im, img, 960, 540, SCREEN_SH)
    return im


def scene_endpress(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    call = load(L / "tt4.png")
    callp = load(L / "tt4_endpressed.png")
    dial = load(L / "dial_full.png")
    box, sr = device_box()
    bw = box[2] - box[0]
    k = bw / 808.0
    paste_phone(im, dial, 960, 540, SCREEN_SH)
    press_at = T_ENDPRESS[0] + 0.6
    slide0 = press_at + 0.4
    sp = ease_out(seg(t, slide0, slide0 + 0.6))
    if t < slide0:
        paste_screen(im, call, box, sr)
        paste_screen(im, callp, box, sr, seg(t, press_at, press_at + 0.12))
    tp = min(1.0, seg(t, press_at - 0.55, press_at + 0.8) + sp * 1.5)
    touch(im, box[0] + 282 * k, box[1] + (1410 + 85) * k, tp,
          clip=[box[0] + 98 * k, box[1] + 1423 * k, box[0] + 350 * k, box[1] + 1578 * k], clip_r=60 * k)
    if sp > 0:
        w, h = int(box[2] - box[0]), int(box[3] - box[1])
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        src = callp if t < slide0 + 0.35 else call
        lay.alpha_composite(src.resize((w, h), Image.LANCZOS), (0, int(sp * h)))
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=sr, fill=255)
        lay.putalpha(Image.composite(lay.getchannel("A"), Image.new("L", (w, h), 0), m))
        im.alpha_composite(lay, (int(box[0]), int(box[1])))
    draw_island(im)
    return im


def scene_contacts(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    box, sr = device_box()
    bw = box[2] - box[0]
    k = bw / 808.0
    dial = load(L / "dial_full.png")
    scroll = 980 * ease_io(seg(t, 20.3, 22.4))
    scr = list_screen(SRC / "contacts_chrome.png", SRC / "contacts_rows.png", box, scroll)

    sw = ease_io(seg(t, 20.15, 20.85))
    if sw <= 0:
        paste_phone(im, dial, 960, 540, SCREEN_SH)
        touch(im, box[0] + 330 * k, box[1] + 1631 * k, seg(t, 19.70, 20.15),
              clip=[box[0] + 246 * k, box[1] + 1589 * k, box[0] + 414 * k, box[1] + 1678 * k], clip_r=44 * k)
    else:
        phone_shadow(im)
        def paste_shift(sprite, dx):
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            paste_rounded(lay, sprite, [box[0] + dx, box[1], box[2] + dx, box[3]], sr)
            clip_layer(lay, box, sr)
            im.alpha_composite(lay)
        paste_shift(dial, -bw * sw)
        paste_shift(scr, bw * (1 - sw))
        ov = phone_overlay(SCREEN_SH)
        im.alpha_composite(ov, (int(960 - ov.width / 2), int(540 - ov.height / 2)))

    tap_t = 23.0
    row_cy = box[1] + (822 + 5 * 150 + 70 - scroll) * k
    ring = seg(t, tap_t - 0.1, tap_t + 0.45)
    if ring > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        x0 = box[0] + 56 * k
        x1 = box[2] - 56 * k
        d.rounded_rectangle([x0, row_cy - 62 * k, x1, row_cy + 62 * k], radius=40 * k,
                            outline=(20, 20, 19, int(190 * (1 - seg(ring, 0.6, 1.0)))), width=max(2, int(3 * k)))
        im.alpha_composite(lay)
        touch(im, x1 - 96 * k, row_cy, seg(t, tap_t - 0.5, tap_t + 0.5),
              clip=[x0, row_cy - 62 * k, x1, row_cy + 62 * k], clip_r=40 * k)

    sp = ease_io(seg(t, tap_t + 0.3, tap_t + 1.0))
    if sp > 0:
        ytop = box[1] + (1 - sp) * (box[3] - box[1])
        scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(scrim).rounded_rectangle([box[0], box[1], box[2], box[3]], radius=sr,
                                                fill=(10, 10, 9, int(26 * sp)))
        im.alpha_composite(scrim)
        if sp < 1:
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dd = ImageDraw.Draw(sh)
            for i in range(34):
                aa = int(54 * (i / 33) ** 2)
                dd.line([(box[0], ytop - 34 + i), (box[2], ytop - 34 + i)], fill=(18, 18, 17, aa))
            im.alpha_composite(clip_layer(sh, box, sr))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cimg = load(L / "call_contact.png").resize((int(bw), int(box[3] - box[1])), Image.LANCZOS)
        lay.alpha_composite(cimg, (int(box[0]), int(ytop)))
        im.alpha_composite(clip_layer(lay, box, sr))
    draw_island(im)
    return im


def scene_four(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = 700
    pics = [load(L / "dial_full.png"), load(L / "tt4.png"),
            list_screen(SRC / "contacts_chrome.png", SRC / "contacts_rows.png", [0, 0, 808, 1748], scroll=560),
            list_screen(SRC / "recents_chrome.png", SRC / "recents_rows.png", [0, 0, 808, 1748], scroll=560)]
    names = ["拨号", "通话", "通讯录", "通话记录"]
    card, rect, sr = phone_card(pics[0], sh)
    body_w = card.width - 20
    gap = 52
    total = 4 * body_w + 3 * gap
    x0 = (W - total) / 2 + body_w / 2
    cy = 470
    for i in range(4):
        st = T_FOUR[0] + 0.05 + i * 0.09
        p = ease_out(seg(t, st, st + 0.55))
        if p <= 0:
            continue
        c, r2, sr2 = phone_card(pics[i], sh)
        sc = 0.94 + 0.06 * p
        c = c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)
        cx = x0 + i * (body_w + gap) + (1 - p) * 50
        yy = cy + (1 - p) * 60
        if abs(p - 1) > 1e-3:
            c = c.rotate(-2.2 + i * 1.0, resample=Image.BICUBIC, expand=True)
        shadowed(im, [cx - c.width * 0.40, yy - c.height * 0.40, cx + c.width * 0.40, yy + c.height * 0.40],
                 radius=sr2, blur=38, alpha=0.16 * p, dy=18)
        c.putalpha(c.getchannel("A").point(lambda v: int(v * min(1.0, p * 2.0))))
        im.alpha_composite(c, (int(cx - c.width / 2), int(yy - c.height / 2)))
        la = seg(t, st + 0.3, st + 0.65)
        if la > 0:
            dot_text(im, names[i], (cx, 900), px=20, k=2.0, color=(96, 94, 89), alpha=la, anchor="ct")
    return im


def scene_end(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a1 = seg(t, 27.70, 28.15)
    a2 = seg(t, 27.95, 28.38)
    if a1 > 0:
        s1 = dot_sprite("DAY11", 20, 5.6, INK)
        s2 = dot_sprite("电话", 20, 5.6, INK)
        gap = 78
        total = s1.width + gap + s2.width
        x = 960 - total / 2
        dot_text(im, "DAY11", (x, 300), px=20, k=5.6, color=INK, alpha=a1)
        dot_text(im, "电话", (x + s1.width + gap, 300), px=20, k=5.6, color=INK, alpha=a1)
        # 中间一个点阵方点当分隔
        cy = 300 + s1.height / 2
        dd = ImageDraw.Draw(im)
        r = 5.6 * 1.6
        dd.rounded_rectangle([960 - r, cy - r, 960 + r, cy + r], radius=r * 0.34,
                             fill=INK + (int(255 * a1),))
    if a2 > 0:
        dot_text(im, "钟鑫", (960, 560), px=20, k=3.6, color=(80, 78, 73), alpha=a2, anchor="ct")
    for i, wd in enumerate(["胶囊", "滚轮", "点阵", "灰奶油"]):
        p = seg(t, 28.15 + i * 0.07, 28.5 + i * 0.07)
        if p > 0:
            dot_text(im, wd, (960 + (i - 1.5) * 320, 690), px=20, k=2.0, color=(96, 94, 89), alpha=p, anchor="ct")
    return im


LABELS = [
    (0.0, 5.6, "01 输入"),
    (5.6, 9.2, "02 按压"),
    (9.2, 12.2, "03 打开"),
    (12.2, 14.8, "04 呼叫"),
    (14.8, 18.0, "05 通话"),
    (18.0, 19.6, "06 挂断"),
    (19.6, 24.8, "07 通讯录"),
    (24.8, 27.6, "08 四屏"),
]


def scene_label(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for a, b, txt in LABELS:
        if a <= t < b:
            fade = seg(t, a, a + 0.3) * (1 - seg(t, b - 0.12, b))
            if fade > 0:
                dot_text(im, txt, (78, 988), px=20, k=2.2, color=(78, 76, 71), alpha=fade)
            break
    return im


def build(t, base, scale):
    im = base.copy().convert("RGBA")
    im = light_sweep(im, t).convert("RGBA")
    if t < T_MATRIX[0]:
        im.alpha_composite(scene_point(t))
    elif t < T_PRESS[0]:
        im.alpha_composite(scene_matrix(t))
    elif t < T_OPEN[0]:
        im.alpha_composite(scene_press(t))
    elif t < T_CALLPRESS[0]:
        im.alpha_composite(scene_open(t))
    elif t < T_TALK[0]:
        im.alpha_composite(scene_callpress(t))
    elif t < T_ENDPRESS[0]:
        im.alpha_composite(scene_talk(t))
    elif t < T_CONTACTS[0]:
        im.alpha_composite(scene_endpress(t))
    elif t < T_FOUR[0]:
        im.alpha_composite(scene_contacts(t))
    elif t < T_END[0]:
        im.alpha_composite(scene_four(t))
    else:
        im.alpha_composite(scene_end(t))
    im.alpha_composite(scene_label(t))

    act = next((i for i in range(len(ACTS) - 1) if ACTS[i] <= t < ACTS[i + 1]), len(ACTS) - 2)
    z = 1 + 0.028 * ease_io(seg(t, ACTS[act], ACTS[act + 1]))
    if z > 1.0005:
        big = im.resize((int(W * z) + 1, int(H * z) + 1), Image.BILINEAR)
        x0 = (big.width - W) // 2
        y0 = (big.height - H) // 2
        im = big.crop((x0, y0, x0 + W, y0 + H))

    out = vignette(im.convert("RGB"))
    out = grain(out, 0.024, int(t * 12))
    if scale != 1.0:
        out = out.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default="output/d11-promo/frames169")
    ap.add_argument("--stills", default="output/d11-promo/stills169")
    ap.add_argument("--stills-only", action="store_true")
    ap.add_argument("--keys", default="")
    ap.add_argument("--start", type=int, default=0)
    args = ap.parse_args()

    outdir = ROOT / args.out
    stdir = ROOT / args.stills
    outdir.mkdir(parents=True, exist_ok=True)
    stdir.mkdir(parents=True, exist_ok=True)
    base = paper()

    if args.keys:
        for x in args.keys.split(","):
            if not x.strip():
                continue
            tt = float(x)
            build(tt, base, args.scale).save(stdir / f"key-{tt:05.2f}.png", "PNG", compress_level=3)
        print("[promo169] keys ->", stdir)
        return 0

    n = int(round(DUR * FPS))
    for i in range(args.start, n):
        t = i / FPS
        im = build(t, base, args.scale)
        if not args.stills_only:
            im.save(outdir / f"{i + 1:04d}.png", "PNG", compress_level=1)
        if (i + 1) % 60 == 0:
            print(f"[promo169] {i+1}/{n}", flush=True)
    print("[promo169] done", n, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
