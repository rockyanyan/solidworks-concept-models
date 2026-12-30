<div align="center">

<img src="docs/banner.png" alt="SolidWorks 概念建模成果" width="100%" />

<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="badge" />
<img src="https://img.shields.io/badge/34%20files-0ea5e9?style=for-the-badge&logo=files&logoColor=white" alt="badge" />
<img src="https://img.shields.io/badge/ai--generated-6366f1?style=for-the-badge" alt="badge" />
<img src="https://img.shields.io/badge/cad-6366f1?style=for-the-badge" alt="badge" />
<img src="https://img.shields.io/badge/com--automation-6366f1?style=for-the-badge" alt="badge" />

</div>

---

# SolidWorks 概念建模成果

> 🤖 **AI 生成声明 · AI-GENERATED CONCEPT**
>
> 本仓库中的 **iPhone 20「Horizon / 无界」概念设计和全部概念图，均由 AI 生成**。AI 代理根据一句自然语言需求，自行构想外观、确定尺寸参数、编写并执行 SolidWorks 自动化建模脚本、导出多视图渲染、排版生成设计板。
>
> **它不是 Apple 官方设计、不是产品预告、不是真实产品照片，也不代表任何在售或未来产品。**
> 关键词：**虚构概念 · AI 生成 · CAD 自动化能力演示**。

`AI-Generated Concept` · `Fictional Design` · `Not an Apple Product` · `Parametric SolidWorks Model`

两个用 SolidWorks COM API 参数化建模的完整案例：**iPhone 20「Horizon / 无界」虚构概念机** 与 **5559-2×2P Mini-Fit Jr. 母胶壳**。所有几何均为真实三维实体，非贴图；建模脚本可直接改参数重生成。

## 关于「AI 生成的概念图」

这里的「AI 生成」指的是**整条设计—建模—出图链路由 AI 代理完成**，而不是用文生图扩散模型画出来的插画：

| 阶段 | AI 完成的工作 | 产物 |
| --- | --- | --- |
| 概念构思 | 从「幻想一下 iPhone 20 的外观」出发，自拟设计语言、配色、部件布局与全部尺寸 | 设计参数与结构清单 |
| 参数化建模 | 编写 Python 脚本，通过 COM 直连本机 SolidWorks 逐特征建模、按面着色、写自定义属性 | `models/*.SLDPRT`、`.step` |
| 视图导出与审查 | 自动切换标准视图、导出位图、检查草图完全定义与特征错误、生成审查报告 | `previews/**/view_*.png`、`docs/*_summary.md` |
| 概念图排版 | 对渲染图做去坐标轴、暗部提亮、裁切对齐，合成多视图设计板与参考对照图 | `iPhone20_Concept_Board.png`、`5559_photo_vs_model.png` |

因此 `previews/` 下的图片是 **SolidWorks 模型视口的自动渲染截图 + AI 排版合成图**，不是摄影照片，也不是手绘或扩散模型效果图。

补充说明：

- **5559 端子胶壳是真实器件**，按厂商规格书还原，不属于虚构概念；但它的预览图与对照图同样由上述 AI 流程生成。
- 全部内容仅用于 **CAD 参数化建模与 AI 自动化能力演示**，不可用作产品宣传、外观设计依据或工程制造输入。
- 商标归各自所有者：Apple、iPhone、MagSafe（Apple Inc.），Mini-Fit Jr.、Molex（Molex LLC），SOLIDWORKS（Dassault Systèmes）。`docs/apple_logo.svg` 取自 Simple Icons，仅作徽标形态引用。

## 目录

```
models/                     原生 SLDPRT 与 STEP 通用格式
previews/                   概念设计板、对照图、多视图 PNG
  ├─ 5559/                  端子胶壳五视图
  └─ iPhone20/              iPhone 20 六视图（含底视）
scripts/                    建模 / 审查 / 出图脚本
  └─ legacy/                v2、v3 版本脚本备份
docs/                       徽标 SVG、构建日志、审查摘要
```

## 01 — iPhone 20「Horizon / 无界」

**外形**：72.0 × 148.0 × 7.20 mm，含镜头平台总厚 11.49 mm；实测包围盒 −36.22 ~ +36.22 × −74 ~ +74 × 0 ~ 11.49 mm，体积 80130.54 mm³。

| 部位 | 结构 |
| --- | --- |
| 正面 | 1.15 mm 四边等宽极窄边框、R12 连续圆角、抛光高光边；21.6 × 6.4 mm **灵动岛真实凹槽**（−49.19 mm³） |
| 前摄 | 五层光学结构：金属镜圈 / 黑圈 / 蓝宝石镜片 / 瞳孔 / 镀膜反光点；右侧 Face ID 点阵投影器、泛光感应、环境光传感器 |
| 背板 | 雾面深灰玻璃、**精确 Apple 徽标**（官方 SVG 轮廓，主体与叶片共用同一 viewBox 变换，0.22 mm 立体浮雕）、MagSafe 磁吸环 + 18 颗磁铁阵列 + 定位圈 |
| 相机 | Horizon 悬浮横梁，两端桥脚连机身、中段离背板 0.60 mm 悬空；三颗 Ø11.2 mm 九层光学镜筒（法兰 / 滚花 / 台阶 / 黑圈 / 光圈 / 镜片 / 镀膜 / 瞳孔 / 反光点），双色温闪光灯、LiDAR、激光铭牌、麦克风倒角环 |
| 中框 | 原色钛金属 + 天线隔断条；**0.38 mm 按键安装槽 + 独立圆角实体键**（外凸 0.22 mm）：音量 +/−、操作键、电源键、带 5 道防滑纹的相机控制键 |
| 底部 | USB-C 8.4 × 2.6 mm 跑道开口（切入 4.2 mm）+ 金属内衬 + 金属舌片 + 双面金触点；两侧各 4 个 Ø0.9 mm 立体声微孔 |
| 其他 | SIM 卡托轮廓与顶出孔、顶部/底部麦克风、亮银悬浮横梁分色 |

**验收**：85 个草图全部完全定义（0 个 Fix 替代尺寸），重建无特征错误，按面着色回读通过，自检 `pass`（100 分）。

## 02 — 5559-2×2P 母胶壳

型号 **DLL-5559-4R-V0**（立创商城 C22367891，浙江德利 DL42002-4R-V0），属 Mini-Fit Jr. 4.2 mm 系列，对应 Molex 5559-04P / 39-01-2040。尺寸依据厂商规格书第 7 页 2×2P 图纸，非估算。

- 总长 24.1 ± 0.5 mm；插合面 9.7 ± 0.4 × 9.7 ± 0.4 mm；含上下翼总高 11.8 ± 0.4 mm
- 2×2 方孔 3.5 × 3.5 mm，孔距 4.2 ± 0.2 mm；2/3 号腔对角下两角 0.7 mm 防呆倒角贯穿全长
- 前端顶防呆凸键、左下 45° 外倒角、顶面双纵向导轨、上下梯形翼、尾端下凸耳
- SolidWorks 实测包围盒 9.7 × 11.85 × 24.1 mm，与规格书吻合；8 个草图全部完全定义
- 自定义属性写入针脚定义（1 红 / 2 白 / 3 黑 / 4 空）

**已知差异**：最初的两视图参考图带左右水平大耳（Molex 面板安装耳版本，总宽约 15.1 mm），与实物照片、规格书的上下梯形翼结构不同。本模型按实物与规格书建，未做左右水平大耳；内部端子锁片/卡扣细节未作制造级还原。

## 脚本用法

依赖：Windows + 已安装 SolidWorks + Python（`win32com` / `comtypes`）。脚本通过 COM 直连本机 SolidWorks，自动新建零件、建模、着色、保存并导出 STEP。

```bash
python scripts/build_iphone20.py      # 重建 iPhone 20 概念机
python scripts/build_5559.py          # 重建 5559 母胶壳
python scripts/review_iphone20.py     # 导出多视图 + 审查报告
python scripts/make_iphone20_board.py # 生成概念设计板
```

各脚本顶部集中定义了尺寸常量，改参数后重跑即可。审查脚本会检查草图完全定义状态、特征错误、几何测量与外观回读。

## 参考资料

- DLL-5559-4R-V0 规格书（立创商城 C22367891），本地留存未纳入本仓库
- Apple 徽标轮廓取自 Simple Icons SVG：`docs/apple_logo.svg`

---

*AI-generated fictional concept. 由 WorkBuddy（AI 代理）通过 SolidWorks 自动化生成，用于 CAD 参数化建模与 AI 自动化能力演示；与 Apple 及文中提及的各品牌无关。*
