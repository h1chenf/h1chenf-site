# 主角的动作

骨架和模型在 `../protagonist/v4/`。图烘好以后进 `game/`，这里是做动作和出图的脚本。
摆姿势之前先看 `pose_rules.py` 开头：那是制作人定的硬约束（前倾、拧转、手腕不过额头、刀不竖在身前这些）。

三代做法都在用，新招用第三代。走、跑、停、转身、闪避另有一套（见下面）：

| 做法 | 文件 | 现在用在 |
|---|---|---|
| 关键姿势 + 停帧（侧面平面里摆） | `planar_pose.py`、`moves_hero.py`、`moves_blade.py`、`moves_blade_anim.py` → `bake_hero.py`、`bake_blade.py` | 跳、架刀、受击、开场翻窗，惊鸿等六招 |
| 连续运动（每个 tick 一张，身子一直在动） | `flow.py`、`flow_jjj.py`、`flow_moves.py` → `bake_flow.py`；短片 `flow_clip.py`、`flow_show.py` | 断水、逆鳞、折竹、回风、裂碑 |
| 三维身子（能转身、腾空、脚拧地，两手去够刀） | `body3.py`、`skills3.py`、`skills4.py`、`skills_solo.py` → `acts_lib.py` + `bake3.py` | 缠丝、翻鹞、穿针、一闪、飞梭、剪烛、回针、摇烛 |

## 加一招技能

```bash
bin=../../bin/blender-py                       # 或者任何装了 bpy、numpy、Pillow 的 python
$bin skill_view.py 招名 看.png --r 0,60,2 --check     # 灰模逐格看 + 自检（滑脚、够不着、刀入地、手腕过额头、刀穿身子）
$bin skill_show.py --move 招名 --out 目录 --art <项目文件>/art-tools --foes ../../../../game/oil/art/foes    # 放进残亭出短片
$bin bake3.py --rule 招名                             # 查规矩：刀碰到身上的那一刻就出伤害
$bin bake3.py --out ../../../../game/acts 招名        # 烘成动作包，直接进游戏
$bin bake3.py --out ../../../../game/acts --retune 招名     # 只改伤害、顿帧、推力这些数
```

然后在 `game/acts/技能按键.json` 写一行，跑 `godot --headless --path game -- --skilltest`。
动作包的格式写在 `bake3.py` 开头，登记的写法在 `acts_lib.py` 开头，为什么这样查见 `../../godot/hero_blade_game/acts/README.md`。

第一次用 `body3.py` 会用 bpy 从 `../protagonist/v4/hero_rigged.blend` 导一份骨架缓存到 `~/.cache/`，之后只要 numpy。
这个 `.blend` 不进仓库，没有就先跑一遍 `../protagonist/v4/rig_hero.py`（几秒钟）。

## 主角和人形 BOSS 通用的招

一招只编一次，主角、裁缝，以后别的人形角色都能打。招谱按主角的身材写，换谁来打就按谁的腿长、胳膊长换算。

| 文件 | 做什么 |
|---|---|
| `score.py` | 通用层：每个角色一个台子（`HeroStage`、`TailorStage`），换算身材、分配主刃副刃、快慢表、够到对方身上该挨的地方 |
| `force.py` | 发力：脚蹬地、胯先走、腰拧开、肩送出去、手和刀最后甩，自动加在每一下上；`power=0` 关掉 |
| `skills5.py` | 五套招谱（蹴烛、走针、伏线、盘扣、挑灯）和每个角色的快慢表 `TIMING` |
| `reacts.py` | 挨打的人怎么反应，只给看动作用，不进游戏 |
| `score_view.py`、`score_film.py` | 灰模逐格图和自检；灰模短片 |

```bash
python score_view.py cuzhu hero 看.png --r 0,60,2     # 逐格看，--check 只打印自检
python score_film.py cuzhu tailor 出片.mp4            # 原速两遍、1/3 慢放一遍
```

裁缝的引擎在 `../boss_tailor/`（分支 `claude/project-thread-mm1if1`），跑她之前设好 `TAILOR_ENGINE`（那个目录）和 `TAILOR_DATA`（她的骨架缓存）。

**接一个新的人形角色**：照 `TailorStage` 写一个台子（腿长、胳膊长、胯高、站架、主刃副刃在它的引擎里叫什么），加进 `skills5.py` 的 `STAGES`，每招填一行 `TIMING`。
BOSS 的快慢：头一下出手前至少半秒，同一组里和主角一样快，两组之间至少 33 tick；憋住的时候人还在慢慢往下沉，不是停住。

**摆蓄力和打中**：两张要拉开。蓄的时候胯往后坐、往下沉，上身拧到反方向，刀拖在最后；打中的时候后腿蹬直，胯和肩都送到前面。
`force.py` 只管先后顺序和多出来的那点甩劲，两张摆得太近，它救不回来。

## 主角单人的招：抽选

一次编一批灰模给制作人挑，挑中的才往下做，没挑中的删掉。主角一个人打，不配挨打的人：挨打的反应只在投技、抓取这类两个人贴在一起演的招里才编。

| 文件 | 做什么 |
|---|---|
| `skills_solo.py` | 招谱：现在只有摇烛（已经进游戏）；挑中的追刀、踩水重排过，在 `skills_ground.py`（见下一节）。每套一句话的说明在 `SAY`，短片里另外要画的东西在 `DRESS` |
| `score_check.py` | 穿帮清单：脚滑、够不着、刀穿身、身子入地、膝盖翻面、全身不动的格子，一套几秒钟。五套通用的也能查 |
| `solo_film.py` | 灰模短片：原速两遍，再 1/3 慢放一遍；右下角一排点，打中一下亮一个 |
| `film_actor.py`、`film_kit.py` | 短片里的人和陪衬（线、水花）；画面、写字、出片。`spray` 画脚底溅的水点，只为了让人看出他在滑，不是定下来的特效 |

```bash
python score_check.py yaozhu                          # 先查穿帮，不写招名就全查
python score_view.py yaozhu hero 看.png --r 0,60,2    # 再逐格看
python solo_film.py yaozhu 出片.mp4 --no 3            # --no 是写在名字前面的号
python solo_film.py yaozhu 看.png --sheet 0,96,4      # 照短片的样子出逐格小图
```

挑中了要进游戏：`acts_lib.py` 登记一条，`src` 写 `"score:skills_solo"`，后面和别的技能一样烘（见上面“加一招技能”）；`game/feel/分级表.json` 的“招式”里写上每一下算轻刀还是重刀，再跑一遍 `python bake_loco.py --out ../../../../game/loco --table`，收招接走、跑、闪避才顺。

编这类招用得上的几样（`s` 是台子，写法见 `score.py`）：

- `s.stake(t0, t1, 刀柄在哪, 刀朝哪)`：刀钉在地里不动，人攥着刀柄绕着它走。
- `s.drag(t0, t1)`：刀尖一路擦着地拖。
- `s.m.toss(t0, t1, [(格, (x, y, z)), …])`：刀脱手自己转着飞，再接回手里，写的是刀重心走的路；转多快照 `th` 写的来。右手这时候空着，要另外写（`rw=0` 加 `hand_free`）。一招里可以抛几次。
- `rev=180`：反握，刀从小指那边出来。
- `s.m.hand_blade("L", …)`：左掌托着刀背；加 `push=True` 是顶在刀环后头往前推。
- 翻跟头时 `flip` 一路往上加，落地后写 `s.ready(…, flip=360)` 接住，不然人会倒着转回来。
- 扎下去的那种招，出伤害写在刀还在往里走的那一格，别写在已经扎停的那一格。

## 按“力从地起”重排的招（12-24 起）

制作人要主角出招按“力从地起”：后脚蹬地，胯、胸、胳膊、刀尖一节带一节，不是全身同一格到位。
排过的有三招：走针（V；F 是 12-22 的原样，只为了来回比）、追刀（5）、踩水（6）。
他看了追刀、踩水的新旧并排片，要其余的动作也这样改：一次排两套，先出新旧并排的灰模片子，他点头了再换进游戏。折竹、断岳锁过版，不动。

| 文件 | 做什么 |
|---|---|
| `toes.py` | 脚趾关节。`ToeRig` 把主角脚掌的前半截分出来单独弯，`ToeStage` 是带脚趾的台子：蹬地时脚跟先抬、脚趾留在地上，脚尖够不着地了才伸直。迈步和腾空的脚离地、落地那几格怎么接，写在文件开头。骨架文件和 `body3.py`、`score.py` 都没改，别的招还是用没有脚趾的那副 |
| `retime.py` | 每一节各走各的钟。把一招写好的姿势拆成五组（胯的位置、胯的朝向、胸、握刀点、刀身），每组按自己的快慢表重走一遍。姿势走的路不变，变的是谁先谁后。要 scipy（`setup.sh` 装了） |
| `tempo.py` | 跳起来的、整圈转身的、跪着滑的、刀脱手的招，光改时间不够，用它把姿势和时间一起写：胯、胸、手、刀各写各的线，格数直接写真实第几格。写法和排的时候要守的几条在文件开头 |
| `skills_ground.py` | 用 `tempo.py` 排的招：追刀、踩水。`python skills_ground.py` 打印每一下在第几格、刀尖多快、穿帮清单 |
| `skills_force.py` | 用 `retime.py` 重排的招。`zouzhen` 是重排的走针，`zouzhen_old` 是 12-22 原样。每一下刀尖最快排在第几格、整条链多长，写在开头的 `T`、`K`；他定下来的三件事写在文件开头 |

```bash
python skills_force.py                          # 两版各打印：共几格、第几格出伤害、那一格刀尖多快、穿帮清单
python bake3.py --rule zouzhen zouzhen_old      # 查“砍中当场出伤害”的规矩
python bake3.py --out ../../../../game/acts zouzhen zouzhen_old
```

重排以后扎得慢：前三下刀尖最快 6 米每秒上下（12-22 那版 25，真人出拳 5 到 7）。有两处跟着变了：

- `bake3.py` 查“出伤害那一刻刀在动”原来要刀尖快过 8 米每秒，这三下够不着。`acts_lib.py` 里这三下写了 `least=5.0`，只对写了的这一下放低，别的招还是 8。
- 游戏里“刀刃碰到身子就提前出伤害”那一段（`game/feel/blade.gd`）只认一格走 10 像素以上的刀，这三下一格才走 3 像素，认不出来，所以都是到了写的那一格才掉血。敌人贴得很近时，刀会先进身子几格才掉血。要改得动游戏代码，没动。

跑一大段的招（追刀冲 6 米、踩水滑到身后）要写 `aim`：图里的步子只照一个距离排，敌人站得近还照原样走，就会顶着它原地空跑或者滑过头。
刀脱手飞出去砍人的（追刀）再写 `toss`：刀自己飞到敌人身上，弹回来落进手里。两样的格式在 `bake3.py` 开头，例子在 `acts_lib.py` 的追刀、踩水；游戏自检会让敌人从贴身站到最远各挨一遍。

量先后的检查脚本（八条草稿、真人拳击的数）还没进仓库，在项目文件 `art-tools/motion-review_12-24/脚本/`。

## 裁缝自己的招

只有她能打的招，不换算身材，直接用她的尺寸写。现在三招：圆规、开剪、谢幕（灰模，等用户挑）。

| 文件 | 做什么 |
|---|---|
| `skills_tailor.py` | 三招的招谱。一路转着打的用 `dance()`：手、刃、腿都按“相对身子正面”写，身子转到哪它们跟到哪 |
| `tailor_film.py` | 灰模短片：原速两遍，再 1/3 慢放一遍，慢放时右边是两只靴子的近景 |

```bash
python tailor_film.py yuangui 出片.mp4                  # 圆规；开剪是 kaijian，谢幕是 xiemu
python tailor_film.py yuangui 出图.png --still 38,56    # 只出这几个 tick
```

**她的脚踝**：她穿硬筒细高跟，静止时脚背已经快绷直了，小腿和靴子之间只剩十几度能动。
引擎里的 `boots.py` 管这件事：弯到头就提跟、立到前脚掌、翻到鞋边，不硬贴地。没有这个文件的旧引擎跑不了这三招。
摆她的腿时别把脚写死成平踩，写“脚想摆成什么样”就行，够不到它自己会收。

**转着圈又抬腿、举刃**：腿写“大腿指哪、膝盖弯多少”（`leg()`），刃写“指哪”（`hand()`），别用先外张再前抬、先定斜面再定角度的旧写法，抬平、举过头顶时会自己拧起来。

## 图怎么存

| | 存法 | 谁来做 |
|---|---|---|
| 像素房间（60px） | 一张颜色、一张法线、一张遮罩，每帧裁到有东西的地方 | 技能 `bake3.py`、走跑 `bake_loco.py`，烘出来就是；待机和九招 `pack_hero.py` |
| 油画房间（360px） | 分页，每像素两字节：`<名>_<第几页>.png` 存轮廓和离轮廓多远，`<名>_<第几页>_n.png` 一半大小，存法线和“刀、引线、普通” | `oil_pages.py`，上面三个脚本都调它 |

`bake_hero.py`、`bake_blade.py`、`bake_flow.py` 烘出来的是宽格子（每帧一样大，油画那套八字节一像素），**不能直接放进 `game/`**，再过一遍 `pack_hero.py`：

```bash
python pack_hero.py --pixel <烘出来的 hero 目录> --oil <烘出来的 oil_hero 目录> --game ../../../../game
```

这三个脚本要一份宽格子的底图（`--base-pixel`、`--base-hd`）。现在 `game/` 里的是裁过的，底图从提交记录里取：`git archive 86f9da8 game/hero game/oil/art/hero | tar x -C 目录`。
重烘别的招不会动到没烘的：`pack_hero.py` 只收游戏在用的动作（开头的 `LIVE`）。

## 走、跑、停、转身、闪避

| 文件 | 做什么 |
|---|---|
| `loco.py` | 动作本身：站姿、步态（胯、上身、胳膊、刀各摆各的，错开时间）、起步、刹停、转身、影穿。用 `body3.py` 的身子和下摆 |
| `loco_air.py` | 起跳、半空、落地 |
| `loco_human.json` | 真人的走、跑各叠成一圈，步态就从这里读。动捕来的，怎么叠的见项目文件 `art-tools/动捕_12-30/走跑_真人/` |
| `loco_lib.py` | 把所有动作摊成一格一格的库，再算“现在这一格，换去做别的接哪一格”；`Player` 就是游戏里那套规则 |
| `loco_check.py` | 自检：滑脚、够不着、脚陷地、刀入地、刀穿身子、哪个关节一跳 |
| `loco_view.py`、`loco_show.py` | 灰模逐格图；新旧上下对比的短片 |
| `bake_loco.py` | 烘成 `game/loco/` 的图和表 |

进旧试玩版：怎么改、怎么烘见 `../../godot/hero_locomotion/README.md`。

**进新工程（`taper/`）**：动作不烘图，直接导出每根骨头。`taper_loco.py` 只写“按什么键接到哪一格”的表，动作数据在项目文件的总包里重打，两样要一起换（步骤见 `art-tools/hero-blade-moves/重排总包_12-25/导进引擎/说明.md`）。

- **站姿**写在 `loco.py` 的 `IDLE`、`IDLE_FEET`：真人放松站着的样子，390 格一圈，轻轻换重心。每段起步、停下、转身、落地都从它起、在它收；二十四段招的收势也对着它。所以改了站姿，走跑这一套和总包都要重出。
- 用户点过的：不许罗锅、不许往前探脖子，也别绷成立正。
- `LOCO_HANDS=empty` 出刀背在背上的那一套：身子一格不差，只有胳膊不同。
- 改完先跑 `loco_check.py --all`，再在游戏里跑 `bash taper/check.sh joins,sheath,slash,move`。

## 别的

- `hero_palette.py`：主角的颜色，按 `docs/08`。`hero_lighting.py`：近灯、远灯怎么打光的参考。
- `softraster.py`、`fastraster.c`：把三维面片画成图，不用显卡。
- `pose_sheet_hero.py`、`anim_sheet.py`、`preview_hero.py`、`preview_rig.py`：关键姿势图、逐帧对照图、静态预览。
- `blade_fx.py`：刀光和刀痕的形状。现在游戏里都不画，做法留着。
