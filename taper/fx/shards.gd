extends Node3D
## 主角碎开：照他那一格的姿势，从心口裂起，裂成一片一片的影屑散出去，落下来，越来越小。刀是真东西，不碎，脱了手整把掉在地上。
##
## 不认模型：碎的那一格从镜头那儿把他的身影拍下来，印在一张裂好了的平面上，再一片一片飞开。以后换主角的模型、换壳，这里不用动。
## 片子怎么裂、怎么飞写在 shards.gdshader，全看过了几格；这里只管拍、数格子、让刀掉下来。长度是米，快慢是米每秒。

const WIDE: float = 3.2              ## 拍多大一块，心口在正中。伸得最开的姿势，手脚离心口也不到一米半
const DOTS: int = 768               ## 拍成多少个点见方
const Z: float = 0.25                ## 片子都在人前面一点，跟墨点一样
const LAYER: int = 1 << 18           ## 拍的时候只认这一层：身子在里头，刀不在
const RINGS: PackedFloat32Array = [0.06, 0.14, 0.24, 0.36, 0.49, 0.64, 0.81, 1.0, 1.2, 1.42, 1.66]          ## 一圈一圈的裂缝离心口多远
const RAYS: int = 15                 ## 从心口往外走几道
const BLOW: float = 2.4              ## 挨的那一下把片子推多快
const KEEP: float = 0.5              ## 人原来的去势，片子留几成
const HEAVY: float = 0.36            ## 刀的分量在哪：从手握着的地方往刀尖多远
const BUTT: float = -0.21            ## 柄尾那个环，从手握着的地方往后多远
const BOUNCE: float = 0.22           ## 刀磕在地上弹起来几成
const LIES: float = 0.012            ## 刀躺在地上，中线离地多高
const KNOCK: float = 0.6             ## 刀的一头碰地碰得比这还轻，就不响
const Warm: GDScript = preload("res://look/warm.gd")
const Figure: GDScript = preload("res://hero/figure.gd")
const Nums: GDScript = preload("res://hero/nums.gd")

signal knocked(x: float, hard: float, tip: bool)          ## 刀磕着地了，给声音用：在哪儿（左右）、往下多快（米每秒）、是不是刀尖那头。两头各最多报一回

var t: float = -1.0                  ## 碎了几格，-1 = 没碎
var ground: Callable = func(_x: float) -> float: return 0.0          ## 这儿的地有多高，main 换房间的时候给
var blind: bool = DisplayServer.get_name() == "headless"             ## 不开画面跑的，没有帧可等
var sheet: MeshInstance3D            ## 裂好了的那张平面
var rim: PackedVector2Array = []     ## 它最外头那一圈
var sword: Node3D                    ## 掉下来的刀。原点在它的分量上，绕着这儿转；朝向跟骨架里刀那根骨头一样，y 朝刀尖

var _mat: ShaderMaterial = ShaderMaterial.new()
var _eye: SubViewport                # 拍身影用的
var _lens: Camera3D
var _asked: int = 0                  # 要拍的时候，一共画过几帧了
var _whole: Node3D                   # 还没换成片子的那个人
var _steel: MeshInstance3D           # 掉下来的那把看得见的
var _own: MeshInstance3D             # 他手里那把，掉下来的照它的样子
var _v: Vector2 = Vector2.ZERO       # 刀往哪边走、转多快
var _w: float = 0.0
var _said: Array[bool] = [false, false]          # 刀尖、柄尾磕地报过没有
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _init() -> void:
	_mat.shader = preload("res://fx/shards.gdshader")
	_mat.set_shader_parameter("wide", WIDE)
	sheet = MeshInstance3D.new()
	sheet.mesh = _cracked()
	sheet.material_override = _mat
	sheet.custom_aabb = AABB(Vector3(-500, -100, -5), Vector3(1000, 300, 10))
	sheet.visible = false
	add_child(sheet)
	add_child(Warm.new(_mat.duplicate()))          # 用它自己的一份：跟片子共一份的话，那个小点也跟着碎
	sword = Node3D.new()
	sword.visible = false
	add_child(sword)
	_steel = MeshInstance3D.new()
	sword.add_child(_steel)
	_eye = SubViewport.new()
	_eye.size = Vector2i(DOTS, DOTS)
	_eye.transparent_bg = true
	_eye.msaa_3d = Viewport.MSAA_4X
	_eye.render_target_update_mode = SubViewport.UPDATE_ONCE             # 开头先空拍一张：头一回拍要现开一块地方，会卡一下
	_lens = Camera3D.new()
	_lens.projection = Camera3D.PROJECTION_FRUSTUM
	_lens.near = 1.0
	_lens.cull_mask = LAYER
	_eye.add_child(_lens)
	add_child(_eye)


func _ready() -> void:
	_lens.current = true
	_mat.set_shader_parameter("body", _eye.get_texture())


## 裂纹：从心口往外的一道一道、绕着心口的一圈一圈，都是歪的；围出来的每一块，有的再斜着断成两片。每一片各记各的正中（UV）和几个随手抽的数（COLOR、UV2）。
func _cracked() -> ArrayMesh:
	_rng.seed = 11
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var off: PackedFloat32Array = []
	for j: int in RAYS:
		off.append(_rng.randf_range(-0.33, 0.33))
	var rows: Array[PackedVector2Array] = []
	for i: int in RINGS.size():
		var step_: float = RINGS[i] - (RINGS[i - 1] if i > 0 else 0.0)
		var row: PackedVector2Array = []
		for j: int in RAYS:
			off[j] = clampf(off[j] + _rng.randf_range(-0.14, 0.14), -0.4, 0.4)
			row.append(Vector2.from_angle(TAU * (j + off[j]) / RAYS) * (RINGS[i] + _rng.randf_range(-0.32, 0.32) * step_))
		rows.append(row)
	rim = rows[-1]
	for j: int in RAYS:
		var k: int = (j + 1) % RAYS
		_piece(st, [Vector2.ZERO, rows[0][j], rows[0][k]])
		for i: int in range(1, rows.size()):
			var a: Vector2 = rows[i - 1][j]
			var b: Vector2 = rows[i][j]
			var c: Vector2 = rows[i][k]
			var d: Vector2 = rows[i - 1][k]
			match _rng.randi() % 3:
				0:
					_piece(st, [a, b, c, d])
				1:
					_piece(st, [a, b, c])
					_piece(st, [a, c, d])
				2:
					_piece(st, [a, b, d])
					_piece(st, [b, c, d])
	return st.commit()


func _piece(st: SurfaceTool, line: Array[Vector2]) -> void:
	var mid: Vector2 = Vector2.ZERO
	for p: Vector2 in line:
		mid += p / line.size()
	st.set_uv(mid)
	st.set_uv2(Vector2(_rng.randf(), _rng.randf()))
	st.set_color(Color(_rng.randf(), _rng.randf(), _rng.randf(), _rng.randf()))
	for i: int in range(1, line.size() - 1):
		for p: Vector2 in [line[0], line[i], line[i + 1]]:
			st.add_vertex(Vector3(p.x, p.y, 0.0))


## 他就在这一格碎。cam = 看着他的镜头；blow = 挨的那一下往哪边推（1 右、-1 左、0 没有）；going = 他正往哪边走多快。
func shatter(figure: Node3D, cam: Camera3D, blow: float, going: Vector2) -> void:
	clear()
	t = 0.0
	_whole = figure
	for x: MeshInstance3D in figure.model.find_children("*", "MeshInstance3D", true, false):
		if x.name.contains("sword"):
			_own = x
			x.layers &= ~LAYER
		else:
			x.layers |= LAYER
	var eye: Vector3 = cam.global_position
	var heart: Vector3 = flat(figure.heart(), eye)
	var deep: float = eye.z - Z
	_lens.global_transform = Transform3D(Basis.IDENTITY, eye)
	_lens.far = deep + 10.0
	_lens.size = WIDE / deep * _lens.near
	_lens.frustum_offset = Vector2(heart.x - eye.x, heart.y - eye.y) / deep * _lens.near
	_eye.render_target_update_mode = SubViewport.UPDATE_ONCE
	_asked = Engine.get_frames_drawn()
	var low: Callable = func(x: float) -> float: return flat(Vector3(x, ground.call(x), 0.0), eye).y
	_mat.set_shader_parameter("heart", heart)
	_mat.set_shader_parameter("lean", randf() * TAU)
	_mat.set_shader_parameter("shove", Vector2(blow * BLOW, 0.0) + going * KEEP)
	_mat.set_shader_parameter("ground", Vector2(low.call(heart.x), (low.call(heart.x + 0.6) - low.call(heart.x - 0.6)) / 1.2))
	_mat.set_shader_parameter("t", 0.0)
	_let_go(figure, going)


## 世界里的一个点，从镜头那儿看着落在片子那个平面上的哪儿。
func flat(p: Vector3, eye: Vector3) -> Vector3:
	return eye.lerp(p, (eye.z - Z) / (eye.z - p.z))


## 刀脱了手：照他手里（背上）那把做一把一样的，摆在一样的地方，从这儿往下掉。
func _let_go(figure: Node3D, going: Vector2) -> void:
	var mid: Transform3D = Transform3D(Basis.IDENTITY, Vector3(0.0, HEAVY, 0.0))
	sword.global_transform = figure.blade() * mid
	_steel.transform = mid.affine_inverse() * figure.bound(_own)
	_steel.mesh = _own.mesh
	_steel.material_override = _own.material_override
	for i: int in _own.mesh.get_surface_count():
		_steel.set_surface_override_material(i, _own.get_surface_override_material(i))
	_v = (going * 0.3).limit_length(1.2)
	var side: float = sword.global_basis.y.x
	_w = -signf(side if absf(side) > 0.02 else 1.0) * 1.4                # 刀尖那头先沉下去；正竖着的也给一点，不然戳在地上立着
	_said = [false, false]
	_own.visible = false
	sword.visible = true


## 走 rate 格。慢镜里一次不到一格。
func step(rate: float = 1.0) -> void:
	if t < 0.0:
		return
	t += rate
	_mat.set_shader_parameter("t", t)
	# 身影要等画过一帧才拍得到，人先原样留着
	if _whole != null and (blind or Engine.get_frames_drawn() > _asked):
		_whole.visible = false
		_whole = null
		sheet.visible = true
	_drop(rate / 60.0)


## 刀往下掉。两头哪头先碰着地，就从哪头磕一下，另一头跟着拍下去。
func _drop(dt: float) -> void:
	_v.y -= Nums.GRAVITY * dt          # 跟人往下掉一样快
	sword.global_position += Vector3(_v.x, _v.y, 0.0) * dt
	sword.global_basis = Basis(Vector3.BACK, _w * dt) * sword.global_basis
	var on: PackedFloat32Array = []         # 碰着地的那几头，离它的分量左右多远
	for tip: bool in [true, false]:
		var arm: Vector3 = sword.global_basis.y * ((Figure.BLADE if tip else BUTT) - HEAVY)
		var under: float = ground.call(sword.global_position.x + arm.x) + LIES - (sword.global_position.y + arm.y)
		if under > 0.0:
			sword.global_position.y += under
			on.append(arm.x)
			var hard: float = -(_v.y + _w * arm.x)
			if hard >= KNOCK and not _said[0 if tip else 1]:
				_said[0 if tip else 1] = true
				knocked.emit(sword.global_position.x + arm.x, hard, tip)
	if on.is_empty():
		return
	_v.x *= 0.7
	var stiff: float = pow(Figure.BLADE - BUTT, 2.0) / 12.0
	for k: int in 6:                        # 两头都着了地，来回多抵几遍，不然它躺在那儿一直颤
		for x: float in on:
			var down: float = _v.y + _w * x
			if down < 0.0:
				var hit: float = -down * (1.0 + (BOUNCE if k == 0 and down < -1.0 else 0.0)) / (1.0 + x * x / stiff)
				_v.y += hit
				_w += x * hit / stiff


## 收干净：他又站起来了。
func clear() -> void:
	t = -1.0
	_whole = null
	sheet.visible = false
	sword.visible = false
	if _own != null and is_instance_valid(_own):
		_own.visible = true
	_own = null
