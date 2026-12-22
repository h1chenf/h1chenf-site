# 濡墨鹤

城外精英。游戏里的行为在 `game/oil/crane.gd`，画法在 `game/oil/crane_view.gd`，怎么打写在 `game/怎么玩.txt`。

## 文件

| 文件 | 做什么 |
| --- | --- |
| `crane.py` | 程序化建模和 21 根骨头，尺寸逐点量自概念图 |
| `poses.py` | 四招（点墨、拖笔、鹤步折返、悬针）的关键姿势 |
| `poses2.py` | 鹤舞版的 29 个关键姿势，还没做成动作，等用户看过再定 |
| `clips.py` | 21 段动作的节奏、事件和出招判定 |
| `anim.py` | 在关键姿势之间补帧，逐帧渲染 |
| `inkify.py` | 把渲出来的几何边改成毛笔的样子 |
| `pack_game.py` | 打成游戏用的图集和判定表 |
| `pose_sheet.py`、`anim_strip.py` | 拼成姿势图、逐帧图给人看 |
| `scene.py`、`compose.py` | 残亭场景。油画房间的 `oil/stage.py` 也用它 |

## 重新出图

在这个目录里跑：

```bash
SAMPLES=16 ../../bin/blender-py anim.py 帧目录 --ppm 205.714 --light duel --bake 1       # 21 段 418 帧，约 15 分钟
../../.venv/bin/python pack_game.py 帧目录 ../../../../game/oil/art/crane --ink           # 笔锋化并打图集，约 8 分钟
../../.venv/bin/python pack_game.py --rehit ../../../../game/oil/art/crane                # 只改了 clips.py 里的判定：几秒
```

游戏里用的是带 `--ink` 的这一版。

## 摆姿势的规矩（用户 12-17 点评）

- 两膝任何时候不往里并（不许内八）。
- 起跳和出招先蓄后发，头领着身子走，颈和喙慢半拍，两条腿不同步。
- 抬起来的腿膝盖往后折，脚尖垂着；撑地的腿绷直。

## 坑

- 图集的透明通道编了两样东西：≤100 是边上像素的覆盖率，>100 是实心像素离轮廓多远。游戏里 `crane_figure.gdshader` 拆开用。
- 判定在像素世界（34.29 像素 = 1 米），画面在油画房间的米数里。
- 悬针每一啄之前先滴墨，墨滴的 x 就是扎下去的 x，自检会逐个比对。
- `inkify.py` 的噪声钉在髋上，换动作时粗细起伏不会跳。
