"""DAY11 · 电话 · 宣传片 v6 —— 1920×1080 / 24fps / 35.0s

v6 在 v5.1 的纸/点阵/样机语言上，加两套新语法：
1. 三个光标特写（hero 胶囊 / 挂断 / 顾言）：硬切进、鼠标 + 网点波纹、硬切出；
2. 两个拼贴手特写（拨右轮 / 按绿胶囊）：报纸剪影手压在真机上。
时间轴在 promo_timeline_v6.py；手/光标/放大屏在 collage_hand.py + promo_fx.py。
不修改 v5.1 的 promo169.py。
"""

from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# 复用 v5.1 的纸、点阵、样机
import promo169 as v5
from promo169 import (
    CELL, DIGITS, GAP, INK, L, NUM, PAPER, SCREEN_SH, SRC, W, H,
    clip_layer, device_box, dot_text, draw_cells, draw_island, draw_number,
    grain, light_sweep, list_screen, load, number_layout, paste_cover,
    paste_phone, paste_rounded, paste_screen, phone_overlay, phone_shadow,
    shadowed, touch, vignette,
)

import promo_fx as fx
import collage_hand as ch
import promo_timeline_v6 as tl

FPS = tl.FPS
DUR = tl.DUR
SEC = tl.SEC
BEAT = tl.BEAT
MACRO = tl.MACRO
FOCUS = tl.FOCUS
LABELS = tl.LABELS

DIGITS = DIGITS
SCREEN_SH = SCREEN_SH


# ---------------------------------------------------------------- 小工具
def seg(t, ab):
    a, b = ab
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


def lerp(a, b, u):
    return a + (b - a) * u


def phone(img, im, alpha=1.0):
    v5.paste_phone(im, img, 960, 540, SCREEN_SH, alpha)


def pill_crops():
    return v5._pill_crops()


def screen_vshift(screen: Image.Image, dy_design: float) -> Image.Image:
    """整块屏内容上下位移（只做滚轮段；可见区域没有状态栏/底栏）。"""
    if abs(dy_design) < 0.3:
        return screen
    dy = int(round(dy_design * screen.height / 1748.0))
    out = Image.new("RGBA", screen.size, (0, 0, 0, 0))
    out.alpha_composite(screen, (0, dy))
    return out


@functools.lru_cache(maxsize=4)
def hand_scaled(pose: str, mirror: bool, scale_pct: int):
    sp, tip = ch.hand_sprite(pose, mirror)
    sc = scale_pct / 100.0
    sp = sp.resize((int(sp.width * sc), int(sp.height * sc)), Image.LANCZOS)
    return sp, (int(tip[0] * sc), int(tip[1] * sc))


def paste_hand(im, pose, mirror, scale, tip_x, tip_y):
    sp, tip = hand_scaled(pose, mirror, int(round(scale * 100)))
    im.alpha_composite(sp, (int(round(tip_x - tip[0])), int(round(tip_y - tip[1]))))


# ---------------------------------------------------------------- 场景
def scene_point(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = seg(t, (0.1, 0.55))
    breathe = 1 + 0.05 * math.sin(t * math.pi * 1.1)
    cell = CELL * (0.72 + 0.28 * ease_io(seg(t, (0.0, 1.15)))) * breathe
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

    grow = seg(t, BEAT["one_grow"])
    cells = [(rx, ry) for ry, row in enumerate(DIGITS["1"]) for rx, b in enumerate(row) if b == "1"]
    cells.sort(key=lambda c: ((c[0] - 2) ** 2 + (c[1] - 3) ** 2, c[1], c[0]))
    n = len(cells)
    for i, (rx, ry) in enumerate(cells):
        if i == 0:
            s, a = CELL, 1.0
        else:
            st = i / max(1, n) * 0.42
            p = v5.seg(grow, st, min(1.0, st + 0.3))
            if p <= 0:
                continue
            s, a = CELL * (0.55 + 0.45 * ease_out(p)), p
        cx = x0 + rx * CELL + CELL / 2
        cy = y0 + ry * CELL + CELL / 2
        d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2],
                            radius=s * 0.34, fill=INK + (int(255 * a),))

    land0, land1 = BEAT["digits_land"]
    span = land1 - land0
    for ci in range(1, len(NUM)):
        st = land0 + (ci - 1) / (len(NUM) - 1) * (span * 0.85)
        p = seg(t, (st, st + span * 0.15))
        if p <= 0:
            continue
        gx = x0 + ci * (5 * CELL + GAP)
        s = 1.0 + 0.18 * (1 - ease_out(p))
        for (dx, dy, w_, r_, fill_a) in draw_cells(DIGITS[NUM[ci]], gx, y0, CELL * s, min(1.0, p * 3)):
            d.rounded_rectangle([dx, dy, dx + w_, dy + w_], radius=r_ * s, fill=fill_a)

    q = smoother(seg(t, BEAT["pan"]))
    startx = 45
    endx = pad + total - 1780
    cx0 = startx + (endx - startx) * q
    im.alpha_composite(wide.crop((int(cx0), 0, int(cx0) + W, H)))
    return im


def scene_press_wide(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rest, _ = pill_crops()
    draw_number(im, "147 9704", 680, 430, 20)
    draw_number(im, "0414", 680, 592, 20)

    cap_w = 620
    cap_h = cap_w * rest.height / rest.width
    cx, cy = 1560, 700
    box = [cx - cap_w / 2, cy - cap_h / 2, cx + cap_w / 2, cy + cap_h / 2]
    shadowed(im, box, radius=int(cap_h / 2), blur=30, alpha=0.26, dy=26)
    paste_rounded(im, rest, box, radius=int(cap_h / 2))

    a = seg(t, BEAT["copy_in"])
    if a > 0:
        dot_text(im, "按下去，会陷", (1260, 460), px=20, k=3.6, color=INK, alpha=a)
    return im


def scene_hero_macro(t):
    """把 5.1–6.2 的纸面海报按 1.68× 裁进胶囊：号码残片 + 文案 + 大胶囊 + 鼠标点击。"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rest, press = pill_crops()

    sc = 1.68
    px, py = 960.0, 540.0

    def mx(x):
        return px + (x - 1560.0) * sc

    def my(y):
        return py + (y - 700.0) * sc

    draw_number(im, "147 9704", mx(680), my(430), 20 * sc, alpha=0.92)
    draw_number(im, "0414", mx(680), my(592), 20 * sc, alpha=0.92)
    dot_text(im, "按下去，会陷", (mx(1260), my(460)), px=20, k=3.6 * sc, color=INK, alpha=0.92)

    cap_w = 620 * sc
    cap_h = cap_w * rest.height / rest.width
    cx, cy = px, py
    held = BEAT["hero_click"] <= t < BEAT["hero_release"]
    sh = 0.965 if held else 1.0
    box = [cx - cap_w * sh / 2, cy - cap_h * sh / 2,
           cx + cap_w * sh / 2, cy + cap_h * sh / 2]
    shadowed(im, box, radius=int(cap_h / 2),
             blur=14 if held else 34, alpha=0.10 if held else 0.26,
             dy=4 if held else 28)
    paste_rounded(im, press if held else rest, box, radius=int(cap_h / 2))

    im = fx.print_texture(im, 0.05)

    click_x = box[0] + cap_w * sh * 0.78
    click_y = cy
    x, y, _ = fx.cursor_at(t, *BEAT["hero_cursor_in"], (1770, 330),
                           (click_x, click_y), bend=(40, 90))
    pressp = seg(t, (BEAT["hero_click"], BEAT["hero_click"] + 0.10)) *         (1 - seg(t, (BEAT["hero_release"], BEAT["hero_release"] + 0.12)))
    fx.dot_ripple(im, click_x, click_y,
                  seg(t, (BEAT["hero_click"], BEAT["hero_click"] + 0.30)), 1.25)
    fx.paste_cursor(im, x, y, 1.40, pressp)
    return im


def scene_open(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rest, _ = pill_crops()
    dial = load(L / "dial_full.png")
    dbox, sr = device_box()
    cap_w = 620
    cap_h = cap_w * rest.height / rest.width
    start = [1560 - cap_w / 2, 700 - cap_h / 2, 1560 + cap_w / 2, 700 + cap_h / 2]
    t0 = SEC["open"][0]
    p = ease_io(seg(t, (t0, t0 + 0.9)))
    box = [start[i] + (dbox[i] - start[i]) * p for i in range(4)]

    b = 1 - seg(t, (t0 + 0.12, t0 + 0.34))
    if b > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        paste_cover(lay, rest, box, radius=int((box[3] - box[1]) / 2))
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * b)))
        im.alpha_composite(lay)
    a = seg(t, (t0 + 0.18, t0 + 0.46))
    if a > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rad = int((box[3] - box[1]) / 2 * (1 - p) + sr * p)
        paste_cover(lay, dial, box, radius=rad)
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        im.alpha_composite(lay)

    ba = seg(t, (t0 + 0.86, t0 + 1.10))
    if ba > 0:
        ov = phone_overlay(SCREEN_SH)
        if ba < 1:
            ov = ov.copy()
            ov.putalpha(ov.getchannel("A").point(lambda v: int(v * ba)))
        shadowed(im, [dbox[0] - 30, dbox[1] - 22, dbox[2] + 30, dbox[3] + 22],
                 radius=90, blur=34, alpha=0.22 * ba, dy=26)
        im.alpha_composite(ov, (int(960 - ov.width / 2), int(540 - ov.height / 2)))
    return im


def scene_hand_a(t):
    """拨右轮：整块屏内容上移，手从右侧入画、跟着轮走。"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shift = -46.0 * ease_io(seg(t, BEAT["hand_a_drag"]))
    scr = screen_vshift(load(L / "dial_full.png"), shift)
    info, im = fx.screen_plate(im, scr, MACRO["hand_a"], FOCUS["hand_a"])
    s = info["s"]

    dr = BEAT["hand_a_drag"]
    u_in = ease_out(seg(t, BEAT["hand_a_in"]))
    u_out = ease_out(seg(t, BEAT["hand_a_out"]))
    if t < dr[0]:
        tx, ty = lerp(2090, 960, u_in), lerp(720, 540, u_in)
    elif t < dr[1]:
        tx, ty = 960, 540 + shift * s
    else:
        tx, ty = lerp(960, 2090, u_out), lerp(540 + shift * s, 720, u_out)

    if t < BEAT["hand_a_out"][0]:
        fx.tip_shadow(im, tx, ty, 0.9, 58)
    paste_hand(im, "press", False, 0.85, tx, ty)
    return im


def scene_hand_b(t):
    """按绿胶囊：手从右侧移到胶囊，按下，网点波纹。"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pressed = t >= BEAT["hand_b_press"]
    scr = load(L / ("dial_callpressed.png" if pressed else "dial_full.png"))
    info, im = fx.screen_plate(im, scr, MACRO["hand_b"], FOCUS["hand_b"])

    u_in = ease_out(seg(t, BEAT["hand_b_in"]))
    u_out = ease_out(seg(t, BEAT["hand_b_out"]))
    p = 1.0 if pressed else 0.0
    if t < BEAT["hand_b_in"][1]:
        tx, ty = lerp(2090, 960, u_in), lerp(720, 540, u_in)
    elif t < BEAT["hand_b_out"][0]:
        tx, ty = 960, 540 + 14 * p
    else:
        tx, ty = lerp(960, 2090, u_out), lerp(540 + 14 * p, 720, u_out)

    if t < BEAT["hand_b_out"][0]:
        fx.tip_shadow(im, tx, ty, 1.0, 62 + 34 * p)
    fx.dot_ripple(im, 960, 540,
                  seg(t, (BEAT["hand_b_press"], BEAT["hand_b_press"] + 0.42)), 1.2,
                  clip=info["screen_box"], clip_r=info["screen_r"])
    paste_hand(im, "press", False, 0.85, tx, ty)
    return im


def scene_callrise(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dialp = load(L / "dial_callpressed.png")
    call = load(L / "call_full.png")
    box, sr = device_box()
    paste_phone(im, dialp, 960, 540, SCREEN_SH)
    sp = ease_out(seg(t, BEAT["call_rise"]))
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
    for i, tt in enumerate(BEAT["talk_ticks"]):
        if t >= tt:
            idx = i + 1
    img = load(L / ("call_full.png" if idx == 0 else f"tt{idx}.png"))
    paste_phone(im, img, 960, 540, SCREEN_SH)
    return im


def scene_end_prep(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paste_phone(im, load(L / "tt4.png"), 960, 540, SCREEN_SH)
    box, sr = device_box()
    k = (box[2] - box[0]) / 808.0
    key = (box[0] + 282 * k, box[1] + (1410 + 85) * k)
    x, y, _ = fx.cursor_at(t, *BEAT["end_cursor_in"], (1280, 700), key, bend=(30, 40))
    fx.paste_cursor(im, x, y, 1.0, 0.0)
    return im


def scene_end_macro(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pressed = t >= BEAT["end_click"]
    scr = load(L / ("tt4_endpressed.png" if pressed else "tt4.png"))
    info, im = fx.screen_plate(im, scr, MACRO["end"], FOCUS["end"])
    x, y, _ = fx.cursor_at(t, SEC["end_macro"][0], SEC["end_macro"][0] + 0.40,
                           (1260, 760), (960, 540), bend=(40, 60))
    pressp = seg(t, (BEAT["end_click"], BEAT["end_click"] + 0.10)) * \
        (1 - seg(t, (BEAT["end_click"] + 0.5, BEAT["end_click"] + 0.65)))
    fx.dot_ripple(im, 960, 540,
                  seg(t, (BEAT["end_click"], BEAT["end_click"] + 0.30)), 1.3,
                  clip=info["screen_box"], clip_r=info["screen_r"])
    fx.paste_cursor(im, x, y, 1.42, pressp)
    return im


def scene_end_slide(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    call = load(L / "tt4.png")
    callp = load(L / "tt4_endpressed.png")
    dial = load(L / "dial_full.png")
    box, sr = device_box()
    paste_phone(im, dial, 960, 540, SCREEN_SH)
    sp = ease_out(seg(t, BEAT["end_slide"]))
    if sp > 0:
        w, h = int(box[2] - box[0]), int(box[3] - box[1])
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        src = callp if t < BEAT["end_slide"][0] + 0.12 else call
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
    scroll = 980 * ease_io(seg(t, BEAT["contacts_scroll"]))
    scr = list_screen(SRC / "contacts_chrome.png", SRC / "contacts_rows.png", box, scroll)

    sw = ease_io(seg(t, BEAT["contacts_push"]))
    if sw <= 0:
        paste_phone(im, dial, 960, 540, SCREEN_SH)
        touch(im, box[0] + 330 * k, box[1] + 1631 * k,
              seg(t, (BEAT["contacts_tab"] - 0.05, BEAT["contacts_tab"] + 0.35)),
              clip=[box[0] + 246 * k, box[1] + 1589 * k,
                    box[0] + 414 * k, box[1] + 1678 * k], clip_r=44 * k)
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

    row_cy = box[1] + (822 + 5 * 150 + 70 - scroll) * k
    x0 = box[0] + 56 * k
    x1 = box[2] - 56 * k
    ring = seg(t, (26.85, 27.25))
    if ring > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).rounded_rectangle(
            [x0, row_cy - 62 * k, x1, row_cy + 62 * k], radius=40 * k,
            outline=(20, 20, 19, int(190 * (1 - v5.seg(ring, 0.7, 1.0)))),
            width=max(2, int(3 * k)))
        im.alpha_composite(lay)

    if t >= BEAT["contact_cursor"][0]:
        x, y, _ = fx.cursor_at(t, *BEAT["contact_cursor"], (box[2] - 40, box[1] + 210),
                               (box[0] + 620 * k, row_cy), bend=(30, 20))
        fx.paste_cursor(im, x, y, 1.0, 0.0,
                        alpha=seg(t, (BEAT["contact_cursor"][0], BEAT["contact_cursor"][0] + 0.20)))
    return im


def scene_contact_macro(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    scr = list_screen(SRC / "contacts_chrome.png", SRC / "contacts_rows.png",
                      [0, 0, 804, 1748], scroll=980)
    info, im = fx.screen_plate(im, scr, MACRO["contact"], FOCUS["contact"])
    s = info["s"]
    sx0, sy0 = info["screen_box"][0], info["screen_box"][1]

    row_cy = 662.0
    x0 = sx0 + 56 * s
    x1 = sx0 + 748 * s
    y0 = sy0 + (row_cy - 62) * s
    y1 = sy0 + (row_cy + 62) * s
    ring = seg(t, (SEC["contact_mac"][0] + 0.05, SEC["contact_mac"][0] + 0.45))
    if ring > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).rounded_rectangle(
            [x0, y0, x1, y1], radius=40 * s,
            outline=(20, 20, 19, int(200 * (1 - v5.seg(ring, 0.7, 1.0)))),
            width=max(2, int(3 * s)))
        im.alpha_composite(lay)

    click_x = sx0 + 620 * s
    click_y = sy0 + row_cy * s
    x, y, _ = fx.cursor_at(t, SEC["contact_mac"][0], SEC["contact_mac"][0] + 0.42,
                           (1250, 760), (click_x, click_y), bend=(20, 40))
    pressp = seg(t, (BEAT["contact_click"], BEAT["contact_click"] + 0.10)) * \
        (1 - seg(t, (BEAT["contact_click"] + 0.5, BEAT["contact_click"] + 0.65)))
    sel = seg(t, (BEAT["contact_click"], BEAT["contact_click"] + 0.12))
    if sel > 0:
        hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(hi).rounded_rectangle(
            [x0, y0, x1, y1], radius=40 * s,
            fill=(20, 20, 19, int(20 * sel)),
            outline=(20, 20, 19, int(150 * sel)),
            width=max(2, int(3 * s)))
        im.alpha_composite(hi)
    fx.dot_ripple(im, click_x, click_y,
                  seg(t, (BEAT["contact_click"], BEAT["contact_click"] + 0.30)), 1.25,
                  clip=info["screen_box"], clip_r=info["screen_r"])
    fx.paste_cursor(im, x, y, 1.40, pressp)
    return im


def scene_callrise2(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    box, sr = device_box()
    scr = list_screen(SRC / "contacts_chrome.png", SRC / "contacts_rows.png", box, scroll=980)
    paste_phone(im, scr, 960, 540, SCREEN_SH)
    sp = ease_io(seg(t, BEAT["call_rise2"]))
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
                dd.line([(box[0], ytop - 34 + i), (box[2], ytop - 34 + i)],
                        fill=(18, 18, 17, aa))
            im.alpha_composite(clip_layer(sh, box, sr))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cimg = load(L / "call_contact.png").resize((int(box[2] - box[0]), int(box[3] - box[1])),
                                                   Image.LANCZOS)
        lay.alpha_composite(cimg, (int(box[0]), int(ytop)))
        im.alpha_composite(clip_layer(lay, box, sr))
    draw_island(im)
    return im


def scene_four(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = 700
    pics = [load(L / "dial_full.png"), load(L / "tt4.png"),
            list_screen(SRC / "contacts_chrome.png", SRC / "contacts_rows.png",
                        [0, 0, 808, 1748], scroll=560),
            list_screen(SRC / "recents_chrome.png", SRC / "recents_rows.png",
                        [0, 0, 808, 1748], scroll=560)]
    names = ["拨号", "通话", "通讯录", "通话记录"]
    card, rect, sr = v5.phone_card(pics[0], sh)
    body_w = card.width - 20
    gap = 52
    total = 4 * body_w + 3 * gap
    x0 = (W - total) / 2 + body_w / 2
    cy = 470
    for i in range(4):
        st = SEC["four"][0] + 0.05 + i * 0.09
        p = ease_out(seg(t, (st, st + 0.55)))
        if p <= 0:
            continue
        c, r2, sr2 = v5.phone_card(pics[i], sh)
        sc = 0.94 + 0.06 * p
        c = c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)
        cx = x0 + i * (body_w + gap) + (1 - p) * 50
        yy = cy + (1 - p) * 60
        if abs(p - 1) > 1e-3:
            c = c.rotate(-2.2 + i * 1.0, resample=Image.BICUBIC, expand=True)
        shadowed(im, [cx - c.width * 0.40, yy - c.height * 0.40,
                      cx + c.width * 0.40, yy + c.height * 0.40],
                 radius=sr2, blur=38, alpha=0.16 * p, dy=18)
        c.putalpha(c.getchannel("A").point(lambda v: int(v * min(1.0, p * 2.0))))
        im.alpha_composite(c, (int(cx - c.width / 2), int(yy - c.height / 2)))
        la = seg(t, (st + 0.3, st + 0.65))
        if la > 0:
            dot_text(im, names[i], (cx, 900), px=20, k=2.0, color=(96, 94, 89),
                     alpha=la, anchor="ct")
    return im


def scene_end(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    t0 = SEC["end"][0]
    a1 = seg(t, (t0 + 0.05, t0 + 0.50))
    a2 = seg(t, (t0 + 0.30, t0 + 0.75))
    if a1 > 0:
        s1 = v5.dot_sprite("DAY11", 20, 5.6, INK)
        s2 = v5.dot_sprite("电话", 20, 5.6, INK)
        gap = 78
        total = s1.width + gap + s2.width
        x = 960 - total / 2
        dot_text(im, "DAY11", (x, 300), px=20, k=5.6, color=INK, alpha=a1)
        dot_text(im, "电话", (x + s1.width + gap, 300), px=20, k=5.6, color=INK, alpha=a1)
        cy = 300 + s1.height / 2
        dd = ImageDraw.Draw(im)
        r = 5.6 * 1.6
        dd.rounded_rectangle([960 - r, cy - r, 960 + r, cy + r], radius=r * 0.34,
                             fill=INK + (int(255 * a1),))
    if a2 > 0:
        dot_text(im, "钟鑫", (960, 560), px=20, k=3.6, color=(80, 78, 73), alpha=a2, anchor="ct")
    for i, wd in enumerate(["胶囊", "滚轮", "点阵", "灰奶油"]):
        p = seg(t, (t0 + 0.50 + i * 0.07, t0 + 0.85 + i * 0.07))
        if p > 0:
            dot_text(im, wd, (960 + (i - 1.5) * 320, 690), px=20, k=2.0,
                     color=(96, 94, 89), alpha=p, anchor="ct")
    return im


def scene_label(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if tl.is_insert(t):
        return im
    for a, b, txt in LABELS:
        if a <= t < b:
            fade = seg(t, (a, a + 0.25)) * (1 - seg(t, (b - 0.12, b)))
            if fade > 0:
                dot_text(im, txt, (78, 988), px=20, k=2.2, color=(78, 76, 71), alpha=fade)
            break
    return im


DRIFT = {
    "point": (6, 0), "digit": (8, 0), "land": (10, 0), "pan": (12, 0),
    "press": (-6, 0), "open": (0, 0), "call": (0, 0), "talk": (0, 0),
    "end_prep": (0, 0), "end_slide": (-8, 0), "contacts": (8, 0),
    "call_rise": (0, 0), "four": (0, 0), "end": (0, 0),
}


def build(t, base, scale):
    im = base.copy().convert("RGBA")
    im = light_sweep(im, t).convert("RGBA")
    sec = tl.sec_at(t)

    if sec == "point":
        im.alpha_composite(scene_point(t))
    elif sec in ("digit", "land", "pan"):
        im.alpha_composite(scene_matrix(t))
    elif sec == "press":
        if t < BEAT["hero_cursor_in"][0]:
            im.alpha_composite(scene_press_wide(t))
        else:
            im.alpha_composite(scene_hero_macro(t))
    elif sec == "open":
        im.alpha_composite(scene_open(t))
    elif sec == "hand_a":
        im.alpha_composite(scene_hand_a(t))
    elif sec == "hand_b":
        im.alpha_composite(scene_hand_b(t))
    elif sec == "call":
        im.alpha_composite(scene_callrise(t))
    elif sec == "talk":
        im.alpha_composite(scene_talk(t))
    elif sec == "end_prep":
        im.alpha_composite(scene_end_prep(t))
    elif sec == "end_macro":
        im.alpha_composite(scene_end_macro(t))
    elif sec == "end_slide":
        im.alpha_composite(scene_end_slide(t))
    elif sec == "contacts":
        im.alpha_composite(scene_contacts(t))
    elif sec == "contact_mac":
        im.alpha_composite(scene_contact_macro(t))
    elif sec == "call_rise":
        im.alpha_composite(scene_callrise2(t))
    elif sec == "four":
        im.alpha_composite(scene_four(t))
    else:
        im.alpha_composite(scene_end(t))

    im.alpha_composite(scene_label(t))

    insert = tl.is_insert(t)
    if insert:
        if sec == "press":
            a, b = BEAT["hero_cursor_in"][0], SEC["press"][1]
        else:
            a, b = SEC[sec]
        z = 1 + 0.012 * ease_io(seg(t, (a, b)))
    else:
        if sec in ("digit", "land", "pan"):
            a, b = SEC["digit"][0], SEC["pan"][1]
        elif sec == "press":
            a, b = SEC["press"][0], BEAT["hero_cursor_in"][0]
        else:
            a, b = SEC[sec]
        if sec == "end":
            b = BEAT["end_still"]
        z = 1 + 0.045 * ease_io(seg(t, (a, b)))
    if z > 1.0005:
        big = im.resize((int(W * z) + 1, int(H * z) + 1), Image.BILINEAR)
        dx, dy = DRIFT.get(sec, (0, 0)) if not insert else (0, 0)
        x0 = (big.width - W) // 2 + int(dx * z)
        y0 = (big.height - H) // 2 + int(dy * z)
        im = big.crop((x0, y0, x0 + W, y0 + H))

    if not insert and not (sec == "end" and t >= BEAT["end_still"]):
        fx.dust(im, t, 1.0)

    out = vignette(im.convert("RGB"), 0.16 if insert else 0.13)
    out = grain(out, 0.026 if insert else 0.024, int(t * 12))
    if scale != 1.0:
        out = out.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default="output/d11-promo/frames169v6")
    ap.add_argument("--stills", default="output/d11-promo/stills169v6")
    ap.add_argument("--stills-only", action="store_true")
    ap.add_argument("--keys", default="")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=0)
    args = ap.parse_args()

    outdir = v5.ROOT / args.out
    stdir = v5.ROOT / args.stills
    outdir.mkdir(parents=True, exist_ok=True)
    stdir.mkdir(parents=True, exist_ok=True)
    base = v5.paper()

    if args.keys:
        for x in args.keys.split(","):
            if not x.strip():
                continue
            tt = float(x)
            build(tt, base, args.scale).save(stdir / f"key-{tt:05.2f}.png", "PNG", compress_level=3)
        print("[promo169v6] keys ->", stdir)
        return 0

    n = int(round(DUR * FPS))
    end = n if args.end <= 0 else min(n, args.end)
    for i in range(args.start, end):
        t = i / FPS
        im = build(t, base, args.scale)
        if not args.stills_only:
            im.save(outdir / f"{i + 1:04d}.png", "PNG", compress_level=1)
        if (i + 1) % 60 == 0:
            print(f"[promo169v6] {i+1}/{n}", flush=True)
    print("[promo169v6] done", n, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
