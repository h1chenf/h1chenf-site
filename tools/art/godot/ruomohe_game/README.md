# 濡墨鹤进游戏（12-17）

把濡墨鹤从“残亭里一张会晃的静止剪影”换成会打的城外精英：Gemini 给的四招（点墨、拖笔、鹤步折返、悬针）、
暗的失衡值（砍腿攒、腿抖提示、跪折垂头）、血到红线斩颈处决。动作是 `tools/art/blender/ruomohe` 烘的 21 段帧。

## 放进工程的文件

`game/` 下的 14 个文件按同样的路径放进可玩版工程（`烛城开场灰盒_落壁影`），另加动作图集：

| 文件 | 改了什么 |
| --- | --- |
| `oil/crane.gd`（新） | 鹤本体：状态机、四招、二阶段、失衡、跪折、处决、挨打的四块（头/颈/腿/身子）、出手框、特效事件队列 `fxq` |
| `oil/crane_view.gd`（新） | 鹤的画面：倒影、地上的墨、鹤本身、`front` 层（墨珠、金芒、斩颈刀光、悬针滴墨） |
| `oil/shaders/crane_figure.gdshader`（新） | 墨剪影 + 干笔吃边 + 雾边 + 挨刀提亮 + 檐口线以上不画 + 死后从上往下化墨 |
| `oil/shaders/crane_reflect.gdshader`（新） | 湿地倒影（同 reflect.gdshader，透明度从图集编码里拆） |
| `oil/shaders/ink_stain.gdshader`（新） | 贴地的墨渍（边是笔触噪声，不是正圆） |
| `oil/art/crane/*.png` + `crane_anim.json`（新） | 21 张图集 + 判定表，15 MB，不进仓库：project-files `art-tools/ruomohe-moves/进游戏_12-17/工程改动/oil/art/crane/`，或按下面“重新烘图”生成 |
| `oil/oil_room.gd` | 用 `Crane` / `CraneView` 换掉 `crane_target.gd` 和那张静止鹤；图集进预取表 |
| `room.gd` | 残亭的 `enemy` = 鹤（main.gd 给它 player / fx，开打时显示血条） |
| `rooms.gd` | 残亭右墙 x1 5052 → 5118（主角能钻到鹤喙底下、挤到鹤身后，撞墙停在右边柱脚石台前）；新加 `cap_x` 给截图用 |
| `main.gd`（CRLF，别改成 LF） | `--capture` 走进残亭时停在 `cap_x`（19–21 构图不变） |
| `oil/oil_test.gd` | 同上，按 `cap_x` 停 |
| `art_cache.gd` | 鹤的图集是灰度+透明 PNG，读进来原样当 RG8 用（R = 明度，G = 编码），不同显卡后端通道排法一样 |
| `player.gd` | 敌人的出手可以带 `from_x`（出手的人在哪）：鹤喙刺穿主角站的地方时，框中心在主角身后，架刀的正面判断和挨打的击退方向按 `from_x` 算 |
| `selftest.gd` | 进残亭后多 8 步打鹤（见下） |
| `怎么玩.txt` | 鹤的招式、怎么打、调手感在哪、备份位置 |

`oil/crane_target.gd` 和 `oil/art/crane.png / crane_mask.png / crane.json` 不再用了，留着不影响。

这批文件是在用户电脑 12-17 11:33 那份工程上改的（已装油画残亭、画面外框；残烛暖光还没装）。
以后别的线程再改 `oil_room.gd`、`player.gd`、`main.gd`、`selftest.gd`，要在用户电脑当时那份上合并。

## 怎么打（摘要，详见 `怎么玩.txt`）

- 点墨：颈缩 Z 字、喙尖一点金芒 = 能架；架住喙插地约 1.2 秒白打。判定是整根喙（1.12–1.42 秒）。
- 拖笔：贴地横扫，跳过去。
- 鹤步折返：3 秒内腿上挨第三刀触发，连踢两下（不亮金芒，架不住）、后滑、45° 斜啄炸墨。
- 悬针（半血）：上檐倒挂，身子藏进檐影只垂喙；檐影里先甩下一滴墨标落点，落地约 0.3 秒后竖针扎下来；三下后扎地挣扎 3.2 秒。架不住。
- 失衡：不显示，砍腿攒，快满鹤腿发抖；满了跪折、头垂到刀的高度，砍头/颈伤害 ×2；血到 20% 以下跪折 = 斩颈处决。
- 调手感：`oil/crane.gd` 开头的 `@export`（血 24、红线 0.2、半血二阶段、每刀失衡 0.2、腿抖 0.6、跪 2.2 秒、悬针间隔 16 秒、挣扎 3.2 秒、醒来距离 6.2 米、活动范围 −2.8…2.3 米）。

## 几个坑

- 图集的透明通道编了两样东西：≤100 = 边上像素的覆盖率（c/100），>100 = 实心、离轮廓 1+(c−100)/155·23 像素（干笔吃边用）。单调，所以线性过滤没问题。
- 渲染器是 gl_compatibility，LA8 贴图的通道排法不保证，所以 art_cache 把它重解释成 RG8。
- 判定和画面在两个世界：判定在像素世界（34.29 px = 1 米），画面在油画米；`crane.gd` 的 `px` 是鹤脚下的像素 x。
- 悬针每一啄：鹤缩进檐影时最多横挪 0.45 米，让喙尖对准主角；滴墨的 x 就是这一啄扎下去的 x（自检逐个比对）。
- `fxq` 每个事件带序号 `k`，`crane_view` 按序号取，同一帧不会取两次。
- 斩颈刀光只在 `_execute` 里按主角出刀方向发一次（death 段里的 cut 事件不再发，不然会多一道反向的）。
- 右墙 x1 = 5118（油画 2.79 米），主角撞墙时身子正中停在 2.62 米，脚尖到右边柱脚石台前（石台从 2.9 米起）。石台是一级级的石块，看着像能跳上去，现在是墙。

## 跑法

```
# 自检（不开窗口）：49 条，云端约 76 秒
godot --headless --path 工程 -- --selftest
# 截图对比：00–18 必须和改之前逐像素一致，19–21 是残亭
xvfb-run -a -s "-screen 0 1920x1080x24" godot --path 工程 --rendering-driver opengl3 --fixed-fps 30 -- --capture 目录
```

打鹤的 8 步自检：走近鹤醒来停在 2.6 米推近镜头；点墨亮金芒、在出手时架住 → 喙插地；趁卡住砍头；
失衡 0.85 时砍腿 → 跪折；跪着砍头两刀（伤害 ×2）→ 起身失衡清零；半血悬针（硬挡照样挨 2 血、滴墨落点 = 啄的落点、
第三下扎地、挣扎时能砍、之后进冷却）；血到红线砍头 = 斩颈处决、化墨、留一摊墨；走回崖脚。

看鹤每段动作在残亭里的样子（云端，不装进用户工程）：把 `test/crane_test.gd` 放到工程的 `oil/crane_test.gd`，
在 `main.gd` 的 `--oiltest` 那段后面加：

```gdscript
	var cti: int = args.find("--cranetest")
	if cti >= 0:
		var ct: Node = load("res://oil/crane_test.gd").new()
		ct.main = self
		ct.dir = args[cti + 1]
		DirAccess.make_dir_recursive_absolute(ct.dir)
		add_child(ct)
```

然后 `xvfb-run ... --fixed-fps 30 -- --cranetest 目录`，`python3 test/sheet.py 目录 拼图.jpg` 拼成一张看。

## 重新烘图

在 `tools/art/blender/ruomohe/`：

```
SAMPLES=16 ../../bin/blender-py anim.py 帧目录 --ppm 205.714 --light duel --bake 1     # 21 段 418 帧，约 15 分钟
python3 pack_game.py 帧目录 工程/oil/art/crane --ink                                  # 笔锋化 + 打图集，4 进程约 8 分钟
python3 pack_game.py --rehit 工程/oil/art/crane                                       # 只改了 clips.py 的 hits：几秒，不重打图集
```

`--ink`（12-18 起游戏里用这一版）：每帧打图集前过一遍 `inkify.py`，把 3D 渲出来干干净净的几何边改成毛笔画的样子，
对着原画 B1 调的：飞白（顺笔一道道细亮丝，靠边的毛更干，粗笔芯里墨足）、毛边（轮廓外顺笔伸出的细毛）、笔压起伏、
拖笔淡墨（腿两侧、脚下半透明的灰丝）、细墨丝时浓时淡、脚下贴地横着洇开的墨；喙和头（喙尖—头这条线 7.5cm 内）保持实墨。
噪声钉在髋上，粗细起伏每帧同一套，细毛和飞白三套轮换（12 fps 下像一帧一帧重画的）。crane_anim.json 里记 `"ink": true`，
crane_view.gd 见到它就把 shader 的 edge_eat 关掉（不然淡墨会被再吃一遍）。不加 `--ink` 打出来和 12-17 那版一样。

## 装机记录

- 12-17：用户电脑先备份被替换的 9 个文件到 `game\_濡墨鹤会打前备份_落壁影_12-17`（有说明.txt 写怎么退回），
  再写进 36 个文件（14 个代码 + 22 个图集），md5 和云端一致。
