# 打架的定格

两场：打鹤在这一层，裁缝戏台在 `tailor/`（见最后一节）。

把新工程里真打出来的一格画成画：背景是黑纸上擦出来的炭笔，人和鹤是干净的整块黑，颜色只有两处给，鹤要刺过来时嘴尖先亮一下，刀架住时火星炸开。镜头、姿势、站的位置全是游戏里的，这里不另摆。

定格是一格一格离线画的，一张二十秒上下。会动的那一段是在新工程里实时跑的，在 `live/`，见“会动的”那一节。

## 跑法

先装好美术工具（`tools/art/setup.sh`）。中间结果放在 `FIGHT_WORK`（默认 `~/work/fight`），不进仓库。

```bash
cd tools/art/fight; export FIGHT_WORK=~/work/fight; PY=../.venv/bin/python
# 1. 真打一遍，存下要画的那几格（要带濡墨鹤那间房的新工程）
godot --path <taper 的路径> --fixed-fps 60 -- --script=$PWD/dump.gd --out=$FIGHT_WORK/out --at=56,84
# 2. 拆成一层层的数：房子和天光一次，人和鹤每格一次
$PY layers.py 房 天; $PY layers.py 身; FIGHT_TICK=056 $PY layers.py 身
# 3. 画
$PY paint.py                       # 没打的时候，屋里是黑白灰   → 画/静
$PY figures.py                     # 架住那一格（084）           → 画/打
FIGHT_TICK=056 $PY figures.py      # 要刺过来那一格              → 画/亮
$PY sheet.py <放到哪个文件夹>       # 和游戏里现在的样子并排
```

`dump.gd` 要在 3840×2160 的窗口里跑，没有屏幕就套一层 `xvfb-run`。

## 每个文件管什么

| 文件 | 管什么 |
| --- | --- |
| `dump.gd` | 在新工程里真打一遍，存镜头、两副身子每个点在哪、没摆姿势时在哪 |
| `cam.py` | 照存下来的镜头，把世界里的点换到画面上 |
| `room.py` | 残亭那一间：破顶、后排柱子、石板地、塌墙、两边的崖。大小和能踩的地方照游戏里的灰模房 |
| `cast.py`、`layers.py` | 每个像素是哪一块、朝哪边、照到多少天光和火光 |
| `chalk.py` | 一笔一笔的炭笔、粉笔、色粉 |
| `paint.py` | 没打的时候的屋子 |
| `figures.py` | 人、鹤、火星，和火星照出来的颜色 |

## 照着画的几条

- 人身后那一片是亮的灰，黑退到上下和两边。量过：人的明度 0.2，背后 5.4，鹤背后 6.1（按 `docs/08` 的 0 到 10）。
- 人最黑、边最利；鹤淡一档，边上岔出笔锋。
- 亮边只画在能踩的地方。
- 颜色只跟着火：嘴尖那一点金，火星照到的雾、石板、柱子。整张里鲜艳的不到百分之一。

鹤比模型描粗了两三个像素（4K 上数），头后、肩、胯上那几缕往后甩的墨是画上去的，模型里没有。

## 会动的（`live/`）

拿新工程里打鹤那间直接换样子：灰模的房子收起来，换上画好的背景；人和鹤还是游戏里那两副身子、那些动作、那些判定。`taper/` 一行没改，全靠 `--script=` 挂上去，听游戏自己的信号。

```bash
cd tools/art/fight/live
$PY plates.py                      # 出底图，十五秒 → FIGHT_WORK/底图/（要先跑过上面 1 到 3 步）
G="godot --path <taper 的路径> --fixed-fps 60 --resolution 1920x1080 -- --script=$PWD/clip.gd --plates=$FIGHT_WORK/底图"
$G --log                           # 不画，把每一格发生的事印出来（godot 后头加 --headless）
$G --out=<夹> --at=56,95,135        # 只存这几格
$G --out=段0.mkv --from=0 --to=172  # 录一段。分几份同时录，按顺序接起来，一格不差
```

没有显卡的机器上 1080p 一格要一秒多，四份一起录十一秒的片子要四五分钟。没在真显卡上量过帧数。

背景两张画叠着，一张黑白灰，一张全亮。第三张图记着每一笔要多亮的火才露出来，所以火星炸开的时候颜色是一笔一笔冒出来、一笔一笔退回去的，画本身不动。镜头平移时画跟着打架那个面走；底图只够平时那个镜头用，特写和看景要另画。

| 文件 | 管什么 |
| --- | --- |
| `clip.gd` | 排这一段：鹤哪一格出哪一招，人哪一格按什么键；存图、录片子 |
| `plates.py` | 出底图：静（黑白灰）、色（全亮）、序（每一笔要多亮才露）、丝（人和鹤身上的笔丝） |
| `look.gd` | 换样子的总管：背景、两副身子、火照到哪儿 |
| `body.gdshader`、`hair.gdshader`、`strands.gd` | 整块墨的身子；鹤边上的细毛；鹤背后甩着的几缕 |
| `fire.gd`、`tell.gd` | 架住时炸开的粉笔、火星、光圈；出手前嘴尖先亮的那一点，金的架得住，红的架不住 |
| `splash.gd`、`blood.gd` | 砍中甩出去的墨；左上角那几滴血，用粉笔点的 |
| `ground.gd`、`shade.gdshader` | 脚底的墨、溅起来的石渣、火星打在地上的人影 |
| `plate.gdshader`、`paper.gdshaderinc` | 背景：两张画之间一笔一笔地换 |

坑：

- 每一格要先 `await physics_frame` 再 `m.tick()`，还要带 `--fixed-fps 60`。不然 `move_and_slide()` 拿到的是画面那一格的时间，人几乎不动。
- 鹤模型脖子和嘴上存的朝向有一段是朝里的，照它往外描粗会越描越细。`look.gd` 里另算了一份。
- 鹤的身子拆成一片一片、每片只跟一根骨头，不然关节那儿拧成一节一节的竹子。
- 架住的时候人离鹤 3.4 米，嘴尖正好停在刀上。站近了嘴会穿过人；站远了够不着。真玩起来远近不一定，这一条还没处理。

## 裁缝戏台（`tailor/`）

同一个画法，换到一个现有的场景上：重打光那一版裁缝戏台的模型一点没改，照用户那张概念图的镜头收进来，再画。只有定格，没进引擎。

模型在另外两条分支上，先各开一个 worktree：

- 戏台和衣裙：`claude/project-thread-r6ky3q` 的 `tools/art/underground/tailor_stage/`。在那边先搭出件：`tower drape hall props dress box`，再 `curtain.py 右 摆`、`curtain.py 左 摆`、`gown.py A B C D E F G 停`。
- 裁缝的骨架和动作：`claude/project-thread-mm1if1` 的 `tools/art/blender/boss_tailor/`。

```bash
cd tools/art/fight/tailor; PY=../../.venv/bin/python
export FIGHT_WORK=~/work/tailor                      # 别和打鹤那边用同一个文件夹
export TAILOR=<戏台那条分支>/tools/art/underground/tailor_stage TAILOR_WORK=<它存件的地方>
export TAILOR_BOSS=<裁缝那条分支>/tools/art/blender/boss_tailor TAILOR_DATA=<她的骨架数据，在哪见那边的 README>
export FIGHT_HERO=<打鹤那边的 FIGHT_WORK>/out/084     # 主角架住的那一格，dump.gd 存的
$PY stage.py                      # 收模型
$PY layers.py                     # 拆成一层层的数，十五秒
$PY paint.py                      # 没打的时候     → 画/静，三十五秒
$PY bodies.py 她; $PY bodies.py 身  # 摆她的姿势，两个人各拆各的，火星照到哪儿
$PY figures.py                    # 架住那一格     → 画/架住，三十秒
$PY sheet.py <放到哪个文件夹>      # 和现在的戏台上下对照
```

重跑过 `layers.py`，要把 `FIGHT_WORK/画/存/` 整个删掉再画，里头存着上一次的笔道。

| 文件 | 管什么 |
| --- | --- |
| `cam.py` | 镜头。人站的那条线上一米是 202.5 个像素（4K），一米七五的人占屏幕高的六分之一，和平时打架一样大 |
| `stage.py`、`layers.py` | 把现有的件收成一份；每个像素是哪一块、朝哪边、布的直丝朝哪边、窗光照到多少 |
| `hand.py` | 炭笔怎么落，一笔怎么顺着布走 |
| `paint.py` | 没打的时候的戏台，一样东西一个画法：雾、窗、后厅、黑幕、白幕、衣裙、八音盒、塔、台面、裁衣台 |
| `bodies.py`、`figures.py` | 主角、裁缝、火星，和火星照出来的颜色 |

照着画的几条：

- 没打的时候整台是黑白灰，只有裁衣台上那盏小油灯跟前有颜色。刀架住的时候火星照到哪儿，哪儿才有颜色：跟前三件衣裙露出本来的布色，台面映着它们。
- 衣裙的赭、红、蓝是画这张图时配的，设定里没定过。
- 人身后是亮的雾，黑退到上下和两边。塔和黑幕只在朝着台中间的棱上蹭几笔，越往外越少；满屏撒颗粒会像电视雪花。
- 裁缝的姿势是她“平刺”那一招，前头那片刃往下压了一点，好碰到主角的刀。
