---
name: day11-phone-promo
description: >-
  Skill-style reference case and reproducible pipeline for a premium 16:9
  phone-app promo video: paper/print visual language, dot-matrix type, graphite
  device mockup, hard-cut macro cursor clicks, retro collage hands, and a
  restrained interaction-SFX mix. Use when planning, making, or critiquing a
  restrained editorial UI/product promo, or when a "premium dialing video"
  reference is requested.
---

# DAY11 · 电话 · 高级感拨号视频

一句话：把「打电话」还原成一个动作——点阵号码 → 纸上胶囊 → 长成手机 → 手拨轮 / 按下去 → 通话 → 回到人。

## 资源导航

| 想看什么 | 去哪 |
|---|---|
| 最终成片（44.5s，有背景音乐） | [成品（有背景音乐）.mp4](<./成品（有背景音乐）.mp4>) |
| 制作基准版（35s，无配乐） | [v6-35s-24fps-无配乐.mp4](./v6-35s-24fps-无配乐.mp4) |
| 为什么高级 / 视觉语言 | [references/01_案例卡与视觉语言.md](<./references/01_案例卡与视觉语言.md>) |
| 时间轴 / 镜头 / 动效 | [references/02_时间轴与镜头规则.md](<./references/02_时间轴与镜头规则.md>) |
| 光标特写 / 拼贴手 / 网点 | [references/03_点击特写与拼贴手.md](<./references/03_点击特写与拼贴手.md>) |
| 声音 / 44.5s 演讲文案 | [references/04_声音与演讲文案.md](<./references/04_声音与演讲文案.md>) |
| 复现 / 依赖 / 避坑 | [references/05_复现与避坑.md](<./references/05_复现与避坑.md>) |
| 原始制作记录 | [references/06_制作说明-原始记录.md](<./references/06_制作说明-原始记录.md>) |
| 可跑的最小管线 | [examples/promo-pipeline/](./examples/promo-pipeline/) |
| 15 张关键静帧 | [previews/](./previews/) |
| 分镜 / 手部原图 / 时间轴 | [assets/](./assets/) |

## 什么时候用

- 做 16:9 的 App / 界面概念宣传片，想要「印刷感、编辑感、克制」，而不是玻璃拟态/AI 花活。
- 需要把 Figma 截图做成有镜头、有因果、有触感的动态片子。
- 需要 macro 点击特写、拼贴手、点阵字、纸面/样机的一整套做法。
- 只是要找「高级感拨号视频」参考时，先看 `previews/` 和两支成片。

## 先看什么（AI 读法）

1. 本文件 → `references/01`（先知道为什么成立）。
2. `references/02` + `03`（镜头、特写、手的具体数字）。
3. `previews/` 对照逐帧；成片看节奏。
4. 要动手时再读 `references/05` + `examples/promo-pipeline/README.md`。

## 工作流

1. **定母题**：一个动作 / 一个物件 / 一个视觉系统（本 case：胶囊 → 手机）。
2. **定语言**：纸 / 墨 / 点阵 / 样机 / 点缀色；先写规则，再写代码。
3. **排时间轴**：全屏—特写—全屏的呼吸；每个交互给「按下去 → 变了」的镜头。
4. **换素材**：只换 `output/.../layers` 与 `layers2`；不动 Figma 原图层。
5. **渲染 / 打包**：先 `--keys` 看静帧，再全量；音效/打包按 README。
6. **验收**：见下；不通过不交付。

## 硬规矩（不要做）

- ❌ 不改用户 Figma 图层；只读截图/导出；要动先问。
- ❌ 不做 AI 味缓动：不弹跳、不从 scale(0) 起、不无限循环；进 ease-out，出更快。
- ❌ 不做「平」的片子：全片只有一种居中推近、没有景别对比，必加特写/手/前景层。
- ❌ 界面不能像悬浮截图：必须有样机框、贴屏、同心圆角、接触 + 环境双层影。
- ❌ 字体不要默认无衬线：本 case 是 5×7 点阵数字 + 宋体 1-bit 点阵中文。
- ❌ 特写不要无限放大：源图 725×1568、正常屏 430×930，特写 2.8–3.4× 上限；用印刷网点包住。
- ❌ 不照抄参考构图；要能回答「这个视觉决定替内容说什么」。
- ❌ 尾卡不要还在动：最后 0.6s 静止（相机、纸屑、标题都停）。

## 验收

- [ ] 规格：1920×1080 / 24fps（或重剪版 60fps）/ 时长按版本 / 帧数正确 / H.264+AAC。
- [ ] 每个点击有可见因果：按下有 pressed 态 + 波纹/阴影变化，切回全屏时结果已发生。
- [ ] 手机是真机感：边框 5% 屏宽、`screen_r = body_r − bezel`、灵动岛/侧键/胶圈/投影齐全。
- [ ] 特写不糊：1:1 看胶囊/挂断/顾言行的上采样，网点压住；没有明显锯齿。
- [ ] 手：只露手掌/手指，手腕出画；指尖落在轮/胶囊上；投影落在屏上。
- [ ] 节奏：没有连续两段同速推近；特写硬切进出；尾卡 0.6s 静止。
- [ ] 声音：无配乐版只有交互音效，峰值≈-6dBFS，静音段只有底噪。
- [ ] 干净：没有动 Figma、没有把 key 写进文件、没有把 1.9GB 帧塞进参考包。

## 安装成全局 skill（可选）

把本目录复制/软链到 skills 目录，并把目录名改成 `day11-phone-promo`，保留根 `SKILL.md` 即可；不安装也能作为参考包直接读。

## 来源

原项目：`D:\Projects\AI研究\figma插件`（DAY11 · 电话，作者钟鑫，2026-12-01）。v6 35s 与 44.5s 重剪版见根目录。
