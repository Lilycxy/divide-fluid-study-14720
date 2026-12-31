# 分流尺  /  Divide

一只橙色翻斗、一条可横移的分水刃、两只带刻度的接液槽。试着让翻斗做同一套动作，只移动分水刃，看看哪一槽先升高。

**先看 [5.5 秒演示](Divide.mp4)**。用 Blender 4.5.18 LTS 打开同目录下的 `Divide.blend`，保持 `bake/` 与工程相邻。无需安装插件、联网或打开脚本自动运行。原件已计算好居中方案，直接拖动时间轴即可。所有数值以本次工程为准。

| 观察位置 | 看什么 | 图 |
|---|---|---|
| 第 27 帧 · Loading | 水面与翻斗内壁的相对位置 | [装载](stills/02-Reservoir.png) |
| 第 71 帧 · Divider | 来水遇到分水刃 | [刃口](stills/03-Edge.png) |
| 第 72 帧 · Complete | 整机、转轴和两条水路 | [全景](stills/01-Flow.png) |
| 第 132 帧 · Readout | 居中工况的两槽读数 | [基准](stills/04-Tanks.png) |
| 第 132 帧 · Readout | 副本把分水刃左移 85 mm 后重新模拟 | [对照](stills/05-Shift.png) |

## 在哪里改

- `01 / Tip angle` 的 X 轴旋转驱动翻斗，指针通过复制旋转约束跟随。第 1、9、28、61、79、86、124、132 帧的角度依次为 0°、0°、28°、94°、113°、113°、0°、0°。
- `02 / Separator offset` 的 X 位移控制 `Knife | split crest`。活动范围为 ±95 mm。换位置后需要重新计算液体，方法见[动手题](TASK.md)。
- `Charge | initial volume` 用 Geometry 注入初始液体。九个碰撞体含翻斗、分水刃、左右槽及挡板。`FLIP | two outlets` 保留原生流体域、粒子和网格。模块化缓存包含 132 帧的配置、数据和 BOBJ 网格，共 1,848 个文件。
- 选中 `Look | Follow` 查看运动机位。另外五个相机分别为 Complete、Loading、Divider、Readout、Return。静帧用 Cycles 1440 × 1200、16 采样，视频用 864 × 720、6 采样、24 fps，无音轨。工程保留 100% 分辨率与 20 采样。
- 九个顶层集合，319 个对象，16 种节点材质。倒角、加权法线、约束、关键帧和液体模拟均可编辑。没有骨骼 Rig、几何节点、外链库、外部贴图或声音依赖。

## 核对

1. 解压到独立目录。可选运行 `python verify.py` 核对 [SHA-256 清单](SHA256SUMS)。此步骤用于未编辑的原件。
2. 可选用 Blender 逐帧比对缓存，命令见[动手题](TASK.md)。[实测报告](checks/native.json)含每帧顶点数与液面范围，[输入对比](checks/inputs.json)列出三组试验实际复核的参数。
3. [静帧索引](checks/stills.json)和[视频逐帧记录](checks/video.json)标出相机与输出信息。交付一个完整的居中工程。另两次试验仅附测量记录，左移试验另有一张同机位图。

[制作与授权](RIGHTS.md)
