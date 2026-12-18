# promo-pipeline · v6 最小可跑包

这是 DAY11 · 电话 v6（35s / 24fps）的自包含管线：脚本 + 界面图层 + 手部 mask + 音效。
**不含 840 帧（1.9GB）**；先跑 `--keys` 看静帧，再决定是否全量。

## 先决条件

- Python 3.10+；`pip install -r requirements.txt`
- Windows 字体：`C:\Windows\Fonts\simsun.ttc`（点阵中文）、`NotoSansSC-VF.ttf`（分镜）
- ffmpeg：`pack169_v6.py` 顶部 `FFMPEG` 写死了本机路径，换机器改它
- 老 ffmpeg 的两个坑：用相对路径（不要中文绝对路径）、AAC 加 `-strict -2`

## 命令

在本目录下：

```bash
python tools/promo169_v6.py --keys "6.7,12.8"   # 先验证：出关键帧到 output/d11-promo/stills169v6/
python tools/promo169_v6.py                     # 全量 840 帧 → output/d11-promo/frames169v6/
python tools/promo_audio169_v6.py output/d11-promo/audio169v6.wav
python tools/pack169_v6.py                      # MP4 + GIF + 16 格分镜
```

部分重渲：

```bash
python tools/promo169_v6.py --start 784 --end 840
python tools/promo169_v6.py --start 638 --end 656
```

## 里面有什么

```
tools/
  promo169.py            v5.1 公共函数（纸/点阵/样机）——v6 依赖，不要删
  promo_audio169.py      v5 音频合成 helper——v6 音频依赖
  promo169_v6.py         v6 渲染器（35s / 840 帧）
  promo_fx.py            screen_plate / 光标 / 网点波纹 / 印刷网点 / 纸屑
  collage_hand.py        拼贴手（生图剪影 + 报纸纹/网点/剪纸边/套色）
  promo_timeline_v6.py   时间轴（渲染/音频共用）
  promo_audio169_v6.py   35s 音效（无配乐）
  pack169_v6.py          MP4 + GIF + 分镜
output/
  d11-promo/layers/      9 张界面图层
  d11-promo/hand_masks/  press/drag + hand_masks.json
  d11-promo/gen/         4 张手部剪影原图 + manifest
  d11-promo/audio169v6.wav
  d09-四屏/layers2/      contacts/recents 5 个文件
```

## 怎么改成自己的项目

1. **换界面**：替换 `output/d11-promo/layers/` 与 `layers2/` 的截图；保持设计坐标 804×1748（拨号）/808×1748（列表）。
2. **换时间轴**：改 `promo_timeline_v6.py` 的 `SEC` / `BEAT`；渲染和音频会一起变。
3. **换特写**：`FOCUS` / `MACRO` 在时间轴里；`screen_plate()` 的 `m` 别超过 3.4。
4. **换手**：`scripts/gen_hand.py`（需要 `IMG_API_KEY`）生成新剪影，`collage_hand.py --build-masks` 重新切；或者直接换 `hand_masks/press.png`。
5. **换声音**：改 `promo_audio169_v6.py` 的事件时间；峰值压到约 -6dBFS。
6. **换输出名**：`pack169_v6.py` 里的 v6 文件名/分镜时间。

## 注意

- 全量渲染约 **1.9GB**；不要在参考包目录里直接跑，复制到临时/新项目再跑。
- `promo169.py` / `promo_audio169.py` 是 v5 依赖，不能删；v6 只调用其中函数。
- `gen_hand.py` 在 `../../scripts/`；本次 4 张原图与 mask 已随包提供，**渲染不需要 key**。
- 本包是 Windows 环境实测；`FFMPEG`、字体、源图路径在别的机器上要改。
- 原项目 44.5s 重剪版是用户自己剪的，不在此管线内；口播时间轴见 `references/04`。
