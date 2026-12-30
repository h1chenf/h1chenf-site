# 主角新样子的粗模

试主角长什么样用的。**形象还没定，用户没点头**，这里出来的都是纯黑粗模，不进游戏，也不是设定。

能做的：把一个真人的身子套到主角现在那 31 根骨头上，穿上衣服，照做好的动作摆出站、走、跑、劈，几秒看一张黑影子，再摆进残石古亭里拍。

| 人 | 样子 |
| --- | --- |
| 甲 | 一件松的黑外衣，肩上直着落到膝盖上头，两侧开衩，软立领，高筒靴 |
| 乙 | 收腰的短上衣，前头短、后头长，立领敞着 |
| 丙 | 影子自己，什么也不穿 |

三个人的身子、头、刀、右小臂上的线都一样。

## 先备好

```bash
bash tools/art/setup.sh                     # 装工具
cd tools/art/blender/hero_look
export HERO_WORK=/tmp/hero_look             # 算出来的放哪，默认是这儿的 _out/（不进仓库）
mkdir -p $HERO_WORK && pip download anny==0.6.2 --no-deps -d $HERO_WORK && unzip -q $HERO_WORK/anny-*.whl -d $HERO_WORK/anny
export HERO_STAND=…/站定_背刀.bin           # 动捕师的放松站
export HERO_WALK=…/走_背刀_右手少摆.bin     # 动捕师的走，右手几乎不摆
export HERO_RUN=…/跑_背刀.bin               # 动捕师的跑
```

身子的底子是 MakeHuman 的网格和形变，CC0，从 `anny` 这个包里取。三段动作的格式跟 `taper/hero/data/poses.bin.gz` 一样，一格 219 个数，在项目文件夹 `art-tools/动捕_12-30/`。

## 怎么跑

都用 `tools/art/.venv/bin/python`。

```bash
python fit.py                               # 身子，两秒
python men.py 甲 calm,walkr:48,runr:10      # 穿衣服、摆姿势。一个姿势二十多秒，几个人可以同时跑
python men.py 甲 duanyue:21                 # 招式名:第几格，刀拿在手里
python peek.py calm 甲乙丙 a.png 0,35       # 黑影子和素模，几秒一张
python sheet.py b.png                       # 三个人、四个姿势排一张
python export.py 甲站.glb 甲/calm           # 导出去拍；三个人并排写 甲/calm/-2.6 乙/calm/0 丙/calm/2.6
```

`film/` 是残石古亭里拍照用的脚本和布的着色器，放进试验房的 `taper/rooms/film/`（那间房在分支 `claude/project-thread-drcvrc`，还没合），布的贴图放 `try/`。常用的几个开关：

- `--glb=名:文件,…`、`--at=站哪`、`--pics=图名:一屏几米高:镜头对着哪:脚在屏幕几成`。
- `--nomirror`：影子不进水里的倒影，只有刀和线进。`--noshadow`：影子不投影子。
- `--edge=.45:.62`：靠灯那一侧留多亮一条边（反光:糙）。
- `--more=3`：多存三格。雨丝正好划过人身上，看着像多了一把刀，换一格用。

## 改哪儿

| 想改 | 在哪 |
| --- | --- |
| 胖瘦、胸背多厚、脸的侧影 | `shape.py` 的 `person()` |
| 外衣多长、多松、袖子到哪、领子 | `men.py` 的 `coat()` |
| 裤子、靴子 | `men.py` 的 `trousers()`、`boots()` |
| 头发 | `hairs.py`，现在用 `cut` |
| 刀怎么背 | `men.py` 的 `D_`、`E_`，数是动捕师给的：斜 12 度，刀面侧过来 65 度 |

## 试过的坑

- 跑要用 `runr`（真人的跑）。`run` 是旧跑法，人往前趴，用户嫌过像大虾。
- 骨头的名字、位置、腿和胳膊的长短都不能动，动了做好的招就对不上。肩宽、胸厚随便改。
- 裤腿贴着肉、靴筒跟着小腿肚子走，黑影子看着就像光腿穿 T 恤。靴筒要直，裤子要在膝盖下头堆一点。
- 头连头发高过身高的七分之一，人就显矮显小。现在的头收了 6%，头发顶上只厚一厘米半。
- 松的外衣要按躯干算碰撞，别算胳膊，不然走起来下摆会挂在左手上。
- 袖子和身子在胯那儿离得近，揉到一起会长出一块。`coat()` 里低于肩窝的地方几乎不揉。
