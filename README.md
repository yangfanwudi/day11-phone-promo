# DAY11 · 电话 · 高级感拨号视频

一句话：把「打电话」还原成一个动作——**点阵号码 → 纸上胶囊 → 长成手机 → 手拨轮 / 按下去 → 通话 → 回到人**。

一个可复现的 16:9 手机 App 概念宣传片参考包：纸/印刷视觉语言、点阵字、石墨色样机、硬切 macro 光标点击、复古拼贴手，以及克制的交互音效。

![关键帧：手机样机](https://cdn.jsdelivr.net/gh/yangfanwudi/day11-phone-promo@0caac326677e2ab39b6a43c003bd10ac72d17869/previews/06-%E6%89%8B%E6%9C%BA-9.6s.png)
![关键帧：手拨轮](https://cdn.jsdelivr.net/gh/yangfanwudi/day11-phone-promo@0caac326677e2ab39b6a43c003bd10ac72d17869/previews/07-%E6%89%8B%E6%8B%A8%E8%BD%AE-11.3s.png)
![关键帧：四屏](https://cdn.jsdelivr.net/gh/yangfanwudi/day11-phone-promo@0caac326677e2ab39b6a43c003bd10ac72d17869/previews/14-%E5%9B%9B%E5%B1%8F-30.5s.png)

## 成片

| 版本 | 文件 | 规格 |
| :--- | :--- | :--- |
| 最终重剪版（带背景音乐） | [成品（有背景音乐）.mp4](<./成品（有背景音乐）.mp4>) | 1920×1080 · 60fps · 44.5s · H.264 + AAC |
| 制作基准版（无配乐） | [v6-35s-24fps-无配乐.mp4](./v6-35s-24fps-无配乐.mp4) | 1920×1080 · 24fps · 35.0s · H.264 + AAC |

> 两支原片原样保存在仓库根目录，仓库体积约 140MB；只克隆文档可改用稀疏检出。

## 目录结构

```text
.
├── SKILL.md                    # 主题、工作流、硬规矩与验收清单
├── references/                 # 6 份制作文档
│   ├── 01_案例卡与视觉语言.md
│   ├── 02_时间轴与镜头规则.md
│   ├── 03_点击特写与拼贴手.md
│   ├── 04_声音与演讲文案.md
│   ├── 05_复现与避坑.md
│   └── 06_制作说明-原始记录.md
├── previews/                   # 15 张关键静帧
├── assets/                     # 分镜板、时间轴与手部原图
├── scripts/                    # 蒙版、预览图、时间轴生成脚本
├── examples/promo-pipeline/    # 可跑的最小渲染管线（layers + masks + tools）
├── 成品（有背景音乐）.mp4
└── v6-35s-24fps-无配乐.mp4
```

## 从哪里看起

1. 先读 [SKILL.md](./SKILL.md) 与 `references/01_案例卡与视觉语言.md`，知道为什么成立。
2. 再看 `references/02` + `03`，对照 `previews/` 逐帧看镜头、特写和手。
3. 要动手复现时读 `references/05_复现与避坑.md` 与 `examples/promo-pipeline/README.md`。
4. 全量渲染会产出约 1.9GB 帧，请复制 `examples/promo-pipeline` 到临时目录或新项目再跑。

## 使用方式

- 作为 Agent Skill 使用：把本目录复制到 skills 目录并命名为 `day11-phone-promo`（保留根 `SKILL.md`）。
- 作为参考包直接阅读同样成立，不需要安装。

## 声明

- 代码与文档基于 MIT License 开源。
- 片中涉及的角色名称、界面元素与素材仅作设计练习与学习参考；原始 Figma 文件不随包分发，相关权利归各自权利人所有。
