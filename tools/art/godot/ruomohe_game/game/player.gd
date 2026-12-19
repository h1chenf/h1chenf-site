extends CharacterBody2D
## 主角：走、跑、跳、连招，影穿（蹬地突进）、架刀、受伤和死。节点原点 = 脚底。
## 12-16 换成主角 v4 的像素精灵（hero_actor.gd）：待机、跑、起跳/滞空/下落/落地、劈/撩/力劈、架刀、架崩、受击、翻窗。
## 手感数值都是占位；架刀按 05 待讨论 J-6 的提议（0 死很弱，缝腕放宽），都在文件顶部，可在检查器里调。
## 操作：按住 Ctrl / C 或连点两下方向 跑，J 挥刀，K / Shift 影穿，L 架刀，空格 跳（K 不再是跳）。
## 连招（12-16，按动作游戏的通行做法：预备短、出刀一拍、收招可以被下一招和影穿打断、输入提前按会记住）：
##   J J J            劈 → 撩 → 力劈（一段还没收完就按下一下）
##   J（停半拍）J      劈 → 扎；J J（停半拍）J  劈 → 撩 → 扎（等这一段收完再按，换成突刺收尾，够得远）
##   K 后马上 J        蹬地突进 → 扎
##   空中 J            空中斩；空中 下 + J  坠刺（直坠，落地扎进地面）
##   L 架住后马上 J    反击扎（伤害高）
## 攻击会带着人往前走：每一刀前脚踏出去，收招时后脚跟上来，不退回原地。

signal died
signal hp_changed(hp: int, max_hp: int)

const HeroActor: GDScript = preload("res://hero_actor.gd")
const Palette: GDScript = preload("res://palette.gd")
const Level: GDScript = preload("res://level.gd")

@export var walk_speed: float = 68.0        # px/s，约 2 米/秒（走的动作 10 拍两步，一步约 0.8 米）
@export var run_speed: float = 150.0        # px/s，约 4.4 米/秒（12-16 加跑步前只有一档 108）
@export var run_anim_scale: float = 1.25    # 跑的动作放到 15 fps，步子才跟得上速度
@export var run_by_default: bool = false    # false = 平时走，按住 Ctrl / C 或连点两下方向才跑；true = 反过来，平时跑，按住才走
@export var double_tap_time: float = 0.28   # 这么久内连点两下同一个方向 = 一直跑到停下
@export var gravity: float = 980.0
@export var jump_speed: float = 340.0       # 跳高约 59px（一个身位）
@export var coyote_time: float = 0.09

@export_group("挥刀")
@export var swing_fps_scale: float = 1.4    # 攻击按 16.8 fps 放：劈、撩各 8 拍约 0.48 秒，力劈 10 拍约 0.6 秒
@export var swing_hit_from: float = 0.12    # 刀落下来那几拍有判定（秒，从这一招按下算；各招再加自己的 late）
@export var swing_hit_to: float = 0.28
@export var combo_chain_at: float = 0.30    # 一招打出这么久以后，按过 J 就接下一招（取消掉剩下的收招）
@export var combo_keep: float = 0.35        # 一招收完后这么久内再按 = 停半拍派生（扎）；过了就从第一招重来
@export var dash_attack_window: float = 0.28    # 蹬地突进结束后这么久内按 J = 突进扎
@export var riposte_window: float = 0.45    # 架住后这么久内按 J = 反击扎
@export var plunge_speed: float = 460.0     # 坠刺下坠速度 px/s
@export var swing_damage: float = 1.0
@export var swing_reach: float = 44.0
@export var crit_mult: float = 2.5          # 完美影穿后的下一刀

@export_group("影穿")
@export var dodge_time: float = 0.22
@export var dodge_speed: float = 300.0      # 一次约 66px，能从落壁影身子里穿过去
@export var dodge_cd: float = 0.35
@export var perfect_window: float = 0.16    # 影穿开头这么久里刀光擦身 = 完美闪避（慢镜 + 下一刀暴击）

## 架刀：[0 死裸影, 1 死缝腕]（05 J-6 提议）
const PARRY_WINDOW: Array[float] = [0.11, 0.18]     # 按下后多久内挡得住
const PARRY_CD: Array[float] = [0.55, 0.30]         # 冷却，不能一直按着挡
const PARRY_PUSH: Array[float] = [120.0, 0.0]       # 架住后被震退的初速度：0 死约半步（17px），缝腕不退
const PARRY_CHAIN_CD: Array[float] = [-1.0, 0.12]   # 架住后多久能再架：0 死照旧等冷却；缝腕能连着挡轻击
## 招式表：late = 判定比 swing_hit_from 晚多少秒；dmg = 伤害倍数；reach = 够得多远（px）；
## chain = 能不能被下一招接（收尾招不能）。伤害倍数是我暂定的，待 05 讨论。
const MOVES: Dictionary = {
	"attack1": {"late": 0.0, "dmg": 1.0, "reach": 44.0, "chain": true},
	"attack2": {"late": 0.0, "dmg": 1.0, "reach": 44.0, "chain": true},
	"attack3": {"late": 0.06, "dmg": 1.5, "reach": 50.0, "chain": false},
	"thrust": {"late": -0.06, "dmg": 1.0, "reach": 62.0, "chain": false},
	"air_slash": {"late": 0.0, "dmg": 1.0, "reach": 46.0, "chain": false},
}
const STRING: Array[String] = ["attack1", "attack2", "attack3"]   # J J J
const RIPOSTE_MULT: float = 1.5             # 架住后的反击扎
const PLUNGE_MULT: float = 1.5              # 坠刺
const MAX_HP: Array[int] = [3, 4]
const STAGE_NAMES: Array[String] = ["裸影", "缝腕"]

var actor: Node2D
var facing: int = 1
var control_locked: bool = false            # 翻窗等演出期间不收输入
var demo: bool = false                      # 自动往右走（录屏 / 截图用）
var swinging: bool = false
var fx: Node = null                         # main：顿帧、慢镜、震屏
var stage: int = 0                          # 0 = 裸影（0 死），1 = 缝腕
var hp: int = 3
var crit_ready: bool = false
var ai_axis: float = 0.0                    # 自检用：代替键盘的左右
var use_ai_axis: bool = false
var ai_run: bool = true                     # 自检 / 自动走一遍时用跑还是走
var ai_down: bool = false                   # 自检用：代替“按住下”

var running: bool = false                   # 这一帧是不是在跑（给动作和速度用）
var _run_lock: bool = false                 # 连点两下方向后锁住跑，松开方向才解
var _tap_dir: int = 0
var _tap_ms: int = -100000
var _coyote: float = 0.0
var _swing_t: float = 0.0
var _swing_hit: Array = []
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
var _combo_i: int = 0                       # 现在打到连段的第几下
var _move: String = "attack1"               # 现在这一招
var _move_mult: float = 1.0                 # 这一招额外的伤害倍数（反击）
var _dash_out: float = 0.0                  # 蹬地突进后的刹车起身还剩多久
var _dash_atk_t: float = 0.0                # 突进后还能接扎的时间
var _riposte_t: float = 0.0                 # 架住后还能反击的时间
var _atk_buffer: float = 0.0                # 突进 / 受击硬直里提前按的 J，记这么久
var _air_used: bool = false                 # 这次腾空已经出过空中斩
var _plunging: bool = false
var _slide_v: float = 0.0                   # 出刀瞬间带进来的惯性
var _plunge_land: float = 0.0               # 坠刺落地后扎在地上的时间
var _combo_queued: bool = false
var _combo_keep_t: float = 0.0
var _parry_out: float = 0.0                 # 收刀那两拍
var _air_t: float = 0.0                     # 离地多久了
var _land_t: float = 0.0                    # 落地缓冲的姿势还剩多久
var _hurt_anim: String = "hurt"
var _fx_node: Node2D

## 自检用的计数
var stats: Dictionary = {"parry_ok": 0, "parry_late": 0, "perfect": 0, "hits_taken": 0, "hits_dealt": 0}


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
	actor = HeroActor.new()
	add_child(actor)
	actor.anim_finished.connect(_on_anim_finished)
	actor.root_pulled.connect(_on_root_pulled)
	_fx_node = Node2D.new()
	_fx_node.z_index = 2
	_fx_node.top_level = false
	add_child(_fx_node)
	_fx_node.draw.connect(_draw_fx)
	hp = MAX_HP[stage]


func _on_anim_finished(name: String) -> void:
	if swinging and name == _move and is_on_floor():
		swinging = false
		actor.fps_scale = 1.0
		_combo_keep_t = combo_keep if bool(MOVES[_move]["chain"]) else 0.0


## 攻击收招时动作里身子往回收了几像素，主角就真的往前挪几像素：前脚不动，后脚跟上来。
func _on_root_pulled(px: float) -> void:
	if control_locked or _dead:
		return
	move_and_collide(Vector2(float(facing) * px, 0.0))


func _down_held() -> bool:
	if demo or use_ai_axis:
		return ai_down
	return Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) \
		or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) > 0.5


func _axis() -> float:
	if demo:
		return 1.0
	if use_ai_axis:
		return ai_axis
	var a: float = 0.0
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		a += 1.0
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		a -= 1.0
	var joy: float = Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
	if absf(joy) > 0.3:
		a = signf(joy)
	return a


func _unhandled_input(e: InputEvent) -> void:
	if control_locked or demo or _dead:
		return
	var k: InputEventKey = e as InputEventKey
	if k != null and k.pressed and not k.echo:
		match k.physical_keycode:
			KEY_SPACE, KEY_W, KEY_UP:
				do_jump()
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


## 连点两下同一个方向：跑起来，一直到松开方向为止。
func _tap(dir: int) -> void:
	var now: int = Time.get_ticks_msec()
	if dir == _tap_dir and float(now - _tap_ms) <= double_tap_time * 1000.0:
		_run_lock = true
	_tap_dir = dir
	_tap_ms = now


func _wants_run(a: float) -> bool:
	if a == 0.0:
		_run_lock = false
		return false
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
	if _busy() or swinging or _parry_pose > 0.0 or _plunge_land > 0.0:
		return
	if is_on_floor() or _coyote > 0.0:
		velocity.y = -jump_speed
		_coyote = 0.0


func do_attack() -> void:
	if _dead or control_locked or _plunging or _plunge_land > 0.0:
		return
	if _hurt_t > 0.0 or _dodge_t >= 0.0:
		_atk_buffer = 0.2               # 硬直 / 突进里提前按：记住，能动了马上出
		return
	if not is_on_floor():
		if swinging:
			return
		if _down_held():
			_start_plunge()
		elif not _air_used:
			_air_used = true
			_start_attack("air_slash")
		return
	if _riposte_t > 0.0:
		# 架住之后：反击扎
		_parry_pose = 0.0
		_parry_out = 0.0
		_start_attack("thrust", RIPOSTE_MULT, 1)
		return
	if _parry_pose > 0.0:
		return
	if swinging:
		# 这一招的刀已经落下来了：记一下，到点接下一招
		if _swing_t >= swing_hit_from:
			_combo_queued = true
		return
	if _dash_atk_t > 0.0:
		_start_attack("thrust", 1.0, 1) # 蹬地突进 → 扎
		return
	if _combo_keep_t > 0.0 and _move in STRING:
		_start_attack("thrust")         # 停半拍再按：派生突刺收尾
		return
	_combo_i = 0
	_start_attack(STRING[0])


func _start_attack(move: String, mult: float = 1.0, skip: int = 0) -> void:
	var a: float = _axis()
	if a != 0.0:
		_set_facing(int(signf(a)))
	_move = move
	_move_mult = mult
	_combo_queued = false
	_combo_keep_t = 0.0
	_dash_atk_t = 0.0
	_dash_out = 0.0
	_riposte_t = 0.0
	_atk_buffer = 0.0
	swinging = true
	_swing_t = 0.0
	_swing_hit.clear()
	actor.set_slash_color(Palette.c("vfx_parry_gold") if (crit_ready or mult > 1.0) else Palette.c("vfx_blade_edge"))
	actor.frozen_pose = -1
	actor.fps_scale = swing_fps_scale
	actor.play(move, true)
	if skip > 0:
		# 从突进 / 架刀接过来：身子已经蓄好了，跳过预备那一拍直接出刀
		actor.pose_i = skip
		actor._show()
		_swing_t = float(skip) / (actor.ANIM_FPS * swing_fps_scale)
	# 跑着出刀：带一点惯性往前滑一小步，不是原地急停
	_slide_v = velocity.x * 0.45 if is_on_floor() else 0.0


## 坠刺：空中 下 + J。直坠，落地那一下才是重头。
func _start_plunge() -> void:
	_plunging = true
	_plunge_land = 0.0
	swinging = false
	_swing_hit.clear()
	_move_mult = PLUNGE_MULT
	velocity = Vector2(float(facing) * 30.0, plunge_speed)


func do_dodge() -> void:
	if _busy() or _dodge_cd > 0.0 or _plunging:
		return
	var a: float = _axis()
	if a != 0.0:
		_set_facing(int(signf(a)))
	if swinging:
		swinging = false            # 任何一招都能被影穿打断
		actor.fps_scale = 1.0
	_combo_keep_t = 0.0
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


func do_parry() -> void:
	if _busy() or swinging or _parry_cd > 0.0 or _plunging or _plunge_land > 0.0 or not is_on_floor():
		return
	_parry_t = 0.0
	_parry_cd = PARRY_CD[stage]
	_parry_pose = 0.22
	_parry_out = 0.0
	_combo_keep_t = 0.0
	_dash_out = 0.0
	_dash_atk_t = 0.0
	actor.frozen_pose = -1
	actor.fps_scale = 2.0           # 抬刀要快：第 2 拍（0.04 秒）刀已经竖在身前
	actor.play("parry", true)


func _set_facing(f: int) -> void:
	if f != facing:
		facing = f
		actor.set_facing(facing)


# ---------------- 主循环 ----------------

func _physics_process(delta: float) -> void:
	_tick(delta)
	if control_locked or _dead:
		return
	var a: float = _axis()
	if (swinging and is_on_floor()) or _parry_pose > 0.0 or _hurt_t > 0.0 or _dash_out > 0.0 or _plunge_land > 0.0:
		a = 0.0
	if _dodge_t >= 0.0:
		# 蹬地突进：先蓄 0.04 秒几乎不动，然后一下蹬出去，越往后越慢（连刹车一共约 66px，和原来一样远）
		_dodge_t += delta
		var load_t: float = 0.04
		var v: float = dodge_speed * 0.15
		if _dodge_t > load_t:
			var k: float = clampf((_dodge_t - load_t) / maxf(dodge_time - load_t, 0.001), 0.0, 1.0)
			v = lerpf(dodge_speed * 1.62, dodge_speed * 0.5, k)
		velocity = Vector2(float(facing) * v, 0.0)
		if _dodge_t >= dodge_time:
			_dodge_t = -1.0
			_dodge_cd = dodge_cd
			_dash_out = 0.2
			_dash_atk_t = dash_attack_window
			velocity.x = float(facing) * dodge_speed * 0.3
	elif _plunging:
		velocity = Vector2(float(facing) * 30.0, plunge_speed)
	elif _hurt_t > 0.0 or _dash_out > 0.0 or _plunge_land > 0.0:
		# 硬直 / 突进后前脚刹住 / 坠刺扎在地上：只剩惯性
		velocity.x = move_toward(velocity.x, 0.0, (900.0 if _dash_out > 0.0 else 500.0) * delta)
		velocity.y = minf(velocity.y + gravity * delta, 520.0)
	else:
		running = _wants_run(a)
		_slide_v = move_toward(_slide_v, 0.0, 420.0 * delta) if (swinging and is_on_floor()) else 0.0
		velocity.x = a * (run_speed if running else walk_speed) + _push_v + _slide_v
		if is_on_floor():
			_coyote = coyote_time
			velocity.y = maxf(velocity.y, 0.0) if velocity.y > 0.0 else velocity.y
		else:
			_coyote -= delta
			velocity.y = minf(velocity.y + gravity * delta, 520.0)
	move_and_slide()
	# 节点位置保持浮点（物理要用），只有画出来的角色贴整数像素
	actor.position = position.round() - position
	if a != 0.0 and _dodge_t < 0.0 and not _plunging:
		_set_facing(int(signf(a)))
	if is_on_floor():
		_air_used = false
		if _plunging:
			_plunge_hits()
			_plunging = false
			_plunge_land = 0.26
			velocity = Vector2.ZERO
			_burst(position + Vector2(float(facing) * 12.0, -1.0), Palette.c("ground_wet_edge"), 8, 70.0)
			if fx:
				fx.shake(2.0)
		elif swinging and _move == "air_slash":
			swinging = false            # 空中斩落地：收招
			actor.fps_scale = 1.0
			_land_t = 0.2
	if _plunging:
		_plunge_hits()
	if swinging:
		_swing_t += delta
		_swing_hits()
		if _combo_queued and _swing_t >= combo_chain_at and bool(MOVES[_move]["chain"]):
			_combo_i += 1
			_start_attack(STRING[mini(_combo_i, STRING.size() - 1)])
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
	_combo_keep_t = maxf(_combo_keep_t - delta, 0.0)
	_land_t = maxf(_land_t - delta, 0.0)
	_dash_out = maxf(_dash_out - delta, 0.0)
	_dash_atk_t = maxf(_dash_atk_t - delta, 0.0)
	_riposte_t = maxf(_riposte_t - delta, 0.0)
	_atk_buffer = maxf(_atk_buffer - delta, 0.0)
	_plunge_land = maxf(_plunge_land - delta, 0.0)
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
	best = roundf(best * 5.0) / 5.0
	actor.set_lamp(Vector2(dir.x, -dir.y).normalized() if best > 0.0 else Vector2.ZERO, best)


func _pose(a: float) -> void:
	var on_floor: bool = is_on_floor()
	_air_t = 0.0 if on_floor else _air_t + get_physics_process_delta_time()
	actor.reflection.visible = on_floor or _air_t < 0.06
	actor.fx.visible = swinging
	if _plunging:
		actor.show_frame("plunge", int(Time.get_ticks_msec() / 80) % 2)
		return
	if _plunge_land > 0.0:
		actor.show_frame("plunge", 2 if _plunge_land > 0.1 else 3)
		return
	if swinging:
		return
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
	if _dodge_t >= 0.0:
		# 蹬地突进：蓄 → 蹬 → 滑
		actor.show_frame("dash", 0 if _dodge_t < 0.04 else (1 if _dodge_t < 0.13 else 2))
		return
	if _dash_out > 0.0:
		# 前脚落地刹住 → 起身
		actor.show_frame("dash", 3 if _dash_out > 0.11 else (4 if _dash_out > 0.05 else 5))
		return
	actor.frozen_pose = -1
	actor.fps_scale = 1.0
	if not on_floor and _air_t >= 0.06:
		# 起跳 / 滞空 / 下落（台阶上一两帧的离地不算）
		if velocity.y < -140.0:
			actor.play("jump_up")
		elif velocity.y < 120.0:
			actor.play("jump_top")
		else:
			actor.play("fall")
		_land_t = 0.2 if _air_t > 0.22 else 0.0
		return
	if _land_t > 0.0 and a == 0.0:
		actor.fps_scale = 1.3
		actor.play("land")
		return
	_land_t = 0.0
	if a == 0.0:
		actor.play("idle")
	elif running:
		actor.fps_scale = run_anim_scale
		actor.play("run")
	else:
		actor.play("walk")


# ---------------- 打人 ----------------

func attack_rect() -> Rect2:
	var reach: float = float(MOVES[_move]["reach"]) if MOVES.has(_move) else swing_reach
	var x: float = position.x + (2.0 if facing > 0 else -2.0 - reach)
	if _move == "thrust":
		return Rect2(x, position.y - 40.0, reach, 16.0)       # 扎：一条线，够得远但很窄
	if _move == "air_slash":
		return Rect2(x, position.y - 54.0, reach, 62.0)       # 空中斩：往下多盖一截
	return Rect2(x, position.y - 50.0, reach, 44.0)


func hurt_rect() -> Rect2:
	return Rect2(position + Vector2(-7, -54), Vector2(14, 54))


func _swing_hits() -> void:
	var late: float = float(MOVES[_move]["late"])
	if _swing_t < swing_hit_from + late or _swing_t > swing_hit_to + late:
		return
	_hit_in(attack_rect(), swing_damage * float(MOVES[_move]["dmg"]) * _move_mult)


## 坠刺的判定：人下面和身前一小块，下坠途中和落地那一下都算。
func _plunge_hits() -> void:
	var x: float = position.x + (-6.0 if facing > 0 else -30.0)
	_hit_in(Rect2(x, position.y - 44.0, 36.0, 52.0), swing_damage * PLUNGE_MULT)


func _hit_in(r: Rect2, base_dmg: float) -> void:
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e in _swing_hit or not e.has_method("hurt_rect") or not e.is_hittable():
			continue
		if r.intersects(e.hurt_rect()):
			_swing_hit.append(e)
			var dmg: float = base_dmg
			var crit: bool = crit_ready
			if crit:
				dmg *= crit_mult
				crit_ready = false
			e.take_hit(dmg, facing, crit)
			stats["hits_dealt"] += 1
			var heavy: bool = crit or base_dmg > swing_damage
			if fx:
				fx.hitstop(0.09 if heavy else 0.05)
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
			if _parry_t >= 0.0 and from_front and not a["heavy"]:
				_parry_ok(e, r)
				continue
			var broke: bool = _parry_t >= 0.0 and a["heavy"]
			if broke:
				_flash_t = 0.1          # 硬挡重劈：引线崩一下，照样挨满
			if _parry_cd > 0.0 and _parry_t < 0.0:
				stats["parry_late"] += 1
			if _invuln > 0.0:
				continue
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
	if fx:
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
	swinging = false
	_plunging = false
	_plunge_land = 0.0
	_dash_out = 0.0
	_dash_atk_t = 0.0
	_riposte_t = 0.0
	_combo_keep_t = 0.0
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
	if fx:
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
	get_tree().create_timer(1.4).timeout.connect(func() -> void: died.emit())


## 翻窗演出（main.gd 调）：节点留在窗台不动，11 拍动作自己带位移，播完再把节点挪到落脚点。
func vault_begin() -> void:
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


## 灰盒里死了：在台阶口重来，死过一次就换成缝腕的招架。
func respawn(at: Vector2, new_stage: int) -> void:
	stage = clampi(new_stage, 0, MAX_HP.size() - 1)
	hp = MAX_HP[stage]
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
	swinging = false
	_plunging = false
	_plunge_land = 0.0
	_dash_out = 0.0
	_atk_buffer = 0.0
	_combo_keep_t = 0.0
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
	# 完美影穿后，下一刀会暴击：头顶一个很小的暖点
	if crit_ready and not _dead:
		_fx_node.draw_rect(Rect2((Vector2(-1, -66) + actor.position).round(), Vector2(2, 2)), Palette.c("vfx_parry_gold"))
