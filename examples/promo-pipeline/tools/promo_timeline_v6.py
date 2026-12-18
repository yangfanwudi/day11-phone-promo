"""DAY11 · 电话 · 宣传片 v6 —— 35.0s / 24fps / 840 帧

所有节拍只在这里写一次：渲染器、音频、打包都 import 这套数字。
时间单位：秒。画面帧号 = t * FPS（0001.png 对应 t=0）。
"""

from __future__ import annotations

W, H = 1920, 1080
FPS = 24
DUR = 35.0
N = int(round(DUR * FPS))  # 840

# 段落（硬切边界）
SEC = {
    "point":       (0.00, 1.20),
    "digit":       (1.20, 2.40),
    "land":        (2.40, 3.30),
    "pan":         (3.30, 5.10),
    "press":       (5.10, 7.80),
    "open":        (7.80, 10.60),
    "hand_a":      (10.60, 11.90),
    "hand_b":      (11.90, 13.30),
    "call":        (13.30, 15.90),
    "talk":        (15.90, 19.40),
    "end_prep":    (19.40, 20.00),
    "end_macro":   (20.00, 21.50),
    "end_slide":   (21.50, 22.30),
    "contacts":    (22.30, 27.30),
    "contact_mac": (27.30, 28.70),
    "call_rise":   (28.70, 29.90),
    "four":        (29.90, 32.70),
    "end":         (32.70, 35.00),
}

# 段内节拍
BEAT = {
    # 点阵 / 号码
    "one_grow":        (1.20, 1.95),
    "digits_land":     (1.90, 3.40),
    "pan":             (2.90, 5.10),
    # 全屏按压预备
    "copy_in":         (5.45, 6.10),
    # 特写①：hero 胶囊
    "hero_cursor_in":  (6.20, 6.55),
    "hero_click":      6.60,
    "hero_release":    7.10,
    # 胶囊长成手机
    "open_grow":       (7.80, 8.70),
    "open_dial_in":    (7.98, 8.26),
    "open_body_in":    (8.66, 8.92),
    # 手 A：拨右轮
    "hand_a_in":       (10.60, 10.95),
    "hand_a_drag":     (10.95, 11.50),
    "hand_a_out":      (11.60, 11.90),
    # 手 B：按绿胶囊
    "hand_b_in":       (11.90, 12.22),
    "hand_b_press":    12.70,
    "hand_b_out":      (13.04, 13.30),
    # 呼叫屏升起
    "call_rise":       (13.35, 14.05),
    # 通话计时
    "talk_ticks":      (16.00, 16.70, 17.40, 18.10),
    # 挂断
    "end_cursor_in":   (19.40, 19.95),
    "end_click":       20.50,
    "end_slide":       (21.50, 22.30),
    # 通讯录
    "contacts_tab":    22.60,
    "contacts_push":   (22.80, 23.50),
    "contacts_scroll": (23.60, 25.80),
    "contact_cursor":  (26.60, 27.25),
    # 特写③：点顾言
    "contact_click":   27.80,
    # 通话屏升起
    "call_rise2":      (28.70, 29.45),
    # 四屏 / 尾卡
    "four_in":         (29.90, 32.70),
    "end_title":       (32.75, 33.20),
    "end_author":      (33.00, 33.45),
    "end_words":       (33.20, 33.75),
    "end_still":       34.40,
}

# 特写倍数（相对正常画面里 430×930 的屏）
MACRO = {
    "hand_a": 3.20,
    "hand_b": 3.20,
    "end": 3.40,
    "contact": 2.80,
}

# 特写焦点（804×1748 设计坐标）
FOCUS = {
    "hero": (503.0, 1422.0),      # 绿胶囊中心（纸面图形，不走屏幕）
    "hand_a": (604.0, 720.0),     # 右轮中段
    "hand_b": (503.0, 1422.0),    # 绿胶囊
    "end": (282.0, 1495.0),       # 挂断键
    "contact": (360.0, 662.0),    # 顾言行（滚到 980 之后）
}

# 章节角标
LABELS = [
    (0.00, 5.10, "01 输入"),
    (5.10, 7.80, "02 按压"),
    (7.80, 10.60, "03 打开"),
    (10.60, 13.30, "04 拨号"),
    (13.30, 19.40, "05 通话"),
    (19.40, 22.30, "06 挂断"),
    (22.30, 29.90, "07 通讯录"),
    (29.90, 32.70, "08 四屏"),
]

# 特写段：这些时间不做全局居中推近（特写自己控制构图）
MACRO_RANGES = [
    SEC["hand_a"], SEC["hand_b"], SEC["end_macro"], SEC["contact_mac"],
]

# 插入镜头（含 hero 纸面特写）：隐藏角标、跳过前景纸屑、用小推近
INSERT_RANGES = MACRO_RANGES + [(BEAT["hero_cursor_in"][0], SEC["press"][1])]


def sec_at(t: float) -> str:
    for name, (a, b) in SEC.items():
        if a <= t < b:
            return name
    return "end"


def is_macro(t: float) -> bool:
    return any(a <= t < b for a, b in MACRO_RANGES)


def is_insert(t: float) -> bool:
    return any(a <= t < b for a, b in INSERT_RANGES)


def local(t: float, name: str) -> float:
    a = SEC[name][0]
    return t - a


if __name__ == "__main__":
    # 自检：段落必须无缝、总长 35.0
    edges = sorted(SEC.values())
    for (_, b), (a2, _) in zip(edges, edges[1:]):
        assert abs(b - a2) < 1e-9, (b, a2)
    assert abs(edges[0][0] - 0.0) < 1e-9
    assert abs(edges[-1][1] - DUR) < 1e-9
    assert N == 840
    print("timeline v6 ok:", DUR, "s /", N, "frames /", len(SEC), "sections")
