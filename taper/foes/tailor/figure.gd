extends Node3D
## 裁缝的样子：一套骨骼、两片剪刃，直接站在房间里，和主角同一个镜头、同一片天。
## 只管“现在这个姿势长什么样”。姿势谁给的、打到哪一步，这里都不知道。朝左就是整个镜像，光照在世界里算，不跟着翻。

const Data: GDScript = preload("res://foes/tailor/data.gd")
const HER: Shader = preload("res://foes/tailor/her.gdshader")
const ROOM: AABB = AABB(Vector3(-6, -1, -6), Vector3(12, 8, 12))

static var _mesh: ArrayMesh = null
static var _blade: ArrayMesh = null

var skin: ShaderMaterial
var steel: Array[ShaderMaterial] = []
var shears: Array[MeshInstance3D] = []
var faded: float = 0.0                              ## 化掉了几成
var bound: bool = false                             ## 骨架接上了
var shade: Vector3 = Vector3(0.064, 0.094, 0.104)   ## 倒影里她有多黑：比她自己再深一点，还是比主角浅
var _skel: RID
var _body: MeshInstance3D


func _init() -> void:
	Data.ready()
	if _mesh == null:
		_build()
	var grain: Texture2D = load("res://rooms/town/art/grain.webp") as Texture2D
	skin = ShaderMaterial.new()
	skin.shader = HER
	skin.set_shader_parameter("cloth", load(Data.DIR + "cloth.png"))
	skin.set_shader_parameter("grain", grain)
	_body = MeshInstance3D.new()
	_body.mesh = _mesh
	_body.custom_aabb = ROOM
	_body.material_override = skin
	add_child(_body)
	_skel = RenderingServer.skeleton_create()
	RenderingServer.skeleton_allocate_data(_skel, int(Data.J["nb"]) + int(Data.J["nc"]))
	for i: int in 2:
		var m: ShaderMaterial = skin.duplicate()
		m.set_shader_parameter("steel", 1.0)
		var s: MeshInstance3D = MeshInstance3D.new()
		s.mesh = _blade
		s.custom_aabb = ROOM
		s.material_override = m
		add_child(s)
		shears.append(s)
		steel.append(m)


## 骨架要等进了场景再接：网格一进场景，引擎会把手工接上的骨架摘掉，早接了她就一直僵站着。
func _ready() -> void:
	share_bones(_body, _body)
	bound = true


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _skel.is_valid():
		RenderingServer.free_rid(_skel)


static func _build() -> void:
	var g: Dictionary = Data.G
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = g["pos"]
	a[Mesh.ARRAY_NORMAL] = g["nor"]
	a[Mesh.ARRAY_TEX_UV] = g["uv"]
	a[Mesh.ARRAY_BONES] = g["bone"]
	a[Mesh.ARRAY_WEIGHTS] = g["weight"]
	a[Mesh.ARRAY_INDEX] = g["idx"]
	_mesh = ArrayMesh.new()
	_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	a = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = g["s_pos"]
	a[Mesh.ARRAY_NORMAL] = g["s_nor"]
	a[Mesh.ARRAY_INDEX] = g["s_idx"]
	_blade = ArrayMesh.new()
	_blade.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	Data.let_go()


## 照 pose.gd 算好的摆。
func show_pose(o: RefCounted) -> void:
	for b: int in o.rest.size():
		var m: Basis = Basis(o.gq[b])
		RenderingServer.skeleton_bone_set_transform(_skel, b, Transform3D(m, o.gp[b] - m * o.rest[b]))
	for i: int in 2:
		shears[i].visible = o.blade_on[i]
		var t: Transform3D = o.blade[i]
		shears[i].transform = Transform3D(t.basis.orthonormalized() * Basis.from_scale(Vector3.ONE * o.blade_size[i]), t.origin)


## 第 i 片刃上的光亮到几成。
func glint(i: int, k: float, col: Color) -> void:
	steel[i].set_shader_parameter("glint", k)
	steel[i].set_shader_parameter("glint_col", Vector3(col.r, col.g, col.b))


func flash(k: float) -> void:
	skin.set_shader_parameter("flash", k)


## 倒影也用这副骨架。
func share_bones(from: MeshInstance3D, to: MeshInstance3D) -> void:
	if from == _body:
		RenderingServer.instance_attach_skeleton(to.get_instance(), _skel)


func melt(k: float) -> void:
	faded = k
	for m: ShaderMaterial in [skin] + steel:
		m.set_shader_parameter("melt", k)
