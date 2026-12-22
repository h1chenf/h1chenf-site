# 新手感（试玩版）

加在 `game/` 上的一层，新代码都在 `game/feel/`，按 F3 随时切回旧的。这里的 `工具/` 是云端看画面、量刀刃和身子、合成声音用的脚本，不进游戏。

**已经装进用户电脑**（`game/` 和电脑上的一样）。电脑上的备份、装前装后的校验码、退回办法在 `交接\新手感_12-22\`。再往电脑上装：先问用户、先备份，并且以电脑上当时的文件为底合并（技能、走跑闪避两个串也在改 `player.gd`）。

## 规矩（制作人定的）

1. 小怪：轻刀快斩把它钉住，重刀砍飞。精英和 BOSS：普攻永远打不飞，也不后退。
2. 不许“一刀过去、停下摆姿势、然后才出伤害”。所以：
   - 刀刃砍进画出来的身子的那一格就掉血、溅墨、变形、开始飞（`feel/blade.gd`）。原来的判定窗口从“砍到底”才开，晚 1–3 格。
     刀在哪：`feel/刀刃.json`（`工具/blade_trace.py` 从主角图集量的）。身子在哪：`feel/身影.json`（`工具/body_mask.py` 从敌人图集量的；换了图集或加了新敌人重跑一遍，没量过的用挨打的框）。
   - 停顿最多 7 格（0.12 秒），停的时候招式还按三成多的速度往前走，刀是从身子里拖过去的；被砍飞的只顿 2 格。
   - 砍中发白只亮两三格，停顿里也接着暗下去。
   - 砍死当场断开：死亡动作从已经断开的那一格放起（小怪第 2 格，精英第 1 格），击飞的时候也一样。
3. 刀上不加任何刀光。溅出来的是敌人身上的墨（`feel/ink.gd`）。

## 数都在 `feel/分级表.json`

级别、僵直、击退、击飞、倒地、失衡、停顿、镜头、音量全在这一张表里，存盘切回游戏就生效；写错了画面下面会提示，先用上一次对的。

## 新敌人 / BOSS 怎么接 `game/feel/body.gd`

原来那几个接口（`enemy` 组、`is_hittable`、`hurt_rect`、`take_hit(dmg, dir, crit)`、`active_attacks`、`on_parried(by)`、`on_perfect_dodged`）都没变，另外接上这个组件：

```gdscript
const Body: GDScript = preload("res://feel/body.gd")
var body: RefCounted = Body.new("BOSS")          # 小怪 / 重甲小怪 / 精英 / BOSS，和分级表里一样

func feel_body() -> RefCounted:                  # 有这一句，砍中时它才会跟着停顿、发颤
	return body

func take_hit(dmg: float, dir: int, crit: bool) -> void:
	hp -= dmg * body.mult()                      # 瘫着的时候伤害 ×1.5
	if body.struck(dir, 正在出招) == Body.BREAK:  # 失衡攒满：瘫 body.t 秒
		放“瘫”那段动作

func on_parried(by: Node) -> void:               # 金芒招被架住
	if body.parried(by, 往哪边退) == Body.BREAK: 放“瘫”
	else: 停下这一招，放“被架开”，放 body.t 秒

func _physics_process(delta: float) -> void:
	if body.tick(delta):                         # 停顿里：招式和计时都不走
		return
```

- 画的时候：左右加 `body.jolt` 米，整个身子绕脚底转 `body.lean` 弧度；瘫着的时候 `body.broken > 0`。
- 换阶段调 `body.new_phase()`：失衡清零。失衡条要画的话用 `body.posture_k()`（0–1）。
- 正文不要写 `const Feel: GDScript = preload(...)`：标了类型，引擎会把 `Feel.on` 当常数写死，F3 就切不动了。写 `const Feel = preload("res://feel/feel.gd")`。

## 技能怎么接

`acts/<招>/act.json` 的 `hits` 里可以多写两样：`"fin": true` = 收尾重击（小怪会飞），`"push": 米` = 力道（小怪退多远、至少飞多远；精英和 BOSS 不理）。
都不写就看分级表里“招式”那一栏（轻 / 重 / 挑 / 拽，一下写一个；拽 = 往回扯，不是往外推），再没有就按伤害 1.5 倍以上算重。

拿身子撞的（`"body": true`）和线连着往回拽的（`"who": "threaded"`）不看刀刃，照 `act.json` 写的那一格出伤害，肩膀、线到了才算。

## 新杂兵怎么接

照 `oil/foes/foe.gd` 写的，级别写进分级表的「敌人」，飞、倒地、爬起来放哪几张图写进 `feel/poses.gd`，再跑一遍 `工具/body_mask.py`。
飞出去的那几张还没有专门画，现在是拿受击、死亡的图整张转过去；画了专门的动作，只改 `poses.gd`。
浮在空中的（悬帷）写 `hover` 和 `near`，每帧要有 `mid` 这个关键点（竿子中间）：受击图画在半空、躺着的图画在地上，中间那段靠它算高低，不然会一格从半空跳到地上。

## 自检（都不开窗口）

```bash
godot --headless --path game --fixed-fps 60 -- --feeltest     # 新手感：照分级表查，约 40 秒；只跑几份：--feeltest 小怪,连贯（份名见 feel_test.gd 的 PARTS）
godot --headless --path game -- --selftest                    # 原有的，约 2 分半
godot --headless --path game -- --skilltest                   # 原有的，约 4 分钟；只跑几份：--skilltest 通用、残亭、招名,招名
godot --headless --path game -- --locotest                    # 走、跑、停、转身、影穿
```

后三条加 `--old-feel`（写在前面）就是在旧手感下跑，结果要和没有这一层时一样；不要加 `--fixed-fps`，旧手感的顿帧按真实时钟算。改了这一层，新旧两种都要过：`工具/suite.sh 工程目录 记录目录 [--old-feel]` 分三路一起跑，约 3 分钟一遍。

看画面（云端，要 xvfb）：`. 工具/shot.sh; shot 名字 残亭 jiansan JJJ --from 50 --to 80; wait`，再用 `crops.py` 拼图；`clip.py` 拼成带声音的短片（渲短片要用 `sync_clip.py` 做出来的那份工程，它的计时按格走）。`check08.py` 照 docs/08 第 7.4 节量前四条：主角比身后亮多少、黑白各占多少、极亮的点在哪。
脚本里写死了云端的工作目录 `/home/user/feel`：`new/` 是改着的工程，`base/` 是用户电脑上现在的那份，`clip/` 只给渲片用；换地方要改脚本开头那几行。
装进用户电脑：`pack.py` 比着电脑上现在的文件打包，里面的 `装.sh` 先核对、再备份、再写、再逐个核对。

## 改了哪些原有文件

| 文件 | 改了什么 |
|---|---|
| `player.gd` | 停顿只停自己；刀刃碰到就算砍中；影穿、架刀能提前按；挥刀时能架刀 |
| `main.gd` | 挂上 `feel/impact.gd`（镜头、墨、声音、震动、F3 / F4） |
| `oil/foes/foe.gd`、`foe_view.gd` | 六种洇影的僵直、击飞、倒地、爬起来，画面照着转 |
| `oil/foes/fulong / qingdan / xuanwei / zhidu.gd` | 各自特别的反应：正面箱子硬、失衡瘫倒用哪段动作 |
| `oil/crane.gd`、`crane_view.gd` | 濡墨鹤：颤、重刀僵直；失衡仍用它自己的砍腿那套 |
| `luobiying.gd` | 像素的落壁影也接上 |
| `skill_book.gd` | F3、F4 列进“已经有用处的键”；新手感开着、敌人又有 `feel_body()` 时，它自己的推开和当场断开让给这一层，切回旧手感照旧 |
| `selftest.gd` | 一条检查跳过停顿那几格 |
