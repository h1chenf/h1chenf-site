# 裁缝（BOSS 3，银发版）：模型、骨架、招式、关键姿势图

> 动手前先按仓库根目录 `CLAUDE.md` 读 `docs/08-美术统一感规范.md`。招式名字、节奏、二阶段的路数都是工作稿，用户点头前不算定案，也不装进游戏。

用户定过的（12-22）：银发版，用 Tripo 建过一次，够用；身高是主角的 1.5 倍（2.62 米，含高跟），不加大；**没有任何台词**；普攻打不飞、打不断她；不许“一刀过去停住摆姿势，然后才出伤害”。

## 数据

大文件不进仓库，在项目文件 `art-tools/boss-tailor/` 里（`模型_第1次/`、`绑骨_第1版/`）。拷到一个目录，用 `TAILOR_DATA` 指过去：

| 文件 | 是什么 | 谁生成 |
|---|---|---|
| `src.glb` | Tripo 出的原模型（项目文件里叫 `模型_第1次/model.glb`） | 用户批准过的那一次，别再跑 |
| `half_blade_prop.png` | 半片剪刃单物图（`tailor_silver_04_half_blade_prop.png`） | 用户的图 |
| `tex0.jpeg` `tex2.png` | 底色、法线 | `model/s1_import_glb.py` |
| `tailor_rig.npz` `ao.npy` | 骨架、权重、布点；遮挡 | `model/s2` 到 `s5` |
| `shear_low.npz` `half_shear_tex.png` | 剪刃模型和贴图 | `model/shears.py` |
| `hero_poses.npz` | 主角的几个黑色剪影，只用来比大小 | `hero_silhouette.py`（要主角那套 `body3.py`） |
| `LXGWWenKai-Regular.ttf` | 出图用的霞鹜文楷 | 自备 |

## 跑法

要 Python 3.13、`bpy numpy scipy scikit-image numba pillow fast_simplification`，Godot 4.7，`xvfb-run`。

```bash
export TAILOR_DATA=~/tailor_data TAILOR_OUT=/tmp/taper_tailor GODOT=/path/to/godot PYTHON=python3
# 从原模型重搭骨架（约 20 秒；平时不用跑）
for s in s1_import_glb s2_label_parts s3_skeleton s4_cloth_rig s5_occlusion shears; do $PYTHON model/$s.py; done
# 摆动作时看灰模，顺便打印自检（滑脚、够不着、刀尖入地、穿身、关节一跳）
$PYTHON preview.py sanbu t=0,24,40,80,120 cols=5
# 重出给用户看的姿势图
./render_sheet.sh "sanbu huaxian" "0"
```

## 进游戏（现在只在云端试打，没装给用户，也没进 `game/`）

```bash
$PYTHON bake_game.py all          # 动作、伤害框、模型烘成游戏读的数据，约一分钟；只改了几招就 clips 招名 …，只改了数就 pack
$PYTHON bake_game.py reach        # 每一刀在她面前多远挨得着，看有没有贴身的死角
./try.sh build                    # 拼一份试打副本（底要带 feel/ 新手感，用 BASE 指过去）
./try.sh bot fight 3 60 log       # 假人打一遍，不开窗口；假人有哪几种、能加什么选项，见 game/zz_test/tailor_bot.gd 开头
./try.sh shots 目录 sanbu:35,40,45:2.0:1      # 某一招某几格的画面
./try.sh film 目录 9 11 dodge 41              # 第 9 到 11 次换动作的衔接画面，号照 log 印的
./try.sh test                     # 装了她以后，游戏原有的四条自检
```

- 她不改别的敌人，只在 `player.gd`、`room.gd` 里按锚点插几行（`patch_game.py`）：投技抓人、封一项能力、房间自己指定场地。锚点对不上会停下来报错，不乱改。
- **怎么打和怎么画是分开的**：`tailor.gd` 只管打，`tailor_view.gd` + `tailor_body.gd` + 着色器只管画。最后要什么画风还没定（用户：画面里不能像一个 3D 人物），现在是活的 3D 直接渲，算临时的；换画法不用动打架的部分。
- 挨打、失衡、被架开用全游戏共用的 `feel/body.gd`，数在 `feel/分级表.json` 的 BOSS 那一级，这里不另写。她自己的数（远近、一句几招、歇几拍、封多久）全在 `fight_table.py` 的 `FIGHT`。

她怎么打（都是起步的做法，用户没逐条点过头）：

- 一拍 40 格，三拍一小节正好两秒。招按句出（`FIGHT` 的 p1、p2），一句打完歇两拍，那是还手的时候。
- 圆舞（一、二阶段都有）有三个版本，前 50 格一模一样：大步；小步 `_jin`（主角贴着她、或者前面没地方）；回身 `_hui`（第一刀被闪到背后，只转半圈，面朝他打后两刀）。起转那一格看一眼主角在哪再定。
- 一阶段绕到她背后会挨背刺；二阶段没有背刺，挨多了刀她就滑开再杀回来。坠裁在天上的时候跟着主角挪落点，扎下来前锁死。
- 粉线弹在主角那会儿站的地方，之后不再动。剪断腕上的线封一项能力，砍中她三下或者十秒还回来；影穿封着的时候不出只能靠影穿躲的招。

自检要看的几样：假人被哪一刀打中（只会躲、只会架的都该是空的）、她站着最久几秒（超过四秒多半是有个站位她什么都出不了）、三种版本的圆舞都出过、会还手的假人 0 死打得赢、只会贴脸乱砍的（greedy，两个阶段都要）一局都赢不了。

## 文件

- `taper_math.py`：向量、旋转、时间线 `Curve`、落脚 `Feet`、刀转的斜面 `plane/wheel`。从主角的 `body3.py` 抄来的公共部分。
- `engine.py`：动作引擎。一招 = 一个 `Move`，`m.key(tick, ...)` 写姿势（同一个 tick 再写一遍 = 改掉前面的），`build()` 出每 tick 全身，`check()` 自检。`shorter(k)` 同一招走小步，`about(t0, t1)` 一整圈改成半圈。
- `cloth.py`：裙摆（左右两片各 8×5 个布点）、前襟、长发，每 tick 真算，会自己飘，不穿腿。
- `moves_phase1.py`：圆舞三步、踩线滑斩、飞刃回线、合剪、邀舞、转离、背刺、挑空。
- `moves_phase2.py`：剪尽（转阶段）、圆舞合剪、纺锤突刺、弹粉线三裁、坠裁，还有被架开、瘫、踩线滑行、落败。
- `moves_extra.py`：进游戏才用得上的：循环站架、二阶段的滑行、被架开、瘫，圆舞的小步版和回身版。
- `move_list.py`：招名 → 编排函数。
- `fight_table.py`：哪几格有伤害、架不架得住、预警在哪、出招的远近和一句一句的编排。
- `bake_game.py`：烘成 `boss/tailor/data/`。剪刃换手、脱手的那几格会揉一下（`settle`）；线头系在哪只手、哪片刃也记下来，换招时跟着走。
- `game/boss/tailor/`：游戏里的脚本。`game/zz_test/`：云端试打的房间和假人，不装给用户。
- `key_sheet.py` `export_godot.py` `godot_sheet/`：姿势图排版，Godot 无头渲染人和剪刃。

## 坑

- Tripo 的贴图坐标是按面角存的，不是按点；V 从下往上，进 Godot 要翻。
- 模型右手、左手都多长了一截第六指，`s3` 里压掉了。
- 合剪时铆钉放太高会挡脸，放太远两只手够不着指环。
- 刃停着不动时要让刃面朝镜头（`edgeR/edgeL=90`），不然侧面只剩一条线。
- 脸在侧视图里只看得见头发，所以 `LOOK3` 让她的脸往镜头这边让 26 度。
- 前襟窄，布料里限制了它往两边最多甩多少（`lat`），不然会翻到大腿外侧。
- 前臂拧过半圈，角度从 180 度那边绕回来，画面上会一格之内拧一整圈：`_unroll` 逐格挑不绕的那条。
- 胳膊肘、手腕朝哪边是按姿势猜的，伸直的那一格会翻面：限制每格最多转多少度。
- 接动作时骨头要按“相对胸口、相对胯”各走各的近路，一节一节相对父骨去转，手会抡一大圈。
- 左右翻过来画（`facing` 换边）会把转圈的方向也反过来，所以半路转身不能靠翻，要单做一个版本（`_hui`）。翻面只放在站定了接下一段的时候。
- 截图时 3D 那边的位置要手动推一把（`force_update_transform`），不然 2D 已经翻过来了、3D 还是上一格的，人会跑到屏幕另一头。那是截图的毛病，不是游戏的。

## 还没做

- 姿势等用户点头，点头前动作都是草稿：落地、拔剪、扑空收刃、换招这些图上没有的更是。
- 主角“被请住手”的图：现在借受击的那一张，手没抬起来，看着像要剪他的头。要用主角那套 `body3.py` 补一张。
- 真正的场地（针塔二层风廊）：净高至少 6 米（坠裁跳起来头在 5 米）；主角走得到的边比她的边最多宽 1 米，再宽他缩在墙角她就够不着。
- 两首主题曲的拍子还没量，量完把一拍 40 格对上去。
