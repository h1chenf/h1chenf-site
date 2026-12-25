# 边走边拧

地底五间接成一圈，边走边拧四个钮（底子、线、颜色、人物），给用户找全游戏的底子画风。标杆间第二轮用。按键、每一档量出来的数、没过的地方，都写在 `pc/说明.txt`。

## 跑

数据不进仓库，每个新环境先备一次（要能读到 project-files）。命令都在仓库根目录跑：

```
bash tools/art/godot/knobs/setup.sh
G=tools/art/bin/godot; P=tools/art/godot/knobs
xvfb-run -a -s "-screen 0 1920x1080x24" $G --rendering-driver opengl3 --path $P -- --size 1920x1080 --room 蜡根桥 --go 20 --set 1,1,1,1,2 --shot 图.png
bash $P/pc/pack.sh 放成品的文件夹
```

`--set` 依次是底子、密度、线、颜色、人物，各从 0 数起。别的参数写在 `main.gd` 开头。打包要装 Godot 4.7.2 的导出模板，只用到 `windows_release_x86_64.exe`。

## 改

| 要改什么 | 在哪 |
| --- | --- |
| 档名、现成的几组、没过的标记 | `knobs.gd` |
| 房间怎么接、每间的主色、濡墨鹤站哪 | `walk.gd` 开头 |
| 线 | `shader/ink.gdshader` |
| 像素格子、明暗分档、颜色 | `shader/grade.gdshader` |
| 濡墨鹤的动作 | `tools/art/blender/knobs/crane.py` 存成一张图，`foe.gd` 照着放 |
| 裁缝站着的样子 | `tools/art/blender/knobs/tailor.py` 存站姿，`guest.gd` 照着放，三种人物画法在 `shader/tailor.gdshader` |

她只当模特，用来判“人物”那个钮（用户 12-25 点头的范围：不做演出，不改她的模型和动作）。站姿用“一支舞”那版的“站”。

房间的数据和 `stage.gd`、多数 shader 是从重打光那条线的“五间_自己走一遍”拿来的。

## 量

| 关 | 怎么量 |
| --- | --- |
| 跑得动 | `pc/量帧.ps1`，要在真显卡上跑，还没跑过。1060 按慢四倍折算，最坏七倍 |
| 看得清 | `--clear 数.json`，每 2.5 米量一次主角和濡墨鹤上身那块身后有多亮 |
| 动起来稳、发得出去、眼睛歇的地方 | `gates.py 录 目录`，再 `gates.py 量 目录` |

## 坑

- 相机的 `unproject_position` 不认偏轴镜头，量出来的位置是歪的。用 `walk.gd` 的 `seen`。
- 兼容模式拿不到朝向，线只能从远近算：远近的倒数在平面上匀着变，突然拐弯的地方就是棱。
- 贴图要直接读 png。让 Godot 导入的话没有缩小的几档，石头一走就闪。
