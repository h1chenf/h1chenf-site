extends Node3D
## 台球桌的整个场面：桌子、球、杆、灯、灰地。只管照给的位置摆，不管规则和物理。
## 光都在材质里自己算（shade/light.gdshaderinc）：一盏灯，球的影子是软的，没有实时阴影贴图。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Solver: GDScript = preload("res://billiards/sim/solver.gd")
const Model: GDScript = preload("res://billiards/look/table_model.gd")

const R: float = Spec.R
const LAMP_Y: float = 1.12
const SHADE: String = "res://billiards/look/shade/"

## 球的颜色。都压过饱和，1 到 7 在这种暗光里还分得开；9 号是 1 号的颜色加白边
const PAINT: Array[Color] = [
	Color(0.80, 0.77, 0.69), Color(0.72, 0.56, 0.24), Color(0.17, 0.29, 0.50), Color(0.54, 0.165, 0.14), Color(0.34, 0.22, 0.44),
	Color(0.70, 0.38, 0.19), Color(0.16, 0.38, 0.25), Color(0.36, 0.13, 0.11), Color(0.075, 0.072, 0.078), Color(0.72, 0.56, 0.24)]

var balls: Array[MeshInstance3D] = []
var cue: MeshInstance3D
var lamp: Node3D
var triangles: Dictionary = {}                 # 各样东西多少个三角面，自检量预算用

var _ball_mat: Array[ShaderMaterial] = []
var _lit: Array[ShaderMaterial] = []           # 要知道球和杆在哪的材质
var _lamp_mat: ShaderMaterial
var _cue_mat: ShaderMaterial
var _spots: PackedVector4Array = PackedVector4Array()


func _ready() -> void:
	_spots.resize(16)
	var paints: PackedVector3Array = PackedVector3Array()
	paints.resize(16)
	for i: int in PAINT.size():
		paints[i] = Vector3(PAINT[i].r, PAINT[i].g, PAINT[i].b)

	var env: WorldEnvironment = WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.02, 0.02, 0.024)
	add_child(env)

	_put("台呢", Model.cloth(), _mat("cloth"))
	_put("桌架", Model.frame(), _mat("wood"))
	var ground: MeshInstance3D = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(40, 40)
	ground.mesh = plane
	ground.position.y = Model.FLOOR_Y
	ground.material_override = _mat("ground")
	add_child(ground)
	var sky: MeshInstance3D = MeshInstance3D.new()
	var dome: SphereMesh = SphereMesh.new()
	dome.radius = 18.0
	dome.height = 36.0
	dome.radial_segments = 24
	dome.rings = 12
	sky.mesh = dome
	sky.material_override = _mat("sky", false)
	add_child(sky)

	_lamp_mat = _mat("lamp", false)
	lamp = _put("灯", Model.lamp(), _lamp_mat)
	lamp.position.y = LAMP_Y

	_cue_mat = _mat("cue")
	cue = MeshInstance3D.new()
	cue.mesh = Model.cue()
	cue.material_override = _cue_mat
	cue.visible = false
	add_child(cue)

	var digits: Image = Image.load_from_file("res://billiards/look/digits.png")
	digits.generate_mipmaps()
	var tex: ImageTexture = ImageTexture.create_from_image(digits)
	var ball_mesh: ArrayMesh = Model.ball()
	triangles["每颗球"] = ball_mesh.surface_get_array_index_len(0) / 3
	for i: int in PAINT.size():
		var m: ShaderMaterial = _mat("ball")
		m.set_shader_parameter("digits", tex)
		m.set_shader_parameter("id", i)
		m.set_shader_parameter("tint", paints[i])
		m.set_shader_parameter("stripe", 1.0 if i >= 9 else 0.0)
		_ball_mat.append(m)
		var b: MeshInstance3D = MeshInstance3D.new()
		b.mesh = ball_mesh
		b.material_override = m
		b.visible = false
		add_child(b)
		balls.append(b)
	for m: ShaderMaterial in _lit:
		m.set_shader_parameter("paint", paints)


func _mat(name: String, lit: bool = true) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load(SHADE + name + ".gdshader")
	m.set_shader_parameter("lamp", Vector3(0, LAMP_Y, 0))
	if lit:
		_lit.append(m)
	return m


func _put(name: String, kit: RefCounted, mat: ShaderMaterial) -> MeshInstance3D:
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = kit.mesh()
	m.material_override = mat
	triangles[name] = kit.count()
	add_child(m)
	return m


## 第 i 颗球：在哪、转到哪个朝向、看不看得见。lit 是算不算进影子和反光（掉进袋里的不算）
func set_ball(i: int, at: Vector3, turn: Quaternion, shown: bool, lit: bool = true, fade: float = 1.0) -> void:
	var b: MeshInstance3D = balls[i]
	b.visible = shown
	if shown:
		b.transform = Transform3D(Basis(turn), at)
	_spots[i] = Vector4(at.x, at.y, at.z, 1.0 if shown and lit else 0.0)
	_ball_mat[i].set_shader_parameter("fade", fade)


func set_ghost(i: int, bad: float) -> void:
	_ball_mat[i].set_shader_parameter("ghost", bad)


## 杆头在 tip，杆身朝 back（单位向量）
func set_cue(shown: bool, tip: Vector3 = Vector3.ZERO, back: Vector3 = Vector3.BACK, seen: float = 1.0) -> void:
	cue.visible = shown and seen > 0.01
	if shown:
		var side: Vector3 = Vector3.UP.cross(back).normalized()
		cue.transform = Transform3D(Basis(side, back.cross(side), back), tip)
		_cue_mat.set_shader_parameter("seen", seen)
	var end: Vector3 = tip + back * Model.CUE_LEN
	for m: ShaderMaterial in _lit:
		m.set_shader_parameter("stick_a", Vector4(tip.x, tip.y, tip.z, Model.CUE_TIP if cue.visible else 0.0))
		m.set_shader_parameter("stick_b", Vector4(end.x, end.y, end.z, Model.CUE_BUTT))


## 摆完一帧的球，把位置一次交给所有材质
func flush() -> void:
	for m: ShaderMaterial in _lit:
		m.set_shader_parameter("balls", _spots)


func set_lamp_seen(k: float) -> void:
	lamp.visible = k > 0.01
	_lamp_mat.set_shader_parameter("seen", k)
