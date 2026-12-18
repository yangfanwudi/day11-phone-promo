"""v6 新特效：放大屏、鼠标光标、网点波纹、印刷网点、前景纸屑。

只依赖 Pillow + numpy；不改动 v5.1 的 `promo169.py`。
设计坐标统一用 804×1748（拨号屏），正常画面里屏高 930px。
"""

from __future__ import annotations

import functools
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 1920, 1080

PAPER = (239, 237, 231)
INK = (20, 20, 19)
BODY_TOP = (48, 48, 45)
BODY_BOT = (22, 22, 21)

SCREEN_SH = 930
DESIGN_W = 804.0
DESIGN_H = 1748.0
S_NORMAL = SCREEN_SH / DESIGN_H  # 0.5320… 正常画面里 1 设计 px 对应的画面 px


# ---------------------------------------------------------------- 基础
def seg(t, a, b):
    return 0.0 if b <= a else max(0.0, min(1.0, (t - a) / (b - a)))


def ease_out(p):
    p = max(0.0, min(1.0, p))
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)


def ease_io(p):
    p = max(0.0, min(1.0, p))
    return 0.5 - 0.5 * math.cos(math.pi * p)


# ---------------------------------------------------------------- 放大屏
def screen_plate(im, screen, m, focus, out=(960, 540), shadow=True,
                 glass=True, print_amt=0.05):
    """把整块屏按 m 倍画进 1920×1080，焦点 focus（设计坐标）落在 out。

    只画可见的机身/屏幕，不做整机大图，避免 3× 时的内存爆炸。
    返回 dict：s（设计 px→画面 px）、screen_box、screen_r、body_box。
    """
    s = S_NORMAL * m
    sw = int(round(DESIGN_W * s))
    sh = int(round(DESIGN_H * s))
    x0 = out[0] - focus[0] * s
    y0 = out[1] - focus[1] * s
    bez = int(round(sw * 0.050))
    body_r = int(round(sw * 0.195))
    screen_r = body_r - bez
    body_box = [x0 - bez, y0 - bez, x0 + sw + bez, y0 + sh + bez]

    # 机身环境影：按倍数放大，落在纸上
    if shadow:
        _shadow_round(im, body_box, body_r, dy=26 * m, blur=32 * m, alpha=0.20)

    # 机身：只画可见竖条渐变，遮到圆角机身里
    rows = np.arange(H, dtype=np.float32)
    p = np.clip((rows - body_box[1]) / max(1.0, float(body_box[3] - body_box[1])), 0, 1)
    cols = (np.array(BODY_TOP, dtype=np.float32) * (1 - p[:, None])
            + np.array(BODY_BOT, dtype=np.float32) * p[:, None])
    grad = np.repeat(cols[:, None, :], W, axis=1).astype(np.uint8)
    body_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(body_mask).rounded_rectangle(body_box, radius=body_r, fill=255)
    body = Image.fromarray(grad, "RGB").convert("RGBA")
    body.putalpha(body_mask)
    im.alpha_composite(body)

    # 机身高光边 + 外轮廓
    d = ImageDraw.Draw(im)
    lw = max(2, int(round(2 * m / 3.2)))
    d.rounded_rectangle([body_box[0] + lw, body_box[1] + lw,
                         body_box[2] - lw, body_box[3] - lw],
                        radius=body_r - lw, outline=(255, 255, 255, 40), width=lw)
    d.rounded_rectangle(body_box, radius=body_r, outline=(0, 0, 0, 120), width=max(1, lw // 2))
    # 胶圈
    d.rounded_rectangle([x0 - 2, y0 - 2, x0 + sw + 1, y0 + sh + 1],
                        radius=screen_r + 2, outline=(0, 0, 0, 200), width=max(2, lw))

    # 屏幕
    scr = screen.resize((sw, sh), Image.LANCZOS) if screen.size != (sw, sh) else screen.copy()
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=screen_r, fill=255)
    scr.putalpha(ImageChops.multiply(scr.getchannel("A"), mask))
    im.alpha_composite(scr, (int(x0), int(y0)))

    # 玻璃反光（左上到右下的宽斜光）
    if glass:
        gw = Image.new("L", (256, 256))
        gx = np.linspace(0, 1, 256, dtype=np.float32)[None, :]
        gy = np.linspace(0, 1, 256, dtype=np.float32)[:, None]
        gv = np.clip(1.0 - (0.65 * gx + 0.35 * gy), 0, 1) ** 2
        gw = Image.fromarray((gv * 255).astype(np.uint8), "L").resize((sw, sh), Image.BICUBIC)
        alpha = gw.point(lambda v: int(v * 0.045))
        refl = Image.new("RGBA", (sw, sh), (255, 255, 252, 255))
        refl.putalpha(ImageChops.multiply(alpha, mask))
        im.alpha_composite(refl, (int(x0), int(y0)))

    # 屏幕内阴影：让屏“贴”进机身
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([x0, y0, x0 + sw, y0 + sh], radius=screen_r,
                                          outline=(0, 0, 0, 95), width=max(3, int(6 * m / 3.2)))
    lay = lay.filter(ImageFilter.GaussianBlur(max(2, int(5 * m / 3.2))))
    full = Image.new("L", (W, H), 0)
    ImageDraw.Draw(full).rounded_rectangle([x0, y0, x0 + sw, y0 + sh], radius=screen_r, fill=255)
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"), full))
    im.alpha_composite(lay)

    # 灵动岛（只有屏幕顶部在画面内才画）
    if -120 < y0 < H:
        iw, ih = int(sw * 0.22), max(8, int(sh * 0.022))
        ix = x0 + (sw - iw) // 2
        iy = y0 + int(sh * 0.012)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([ix, iy, ix + iw, iy + ih], radius=ih // 2, fill=(4, 4, 5, 255))

    out_im = print_texture(im, print_amt) if print_amt > 0 else im
    return {
        "s": s, "screen_box": (x0, y0, x0 + sw, y0 + sh),
        "screen_r": screen_r, "body_box": body_box,
    }, out_im


def _shadow_round(im, box, radius, dy=26, blur=34, alpha=0.22):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(
        [box[0], box[1] + dy, box[2], box[3] + dy], radius=radius,
        fill=(20, 20, 18, int(255 * alpha)))
    lay = lay.filter(ImageFilter.GaussianBlur(blur))
    im.alpha_composite(lay)


# ---------------------------------------------------------------- 印刷网点
@functools.lru_cache(maxsize=6)
def _dot_pattern(w, h, pitch):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x + y) / pitch
    v = (x - y) / pitch
    return (0.5 + 0.25 * (np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v))).astype(np.float32)


def print_texture(im, amount=0.05, pitch=3.0):
    """45° 细网点；只压暗中间调/暗部，高光不动。让放大读成印刷，不是糊。"""
    if amount <= 0:
        return im
    arr = np.asarray(im)
    rgb = arr[..., :3].astype(np.float32)
    luma = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    dark = np.clip(1.0 - luma / 255.0, 0, 1)
    pat = _dot_pattern(im.width, im.height, float(pitch))
    fac = 1.0 - amount * dark * pat
    out = arr.copy()
    out[..., :3] = np.clip(rgb * fac[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(out, im.mode)


# ---------------------------------------------------------------- 光标
_CURSOR_PTS = [(2, 2), (2, 40), (10, 31), (16, 50), (22, 47), (16, 29), (29, 27)]


@functools.lru_cache(maxsize=8)
def cursor_sprite(scale=1.0, press=0.0):
    w, h = int(36 * scale), int(58 * scale)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pts = [(x * scale, y * scale) for x, y in _CURSOR_PTS]
    d.polygon(pts, fill=INK + (255,), outline=PAPER + (255,), width=max(2, int(3 * scale)))
    if press > 0:
        k = 1.0 - 0.12 * press
        lay = lay.resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS)
    return lay


def paste_cursor(im, cx, cy, scale=1.0, press=0.0, shadow=True, alpha=1.0):
    """cx, cy = 光标尖端；alpha 用来淡入。"""
    sp = cursor_sprite(scale, press)
    if alpha < 1:
        sp = sp.copy()
        a = sp.getchannel("A").point(lambda v: int(v * alpha))
        sp.putalpha(a)
    else:
        a = sp.getchannel("A")
    x = int(round(cx - 2 * scale * (1.0 - 0.12 * press)))
    y = int(round(cy - 2 * scale * (1.0 - 0.12 * press)))
    if shadow:
        sh = Image.new("RGBA", sp.size, (0, 0, 0, 0))
        sh.paste((20, 20, 18, 90), (0, 0), a)
        sh = sh.filter(ImageFilter.GaussianBlur(max(1, int(2.4 * scale))))
        im.alpha_composite(sh, (x + int(3 * scale), y + int(5 * scale)))
    im.alpha_composite(sp, (x, y))


def cursor_at(t, a, b, p0, p1, bend=(0.0, 0.0)):
    """二次贝塞尔：p0 起步，p1 落点，bend 是控制点相对中点的偏移。"""
    u = ease_out(seg(t, a, b))
    c = ((p0[0] + p1[0]) / 2 + bend[0], (p0[1] + p1[1]) / 2 + bend[1])
    x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u ** 2 * p1[0]
    y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u ** 2 * p1[1]
    return x, y, u


# ---------------------------------------------------------------- 网点波纹
def dot_ripple(im, cx, cy, p, scale=1.0, clip=None, clip_r=0):
    """鼠标按下的点阵波纹。p=0 刚按下，p=1 结束（约 0.28s）。"""
    if p <= 0 or p >= 1:
        return
    e = ease_out(p)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)

    r = (10 + 20 * e) * scale
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK + (int(52 * (1 - p)),))

    for ring, (off, ra) in enumerate(((0.0, 245), (0.55, 170))):
        rr = (14 + (96 + ring * 26) * e + off * 12) * scale
        alpha = int(ra * (1 - p) ** 1.25)
        if alpha <= 0:
            continue
        n = 22
        for i in range(n):
            ang = 2 * math.pi * i / n + ring * 0.07
            x = cx + math.cos(ang) * rr
            y = cy + math.sin(ang) * rr
            dr = max(1.0, (5.8 - 3.1 * p) * scale)
            d.ellipse([x - dr, y - dr, x + dr, y + dr], fill=INK + (alpha,))

    if clip is not None:
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([int(v) for v in clip], radius=int(clip_r), fill=255)
        lay.putalpha(ImageChops.multiply(lay.getchannel("A"), mask))
    im.alpha_composite(lay)


def tip_shadow(im, cx, cy, scale=1.0, alpha=78):
    """指尖落点的接触影：压在屏上，让手不是飘的。"""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rx, ry = 30 * scale, 13 * scale
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry + 6 * scale],
              fill=(20, 20, 18, int(alpha)))
    lay = lay.filter(ImageFilter.GaussianBlur(max(2, int(7 * scale))))
    im.alpha_composite(lay)


# ---------------------------------------------------------------- 前景纸屑
@functools.lru_cache(maxsize=1)
def _specks():
    rng = np.random.default_rng(31)
    out = []
    for _ in range(11):
        out.append((
            float(rng.uniform(0, W)),
            float(rng.uniform(0, H)),
            float(rng.uniform(0.7, 2.4)),     # 长度
            float(rng.uniform(9, 26)),        # 速度 px/s
            float(rng.uniform(0, 0.7)),       # 角度
            int(rng.uniform(9, 17)),          # alpha
        ))
    return out


def dust(im, t, fade=1.0, seed=0):
    """极轻的前景纸纤维，按 1.8× 镜头速度漂移，只做全屏镜头。"""
    if fade <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, (x0, y0, ln, sp, ang, aa) in enumerate(_specks()):
        x = (x0 + t * sp * 1.8 + i * 37) % (W + 80) - 40
        y = (y0 + t * sp * 0.55) % (H + 80) - 40
        dx, dy = math.cos(ang) * ln, math.sin(ang) * ln
        a = int(aa * fade)
        if a <= 0:
            continue
        d.line([(x, y), (x + dx, y + dy)], fill=INK + (a,), width=1)
    im.alpha_composite(lay)
