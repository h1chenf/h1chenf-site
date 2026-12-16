extends CharacterBody2D
## 灰盒主角：走、跳、挥刀，12-16 加上影穿、架刀、受伤和死。节点原点 = 脚底。
## 手感数值都是占位；架刀按 05 待讨论 J-6 的提议（0 死很弱，缝腕放宽），都在文件顶部，可在检查器里调。
## 操作：J 挥刀，K / Shift 影穿，L 架刀，空格 跳（K 不再是跳）。

signal died
signal hp_changed(hp: int, max_hp: int)

const HeroActor: GDScript = preload("res://hero_actor.gd")
const Palette: GDScript = preload("res://palette.gd")

@export var run_speed: float = 108.0        # px/s，约 3.2 米/秒
@export var gravity: float = 980.0
@export var jump_speed: float = 340.0       # 跳高约 59px（一个身位）
@export var coyote_time: float = 0.09

@export_group("挥刀")
@export var swing_fps_scale: float = 1.8    # 10 拍挥刀放快到约 0.46 秒
@export var swing_hit_from: float = 0.12    # 刀落下来那几拍有判定（秒，从按下算）
@export var swing_hit_to: float = 0.28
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
var _ghosts: Array[Sprite2D] = []
var _ghost_clock: float = 0.0
var _sparks: Array = []                     # {p 世界坐标, v, life, max, col, s}
var _flash_t: float = 0.0                   # 引线绷亮
var _rim_base: Color = Color(0, 0, 0, 0)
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
	_fx_node = Node2D.new()
	_fx_node.z_index = 2
	_fx_node.top_level = false
	add_child(_fx_node)
	_fx_node.draw.connect(_draw_fx)
	hp = MAX_HP[stage]


func _on_anim_finished(_name: String) -> void:
	if swinging:
		swinging = false
		actor.fps_scale = 1.0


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


# ---------------- 动作 ----------------

func _busy() -> bool:
	return _dead or control_locked or _hurt_t > 0.0 or _dodge_t >= 0.0


func do_jump() -> void:
	if _busy() or swinging or _parry_pose > 0.0:
		return
	if is_on_floor() or _coyote > 0.0:
		velocity.y = -jump_speed
		_coyote = 0.0


func do_attack() -> void:
	if _busy() or swinging or _parry_pose > 0.0 or not is_on_floor():
		return
	var a: float = _axis()
	if a != 0.0:
		_set_facing(int(signf(a)))
	swinging = true
	_swing_t = 0.0
	_swing_hit.clear()
	actor.frozen_pose = -1
	actor.fps_scale = swing_fps_scale
	actor.play("swing", true)


func do_dodge() -> void:
	if _busy() or _dodge_cd > 0.0:
		return
	var a: float = _axis()
	if a != 0.0:
		_set_facing(int(signf(a)))
	if swinging:
		swinging = false
		actor.fps_scale = 1.0
	_parry_pose = 0.0
	_parry_t = -1.0
	_dodge_t = 0.0
	_perfect_used = false
	_ghost_clock = 0.0


func do_parry() -> void:
	if _busy() or swinging or _parry_cd > 0.0:
		return
	_parry_t = 0.0
	_parry_cd = PARRY_CD[stage]
	_parry_pose = 0.22
	actor.frozen_pose = 2
	actor.play("swing", true)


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
	if swinging or _parry_pose > 0.0 or _hurt_t > 0.0:
		a = 0.0
	if _dodge_t >= 0.0:
		_dodge_t += delta
		velocity = Vector2(float(facing) * dodge_speed, 0.0)
		if _dodge_t >= dodge_time:
			_dodge_t = -1.0
			_dodge_cd = dodge_cd
			velocity.x = float(facing) * run_speed * 0.6
	elif _hurt_t > 0.0:
		velocity.x = move_toward(velocity.x, 0.0, 500.0 * delta)
		velocity.y = minf(velocity.y + gravity * delta, 520.0)
	else:
		velocity.x = a * run_speed + _push_v
		if is_on_floor():
			_coyote = coyote_time
			velocity.y = maxf(velocity.y, 0.0) if velocity.y > 0.0 else velocity.y
		else:
			_coyote -= delta
			velocity.y = minf(velocity.y + gravity * delta, 520.0)
	move_and_slide()
	# 节点位置保持浮点（物理要用），只有画出来的角色贴整数像素
	actor.position = position.round() - position
	if a != 0.0 and _dodge_t < 0.0:
		_set_facing(int(signf(a)))
	if swinging:
		_swing_t += delta
		_swing_hits()
	_check_enemy_attacks()
	_pose(a)


func _tick(delta: float) -> void:
	_dodge_cd = maxf(_dodge_cd - delta, 0.0)
	_parry_cd = maxf(_parry_cd - delta, 0.0)
	_parry_pose = maxf(_parry_pose - delta, 0.0)
	_hurt_t = maxf(_hurt_t - delta, 0.0)
	_invuln = maxf(_invuln - delta, 0.0)
	_flash_t = maxf(_flash_t - delta, 0.0)
	_push_v = move_toward(_push_v, 0.0, 424.0 * delta)
	if _parry_t >= 0.0:
		_parry_t += delta
		if _parry_t > PARRY_WINDOW[stage]:
			_parry_t = -1.0
	_update_ghosts(delta)
	_update_sparks(delta)
	# 受伤后的无敌时间里一明一暗；影穿时半透明
	var alpha: float = 1.0
	if _dodge_t >= 0.0:
		alpha = 0.45
	elif _invuln > 0.0 and int(_invuln * 16.0) % 2 == 0:
		alpha = 0.4
	actor.modulate.a = alpha
	# 架住时引线绷亮：边缘光闪一下金色
	if _rim_base.a == 0.0:
		_rim_base = actor.rim_color
	if _flash_t > 0.0:
		actor.set_rim(Palette.c("vfx_parry_gold") if int(_flash_t * 30.0) % 2 == 0 else Palette.c("vfx_blade_edge"))
	elif actor.rim_color != _rim_base:
		actor.set_rim(_rim_base)
	_fx_node.queue_redraw()


func _pose(a: float) -> void:
	if swinging:
		return
	if _parry_pose > 0.0:
		actor.frozen_pose = 2
		actor.play("swing")
		actor._show()
		return
	if _dodge_t >= 0.0:
		actor.frozen_pose = 3
		actor.play("run")
		actor._show()
		return
	if not is_on_floor() or _hurt_t > 0.0:
		actor.frozen_pose = 2
		actor.play("run")
		actor._show()
	else:
		actor.frozen_pose = -1
		actor.play("run" if a != 0.0 else "idle")


# ---------------- 打人 ----------------

func attack_rect() -> Rect2:
	var x: float = position.x + (2.0 if facing > 0 else -2.0 - swing_reach)
	return Rect2(x, position.y - 50.0, swing_reach, 44.0)


func hurt_rect() -> Rect2:
	return Rect2(position + Vector2(-7, -54), Vector2(14, 54))


func _swing_hits() -> void:
	if _swing_t < swing_hit_from or _swing_t > swing_hit_to:
		return
	var r: Rect2 = attack_rect()
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e in _swing_hit or not e.has_method("hurt_rect") or not e.is_hittable():
			continue
		if r.intersects(e.hurt_rect()):
			_swing_hit.append(e)
			var dmg: float = swing_damage
			var crit: bool = crit_ready
			if crit:
				dmg *= crit_mult
				crit_ready = false
			e.take_hit(dmg, facing, crit)
			stats["hits_dealt"] += 1
			if fx:
				fx.hitstop(0.09 if crit else 0.05)
				fx.shake(3.0 if crit else 1.5)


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
			var from_front: bool = (r.get_center().x - position.x) * float(facing) > 0.0
			if _parry_t >= 0.0 and from_front and not a["heavy"]:
				_parry_ok(e, r)
				continue
			if _parry_t >= 0.0 and a["heavy"]:
				_flash_t = 0.1          # 硬挡重劈：引线崩一下，照样挨满
			if _parry_cd > 0.0 and _parry_t < 0.0:
				stats["parry_late"] += 1
			if _invuln > 0.0:
				continue
			take_damage(int(a["dmg"]), r.get_center().x)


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
	_flash_t = 0.18
	var hit_p: Vector2 = Vector2(position.x + float(facing) * 12.0, clampf(r.get_center().y, position.y - 46.0, position.y - 20.0))
	_burst(hit_p, Palette.c("vfx_parry_gold"), 10, 90.0)
	if fx:
		fx.hitstop(0.06)
		fx.shake(1.5)
	if e.has_method("on_parried"):
		e.on_parried(self)


func take_damage(dmg: int, from_x: float) -> void:
	hp = maxi(hp - dmg, 0)
	stats["hits_taken"] += 1
	hp_changed.emit(hp, MAX_HP[stage])
	_invuln = 0.8
	_hurt_t = 0.3
	swinging = false
	actor.fps_scale = 1.0
	_parry_pose = 0.0
	_parry_t = -1.0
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
	_push_v = 0.0
	crit_ready = false
	swinging = false
	actor.fps_scale = 1.0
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


## 影穿残影：拿同一张角色贴图在身后留几个半透明的影子
func _update_ghosts(delta: float) -> void:
	if _dodge_t >= 0.0:
		_ghost_clock -= delta
		if _ghost_clock <= 0.0 and get_parent() != null:
			_ghost_clock = 0.04
			var g: Sprite2D = Sprite2D.new()
			g.texture = actor.sprite.texture
			g.centered = false
			g.offset = actor.sprite.offset
			g.scale = actor.sprite.scale
			g.material = actor.sil
			g.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			g.position = position.round()
			g.z_index = z_index - 1
			g.modulate = Color(1, 1, 1, 0.35)
			g.set_meta("life", 0.22)
			get_parent().add_child(g)
			_ghosts.append(g)
	for g: Sprite2D in _ghosts:
		var life: float = float(g.get_meta("life")) - delta
		g.set_meta("life", life)
		g.modulate.a = maxf(life / 0.22, 0.0) * 0.35
		if life <= 0.0:
			g.queue_free()
	_ghosts = _ghosts.filter(func(g: Sprite2D) -> bool: return float(g.get_meta("life")) > 0.0)


func _draw_fx() -> void:
	for s: Dictionary in _sparks:
		var c: Color = s["col"]
		c.a = clampf(float(s["life"]) / float(s["max"]), 0.0, 1.0)
		var p: Vector2 = (Vector2(s["p"]) - position).round()
		_fx_node.draw_rect(Rect2(p, Vector2(s["s"], s["s"])), c)
	# 完美影穿后，下一刀会暴击：头顶一个很小的暖点
	if crit_ready and not _dead:
		_fx_node.draw_rect(Rect2((Vector2(-1, -66) + actor.position).round(), Vector2(2, 2)), Palette.c("vfx_parry_gold"))
