# 候选画面试看工程

裁缝戏台一份模型，几套画法按键切着看，每套过一遍五道关。标杆间第二轮用。

## 现在到哪

- 炭笔白粉（9 号）、刮蜡收色（13 号）停下了：用户说这批手绘风看多了会视觉疲劳，不当全游戏的画风，以后可以当 BOSS 战换风格的演出，现在不拿裁缝落地。
- “打了光的 3D”能看，留着试架子。它和“高精像素加亮线”要不要继续、换什么新候选，等重新找过再说。
- 没做：主角和裁缝进场、高精像素加亮线、打包。

## 加一种候选

在 `looks/looks.gd` 的 `ALL` 里加一条，写明每种料子用 `looks/` 里哪个 shader。按键、量帧、录像、量关都会自己带上它。

## 数据

不进仓库。中间数据在 project-files `art-tools/four-looks_12-25/中间数据.tar.xz`，解到 `/tmp/w`。四张贴图 `图0–3.png` 从 `art-tools/boss-arenas/裁缝/` 拿，放进 `data/`。命令都在仓库根目录跑：

```
G=tools/art/bin/godot; P=tools/art/godot/four_looks
python3 $P/import.py --cloud                       # 云端没显卡，贴图不压；打包前不加 --cloud 再跑一遍
$G --headless --path $P --import
$G --headless --path $P -s build.gd -- /tmp/w stage strokes
```

从 .blend 重出数据：`tools/art/blender/four_looks/` 里依次跑 `passes.py`、`mesh.py`，再用本工程 `--tone` 拍明暗，最后 `strokes.py`。

## 看和量

```
xvfb-run -a $G --rendering-driver opengl3 --path $P -- --size 1920x1080 --shot 图.png
xvfb-run -a $G --rendering-driver opengl3 --path $P -- --size 1920x1080 --roll 目录 --run 60 --slow 8
tools/art/bin/blender-py $P/gates.py 目录
```

| 关 | 怎么量 |
| --- | --- |
| 跑得动 | `pc/量帧.ps1`，要在真显卡上跑，旁边放打好的 `画面.pck`。1060 按慢四倍折算，最坏七倍。这份脚本还没在用户电脑上跑过 |
| 看得清 | `gates.py`：每 2 米量一次人上身那块身后有多亮。人算纯黑，敌人还没进场，没量 |
| 动起来稳 | `gates.py`：镜头每格挪四分之一像素，看画面闪不闪。纸纹爬不爬要看录像 |
| 发得出去 | `gates.py`：压成 3000 和 6000 kbps 再和原样比。两档码率是我取的 |
| 做得起 | 人记：这间房、这个角色各花了多少 |

`--bench 数.json` 在云端也能跑，但软件渲染的数不算数，只能查脚本通不通。

## 停下的两种做到哪

想法：线不是每帧重算，是先在画面上照样图那套规矩排好，再一笔笔放回模型表面，进游戏后线长在模型上，镜头动它跟着走。

- 做完的：三个镜头位置排笔（9 号 8655 笔、13 号 18856 笔），转成了 Godot 的网格。
- 没做的：给笔画和底子上色的 shader。所以**还没看过一眼画面**，像几成、抖不抖都不知道。
- 顶点里存了什么，见 `build.gd` 的 `_strokes()`。底子的配方在 `strokes.py` 的 `scratch()`、`chalk()`。
- `hero.py` 把主角的骨架、几招、跑闪跳导成数据，还没有 Godot 那头的播放。新工程 `taper/` 也在接带骨架的主角，接之前先看那边。
