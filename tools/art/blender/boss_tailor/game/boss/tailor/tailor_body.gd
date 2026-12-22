extends Node
## 裁缝的 3D 身子：一套骨骼 + 两片剪刃，画在一块透明的小画布（SubViewport）上，外面当一张贴图用。
## 只管“现在这个姿势长什么样”。姿势谁给的、打到哪一步了，这里都不知道；画风换了也只改这里的 look()。
##
##   size_to(画布大小)              和外面那层一样大，一个像素对一个像素
##   aim(脚下在画布哪一点, 一米多少像素, 朝向)
##   show_pose(姿势)                tailor_pose.gd 算好的
##   texture()                      朝左时外面要把这张图左右翻过来贴

const Data: GDScript = preload("res://boss/tailor/tailor_data.gd")
const DIR: String = "res://boss/tailor/"
## 灯：背后上方的窗光，前侧一点天光。[从哪来, 多亮, 颜色]
const LIGHTS: Array = [
	[Vector3(-3.0, 6.0, -5.5), 1.45, Color(0.90, 0.94, 1.0)],
	[Vector3(5.0, 2.6, 5.0), 0.62, Color(0.88, 0.91, 1.0)],
]

static var _mesh: ArrayMesh = null
static var _shear: ArrayMesh = null
static var _rough: ArrayMesh = null
static var _tex: Dictionary = {}

var vp: SubViewport
var cam: Camera3D
var skin: ShaderMaterial
var shears: Array[MeshInstance3D] = []
var steel: Array[ShaderMaterial] = []
var _body: MeshInstance3D
var _skel: RID
var _lamps: Array[DirectionalLight3D] = []
var _face: int = 1


func _ready() -> void:
	if not Data.ready():
		return
	_load()
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	var env: WorldEnvironment = WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0, 0, 0, 0)
	vp.add_child(env)
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.near = 0.1
	cam.far = 60.0
	vp.add_child(cam)
	cam.current = true
	for l: Array in LIGHTS:
		var d: DirectionalLight3D = DirectionalLight3D.new()
		vp.add_child(d)
		d.light_energy = l[1]
		d.light_color = l[2]
		d.shadow_enabled = true
		d.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		d.directional_shadow_max_distance = 40.0
		d.shadow_bias = 0.04
		d.shadow_normal_bias = 1.2
		d.shadow_blur = 1.6
		_lamps.append(d)
	_skel = RenderingServer.skeleton_create()
	RenderingServer.skeleton_allocate_data(_skel, int(Data.J["nb"]) + int(Data.J["nc"]))
	_body = MeshInstance3D.new()
	_body.mesh = _mesh
	_body.custom_aabb = AABB(Vector3(-4, -1, -4), Vector3(8, 6, 8))
	skin = ShaderMaterial.new()
	skin.shader = load(DIR + "tailor_skin.gdshader")
	skin.set_shader_parameter("tex", _tex["skin"])
	skin.set_shader_parameter("nrm", _tex["bump"])
	_body.material_override = skin
	vp.add_child(_body)
	_body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	RenderingServer.instance_attach_skeleton(_body.get_instance(), _skel)
	var rough: MeshInstance3D = MeshInstance3D.new()          # 影子由一个粗身子来投，十二万面不用为影子多画两遍
	rough.mesh = _rough
	rough.custom_aabb = _body.custom_aabb
	rough.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	vp.add_child(rough)
	RenderingServer.instance_attach_skeleton(rough.get_instance(), _skel)
	for i: int in range(2):
		var s: MeshInstance3D = MeshInstance3D.new()
		s.mesh = _shear
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = load(DIR + "shears.gdshader")
		m.set_shader_parameter("tex", _tex["shear"])
		s.material_override = m
		s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		vp.add_child(s)
		shears.append(s)
		steel.append(m)
	_light(1)


func _exit_tree() -> void:
	if _skel.is_valid():
		RenderingServer.free_rid(_skel)
		_skel = RID()


static func _load() -> void:
	if _mesh != null:
		return
	var g: Dictionary = Data.G
	var ao: PackedFloat32Array = g["ao"]
	var col: PackedColorArray = PackedColorArray()
	col.resize(ao.size())
	for i: int in range(ao.size()):
		col[i] = Color(ao[i], ao[i], ao[i])
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = g["pos"]
	a[Mesh.ARRAY_NORMAL] = g["nor"]
	a[Mesh.ARRAY_TEX_UV] = g["uv"]
	a[Mesh.ARRAY_COLOR] = col
	a[Mesh.ARRAY_BONES] = g["bone"]
	a[Mesh.ARRAY_WEIGHTS] = g["weight"]
	a[Mesh.ARRAY_INDEX] = g["idx"]
	_mesh = ArrayMesh.new()
	_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	a = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = g["c_pos"]
	a[Mesh.ARRAY_BONES] = g["c_bone"]
	a[Mesh.ARRAY_WEIGHTS] = g["c_weight"]
	a[Mesh.ARRAY_INDEX] = g["c_idx"]
	_rough = ArrayMesh.new()
	_rough.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	a = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = g["s_pos"]
	a[Mesh.ARRAY_NORMAL] = g["s_nor"]
	a[Mesh.ARRAY_TEX_UV] = g["s_uv"]
	a[Mesh.ARRAY_INDEX] = g["s_idx"]
	_shear = ArrayMesh.new()
	_shear.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	for q: Array in [["skin", "tailor_skin.jpg"], ["bump", "tailor_bump.png"], ["shear", "tailor_shear.png"]]:
		var im: Image = Image.new()
		var b: PackedByteArray = FileAccess.get_file_as_bytes(Data.DIR + str(q[1]))
		if str(q[1]).ends_with("jpg"):
			im.load_jpg_from_buffer(b)
		else:
			im.load_png_from_buffer(b)
		im.generate_mipmaps()
		_tex[q[0]] = ImageTexture.create_from_image(im)


func texture() -> ViewportTexture:
	return vp.get_texture()


func size_to(s: Vector2i) -> void:
	if vp.size != s:
		vp.size = s


func aim(foot: Vector2, ppm: float, face: int) -> void:
	var s: Vector2 = Vector2(vp.size)
	cam.size = s.y / ppm
	var x: float = foot.x if face > 0 else s.x - foot.x
	cam.position = Vector3((s.x * 0.5 - x) / ppm, (foot.y - s.y * 0.5) / ppm, 20.0)
	if face != _face:
		_light(face)


## 人左右翻过来画，灯先反过来翻一次，画面上光还是从同一边来。
func _light(face: int) -> void:
	_face = face
	for i: int in range(LIGHTS.size()):
		var from: Vector3 = LIGHTS[i][0]
		_lamps[i].look_at_from_position(Vector3(from.x * float(face), from.y, from.z), Vector3.ZERO)


func show_pose(o: RefCounted) -> void:
	var rest: PackedVector3Array = o.rest
	var at: PackedVector3Array = o.gp
	var q: Array[Quaternion] = o.gq
	for b: int in range(rest.size()):
		var m: Basis = Basis(q[b])
		RenderingServer.skeleton_bone_set_transform(_skel, b, Transform3D(m, at[b] - m * rest[b]))
	for i: int in range(2):
		shears[i].visible = o.blade_on[i]
		var t: Transform3D = o.blade[i]
		shears[i].transform = Transform3D(t.basis.orthonormalized() * Basis.from_scale(Vector3.ONE * float(o.blade_size[i])), t.origin)


## 刃上的光：gold 能架、red 要闪；k 0–1。
func glint(i: int, k: float, col: Color) -> void:
	steel[i].set_shader_parameter("glint", k)
	steel[i].set_shader_parameter("glint_col", Vector3(col.r, col.g, col.b))
