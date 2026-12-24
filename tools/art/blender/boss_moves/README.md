# BOSS 专属招式：分镜和会动的样片

裁缝、垂蜡檐羽、双影、彩窗白骑士、满壳的自己，五个 BOSS 各五招。
每招先摆三四格分镜，每个 BOSS 再挑一招做成会动的样片，给制作人看招式像不像样。
这里出的是样图，不进游戏。招式都还是提案，他点头的才往下做。

出好的图、片子和素材包在项目文件 `art-tools/boss-moves-storyboard_12-23/`。

## 怎么跑

用装了 `bpy` 的 python，在这个目录里跑。另外要装 `numpy scipy Pillow numba opencv-python-headless manifold3d embreex triangle`，各 BOSS 的引擎要用：

```bash
py=../../bin/blender-py
export TAPER_BOARD=~/taper_board TAPER_ASSETS=~/taper_assets TAPER_ENGINES=~/taper_engines   # 说明在 where.py

$py pose_hero.py                    # 1. 姿势册：每个人一本，存成 pose/*.npz。后面写上姿势名就只重算那几个
$py pose_tailor.py; $py pose_eave.py; $py pose_hidden.py
$py twin_rig.py unpack; $py pose_twin.py; $py knight_mesh.py

$py t_boards.py lo T1a              # 2. 分镜：lo 是小图，先看构图；去掉 lo 出 1120×700 的正式图，在 out/
$py sheet.py 总览.jpg 5 360 T1a T1b T1c      # 拼一张总览

$py anim_xhai.py him                # 3. 样片：先把每个人的动作算出来
$py anim_xhai.py hero
$py anim_xhai.py pose 3             #    每 3 张取 1 张画成灰模连环图，动作在这儿改到满意
$py anim_xhai.py clip 47 48         #    试一张带光带特效的：第 47 张，到 48 为止
./clip.sh anim_xhai.py xhai 86 满壳的自己_劈海        # 出全部画面、编成 mp4，在 film/
```

一张分镜 40 秒左右，样片一张 20 到 30 秒，四个进程一起跑时一段 10 分钟上下。

只改火、刀痕、光这些后期的时候，前面加 `REUSE=1`：身子已经渲过的不再渲，一张几秒。姿势、模型、贴图动过就别加，它只认大小，不认新旧。

| 招 | 脚本 | 先算谁 | 画面名、张数 |
|---|---|---|---|
| 裁缝，立剪 | `anim_tlijian.py` | `her` `hero` | `tlijian` 86 |
| 垂蜡檐羽，倒挂回马枪 | `anim_edao.py` | `it` `hero` | `edao` 63 |
| 双影，抛接 | `anim_wtoss.py` | `him`，再 `her`（要读他的手在哪），`hero` | `wtoss` 76 |
| 彩窗白骑士，倒窗 | `anim_kdao.py` | `hero`（骑士边画边算） | `kdao` 93 |
| 满壳的自己，劈海 | `anim_xhai.py` | `him` `hero` | `xhai` 86 |

## 文件

| 文件 | 做什么 |
|---|---|
| `stage.py` `rend.py` `comp.py` | 台子和镜头、放人进去渲、把人叠到场地上再画刀痕、火星、水花 |
| `flat.py` `sheet.py` | 灰模侧视图、拼总览 |
| `pose_*.py` | 五本姿势册（骑士的在 `knight_fit.py`） |
| `t_` `e_` `w_` `k_` `x_boards.py` | 五个 BOSS 的分镜，每格一个函数 |
| `tstage.py` `gown.py` | 裁缝的戏台、十四件裙子 |
| `bell.py` | 檐羽的大钟房 |
| `hall.py` `twin_rig.py` `twin_rend.py` | 白蜡双拱大殿；双影两个人的骨架、布、贴图，姿势照裁缝的尺寸写，换成各人的身材 |
| `knight_mesh.py` `knight_fit.py` `knight_rend.py` | 从骑士成品里取 165 件的点、法线、贴图；一件跟一处关节摆姿势；彩窗投下来的光 |
| `hid_rend.py` | 白岸、掉壳、线环、新月剑气 `moon()`、掀起来的海 `swell()`；会动的海在 `anim_xhai.py` 的 `sea()` |
| `anim_hero.py` `anim_*.py` | 会动的样片 |
| `page/` | 那一页的源文件（图和片子不进仓库） |

## 要先备好的

动作引擎分在几条分支上，合进 `main` 之前用 `git worktree` 各摆一份，再把 `tools/art/blender/` 下面那个目录链到 `TAPER_ENGINES` 里：

| `TAPER_ENGINES` 里 | 给谁用 | 分支 |
|---|---|---|
| `anim/` | 主角 | `claude/project-thread-4fwzq1` |
| `boss_tailor/` | 裁缝，双影的动作也用它编 | `claude/project-thread-mm1if1` |
| `boss2/` | 垂蜡檐羽 | `claude/project-thread-r4xnr7` |
| `boss_twin/` | 双影的布 | `claude/project-thread-vvhipu` |
| `boss_hidden/` | 满壳的自己 | `claude/project-thread-jbgcjp` |

`TAPER_ASSETS` 里要有下面这些，都从项目文件 `art-tools/` 里来：

| `TAPER_ASSETS` 里 | 从哪来 |
|---|---|
| `tailor/` `eave/` `hall/` `stage/` `bell_raw.png` | `boss-moves-storyboard_12-23/素材包.zip`，解开就是 |
| `twin/` | `boss-twin/成品_12-23/` 整个拷来，再跑 `twin_rig.py unpack` |
| `knight/` | `boss-knight/成品_12-23/` 整个拷来，再跑 `knight_mesh.py` |
| `hidden/` | `boss-hidden/绑骨/` 整个拷来 |

## 坑

- 招式规矩：碰到身上那一刻就出伤害，不许砍完停住摆姿势再出伤害。金芒的意思是这一下能架，别拿它当普通火光。
- 引擎里主角往前是 +x，他在画面右边，出图时左右翻一下（`x_out = X0 - x`）。
- 满壳的自己腿长是引擎单位的 1.33 倍，写位置时要乘进去，不然会冲过头。
- 双影要对上的地方（她踩着他的手、他抓着她的脚踝），`anim_wtoss.py her` 会一遍遍量差多少再挪胯，手上的剑要把挪的那点扣回来，不然剑会扎进地里半米。
- 两把刀交在哪，先用 `anim_xhai.py reach` 量，再改站位，别靠眼睛估。
- 半径、模糊这些数传给 Pillow 前先转成普通小数，numpy 的数会让高斯模糊报错，一整段就断在半路。
- 骑士的布是 `knight_fit.py` 里按公式摆的，没有真算。做正式动作要改用他自己的骨架和布（`boss_window/` 的 `pose.py`、`sway.py`），编完拿 `poke.py` 数腿有没有戳出来。
- 骑士的手要跟着小臂转（`knight_fit.py` 的 `wrist`）。只让手跟着窗和枪走，护手的大口子会朝着镜头，看着像一只空手套。
- 满壳的自己：新骨架一定要配同一版的 `boss_hidden/` 代码，长衣谁压着谁、下摆贴地都是代码里算的。
