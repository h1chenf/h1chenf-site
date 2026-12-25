extends CharacterBody2D
## 主角：走、跑、跳、连招，影穿（蹬地突进）、架刀、受伤和死。节点原点 = 脚底。
## 12-16 换成主角 v4 的像素精灵（hero_actor.gd）：待机、跑、起跳/滞空/下落/落地、劈/撩/力劈、架刀、架崩、受击、翻窗。
## 手感数值都是占位；架刀按 05 待讨论 J-6 的提议（0 死很弱，缝腕放宽），都在文件顶部，可在检查器里调。
## 操作：按住 Ctrl / C 或连点两下方向 跑，J 挥刀，K / Shift 影穿，L 架刀，空格 跳（12-17：W / ↑ 不再是跳，留给惊鸿）。
## 刀谱九招（12-17，0 死裸影就有的那九招；姿势是验收过的第七版关键姿势，见仓库 tools/art/blender/anim/moves_blade.py）：
##   J J J            断水 → 逆鳞 → 折竹（快—快—重；前两刀收招那十几帧里再按就接下一刀）
##   W / ↑ + J        惊鸿：升挑，人跟着挑起来离地；腾空后再按 J 接踏云
##   S / ↓ + J        穿林：低身贯刺，往前冲一大步（断水、逆鳞收招时也能这样接）
##   跑动中 J          掠影：低身大弧掠斩，带一段滑步
##   K 收尾 0.15 秒内 J  影穿真从敌人身边穿过、它到了身后：回马，刹住回身横抽打它，收招时人转过来面对它；
##                    没穿过谁：照常往前出断水（12-18 用户定“穿过敌人才回马”）
##   空中 J J          踏云二连：斜下斩 + 横抹，砍中会在空中顿一下
##   空中 S / ↓ + J    断岳：悬停一下再贯落，落地那一下才有判定
##   L 架住后马上 J    反击 = 穿林（伤害高）
## 每一招的帧都按 1/60 秒的 tick 走（不是 12 fps 匀速放），每帧停几个 tick 在帧表里。
## 12-18 补了过程图（预备、蓄势到出刀之间的半路），节奏放慢，位移分到几帧里走；代码按帧名找帧（_at），不按序号。
## 任何一招都能被影穿打断（断岳要等刀插进地里以后）；过冲之后的收招那几帧，按方向、空格、J 都能直接打断。
## 12-22 走、跑、停、转身、影穿换成一整套连续运动（hero_loco.gd + loco/）：起步要蹬、停下要刹、回头要转过去，
##   往前走多少跟着动作走，踩着地的脚不滑。刹车、转身、影穿落地随时能被 J、影穿、跳、架刀打断；
##   玩法上的朝向（facing）还是按下就换，画出来的朝向（actor.facing）转到一半才翻。

signal died
signal hp_changed(hp: int, max_hp: int)

const HeroActor: GDScript = preload("res://hero_actor.gd")
const Palette: GDScript = preload("res://palette.gd")
const Level: GDScript = preload("res://level.gd")
const SkillBook: GDScript = preload("res://skill_book.gd")
const Feel = preload("res://feel/feel.gd")        # 12-22 新手感：开关（F3）和分级表
const Strike: GDScript = preload("res://feel/strike.gd")    # 12-22 砍中、架住、挨打的停顿和反馈
const Blade = preload("res://feel/blade.gd")      # 12-22 刀刃碰到身子的那一格就出伤害
const HeroLoco: GDScript = preload("res://hero_loco.gd")
const Clock = preload("res://lab/clock.gd")      # 12-24 练功房慢放、停住时，数格子要跟着游戏走
const Shell = preload("res://shell/shell_state.gd")      # 12-24 壳的阶段表

@export var walk_speed: float = 68.0        # px/s，约 2 米/秒。12-22 起地上走多快写在动作里（同样是 68），这个数只管半空
@export var run_speed: float = 150.0        # px/s，约 4.4 米/秒。同上，地上跑多快写在动作里（同样是 150）
@export var run_by_default: bool = false    # false = 平时走，按住 Ctrl / C 或连点两下方向才跑；true = 反过来，平时跑，按住才走
@export var double_tap_time: float = 0.28   # 这么久内连点两下同一个方向 = 一直跑到停下
@export var gravity: float = 980.0
@export var jump_speed: float = 340.0       # 跳高约 59px（一个身位）
@export var coyote_time: float = 0.09

@export_group("挥刀")
@export var dash_attack_window: float = 0.15    # 影穿收尾这么久内按 J：刚穿过的敌人到了身后 = 回马（设计稿：0.15 秒）
@export var huima_reach: float = 96.0       # 12-18 回马：穿过去的敌人在身后这么多像素以内才回身打它，否则照常往前砍
@export var riposte_window: float = 0.45    # 架住后这么久内按 J = 反击（穿林）
@export var plunge_speed: float = 460.0     # 断岳贯落的下坠速度 px/s
@export var plunge_forward: float = 60.0    # 断岳贯落时往前带的速度 px/s
@export var rise_speed: float = 245.0       # 惊鸿把人挑起来的初速度 px/s（约挑起 0.9 米）
@export var hang_time: float = 0.12         # 踏云砍中后在空中顿多久（秒）
var swing_damage: float = 1.0               # 12-24 跟着壳走：换 stage 时照阶段表填
@export var crit_mult: float = 2.5          # 完美影穿后的下一刀
@export var body_gap: float = 10.0          # 出刀往前冲时，离敌人身子至少留这么多像素，不冲进它身子里

@export_group("影穿")
@export var dodge_time: float = 0.22        # 这么久里刀砍不到、也不能干别的。位移写在动作里：一次约 69px，能从落壁影身子里穿过去
@export var dodge_cd: float = 0.35
@export var perfect_window: float = 0.16    # 影穿开头这么久里刀光擦身 = 完美闪避（慢镜 + 下一刀暴击）

## 架刀：[0 死裸影, 1 死缝腕]（05 J-6 提议）
## 12-24 血、伤害、架刀每一段各是多少，都从 shell/壳阶段表.json 来（_load_shell 照着填），一段一个数，按 stage 取
static var PARRY_WINDOW: Array[float] = []          # 按下后多久内挡得住
static var PARRY_CD: Array[float] = []              # 冷却，不能一直按着挡
static var PARRY_PUSH: Array[float] = []            # 架住后被震退的初速度：0 死约半步（17px），缝腕以后不退
static var PARRY_CHAIN_CD: Array[float] = []        # 架住后多久能再架：0 死照旧等冷却（-1）；缝腕以后能连着挡
static var PARRY_HEAVY: Array[bool] = []            # 架不架得住重攻击
static var DAMAGE: Array[float] = []                # 每一刀乘多少
static var MAX_HP: Array[int] = []
static var STAGE_NAMES: Array[String] = []
## 刀谱九招的手感表。每招的帧序、每帧停几个 tick、每帧身子往前多少像素在 hero/hero_sprites.json
## （tools/art/blender/anim/moves_blade_anim.py + bake_blade.py 烘的），这里只放：
##   rect   判定框 [x0, y0, x1, y1]，相对脚底，x 朝前为正、y 朝上为负（照判定那一帧刀扫过的范围定的；回马主要打身后）
##   rect2  踏云第二刀的判定框
##   dmg    伤害倍数（暂定，待 05 讨论：折竹、断岳 ×1.5，其余 ×1）
##   stop   砍中时顿帧几个 tick（设计稿：轻击 3、重击 5）
##   chain  判定结束后过几个 tick 才能接下一招（12-18：等过冲露出来再接）；-1 = 收尾招，到收招那几帧再按才出下一刀
##          12-21 断水 / 逆鳞换成连续运动（帧表里带 "flow"）：三招是从一整段 断水→逆鳞→折竹 切开的，
##          判定一结束就接（chain 0），接的那一帧就放下一招第 0 帧（和这一招这一帧是同一刻），连按时中间不停不跳。
##   next   这一招收招时再按 J 接哪一招
const BLADE: Dictionary = {
	"duanshui": {"rect": [0, -50, 64, -8], "dmg": 1.0, "stop": 3, "chain": 0, "next": "nilin"},
	"nilin": {"rect": [0, -68, 60, -8], "dmg": 1.0, "stop": 3, "chain": 0, "next": "zhezhu"},
	"zhezhu": {"rect": [0, -72, 60, 0], "dmg": 1.5, "stop": 5, "chain": -1},
	"jinghong": {"rect": [0, -76, 58, -8], "dmg": 1.0, "stop": 4, "chain": -1},
	"chuanlin": {"rect": [4, -38, 72, -12], "dmg": 1.0, "stop": 5, "chain": -1},
	"lueying": {"rect": [-6, -56, 66, -6], "dmg": 1.0, "stop": 4, "chain": -1},
	"huima": {"rect": [-66, -50, 28, -12], "dmg": 1.0, "stop": 3, "chain": -1},
	"tayun": {"rect": [0, -58, 54, 4], "rect2": [-2, -48, 68, -14], "dmg": 1.0, "stop": 3, "chain": -1},
	"duanyue": {"rect": [-4, -62, 60, 4], "dmg": 1.5, "stop": 5, "chain": -1},
}
const TICK: float = 60.0                    # 设计稿的帧数表按 60 fps 写
## 位移：12-18 起每帧的位移摊到这一帧的每个 tick 上，先快后慢（1 - (1 - k/n)²）；
## 补了过程图以后，一大步本来就分到了几帧里（12-17 是头一个 tick 走掉六七成，看着像瞬移）
const RIPOSTE_MULT: float = 1.5             # 架住后的反击（穿林）
const PLUNGE_MULT: float = 1.0              # 断岳的倍数已经写在 BLADE 里
const JUMP_EARLY: float = 0.1               # 12-22 落地前多久按的跳也算数（秒）
const LOOK: int = 14                        # 12-22 往下掉的时候往前看几个 tick：地快到了，腿先伸下去

var actor: Node2D
var loco: RefCounted                        # 12-22 基础动作（hero_loco.gd）
var facing: int = 1
var control_locked: bool = false            # 翻窗等演出期间不收输入
var demo: bool = false                      # 自动往右走（录屏 / 截图用）
var swinging: bool = false
var fx: Node = null                         # main：顿帧、慢镜、震屏
var stage: int = 0:                         # 壳到第几段：0 裸影 … 4 完人壳（shell/shell_state.gd）
	set(v):
		stage = clampi(v, 0, Shell.count() - 1)
		swing_damage = DAMAGE[stage] if stage < DAMAGE.size() else 1.0
var hp: int = 3
var crit_ready: bool = false
var ai_axis: float = 0.0                    # 自检用：代替键盘的左右
var use_ai_axis: bool = false
var ai_run: bool = true                     # 自检 / 自动走一遍时用跑还是走
var ai_down: bool = false                   # 自检用：代替“按住下”
var ai_up: bool = false                     # 自检用：代替“按住上”

var running: bool = false                   # 这一帧是不是在跑（给动作和速度用）
var _run_lock: bool = false                 # 连点两下方向后锁住跑，松开方向才解
const RUN_KEEP := 11                        # 12-22 松开方向以后这么多个物理帧（0.18 秒）里又按下，不管哪一边，都接着跑：往回转身不用重新连点
var _run_off: int = 0                       # 连点跑着的时候，方向键从第几个物理帧起是松着的（0 = 按着）
var _side: int = 0                          # 12-22 左右键先按的是哪一边
var _tap_dir: int = 0
var _tap_ms: int = -100000
var _coyote: float = 0.0
var _swing_hit: Array = []                  # 这一刀已经砍中的敌人（濡墨鹤靠它判断“一刀只算一块”，别改名）
var _dodge_t: float = -1.0                  # >=0：正在影穿
var _dodge_cd: float = 0.0
var _perfect_used: bool = false
var _parry_t: float = -1.0                  # >=0：架刀按下后经过的时间
var _parry_cd: float = 0.0
var _parry_pose: float = 0.0                # 架刀姿势停多久
var _push_v: float = 0.0
var _hurt_t: float = 0.0
var _invuln: float = 0.0
var _dead: bool = false
var _hit_ids: Dictionary = {}
var _sparks: Array = []                     # {p 世界坐标, v, life, max, col, s}
var _flash_t: float = 0.0                   # 引线绷亮
var skills: Node                            # 12-22 技能册（skill_book.gd）：acts/ 里的招按 acts/技能按键.json 绑到键上
var moves: Dictionary = BLADE.duplicate()   # 九招 + 技能册装上来的招
var _move: String = ""                      # 现在这一招（moves 的键）
var _move_mult: float = 1.0                 # 这一招额外的伤害倍数（反击）
var _mv: Dictionary = {}                    # 每招的时间表：{start 每帧从第几 tick 起, ticks, adv, total, hit [[从, 到]], turn,
                                            #   at 帧名 → 第几帧, lead 连段接过来时从第几帧放起, free 从第几帧起收招能被走 / 跳 / 再按 J 打断}
var _mv_t: float = 0.0                      # 这一招打了多久（秒，游戏时间：顿帧、慢镜时跟着慢）
var _mv_tick: int = 0                       # 这一物理帧是这一招的第几个 tick
var _mv_frame: int = -1                     # 现在放到第几帧
var _mv_adv: float = 0.0                    # 这一招已经把人往前推了多少像素
var _mv_vx: float = 0.0                     # 这一物理帧招式带来的水平速度
var _mv_face: int = 1                       # 出招时的朝向（回马收招时人会转身，位移和判定框还按出招时的朝向算）
var _mv_seg: int = 0                        # 踏云：0 = 第一刀，1 = 第二刀
var _hang_t: float = 0.0                    # 踏云砍中后的滞空还剩多久
var _dash_out: float = 0.0                  # 半空里影穿完，惯性还收多久（地上的刹车起身在动作里）
var _jumping: bool = false                  # 起跳了还没落地
var _jump_buf: float = 0.0                  # 12-22 落地前提前按的跳，记这么久
var _dash_atk_t: float = 0.0                # 影穿收尾后还能接回马的时间
var _dodge_dir: int = 1                     # 12-18 这次影穿往哪边穿
var _dodge_seen: Dictionary = {}            # 12-18 影穿起步时附近每个敌人在哪边：实例 id → +1 前面 / -1 后面（按影穿方向）
var _riposte_t: float = 0.0                 # 架住后还能反击的时间
var _atk_buffer: float = 0.0                # 突进 / 受击硬直里提前按的 J，记这么久
var _air_used: bool = false                 # 这次腾空已经出过踏云
var _combo_queued: bool = false             # 这一招里又按过 J
var _parry_out: float = 0.0                 # 收刀那两拍
var _air_t: float = 0.0                     # 离地多久了
var _land_t: float = 0.0                    # >0：空中的招（踏云）刚落到地上，下一帧从落地那几段接起
var _hurt_anim: String = "hurt"
var _stop: float = 0.0                      # 12-22 新手感：停顿还剩多久（只停主角自己，敌人那边自己停）
var _dodge_buf: float = 0.0                 # 12-22 影穿、架刀提前按的也记一会儿
var _parry_buf: float = 0.0
var _hit_by: Node = null                    # 12-22 这一下是谁打的
var _swish: int = -1                        # 12-22 第几刀的挥刀声放过了
var _early: bool = false                    # 12-22 这一格还没到判定窗口，但是刀刃已经在扫了：碰到谁算谁
var _fx_node: Node2D

## 自检用的计数
var stats: Dictionary = {"parry_ok": 0, "parry_late": 0, "perfect": 0, "hits_taken": 0, "hits_dealt": 0}
var move_log: Array[String] = []            # 最近出过的招（自检看按键出的是不是该出的那一招）
var hit_log: Array = []                     # 最近砍中的：[招, 第几个 tick, 敌人在出招朝向的前面还是后面（+1 / -1）]


func _init() -> void:
	load_shell()


## 12-24 照壳的阶段表把每一段的数填好。表改了重读以后再叫一次。
func load_shell() -> void:
	PARRY_WINDOW.clear()
	PARRY_CD.clear()
	PARRY_PUSH.clear()
	PARRY_CHAIN_CD.clear()
	PARRY_HEAVY.clear()
	DAMAGE.clear()
	MAX_HP.clear()
	STAGE_NAMES.clear()
	for r: Dictionary in Shell.rows():
		PARRY_WINDOW.append(float(r["架刀时间"]))
		PARRY_CD.append(float(r["架刀冷却"]))
		PARRY_PUSH.append(float(r["架住后退"]))
		PARRY_CHAIN_CD.append(float(r["架住后多久能再架"]))
		PARRY_HEAVY.append(bool(r["能架重攻击"]))
		DAMAGE.append(float(r["伤害"]))
		MAX_HP.append(int(r["血"]))
		STAGE_NAMES.append(str(r["名"]))
	stage = stage
	hp = mini(hp, MAX_HP[stage])
	hp_changed.emit(hp, MAX_HP[stage])


## 12-24 换一段壳，血回满。
func wear(new_stage: int) -> void:
	stage = new_stage
	heal_full()


func heal_full() -> void:
	hp = MAX_HP[stage]
	hp_changed.emit(hp, MAX_HP[stage])


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	floor_snap_length = 6.0
	floor_constant_speed = true
	var shape: RectangleShape2D = RectangleShape2D.new()
	shape.size = Vector2(12.0, 54.0)
	var cs: CollisionShape2D = CollisionShape2D.new()
	cs.shape = shape
	cs.position = Vector2(0.0, -27.0)
	add_child(cs)
	loco = HeroLoco.new()
	loco.load_px()
	actor = HeroActor.new()
	add_child(actor)
	if OS.get_cmdline_user_args().has("--locotest"):
		var t: Node = load("res://loco_test.gd").new()      # 不开窗口的走跑影穿自检，正式玩的时候不会加载
		t.p = self
		add_child(t)
	actor.root_pulled.connect(_on_root_pulled)
	_load_moves()
	_fx_node = Node2D.new()
	_fx_node.z_index = 2
	_fx_node.top_level = false
	add_child(_fx_node)
	_fx_node.draw.connect(_draw_fx)
	skills = SkillBook.new()
	skills.p = self
	add_child(skills)
	hp = MAX_HP[stage]


## 把帧表里九招的 ticks / adv_px 整理成时间表。
func _load_moves() -> void:
	for name: String in BLADE:
		if not actor.anims.has(name):
			push_error("hero/hero_sprites.json 里没有「%s」这一招，请检查工程是否完整" % name)
			continue
		var a: Dictionary = actor.anims[name]
		var ticks: Array = a["ticks"]
		var kinds: Array = a.get("kinds", [])
		var labels: Array = a.get("labels", [])
		var start: Array[int] = []
		var hit: Array = []
		var at: Dictionary = {}
		var free: int = ticks.size()
		var t: int = 0
		for i: int in range(ticks.size()):
			start.append(t)
			var k: String = String(kinds[i]) if i < kinds.size() else ""
			if k == "hit":
				hit.append([t, t + int(ticks[i])])
			elif k == "land":
				hit.append([t, t + 2])          # 断岳：只有落地那一下
			if k == "hit" or k == "land" or k == "over":
				free = i + 1                    # 判定、过冲都放完了：后面是收招
			if i < labels.size():
				at[String(labels[i])] = i
			t += int(ticks[i])
		# 12-18 起手多了一张“预备”（从待战走向蓄势）：连段接过来的人已经在动了，从蓄势放起
		var lead: int = int(at.get("蓄势", 0)) if at.has("预备") else 0
		_mv[name] = {"start": start, "ticks": ticks, "adv": a.get("adv_px", []), "total": t, "hit": hit,
			"turn": int(a.get("turn_at", -1)), "at": at, "lead": lead, "free": free, "flow": a.has("flow")}


## 12-18 招里某一帧（按帧名找，帧表里补了过程图以后序号会变）。
func _at(move: String, label: String) -> int:
	var at: Dictionary = _mv[move]["at"]
	return int(at.get(label, -1))


## 旧动作（12-16 的劈 / 撩 / 力劈）收招时身子往回收了几像素，主角就往前挪几像素。九招不走这里（位移写在帧表里）。
func _on_root_pulled(px: float) -> void:
	if control_locked or _dead:
		return
	move_and_collide(Vector2(float(facing) * px, 0.0))


func _down_held() -> bool:
	if demo or use_ai_axis:
		return ai_down
	return Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) \
		or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) > 0.5


func _up_held() -> bool:
	if demo or use_ai_axis:
		return ai_up
	return Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP) \
		or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) < -0.5


func _axis() -> float:
	if demo:
		return 1.0
	if use_ai_axis:
		return ai_axis
	var a: float = 0.0
	var r: bool = Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)
	var l: bool = Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)
	if r and l:
		a = float(-_side if _side != 0 else _tap_dir)     # 12-22 两边都按着，听后按的。换方向时两根手指总有一小段是叠着的，以前这一小段会先刹住
	elif r or l:
		_side = 1 if r else -1
		a = float(_side)
	else:
		_side = 0
	var joy: float = Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
	if absf(joy) > 0.3:
		a = signf(joy)
	return a


func _unhandled_input(e: InputEvent) -> void:
	if control_locked or demo or _dead:
		return
	if skills.key(e):
		return                              # 12-22 绑了技能的键
	var k: InputEventKey = e as InputEventKey
	if k != null and k.pressed and not k.echo:
		match k.physical_keycode:
			KEY_SPACE:
				do_jump()                   # 12-17：W / ↑ 不再是跳，留给惊鸿（上 + J）
			KEY_A, KEY_LEFT:
				_tap(-1)
			KEY_D, KEY_RIGHT:
				_tap(1)
			KEY_J, KEY_X:
				do_attack()
			KEY_K, KEY_SHIFT:
				do_dodge()
			KEY_L, KEY_Q:
				do_parry()
	var jb: InputEventJoypadButton = e as InputEventJoypadButton
	if jb != null and jb.pressed:
		match jb.button_index:
			JOY_BUTTON_A:
				do_jump()
			JOY_BUTTON_X:
				do_attack()
			JOY_BUTTON_B:
				do_dodge()
			JOY_BUTTON_RIGHT_SHOULDER:
				do_parry()


## 连点两下同一个方向：跑起来，一直到松开方向为止（松开马上又按下的不算，见 RUN_KEEP）。
func _tap(dir: int) -> void:
	var now: int = Time.get_ticks_msec()
	if dir == _tap_dir and float(now - _tap_ms) <= double_tap_time * 1000.0:
		_run_lock = true
		_run_off = 0
	_tap_dir = dir
	_tap_ms = now


func _wants_run(a: float) -> bool:
	var t: int = Clock.frames()
	if _run_off > 0 and t - _run_off > RUN_KEEP:
		_run_lock = false
	if a == 0.0:
		if _run_off == 0:
			_run_off = t
		return false
	_run_off = 0
	if demo or use_ai_axis:
		return ai_run               # 自动走一遍 / 自检：默认跑
	var held: bool = Input.is_physical_key_pressed(KEY_CTRL) or Input.is_physical_key_pressed(KEY_C) \
		or Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT) > 0.5
	if run_by_default:
		return not held
	return held or _run_lock


# ---------------- 动作 ----------------

func _busy() -> bool:
	return _dead or control_locked or _hurt_t > 0.0 or _dodge_t >= 0.0


func do_jump() -> void:
	if _in_recovery():
		_end_move()                     # 12-18 收招那几帧可以直接跳走
	if _busy() or swinging or _parry_pose > 0.0:
		return
	if is_on_floor() or _coyote > 0.0:
		velocity.y = -jump_speed
		_coyote = 0.0
		_jump_buf = 0.0
		_jumping = true
		var a: float = _axis()
		var drawn: int = actor.facing
		if a != 0.0:
			_set_facing(int(signf(a)))
		loco.jump(a != 0.0 and _wants_run(a), facing, actor.anim, actor.pose_i, drawn)     # 12-22 脚蹬在地上推出去，不是凭空弹起来
	else:
		_jump_buf = JUMP_EARLY          # 12-22 落地前一点点就按了：记住，脚一沾地就跳


func do_attack() -> void:
	if _dead or control_locked:
		return
	if _hurt_t > 0.0 or _dodge_t >= 0.0:
		_atk_buffer = 0.2               # 硬直 / 突进里提前按：记住，能动了马上出
		return
	if swinging:
		_combo_queued = true            # 这一招里又按了一下：到点接下一招
		return
	if not is_on_floor():
		if _down_held():
			_start_move("duanyue", PLUNGE_MULT)
		elif not _air_used:
			_air_used = true
			_start_move("tayun")
		return
	if _riposte_t > 0.0:
		# 架住之后：反击。身子已经蓄好了，跳过预备、蓄势，从扑出去那一帧直接贯出去
		_start_move("chuanlin", RIPOSTE_MULT, _at("chuanlin", "刺·出"))
		return
	if _parry_pose > 0.0:
		return
	if _dash_atk_t > 0.0 and _passed_enemy():
		_start_move("huima")            # 影穿真从敌人身边穿过去了：回身横抽，打身后
		return
	_start_move(_ground_move("duanshui"))   # 没穿过谁（或者穿过的离得太远）：照常往前砍


## 12-18 回马的条件（用户定“穿过敌人才回马”）：影穿起步时在前面的敌人，现在到了身后、离得够近。
func _passed_enemy() -> bool:
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if not e.has_method("hurt_rect") or not e.is_hittable():
			continue
		var id: int = e.get_instance_id()
		if not _dodge_seen.has(id) or int(_dodge_seen[id]) <= 0:
			continue
		var r: Rect2 = e.hurt_rect()
		if r.size.x <= 0.0:
			continue
		var behind: float = (position.x - r.get_center().x) * float(_dodge_dir)
		if behind > 0.0 and behind <= huima_reach:
			return true
	return false


## 地面上这一下 J 出哪一招：按住上 = 惊鸿，按住下 = 穿林，跑着 = 掠影，否则是 normal（连段里该出的那一招）。
func _ground_move(normal: String) -> String:
	if _up_held():
		return "jinghong"
	if _down_held():
		return "chuanlin"
	if normal == "duanshui" and running and _axis() != 0.0:
		return "lueying"
	return normal


func _start_move(move: String, mult: float = 1.0, from_frame: int = 0) -> void:
	if not _mv.has(move) or from_frame < 0:
		return
	var a: float = _axis()
	if a != 0.0 and move != "huima":
		_set_facing(int(signf(a)))      # 回马不许转向：它打的就是身后
	_leave_loco()                       # 刹车、转身做到一半也直接出招
	var m: Dictionary = _mv[move]
	_move = move
	_move_mult = mult
	_combo_queued = false
	_dash_atk_t = 0.0
	_dash_out = 0.0
	_riposte_t = 0.0
	_atk_buffer = 0.0
	_parry_pose = 0.0
	_parry_out = 0.0
	_land_t = 0.0
	_hang_t = 0.0
	swinging = true
	_swing_hit.clear()
	_swish = -1
	_mv_face = facing
	_mv_seg = 0
	_mv_t = float(m["start"][from_frame]) / TICK
	_mv_tick = int(m["start"][from_frame])
	_mv_frame = from_frame
	_mv_adv = float(m["adv"][from_frame - 1]) if from_frame > 0 else 0.0
	_mv_vx = 0.0
	move_log.append(move)
	if move_log.size() > 32:
		move_log.pop_front()
	actor.fps_scale = 1.0
	actor.show_frame(move, from_frame)


func _end_move() -> void:
	skills.ended()                          # 12-22 技能打断在半空：人从那个高度落下来；该转身的转过来
	swinging = false
	_mv_frame = -1
	_mv_vx = 0.0
	_hang_t = 0.0
	_combo_queued = false
	actor.frozen_pose = -1


## 断岳还没到能动的时候（悬停、贯落、落地抡刀、刀插进地里那几个 tick）：这时候影穿也打断不了。
func _locked_in_move() -> bool:
	return swinging and _move == "duanyue" and _mv_frame < _at("duanyue", "抽身")


## 12-18 收招（过冲之后那几帧）：站在地上时可以被走、跳打断，再按 J 也直接出下一刀，不用干等收完。
func _in_recovery() -> bool:
	if not swinging or not is_on_floor():
		return false
	return _mv_frame >= int(_mv[_move]["free"])       # 断岳的 free 就是抽身那一帧


## 每个物理帧走一步招式：现在是第几个 tick、该放哪一帧、这一帧把人往前推多少。
func _step_move(delta: float) -> void:
	_mv_vx = 0.0
	if not swinging:
		return
	var m: Dictionary = _mv[_move]
	var start: Array = m["start"]
	var tick: int = int(floor(_mv_t * TICK + 0.001))
	if _move == "tayun" and _mv_seg == 0:
		var t_rest: int = int(start[_at("tayun", "一·收")])
		var t_two: int = int(start[_at("tayun", "二·拧")])
		if tick >= t_rest + 1 and tick < t_two and _combo_queued:
			# 第一刀收招时又按了一下：接第二刀
			_combo_queued = false
			_mv_seg = 1
			_swing_hit.clear()
			tick = t_two
			_mv_t = float(tick) / TICK
		elif tick >= t_two:
			tick = int(start[_at("tayun", "落下")])   # 没再按：跳过第二刀，直接落下
			_mv_t = float(tick) / TICK
			_mv_seg = 1
	elif _move == "duanyue" and _mv_frame < _at("duanyue", "抡") and tick >= int(start[_at("duanyue", "抡")]):
		tick = int(start[_at("duanyue", "贯落")])   # 还没落地：贯落那两帧来回放
		_mv_t = float(tick) / TICK
	tick = skills.skip(tick)                # 12-24 追刀：敌人近，跳过中间一个来回
	if tick >= int(m["total"]):
		var again: bool = _combo_queued
		_end_move()
		if again:
			do_attack()                     # 收尾招里提前按的那一下：收完马上出
		return
	_mv_tick = tick
	var f: int = start.size() - 1
	while f > 0 and int(start[f]) > tick:
		f -= 1
	if f != _mv_frame:
		_mv_frame = f
		actor.show_frame(_move, f)
		if _move == "jinghong" and f == _at("jinghong", "爆发"):
			velocity.y = -rise_speed        # 惊鸿：出刀这一帧人跟着挑起来
	if int(m["turn"]) >= 0 and f >= int(m["turn"]) and facing == _mv_face:
		_set_facing(-_mv_face)              # 回马收刀：人转过来面对身后的敌人
	if _move == "duanyue":
		return                              # 断岳的位移归悬停 / 贯落的速度管
	var adv: Array = m["adv"]
	var n: int = maxi(int(m["ticks"][f]), 1)
	var k: int = clampi(tick - int(start[f]) + 1, 1, n)
	var prev: float = float(adv[f - 1]) if f > 0 else 0.0
	var u: float = 1.0 - float(k) / float(n)
	var target: float = lerpf(prev, float(adv[f]), 1.0 - u * u)
	var dx: float = skills.stride(target - _mv_adv, _mv_adv)      # 12-24 跑、滑的那一段按敌人的远近收放
	_mv_adv = target
	if dx > 0.0 and not skills.through():
		dx = minf(dx, _room_ahead(_mv_face, skills.gap()))
	skills.fly(dx)                          # 12-24 掷出去的刀自己飞
	_mv_vx = float(_mv_face) * dx / maxf(delta, 0.0001)


## 往 dir 那边冲的时候，离最近的敌人身子还有多少像素的空当（已经贴着或者已经在它身子里的不算）。
func _room_ahead(dir: int, keep: float = body_gap) -> float:
	var room: float = 9999.0
	var me: Rect2 = Rect2(position + Vector2(-7, -54), Vector2(14, 54))
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if not e.has_method("hurt_rect") or not e.is_hittable():
			continue
		var r: Rect2 = e.hurt_rect()
		if r.size.x <= 0.0 or r.end.y < me.position.y or r.position.y > me.end.y:
			continue
		var gap: float = (r.position.x - position.x) if dir > 0 else (position.x - r.end.x)
		if gap > 0.0:
			room = minf(room, maxf(gap - keep, 0.0))
	return room


func do_dodge(again: bool = false) -> void:
	if _busy() or _dodge_cd > 0.0 or _locked_in_move():
		if Feel.on and not again and not _dead and not control_locked:
			_dodge_buf = Feel.num("提前按", 0.15)      # 12-22 早按了一点：记住，能动了马上出
		return
	_dodge_buf = 0.0
	_parry_buf = 0.0
	_stop = 0.0                     # 12-22 停顿里按影穿：主角马上能动
	if swinging:
		_end_move()                 # 任何一招都能被影穿打断（回马收招时人已经转过身，按现在的朝向穿）
	var a: float = _axis()
	if a != 0.0:
		facing = int(signf(a))      # 往身后闪：身子由动作转过去，不当场翻过来
	if loco.planted():              # 12-22 刚按了跳、脚还没离地就影穿：贴着地闪出去
		floor_snap_length = 20.0
		apply_floor_snap()
		floor_snap_length = 6.0
		_jumping = false
	loco.dodge(facing)
	# 12-18 记下起步时附近的敌人在哪边：收尾时它到了身后，J 才是回马
	_dodge_dir = facing
	_dodge_seen.clear()
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e.has_method("hurt_rect") and e.is_hittable():
			var r: Rect2 = e.hurt_rect()
			var dx: float = r.get_center().x - position.x
			if r.size.x > 0.0 and absf(dx) < 160.0:
				_dodge_seen[e.get_instance_id()] = 1 if dx * float(facing) > 0.0 else -1
	_parry_pose = 0.0
	_parry_out = 0.0
	_parry_t = -1.0
	_riposte_t = 0.0
	_dodge_t = 0.0
	_dash_out = 0.0
	_perfect_used = false
	# 后脚蹬地：脚后跟溅起几点水
	if is_on_floor():
		_burst(position + Vector2(-float(facing) * 7.0, -1.0), Palette.c("ground_wet_edge"), 5, 46.0)


func do_parry(again: bool = false) -> void:
	if Feel.on:
		# 12-22 挥刀时也能架刀：刀还没砍出去、已经砍完，都直接收刀架起来；正砍着的那几格先让它砍完（记住，砍完马上架）
		if _busy() or _parry_cd > 0.0 or not is_on_floor() or _mid_cut():
			if not again and not _dead and not control_locked:
				_parry_buf = Feel.num("提前按", 0.15)
			return
		if swinging:
			_end_move()
		_dodge_buf = 0.0
		_parry_buf = 0.0
		_stop = 0.0
	elif _busy() or swinging or _parry_cd > 0.0 or not is_on_floor():
		return
	_parry_t = 0.0
	_parry_cd = PARRY_CD[stage]
	_parry_pose = 0.22
	_parry_out = 0.0
	_dash_out = 0.0
	_dash_atk_t = 0.0
	_leave_loco()
	actor.frozen_pose = -1
	actor.fps_scale = 2.0           # 抬刀要快：第 2 拍（0.04 秒）刀已经竖在身前
	actor.play("parry", true)


## 12-22 刀正在砍（判定开着、还没砍到东西），或者技能把人带在半空、断岳还没落地：这几格不能收刀。
func _mid_cut() -> bool:
	if not swinging:
		return false
	if _locked_in_move() or skills.lift() > 4.0:
		return true
	if not _swing_hit.is_empty():
		return false
	for w: Array in _mv[_move]["hit"]:
		if _mv_tick >= int(w[0]) - Blade.EARLY and _mv_tick < int(w[1]):
			return true
	return false


func _set_facing(f: int) -> void:
	facing = f
	if not loco.active and actor.facing != f:
		actor.set_facing(f)                 # 归基础动作管的时候，画出来的朝向由它转


# ---------------- 走、跑、停、转身、影穿（12-22） ----------------

## 现在身子归基础动作管：站在地上，没在出招、架刀、受击；影穿（半空里也算）全归它。跳起来、往下掉的时候见 _aloft。
func _on_foot(a: float) -> bool:
	if swinging or _parry_pose > 0.0 or _hurt_t > 0.0 or _dash_out > 0.0 or (_parry_out > 0.0 and a == 0.0):
		return false
	return _dodge_t >= 0.0 or not (_jumping or (not is_on_floor() and _air_t >= 0.06))


## 12-22 人在半空，没在出招、受击、影穿：起跳、腾空、下落也归基础动作管（走多快、掉多快还在下面算）。
func _aloft() -> bool:
	if swinging or _parry_pose > 0.0 or _hurt_t > 0.0 or _dodge_t >= 0.0:
		return false
	return _jumping or (not is_on_floor() and _air_t >= 0.06)


## 这一个物理帧往前走多快（px/s）。归基础动作管：动作里这一格走了多少就是多少；不归它管：左右键直接给速度。
func _walk(a: float, delta: float) -> float:
	if _hurt_t <= 0.0 and (a != 0.0 or _dodge_t < 0.0):     # 影穿半路松一下方向键，连点出来的“跑”还留着
		running = _wants_run(a)
	if not _on_foot(a):
		if not _aloft():
			_leave_loco()
		return a * (run_speed if running else walk_speed)
	var dir: int = int(signf(a))
	if _dodge_t < 0.0 and dir != 0 and _wall_ahead(dir):
		dir = 0                                 # 顶着墙：站住，不在原地蹬腿
	var air: bool = _dodge_t >= 0.0 and not test_move(global_transform, Vector2(0.0, 4.0))
	if not loco.active:
		loco.enter(actor.anim, actor.pose_i, actor.facing, dir, running, facing, _land_t > 0.0, air)
		_land_t = 0.0
	if dir == 0 and loco.ask == 0:
		loco.look = facing                      # 点一下反方向：身子也转过去
	var dx: float = loco.step(dir, running, delta, not air)
	if actor.facing != loco.face:
		actor.set_facing(loco.face)
	var up: float = -get_floor_normal().y if is_on_floor() else 1.0
	return dx / maxf(delta, 0.0001) / maxf(up, 0.5)     # 石阶上（斜面）：横着挪的还是动作里那么多，脚不滑


## 12-22 半空里每个物理帧（挪完以后）：放哪一格；脚沾地的那一帧接上落地。
func _fly(delta: float) -> void:
	if _aloft():
		if not loco.active:
			loco.fall(actor.anim, actor.pose_i, actor.facing)
		loco.fly(velocity.y, jump_speed, _ground_in(), facing, delta)
	elif loco.active and loco.flying and is_on_floor():
		var a: float = 0.0 if _hurt_t > 0.0 else _axis()
		_dash_out = 0.0                     # 半空里闪完落到地上：马上能动
		if a != 0.0:
			facing = int(signf(a))
			running = _wants_run(a)
		loco.touch(int(signf(a)), running, facing)
	else:
		return
	if actor.facing != loco.face:
		actor.set_facing(loco.face)
	actor.position.x = loco.draw_x(position.x) - position.x


## 照现在这样掉下去，再过几个 tick 脚沾地。最多往前看 LOOK 个 tick，看不到 = -1。
func _ground_in() -> float:
	if velocity.y < -140.0:
		return -1.0
	var space: PhysicsDirectSpaceState2D = get_world_2d().direct_space_state
	var ray: PhysicsRayQueryParameters2D = PhysicsRayQueryParameters2D.create(Vector2.ZERO, Vector2.ZERO, collision_mask, [get_rid()])
	var q: Vector2 = global_position
	var v: Vector2 = velocity
	for i: int in range(LOOK):
		v.y = minf(v.y + gravity / TICK, 520.0)
		ray.from = q - Vector2(0.0, 8.0)
		ray.to = q + v / TICK
		var hit: Dictionary = space.intersect_ray(ray)
		if not hit.is_empty():
			return float(i) + clampf((hit["position"].y - q.y) / maxf(ray.to.y - q.y, 0.1), 0.0, 1.0)
		q = ray.to
	return -1.0


## 离脚下的地多高（像素）；40 以上都算 99。
func _height() -> float:
	var ray: PhysicsRayQueryParameters2D = PhysicsRayQueryParameters2D.create(global_position - Vector2(0.0, 8.0), global_position + Vector2(0.0, 40.0), collision_mask, [get_rid()])
	var hit: Dictionary = get_world_2d().direct_space_state.intersect_ray(ray)
	return 99.0 if hit.is_empty() else maxf(hit["position"].y - global_position.y, 0.0)


func _wall_ahead(dir: int) -> bool:
	var hit: KinematicCollision2D = KinematicCollision2D.new()
	return test_move(global_transform, Vector2(1.5 * float(dir), 0.0), hit) and absf(hit.get_normal().x) > 0.8


## 身子交给别的动作（出招、架刀、跳、受击）：朝向马上对齐。
func _leave_loco() -> void:
	if loco.active:
		loco.active = false
		if actor.facing != facing:
			actor.set_facing(facing)


# ---------------- 主循环 ----------------

func _physics_process(delta: float) -> void:
	if _stop > 0.0:
		Strike.hold(self, delta)            # 12-22 新手感：砍中的停顿，只停自己
		return
	if not actor.is_processing():
		actor.set_process(true)
	_tick(delta)
	if control_locked or _dead:
		return
	if _parry_buf > 0.0:
		_parry_buf -= delta
		do_parry(true)
	if _dodge_buf > 0.0:
		_dodge_buf -= delta
		do_dodge(true)
	if _in_recovery() and _axis() != 0.0:
		_end_move()                         # 12-18 收招那几帧按方向：直接走开
	if _jump_buf > 0.0 and is_on_floor():
		do_jump()
	_step_move(delta)
	var a: float = _axis()
	# 出招时不能走（踏云在空中还能左右带一点）
	if (swinging and _move != "tayun") or _parry_pose > 0.0 or _hurt_t > 0.0 or _dash_out > 0.0:
		a = 0.0
	var vx: float = _walk(a, delta)
	if _dodge_t >= 0.0:
		# 影穿：蹬地、贴着地掠出去、前脚落地，每个物理帧走多少跟着动作；不往下掉
		_dodge_t += delta
		velocity = Vector2(vx, 0.0)
		if _dodge_t >= dodge_time:
			_dodge_t = -1.0
			_dodge_cd = dodge_cd
			_dash_atk_t = dash_attack_window
			if not is_on_floor():
				_dash_out = 0.2             # 半空里闪完：惯性慢慢收掉，人往下落
	elif swinging and _move == "duanyue" and _mv_frame < _at("duanyue", "抡"):
		# 断岳：先在空中悬停几帧（猛禽收翼），再斜着贯落
		velocity = Vector2.ZERO if _mv_frame < _at("duanyue", "贯落") else Vector2(float(_mv_face) * plunge_forward, plunge_speed)
	elif _hurt_t > 0.0 or _dash_out > 0.0:
		# 硬直 / 突进后前脚刹住：只剩惯性
		velocity.x = move_toward(velocity.x, 0.0, (900.0 if _dash_out > 0.0 else 500.0) * delta)
		velocity.y = minf(velocity.y + gravity * delta, 520.0)
	else:
		velocity.x = vx + _push_v + _mv_vx
		if is_on_floor():
			_coyote = 0.0 if _jumping else coyote_time      # 12-22 起跳那一帧脚还算在地上：不清掉的话，0.09 秒里再按一下会在半空又跳一次
			velocity.y = maxf(velocity.y, 0.0) if velocity.y > 0.0 else velocity.y
		else:
			_coyote -= delta
			if _hang_t > 0.0:
				velocity.y = 0.0            # 踏云砍中：在空中顿一下
			else:
				velocity.y = minf(velocity.y + gravity * delta, 520.0)
	move_and_slide()
	if _dodge_t >= 0.0 and not is_on_floor() and not loco.aloft():
		apply_floor_snap()                  # 12-22 离地三四个像素就影穿：也当贴着地闪，脚落回地上
	# 节点位置保持浮点（物理要用），只有画出来的角色贴整数像素
	actor.position = position.round() - position
	if loco.active and not loco.flying:
		actor.position.x = loco.draw_x(position.x) - position.x     # 踩着地的脚钉在同一列像素上
	if is_on_floor() and velocity.y >= 0.0:
		_jumping = false
	if a != 0.0 and _dodge_t < 0.0 and not swinging:
		_set_facing(int(signf(a)))
	_fly(delta)
	if is_on_floor():
		_air_used = false
		if swinging and _move == "duanyue" and _mv_frame < _at("duanyue", "抡"):
			# 断岳落地：这一下才把刀抡下来（先放抡刀那一张，判定只在刀插进地里那一帧）
			var f_land: int = _at("duanyue", "抡")
			_mv_tick = int(_mv["duanyue"]["start"][f_land])
			_mv_t = float(_mv_tick) / TICK
			_mv_frame = f_land
			actor.show_frame("duanyue", f_land)
			velocity = Vector2.ZERO
			_burst(position + Vector2(float(_mv_face) * 14.0, -1.0), Palette.c("ground_wet_edge"), 8, 70.0)
			if fx:
				fx.shake(2.0)
		elif swinging and _move == "tayun":
			_end_move()                 # 踏云落地：收招
			_land_t = 0.2
		elif swinging and _move == "jinghong" and _mv_frame >= _at("jinghong", "过冲"):
			_end_move()
	if swinging:
		_move_hits()
		_mv_t += delta * float(skills.pace)
		_chain_moves()
		skills.tick(delta)
	elif skills.want != "":
		skills.tick(delta)
	elif _atk_buffer > 0.0 and _hurt_t <= 0.0 and _dodge_t < 0.0:
		do_attack()
	_check_enemy_attacks()
	_pose(a)


func _tick(delta: float) -> void:
	_dodge_cd = maxf(_dodge_cd - delta, 0.0)
	_parry_cd = maxf(_parry_cd - delta, 0.0)
	_parry_out = maxf(_parry_out - delta, 0.0)
	if _parry_pose > 0.0 and _parry_pose <= delta:
		_parry_out = 0.12
	_parry_pose = maxf(_parry_pose - delta, 0.0)
	_hang_t = maxf(_hang_t - delta, 0.0)
	_land_t = maxf(_land_t - delta, 0.0)
	_dash_out = maxf(_dash_out - delta, 0.0)
	_dash_atk_t = maxf(_dash_atk_t - delta, 0.0)
	_riposte_t = maxf(_riposte_t - delta, 0.0)
	_atk_buffer = maxf(_atk_buffer - delta, 0.0)
	_jump_buf = maxf(_jump_buf - delta, 0.0)
	_hurt_t = maxf(_hurt_t - delta, 0.0)
	_invuln = maxf(_invuln - delta, 0.0)
	_flash_t = maxf(_flash_t - delta, 0.0)
	_push_v = move_toward(_push_v, 0.0, 424.0 * delta)
	if _parry_t >= 0.0:
		_parry_t += delta
		if _parry_t > PARRY_WINDOW[stage]:
			_parry_t = -1.0
	_update_sparks(delta)
	# 受伤后的无敌时间里一明一暗。影穿不再半透明、不留残影：它现在是一个真的蹬地突进动作
	var alpha: float = 1.0
	if _invuln > 0.0 and int(_invuln * 16.0) % 2 == 0:
		alpha = 0.4
	actor.modulate.a = alpha
	# 架住时引线绷亮：缠在右小臂上的引线和刀刃闪两下金色
	actor.set_flash(_flash_t > 0.0 and int(_flash_t * 30.0) % 2 == 0, Palette.c("vfx_parry_gold"))
	_update_lamp()
	_fx_node.queue_redraw()


## 离灯远近：找对主角影响最大的那盏灯（level.gd 的 LAMPS），告诉精灵灯在哪边、有多亮。
## 强弱取 5 档，不做连续渐变。
func _update_lamp() -> void:
	var chest: Vector2 = position + Vector2(0.0, -34.0)
	var best: float = 0.0
	var dir: Vector2 = Vector2.ZERO
	for spec: Array in Level.LAMPS:
		var lp: Vector2 = Vector2(float(spec[0]), float(spec[1]))
		var reach: float = maxf(float(spec[2]), float(spec[3])) * 0.9 + 30.0
		var energy: float = minf(float(spec[4]) * (0.58 if float(spec[0]) > 1950.0 else 1.0) / 0.26, 1.0)
		var s: float = clampf(1.0 - chest.distance_to(lp) / reach, 0.0, 1.0) * energy
		if s > best:
			best = s
			dir = lp - chest
	for l: Node2D in get_tree().get_nodes_in_group("lamp"):      # 12-24 点亮的油灯
		var at: Vector2 = l.position + l.FLAME - chest
		var k: float = clampf(1.0 - at.length() / 90.0, 0.0, 1.0) * l.power()
		if k > best:
			best = k
			dir = at
	best = roundf(best * 5.0) / 5.0
	actor.set_lamp(Vector2(dir.x, -dir.y).normalized() if best > 0.0 else Vector2.ZERO, best)


func _pose(a: float) -> void:
	var on_floor: bool = is_on_floor()
	_air_t = 0.0 if on_floor else _air_t + get_physics_process_delta_time()
	actor.set_height(0.0 if on_floor else _height())
	if swinging:
		return                          # 九招的帧由 _step_move 按 tick 翻
	if _hurt_t > 0.0:
		# 受击 / 架崩：take_damage 里已经起了动作，这里只是不让别的姿势盖掉
		actor.play(_hurt_anim)
		return
	if _parry_pose > 0.0:
		# 抬刀两拍，然后停在架住的那一拍
		actor.play("parry")
		if actor.pose_i >= 2:
			actor.frozen_pose = 2
			actor._show()
		return
	if _parry_out > 0.0 and a == 0.0 and on_floor:
		actor.frozen_pose = 4 if _parry_out > 0.06 else 5
		actor.play("parry")
		actor._show()
		return
	if loco.active:
		actor.show_loco(loco)               # 走、跑、停、转身、影穿、起跳、腾空、落地
		return
	actor.fps_scale = 1.0
	actor.frozen_pose = actor.pose_i        # 刚收招的这一帧：先停在这一张，下一个物理帧由 _walk 或 _fly 接过去


# ---------------- 打人 ----------------

func attack_rect() -> Rect2:
	if skills.running():
		return skills.rect()
	if BLADE.has(_move):
		var b: Dictionary = BLADE[_move]
		var two: bool = _move == "tayun" and _mv_seg == 1 and _mv_frame >= _at("tayun", "二·拧") and _mv_frame < _at("tayun", "落下")
		return _rect_of(b["rect2"] if two else b["rect"])
	return _rect_of([0, -50, 64, -8])


## 判定框从“相对脚底、朝前为正”换成世界坐标（按出招时的朝向）。
func _rect_of(r: Array) -> Rect2:
	var x0: float = float(r[0])
	var x1: float = float(r[2])
	var left: float = position.x + (x0 if _mv_face > 0 else -x1)
	return Rect2(left, position.y + float(r[1]), x1 - x0, float(r[3]) - float(r[1]))


func hurt_rect() -> Rect2:
	return Rect2(position + Vector2(-7, -54 - skills.lift()), Vector2(14, 54))      # 技能腾空时框跟着人抬


## 这一个 tick 在不在判定窗口里：在就按这一招的判定框打。
func _move_hits() -> void:
	var b: Dictionary = moves[_move]
	var ws: Array = _mv[_move]["hit"]
	for i: int in range(ws.size()):
		var w: Array = ws[i]
		if Feel.on and _mv_tick >= int(w[0]) - Blade.EARLY and _mv_tick < int(w[0]):
			_swing_begins(i)
			if skills.running() and (str(b["hits"][i].get("who", "")) == "threaded" or bool(b["hits"][i].get("body", false))):
				return                      # 拽线、拿身子撞的那一下不是刀砍的，照旧等到那一格
			_early = Blade.cutting(self)    # 12-22 新手感：刀刃碰到身子就出伤害，不等砍到底
			if _early:
				_cut(i, b)
			_early = false
			return
		if _mv_tick >= int(w[0]) and _mv_tick < int(w[1]):
			_swing_begins(i)
			_cut(i, b)
			return


## 第 i 刀在这一格打一下。
func _cut(i: int, b: Dictionary) -> void:
	if skills.running():
		skills.hit(i)                       # 技能一招好几段，每段有自己的判定框、伤害、顿帧
		return
	_hit_in(attack_rect(), swing_damage * float(b["dmg"]) * _move_mult, int(b["stop"]))


## 12-22 第 i 刀开始挥了：放一次挥刀声（新手感）。
func _swing_begins(i: int) -> void:
	var ws: Array = _mv[_move]["hit"]
	var cut: int = 0                        # 第几刀：九招的判定窗口一格一段，前后接着的是同一刀
	for j: int in range(1, i + 1):
		cut += int(skills.running() or int(ws[j][0]) > int(ws[j - 1][1]))
	if cut == _swish:
		return
	_swish = cut
	if Feel.on and fx != null and fx.get("feel") != null:
		fx.feel.swing(float(moves[_move].get("dmg", 1.0)) > 1.0)


## 收招时又按过 J：断水 → 逆鳞 → 折竹；按着上 / 下就改接惊鸿 / 穿林；惊鸿腾空后接踏云（按着下 = 断岳）。
func _chain_moves() -> void:
	if not swinging or not _combo_queued:
		return
	var b: Dictionary = moves[_move]
	var hit: Array = _mv[_move]["hit"]
	var after: int = _mv_tick - int(hit[hit.size() - 1][1])    # 判定结束后过了几个 tick
	if _move == "jinghong":
		if after >= 0 and not is_on_floor():
			if _down_held():
				_start_move("duanyue", PLUNGE_MULT)
			else:
				_air_used = true
				_start_move("tayun")
		return
	if not is_on_floor():
		return
	if int(b["chain"]) < 0:
		if _in_recovery():
			_end_move()                     # 12-18 收尾招收招时再按：不等收完，直接从头起一套
			do_attack()
		return
	if after < int(b["chain"]):
		return
	var nxt: String = _ground_move(String(b.get("next", "duanshui")))
	_start_move(nxt, 1.0, int(_mv[nxt]["lead"]) if _mv.has(nxt) else 0)
	if _move == nxt and bool(_mv[nxt]["flow"]):
		_mv_t += get_physics_process_delta_time()   # 12-21 连续运动：这一帧已经放了下一招第 0 帧（= 上一招接过来那一刻），下一帧接着放第 1 帧，不多停一帧


func _hit_in(r: Rect2, base_dmg: float, stop_ticks: int = 3) -> void:
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e in _swing_hit or not e.has_method("hurt_rect") or not e.is_hittable():
			continue
		var er: Rect2 = e.hurt_rect()
		if r.intersects(er) and (not _early or Blade.touches(e)):
			_swing_hit.append(e)
			# 这一刀把它往哪边打：按它在我的哪一边算（回马打的是身后）
			var side: float = er.get_center().x - position.x
			_land_hit(e, base_dmg, stop_ticks, _mv_face if absf(side) < 1.0 else int(signf(side)))


## 砍中一个敌人：伤害（暴击）、往哪边打、顿帧、震屏。
func _land_hit(e: Node, base_dmg: float, stop_ticks: int, dir: int) -> void:
	if Feel.on:
		Strike.land(self, e, base_dmg, stop_ticks, dir)      # 12-22 新手感
		return
	var dmg: float = base_dmg
	var crit: bool = crit_ready
	if crit:
		dmg *= crit_mult
		crit_ready = false
	e.take_hit(skills.temper(e, dmg), dir, crit)      # 12-22 大招前面几下不致死
	skills.cut(e)                       # 12-22 砍死了：断在这一刻，不慢半拍
	stats["hits_dealt"] += 1
	hit_log.append([_move, _mv_tick, dir * _mv_face])
	if hit_log.size() > 32:
		hit_log.pop_front()
	if _move == "tayun" and not is_on_floor():
		_hang_t = hang_time                 # 踏云砍中：滞空一下
		velocity.y = 0.0
	var heavy: bool = crit or base_dmg > swing_damage
	if fx:
		fx.hitstop(float(stop_ticks) / TICK + (0.03 if crit else 0.0))
		fx.shake(3.0 if heavy else 1.5)


# ---------------- 挨打 / 影穿 / 架刀 ----------------

func _check_enemy_attacks() -> void:
	if _dead:
		return
	if _hit_ids.size() > 200:
		_hit_ids.clear()
	var me: Rect2 = hurt_rect()
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		for a: Dictionary in e.active_attacks():
			var id: String = a["id"]
			if _hit_ids.has(id):
				continue
			var r: Rect2 = a["rect"]
			if _dodge_t >= 0.0:
				# 刀光擦身：影穿开头那一小段里贴近攻击判定
				if not _perfect_used and _dodge_t <= perfect_window and me.grow(10.0).intersects(r):
					_hit_ids[id] = true
					_perfect(e)
				continue
			if not me.intersects(r):
				continue
			_hit_ids[id] = true
			# 12-17 出手的人在哪边（濡墨鹤给 from_x：鹤喙会刺穿过主角站的地方，框的中心可能在主角身后）
			var src_x: float = float(a.get("from_x", r.get_center().x))
			var from_front: bool = (src_x - position.x) * float(facing) > 0.0
			# 12-24 披衣以后重攻击也架得住（阶段表）；飞过来的（shot）还是照旧，弹不弹得回去没定（docs/05 J-1）
			var holds: bool = not a["heavy"] or (PARRY_HEAVY[stage] and not a.get("shot", false))
			if _parry_t >= 0.0 and from_front and holds:
				_parry_ok(e, r)
				continue
			if skills.soak(e, a, from_front):
				continue                    # 12-22 技能里架住了（回针），或者这一刻打不着
			var broke: bool = (_parry_t >= 0.0 or skills.guarding()) and a["heavy"]
			if broke:
				_flash_t = 0.1          # 硬挡重劈：引线崩一下，照样挨满
			if _parry_cd > 0.0 and _parry_t < 0.0:
				stats["parry_late"] += 1
			if _invuln > 0.0:
				continue
			_hit_by = e
			take_damage(int(a["dmg"]), src_x, broke)


func _perfect(e: Node) -> void:
	_perfect_used = true
	crit_ready = true
	stats["perfect"] += 1
	if fx:
		fx.slowmo(0.3, 0.35)
	if e.has_method("on_perfect_dodged"):
		e.on_perfect_dodged()
	_burst(position + Vector2(0, -30), Palette.c("vfx_blade_edge"), 8, 70.0)


func _parry_ok(e: Node, r: Rect2) -> void:
	_parry_t = -1.0
	stats["parry_ok"] += 1
	_push_v = -float(facing) * PARRY_PUSH[stage]
	if PARRY_CHAIN_CD[stage] >= 0.0:
		_parry_cd = PARRY_CHAIN_CD[stage]
	_parry_pose = 0.16
	_riposte_t = riposte_window
	_flash_t = 0.18
	var hit_p: Vector2 = Vector2(position.x + float(facing) * 12.0, clampf(r.get_center().y, position.y - 46.0, position.y - 20.0))
	_burst(hit_p, Palette.c("vfx_parry_gold"), 10, 90.0)
	if Feel.on:
		Strike.parried(self, e, hit_p)      # 12-22 新手感
	elif fx:
		fx.hitstop(0.06)
		fx.shake(1.5)
	if e.has_method("on_parried"):
		e.on_parried(self)


func take_damage(dmg: int, from_x: float, guard_broken: bool = false) -> void:
	hp = maxi(hp - dmg, 0)
	stats["hits_taken"] += 1
	hp_changed.emit(hp, MAX_HP[stage])
	_invuln = 0.8
	_hurt_t = 0.3
	_end_move()
	_leave_loco()
	loco.ask = 0
	_dash_out = 0.0
	_dash_atk_t = 0.0
	_riposte_t = 0.0
	_parry_pose = 0.0
	_parry_out = 0.0
	_parry_t = -1.0
	# 受击 5 拍、架崩 8 拍，都压进 0.3 秒左右的硬直里
	_hurt_anim = "parry_break" if guard_broken else "hurt"
	actor.frozen_pose = -1
	actor.fps_scale = 2.0 if guard_broken else 1.4
	actor.play(_hurt_anim, true)
	var dir: float = 1.0 if position.x >= from_x else -1.0
	velocity = Vector2(dir * 150.0, -120.0)
	_burst(position + Vector2(0, -34), Palette.c("ink_player"), 8, 60.0)
	if Feel.on:
		Strike.hurt(self, _hit_by, from_x)  # 12-22 新手感
	elif fx:
		fx.hitstop(0.08)
		fx.shake(3.5)
	if hp <= 0:
		_die()


func _die() -> void:
	_dead = true
	velocity = Vector2.ZERO
	actor.visible = false
	# 碎成影屑
	for i: int in range(26):
		_sparks.append({"p": position + Vector2(randf_range(-7, 7), randf_range(-54, 0)),
			"v": Vector2(randf_range(-90, 90), randf_range(-160, -20)), "life": randf_range(0.8, 1.4), "max": 1.4,
			"col": Palette.c("ink_player"), "s": randf_range(1.0, 3.0), "grav": 300.0})
	died.emit()                             # 12-24 碎的那一刻就告诉 main：当场记一次、存盘，回灯旁的时间也由它管


## 翻窗演出（main.gd 调）：节点留在窗台不动，11 拍动作自己带位移，播完再把节点挪到落脚点。
func vault_begin() -> void:
	_leave_loco()
	actor.frozen_pose = -1
	actor.fps_scale = 1.0
	actor.reflection.visible = false
	actor.play("window", true)


func vault_end(at: Vector2) -> void:
	position = at
	velocity = Vector2.ZERO
	actor.reflection.visible = true
	actor.play("idle", true)


func is_dead() -> bool:
	return _dead


## 碎了以后在灯旁回来，或者读档：站到 at，换上这一段壳，血满，身上没做完的动作全清掉。
func respawn(at: Vector2, new_stage: int) -> void:
	stage = new_stage
	hp = MAX_HP[stage]
	_sparks.clear()
	_atk_buffer = 0.0
	_hit_by = null
	position = at
	velocity = Vector2.ZERO
	_dead = false
	_hurt_t = 0.0
	_invuln = 0.0
	_dodge_t = -1.0
	_parry_t = -1.0
	_parry_cd = 0.0
	_parry_pose = 0.0
	_parry_out = 0.0
	_push_v = 0.0
	crit_ready = false
	_stop = 0.0
	_dodge_buf = 0.0
	_parry_buf = 0.0
	_end_move()
	_leave_loco()
	loco.ask = 0
	_jumping = false
	_jump_buf = 0.0
	_dash_out = 0.0
	actor.frozen_pose = -1
	actor.fps_scale = 1.0
	actor.play("idle", true)
	actor.visible = true
	_hit_ids.clear()
	hp_changed.emit(hp, MAX_HP[stage])


# ---------------- 特效 ----------------

func _burst(at: Vector2, col: Color, n: int, spd: float) -> void:
	for i: int in range(n):
		var ang: float = randf() * TAU
		_sparks.append({"p": at, "v": Vector2(cos(ang), sin(ang)) * randf_range(spd * 0.4, spd), "life": 0.25, "max": 0.25,
			"col": col, "s": 1.0, "grav": 0.0})


func _update_sparks(delta: float) -> void:
	for s: Dictionary in _sparks:
		s["life"] -= delta
		s["v"].y += float(s["grav"]) * delta
		s["p"] += s["v"] * delta
	_sparks = _sparks.filter(func(s: Dictionary) -> bool: return float(s["life"]) > 0.0)


func _draw_fx() -> void:
	for s: Dictionary in _sparks:
		var c: Color = s["col"]
		c.a = clampf(float(s["life"]) / float(s["max"]), 0.0, 1.0)
		var p: Vector2 = (Vector2(s["p"]) - position).round()
		_fx_node.draw_rect(Rect2(p, Vector2(s["s"], s["s"])), c)
	skills.draw_px(_fx_node)                # 12-22 穿针拽的那根线
	# 完美影穿后，下一刀会暴击：头顶一个很小的暖点
	if crit_ready and not _dead:
		_fx_node.draw_rect(Rect2((Vector2(-1, -66) + actor.position).round(), Vector2(2, 2)), Palette.c("vfx_parry_gold"))
