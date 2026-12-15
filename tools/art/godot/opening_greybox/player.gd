extends CharacterBody2D
## 灰盒主角：走、跳、挥刀（没有敌人，只是试手感）。节点原点 = 脚底。
## 手感数值都是占位，可在检查器里调。

const HeroActor: GDScript = preload("res://hero_actor.gd")

@export var run_speed: float = 108.0        # px/s，约 3.2 米/秒
@export var gravity: float = 980.0
@export var jump_speed: float = 340.0       # 跳高约 59px（一个身位）
@export var coyote_time: float = 0.09

var actor: Node2D
var facing: int = 1
var control_locked: bool = false            # 题词、翻窗等演出期间不收输入
var demo: bool = false                      # 自动往右走（录屏 / 截图用）
var swinging: bool = false
var _coyote: float = 0.0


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


func _on_anim_finished(_name: String) -> void:
	swinging = false


func _axis() -> float:
	if demo:
		return 1.0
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
	if control_locked or demo:
		return
	var jump: bool = false
	var attack: bool = false
	var k: InputEventKey = e as InputEventKey
	if k != null and k.pressed and not k.echo:
		jump = k.physical_keycode in [KEY_SPACE, KEY_W, KEY_UP, KEY_K]
		attack = k.physical_keycode in [KEY_J, KEY_X]
	var jb: InputEventJoypadButton = e as InputEventJoypadButton
	if jb != null and jb.pressed:
		jump = jb.button_index == JOY_BUTTON_A
		attack = jb.button_index == JOY_BUTTON_X
	if jump and (is_on_floor() or _coyote > 0.0):
		velocity.y = -jump_speed
		_coyote = 0.0
	if attack and not swinging and is_on_floor():
		swinging = true
		actor.frozen_pose = -1
		actor.play("swing", true)


func _physics_process(delta: float) -> void:
	if control_locked:
		return
	var a: float = _axis()
	if swinging:
		a = 0.0
	velocity.x = a * run_speed
	if is_on_floor():
		_coyote = coyote_time
		velocity.y = maxf(velocity.y, 0.0) if velocity.y > 0.0 else velocity.y
	else:
		_coyote -= delta
		velocity.y = minf(velocity.y + gravity * delta, 520.0)
	move_and_slide()
	# 节点位置保持浮点（物理要用），只有画出来的角色贴整数像素
	actor.position = position.round() - position
	if a != 0.0 and int(signf(a)) != facing:
		facing = int(signf(a))
		actor.set_facing(facing)
	if swinging:
		return
	if not is_on_floor():
		actor.frozen_pose = 2
		actor.play("run")
		actor._show()
	else:
		actor.frozen_pose = -1
		actor.play("run" if a != 0.0 else "idle")
