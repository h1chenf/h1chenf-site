extends CharacterBody3D
## 主角。眼下只有走、跑、跳的骨架，出招和动作还没接。

const Nums: GDScript = preload("res://hero/nums.gd")

var facing: int = 1
var running: bool = false
var figure: Node3D                   ## 看得见的人。现在是站着的模型，动作接上以后换成骨架动画
var _coyote: float = 0.0
var _jump_buf: float = 0.0
var _tap: Dictionary[String, float] = {"left": 9.0, "right": 9.0}


func _init() -> void:
	axis_lock_linear_z = true
	floor_snap_length = 0.06
	var s: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(Nums.BODY.x, Nums.BODY.y, 0.4)
	s.shape = box
	s.position.y = Nums.BODY.y * 0.5
	add_child(s)
	figure = (load("res://hero/hero.glb") as PackedScene).instantiate()
	var ink: ShaderMaterial = ShaderMaterial.new()
	ink.shader = preload("res://look/silhouette.gdshader")
	for m: MeshInstance3D in figure.find_children("*", "MeshInstance3D", true, false):
		m.material_override = ink
	add_child(figure)


func step(delta: float) -> void:
	for side: String in _tap:
		_tap[side] += delta
		if Input.is_action_just_pressed(side):
			if _tap[side] < Nums.DOUBLE_TAP:
				running = true
			_tap[side] = 0.0
	var way: int = int(signf(Input.get_axis("left", "right")))
	if way == 0:
		running = false
	else:
		facing = way
	velocity.x = way * (Nums.RUN if running or Input.is_action_pressed("run") else Nums.WALK)
	_coyote = Nums.COYOTE if is_on_floor() else _coyote - delta
	_jump_buf = Nums.JUMP_BUFFER if Input.is_action_just_pressed("jump") else _jump_buf - delta
	if _jump_buf > 0.0 and _coyote > 0.0:
		velocity.y = Nums.JUMP
		_jump_buf = 0.0
		_coyote = 0.0
	else:
		velocity.y = maxf(velocity.y - Nums.GRAVITY * delta, -Nums.FALL_MAX)
	move_and_slide()
	figure.scale.x = float(facing)
