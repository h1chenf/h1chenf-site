# 巨针线轴长廊

两边敞着的石廊，斜插着大针，滚着线轴，黑线被风吹得横着飞，柱子上挂着蜡。照用户 12-23 发来的概念图搭的，赶路用，不放 BOSS。

走法：进门先看到图上的角度，镜头再转到侧面，人往右跑三屏。

## 有什么

| | 做细版 | 轻量版 |
| --- | --- | --- |
| 干什么用 | 出图、当母版 | 放进游戏 |
| 三角面 | 262 万 | 62 万 |
| 灯 | 天光加几盏大灯 | 0，光在贴图里 |
| 从哪来 | `scene.py` | `light.sh`，照做细版减面、烘光 |

X 顺着廊往右，人沿 Y = -1.6 跑，侧面的镜头在 -Y 那边 16 米外，一格一米。尺寸全在 `plan.py`。

## 怎么跑

```bash
bash tools/art/setup.sh                                                      # 每个新环境一次
cd tools/art/blender/needle_gallery
../../.venv/bin/python scene.py 图 图.png 1920 24                             # 概念图上的角度，约四分钟
../../.venv/bin/python scene.py 侧10+,侧28+,侧46+ 屏.png 1920 24              # 侧面三屏，带 + 的放一个主角比大小
../../.venv/bin/python check.py                                              # 里外反的、悬空的、挡在人前头的
bash light.sh                                                                # 轻量版，约四十分钟，产出在 tools/art/godot/needle_gallery/stage/
```

中间文件在 `~/work/gallery/`，要换地方设 `STAGE_WORK`。第一次跑要淌蜡、算缝里的深浅，多花几分钟；形状没变的件以后不重算。

| 文件 | 干什么 |
| --- | --- |
| `plan.py` | 尺寸表、两个镜头 |
| `nave.py` | 柱子、拱顶、栏杆、花格窗、楼板，还有第三屏那扇缝到一半的窗 |
| `lace.py` | 花格：`web` 是像冻硬的蕾丝那种，`vine` 是离镜头最近那根柱子上缠的银枝和小花 |
| `sewing.py` | 针、线轴、地上的线、吊灯 |
| `hair.py` | 飞着的黑线 |
| `pour.py` | 蜡：真的往下淌一遍，碰到石头会绕、会堆 |
| `weather.py` | 天，还有风里的蜡屑 |
| `front.py` | 每片面朝哪边：里外反的翻过来 |
| `depth.py` | 缝里压暗、棱上提亮 |
| `paint.py` | 材质、灯、雾 |
| `scene.py` | 搭进 Blender，出图 |
| `light.py` | 轻量版第一步：减面，去掉看不到的，展开 |
| `light_bake.py` | 第二步：把光和颜色烘进贴图 |
| `light_pack.py` | 第三步：打成 glb |
| `compare.py` | 轻量版和做细版同一个镜头对着减，圈出差得最多的几处 |

搭的时候借了 `tailor_stage`、`organ_hall`、`keyhole_gate` 的工具箱，减面、去噪点借了 `arena_lite` 的。

## 放进 Godot

试看工程在 `tools/art/godot/needle_gallery/`：

```bash
tools/art/bin/godot --headless --path tools/art/godot/needle_gallery --import
tools/art/bin/godot --path tools/art/godot/needle_gallery -- --shot 图=图.png --shot 侧28=侧.png --fine
```

不带 `--shot` 就开窗口：左右键跑，空格从头再转一遍镜头。里头的主角借的是 `game/loco` 里现成的跑，只为试看；录一段短片的命令在 `main.gd` 开头。

放进游戏时用 `gallery.gd`：`open(目录, 模型名)` 装上，`swing` 从 0 推到 1 转镜头，`aim(镜头, x)` 摆镜头，`wind` 管风多大。没做碰撞。

## 两个方向怎么兼顾

光是死的，贴图里的反光只对着一个镜头算。这里有两个镜头，所以：

- 面分两组。从侧面看得到的，照侧面烘；只有进门和转镜头时才看得到的，照图上的角度烘。
- 近处两枚针和左边的线轴两边都看得很清楚，各烘一份，转镜头时换。
- 地面也烘两份：图上那份投影着贴，侧面那份铺平了贴。
- 靠镜头那排柱子和栏杆会挡住人，转到侧面时一颗颗点着隐掉。侧面那几张图里它们不在，也不留影子。

## 坑

- 朝里的面，Blender 渲着看不出，烘出来是一块黑。有两种：镜像摆的件（负的缩放）并成一件以后整件朝里，`light_bake.py` 里并之前先翻过来；一件里头有几片搭反了，`front.py` 站到各个镜头里看一遍，见着背面的翻过来。
- 同一件里两块网格用同一种料子会重名，`light.py` 只留得住一块。先并成一块再放进 `Part`。
- 比 8.8 还亮的留给火和招式。做细版在合成里收（`paint.fog`），烘的贴图存的时候收（`paint.shoulder`），两边要一起改。
- 线的带子每一节两个点叠在一处，引擎导入时自动减面会把它整条减没；`gallery.gd` 装的时候重做一份不减的。
- 天的着色器别写 `depth_draw_never`：引擎会把它当透明的画，盖到线的前头。
- `flow.py` 在多进程里出错时会卡住不退，看着像在算。跑超过十分钟就停下来，单独跑一件看报错。
- 出图时画天的那一层要把模型关掉（`scene.py` 里的「物件」），不然它也画一遍模型，线会变成一截截的虚线。
