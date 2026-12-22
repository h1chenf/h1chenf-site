# 新手感试玩版（12-22）

在可玩版（`game\烛城开场灰盒_落壁影`，12-22 03:01Z 那一版）上加的一层，按 F3 随时切回旧的。
**现在只在云端和仓库里，还没装进用户电脑。** 装之前要先问用户、先备份，并且以电脑上当时的文件为底合并（技能、走跑闪避两个串也在改 `player.gd`）。

- `game/`：改过的和新加的文件，路径和工程里一样
- `改前/`：改过的那些文件原来的样子
- `工具/`：云端看画面、量刀刃、合成声音用的脚本，不进游戏

## 规矩（制作人定的）

1. 小怪：轻刀快斩把它钉住，重刀砍飞。精英和 BOSS：普攻永远打不飞，也不后退。
2. 不许“一刀过去、停下摆姿势、然后才出伤害”。所以：
   - 刀刃碰到身子的那一格就掉血、溅墨、变形、开始飞（`feel/blade.gd`）。原来的判定窗口从“砍到底”才开，逆鳞晚 2 格、折竹晚 3 格。
   - 停顿最多 7 格（0.12 秒），停的时候招式还按三成多的速度往前走，刀是从身子里拖过去的；被砍飞的只顿 2 格。
   - 砍中发白只亮两三格，停顿里也接着暗下去。
3. 刀上不加任何刀光。溅出来的是敌人身上的墨（`feel/ink.gd`）。

## 数都在 `feel/分级表.json`

级别、僵直、击退、击飞、倒地、失衡、停顿、镜头、音量全在这一张表里，存盘切回游戏就生效；写错了画面下面会提示，先用上一次对的。

## 新敌人 / BOSS 怎么接 `feel/body.gd`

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
都不写就看分级表里“招式”那一栏（轻 / 重 / 挑 / 拽），再没有就按伤害 1.5 倍以上算重。

## 自检（都不开窗口）

```
godot --headless --path . --fixed-fps 60 -- --feeltest        新手感：照分级表查，约 15 秒
godot --headless --path . -- --selftest                       原有的，约 2 分钟
godot --headless --path . -- --skilltest                      原有的，约 1 分钟
```

后两条加 `--old-feel` 就是在旧手感下跑，结果要和装之前一样。

看画面（云端，要 xvfb）：`. 工具/shot.sh; shot 名字 残亭 jiansan JJJ --from 50 --to 80; wait`，再用 `crops.py` 拼图。

## 改了哪些原有文件

| 文件 | 改了什么 |
|---|---|
| `player.gd` | 停顿只停自己；刀刃碰到就算砍中；影穿、架刀能提前按；挥刀时能架刀 |
| `main.gd` | 挂上 `feel/impact.gd`（镜头、墨、声音、震动、F3 / F4） |
| `oil/foes/foe.gd`、`foe_view.gd` | 六种洇影的僵直、击飞、倒地、爬起来，画面照着转 |
| `oil/foes/fulong / qingdan / xuanwei / zhidu.gd` | 各自特别的反应：正面箱子硬、失衡瘫倒用哪段动作 |
| `oil/crane.gd`、`crane_view.gd` | 濡墨鹤：颤、重刀僵直；失衡仍用它自己的砍腿那套 |
| `luobiying.gd` | 像素的落壁影也接上 |
| `skill_book.gd` | 只把 F3、F4 列进“已经有用处的键” |
| `selftest.gd` | 一条检查跳过停顿那几格 |
