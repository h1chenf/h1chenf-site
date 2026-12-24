# 双影：白衣碎壳女、黑衣面具男

照用户给的两套三视图，用代码搭出来的两个人（没用 Tripo）：模型、贴图、骨架，加上两把针剑和一束蜡线。招式不在这里做。

成品在 `/mnt/project-files/art-tools/boss-twin/成品_12-23/`，不进仓库（贴图太大），里面有 `说明.md`。还没进游戏。

## 重新出一遍

中间结果都写在 `$TWIN`（不设就是 `/home/user/work/tw/`）。参考图先放进 `$TWIN/ref/`：`w_front`、`w_side`、`w_back`、`m_front`、`m_side`、`m_back`、`sword`，都是 1024 见方的 png，存了一份在 `/mnt/project-files/art-tools/boss-twin/参考图/ref/`。

```bash
cd tools/art/blender/boss_twin        # 用 tools/art/setup.sh 装好的那个 python
python props.py                       # 剑和蜡线，约 20 秒
python build.py w && python bake.py w && python rig.py w      # 她，约 1 分半；m 是他，两个可以一起跑
python compare.py w 对照.png           # 上面是图，下面是模型，取景一样
python poses.py w 架子.png near        # 摆四个架子看关节和布（带布要设 TAILOR，见下）
python check.py w 8                   # 数腿有没有从布里戳出来，全是 0 才算过
python pack.py 输出目录                # .blend、.glb、骨架 .npz
python web.py 输出目录 网页目录          # 网页上转着看，把网页目录整个发出去就行
```

`TAILOR` 指到裁缝那只的脚本目录 `boss_tailor/`（在分支 `claude/project-thread-mm1if1` 里）。`poses.py`、`web.py`、`check.py` 借她的布料引擎让拖尾和长摆垂下来；不设就只有身子在动。

## 文件

| 文件 | 做什么 |
| --- | --- |
| `refs.py`、`comb.py` | 三视图的坐标换算、抠剪影；把 1024 的图顺着褶子和发丝梳清楚；把手挡住的那块布补出来 |
| `sdfkit.py`、`sdfkit.c`、`pm.py` | 捏形体、出网格、按格子铺布和绕圈 |
| `white*.py` | 她：身子、头发、泡泡袖、碎瓷臂甲、手和鞋、拖尾；`white.py` 拼起来、定颜色 |
| `black*.py` | 他：头和半面具、手套、裤子、靴子、外套、领子、长摆；`black.py` 拼起来、定颜色 |
| `sword.py`、`props.py` | 针剑和蜡线 |
| `paint.py` | 把三视图“照”回模型上：每个点问正、侧、背哪张看得最正 |
| `low.py`、`bake.py` | 减到游戏面数；展 UV、烘底色、法线、遮挡、粗糙、裂口（缝线）遮罩 |
| `rig.py` | 骨头和权重，名字、次序和裁缝那只一样；顺手量好腿有多粗、布里子上哪些点要防着碰腿 |
| `drape.py` | 布料：在裁缝那套上加一层密的碰撞。编动作时拿 `Drape` 换掉 `Cloth` |
| `pose.py`、`poses.py`、`check.py` | 摆架子看，乱换架子数穿帮 |
| `pack.py`、`web.py`、`web/index.html` | 打包、网页 |
| `view.py`、`shot.py`、`preview.py`、`compare.py` | 出图看样 |

## 约定

- 搭模型时一格就是图上一个像素，X 朝角色左手，脸朝 -Y，脚底是 0。换成米在 `refs.VIEW` 的 `M`：她全高 2.5 米，他 2.6 米。
- 骨架存成动作用的坐标：x 朝前、y 朝左、z 朝上，静止时每根骨头都是单位阵。骨头和 `boss_tailor/engine.py` 的一样多、一样排，换个 `.npz` 就能接着编动作；每个人不一样的尺寸（拳心、脚、胸口、挡布的粗细、头多大）也存在 `.npz` 里，用之前先换掉引擎里写死的那几个（对照表在成品的 `说明.md`）。
- 半张白面具、她的拖尾、他的长摆都是单独一件，能摘能藏。摘掉都看过，底下是完整的。
- 剑两个人同一个模型，只换贴图。原点在握把当中，剑尖朝 -Z。

## 改的时候要知道

- 图上看不见的地方是补的：她大腿后侧的裂纹是把正面的绕过去接的（`white.around`），两个人手挡住的布是从底下搬上来的（`refs.plate`），拖尾的里子是算出来的褶子（`white.lining`）。
- 背视图上两片拖尾当中那道黑是影子，侧视图上的手也不能印到布上。照图贴之前先想好哪些像素不许用（`painter` 里的 `need`、`alt`）。
- 裂口按“离黑多远”过渡，别直接混颜色，混出来是灰的，边是齐的。
- 贴图块之间要留够空（`padding`），不然缩小以后隔壁的黑会渗进白布。没有显卡的浏览器里（软件画的）白布上会冒一串针尖大的黑点，那是软件抗锯齿的毛病，网格是严的（重复点逐位相同），真显卡上没有。
- 改了形状要从 `build.py` 重跑，只改颜色从 `bake.py` 跑起，`rig.py` 每次都要跟着跑（展开以后点的次序会变）。
- 原来那套布只有 8×5 个布点会碰腿，点和点之间是空的，腿又量得太细，迈大步时小腿会从拖尾里戳出来。看图很容易漏掉，用 `check.py` 数。
- 他后摆的背缝是缝死的：缝两边的点左右各跟一半，别改回“跟胯走”，那样后仰时会裂开。后摆最上头一截压着外套下边，要跟外套走。
- 烘的时候别去读 `pack/` 里的图，会读到一半新一半旧的。
