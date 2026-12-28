extends Node3D
## 裁缝的灰模样子：一副骨架、两片剪刃，黑剪影加雾（shade.gdshader）。
## 只管现在这个姿势长什么样，姿势是 pose.gd 算好给的，打到哪一步这里不知道。朝左就是整个镜像。

const Data: GDScript = preload("res://foes/tailor/data.gd")
const Pose: GDScript = preload("res://foes/tailor/pose.gd")
const Warm: GDScript = preload("res://look/warm.gd")
const RED: Color = Color(0.88, 0.34, 0.30)          ## docs/08 的 vfx_crimson：架不住的重手，整条刃都亮
const TIP: float = 1.1                              ## 刃尖离握着的地方多远（米）
const HALO: float = 0.17                            ## 刃亮起来，两边晕开多宽
const ROOM: AABB = AABB(Vector3(-6, -1, -6), Vector3(12, 8, 12))

static var _mesh: ArrayMesh = null
static var _blade: ArrayMesh = null

var _skin: ShaderMaterial = ShaderMaterial.new()
var _steel: ShaderMaterial
var _skel: RID
var _body: MeshInstance3D = MeshInstance3D.new()
var _shears: Array[MeshInstance3D] = []
var _halo: ImmediateMesh = ImmediateMesh.new()
var _lit: float = 0.0
var _rest: PackedVector3Array

# 这一格和上一格的样子，慢镜里要两格之间的
var _q: Array[Quaternion] = []
var _p: PackedVector3Array = []
var _b: Array[Transform3D] = []
var _x: float = 0.0
var _side: float = 0.0
var _lean: float = 0.0
var _lq: Array[Quaternion] = []
var _lp: PackedVector3Array = []
var _lb: Array[Transform3D] = []
var _lx: float = 0.0
var _lside: float = 0.0


func _init() -> void:
	if _mesh == null:
		_build()
	_skin.shader = preload("res://foes/tailor/shade.gdshader")
	_skin.set_shader_parameter("cloth", load(Data.DIR + "cloth.png"))
	_steel = _skin.duplicate()
	_steel.set_shader_parameter("steel", 1.0)
	_body.mesh = _mesh
	_body.custom_aabb = ROOM
	_body.material_override = _skin
	add_child(_body)
	_skel = RenderingServer.skeleton_create()
	RenderingServer.skeleton_allocate_data(_skel, int(Data.J["nb"]) + int(Data.J["nc"]))
	for i: int in 2:
		var s: MeshInstance3D = MeshInstance3D.new()
		s.mesh = _blade
		s.custom_aabb = ROOM
		s.material_override = _steel
		add_child(s)
		_shears.append(s)
	var glow: StandardMaterial3D = StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.cull_mode = BaseMaterial3D.CULL_DISABLED
	glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glow.vertex_color_use_as_albedo = true
	var h: MeshInstance3D = MeshInstance3D.new()
	h.mesh = _halo
	h.custom_aabb = ROOM
	h.material_override = glow
	add_child(h)
	add_child(Warm.new(glow))


## 骨架要等进了场景再接：网格一进场景，引擎会把手工接上的骨架摘掉，早接了她就一直僵站着。
func _ready() -> void:
	RenderingServer.instance_attach_skeleton(_body.get_instance(), _skel)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _skel.is_valid():
		RenderingServer.free_rid(_skel)


static func _build() -> void:
	var g: Dictionary = Data.G
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = g["pos"]
	a[Mesh.ARRAY_TEX_UV] = g["uv"]
	a[Mesh.ARRAY_BONES] = g["bone"]
	a[Mesh.ARRAY_WEIGHTS] = g["weight"]
	a[Mesh.ARRAY_INDEX] = g["idx"]
	_mesh = ArrayMesh.new()
	_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	a = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = g["s_pos"]
	a[Mesh.ARRAY_INDEX] = g["s_idx"]
	_blade = ArrayMesh.new()
	_blade.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	Data.let_go()


## 照 pose.gd 算好的摆。x = 她画在世界的哪儿，face = 朝哪边，lean = 整个人往左歪多少弧度。
func show_pose(o: Pose, x: float, face: int, lean: float) -> void:
	_lq = _q
	_lp = _p
	_lb = _b
	_lx = _x
	_lside = _side
	_rest = o.rest
	_q = o.gq.duplicate()
	_p = o.gp.duplicate()
	_b = []
	for i: int in 2:
		_b.append(Transform3D(Basis(o.blade[i].basis.get_rotation_quaternion()) * Basis.from_scale(Vector3.ONE * o.blade_size[i]), o.blade[i].origin))
	_x = x
	_side = float(face)
	_lean = lean
	_put(_q, _p, _b, _x)


## 慢镜：上一格到这一格之间，走了几成。
func between(k: float) -> void:
	if _lside != _side or _lq.size() != _q.size():
		return
	var q: Array[Quaternion] = []
	var p: PackedVector3Array = []
	for i: int in _q.size():
		q.append(_lq[i].slerp(_q[i], k))
		p.append(_lp[i].lerp(_p[i], k))
	_put(q, p, [_lb[0].interpolate_with(_b[0], k), _lb[1].interpolate_with(_b[1], k)] as Array[Transform3D], lerpf(_lx, _x, k))


func _put(q: Array[Quaternion], p: PackedVector3Array, b: Array[Transform3D], x: float) -> void:
	# 一次写整个变换：镜像着的节点分开去设位置、大小、转角，引擎拆出来的转角会错，人就翻到地底下去
	transform = Transform3D(Basis(Vector3.BACK, _lean) * Basis.from_scale(Vector3(_side, 1.0, 1.0)), Vector3(x - (get_parent() as Node3D).position.x, 0.0, 0.0))
	for i: int in q.size():
		var m: Basis = Basis(q[i])
		RenderingServer.skeleton_bone_set_transform(_skel, i, Transform3D(m, p[i] - m * _rest[i]))
	_halo.clear_surfaces()
	for i: int in 2:
		_shears[i].transform = b[i]
	if _lit > 0.01:
		_halo.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		for i: int in 2:
			_glow(b[i] * Vector3(0.0, 0.1, 0.0), b[i] * Vector3(0.0, TIP, 0.0))
		_halo.surface_end()


## 一条刃周围晕开的光：中间亮，往两边、往两头淡。
func _glow(from: Vector3, to: Vector3) -> void:
	var a: Vector2 = Vector2(from.x, from.y)
	var b: Vector2 = Vector2(to.x, to.y)
	var way: Vector2 = (b - a).normalized() * HALO
	var side: Vector2 = way.orthogonal()
	var z: float = maxf(from.z, to.z) + 0.05
	var full: Color = Color(RED, 0.42 * _lit)
	var none: Color = Color(RED, 0.0)
	for s: float in [-1.0, 1.0]:
		var out: Vector2 = side * s
		for v: Array in [[a, full], [b, full], [b + out, none], [a, full], [b + out, none], [a + out, none],
				[b, full], [b + way, none], [b + out, none], [a, full], [a - way, none], [a + out, none]]:
			_halo.surface_set_color(v[1])
			_halo.surface_add_vertex(Vector3(v[0].x, v[0].y, z))


## 整条刃亮到几成。
func shine(k: float) -> void:
	_lit = k
	_steel.set_shader_parameter("lit", k)


func flash(k: float) -> void:
	_skin.set_shader_parameter("flash", k)
