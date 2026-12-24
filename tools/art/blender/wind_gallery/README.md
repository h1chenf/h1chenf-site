# 云上风廊

照用户 12-23 给的图（biome_07_tower2_wind_gallery）搭的场地。用户定的大小：整张图走一遍，约三屏宽、两屏高。

一路是：石台 44 米，长阶，转角，陡阶，小露台，窄桥，最后到吊着的圆台（14 米宽）。开头的镜头就是图上那个角度。走起来路拐两次弯，镜头跟着人转，人一直往屏幕右边跑。

## 怎么跑

```bash
bash tools/art/setup.sh          # 每个新环境一次
cd tools/art/blender/wind_gallery; P=../../.venv/bin/python
$P sky.py 4096 看                 # 天，半分钟
$P melt.py                       # 蜡，只重做改过的那几堆
$P prep.py                       # 其余的形和深浅。改了任何形都要跑
$P scene.py 正 图.png 1344 8 人    # 出图，一分钟左右。镜头名见 scene.py 的 VIEWS、WALK
$P check.py                      # 面数、悬空的碎块、里外朝反的面
$P check.py 路                    # 沿路走一遍：脚下有没有地，会不会撞上东西
$P check.py 图.png                # 和概念图一块块比明暗（概念图放 /home/user/work/wind/ref.png）
$P scene.py 存 云上风廊.blend       # 存成 .blend，五个镜头都在里头
```

中间文件在 `/home/user/work/wind/`。蜡、深浅、栏杆这些工具借的是 `tailor_stage/`、`organ_hall/`、`keyhole_gate/` 里的，没改它们；`gate_check.py` 是巨门早先那份 `check.py`，巨门那边后来改成了只认它自己的尺寸。

| 文件 | 管什么 |
| --- | --- |
| `plan.py` | 尺寸总表：镜头、每根肋的位置和往外翻多少、石台、两段楼梯、小露台、窄桥、圆台、人走的路 |
| `lace.py` | 窗花格、栏杆、方柱、台阶这些镂空的东西怎么画 |
| `screen.py` | 塔墙：一根根肋、两层窗花格、墙脚、顶上的沿、挂圆台的钩 |
| `walk.py` | 人走的地方：石台、楼梯、台子、桥、圆台，还有底下撑着它们的石头 |
| `melt.py` | 蜡：一堆堆蜡烛、挂在肋上的蜡 |
| `thread.py` | 线：竖琴一样的那一把、圆台上下的两把、两根最长的 |
| `mist.py` | 雾片，还有灯罩里头那团蓝灰的雾气 |
| `sky.c` `sky.py` | 云海、积云、右上角那团旋着的卷云 |
| `paint.py` | 颜色和灯。改颜色只改 `MATS` |
| `scene.py` | 搭进 Blender、出图、存 `.blend` |
| `follow.py` | 镜头怎么跟着人走 |
| `check.py` `sheet.py` | 查毛病、拼对照图 |

## 轻量版

```bash
$P scene.py 存 /home/user/work/wind/烘.blend 无雾
$P follow.py 存 ../arena_lite_walk/scenes/wind_path.json       # 改了路或者镜头才要跑
bash ../arena_lite_walk/run.sh wind 输出目录
$P sky.py 图 输出目录/天.png
```

## 要知道的

- 太阳在灯罩后头，左上方，穿过窗花格落到石台上，地上那些亮斑就是这么来的。最里头那层细格不挡太阳，不然地上只剩碎点子。
- 设定里塔腰风廊是下雨的夜里，这里照图做成了白天。
- 蜡都有来处：蜡是从一支支烛口淌下来的，烛都立在台阶、窗台、肋腰的蜡沿上。
- 截面的点要按一个方向绕，绕反了面就朝里：Blender 里看不出来，进 Godot 是黑的或者没有。`check.py` 会报。

## 没做

- 碰撞。人走的那条路在 `plan.py` 的 `ROUTE` 里，宽窄在 `WIDE1`、`WIDE2`、`WIDE3`。
- 石台左边那头（图外面）只做到看得见的地方。
