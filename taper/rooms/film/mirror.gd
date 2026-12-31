extends Node3D
## 水面：一块平的水，映出它后面的东西。倒影有两种来法，都能开关，量完再定用哪种：
##   平面   水底下架一台上下反过来的机位，把场景再画一遍贴回水面。清楚、不缺角，代价是多画一遍。
##   屏幕   引擎的屏幕反射。本来湿地就要开，等于白送；只映得出画面里看得见的东西。
## 为了省，“平面”那一遍只画水面那一条用得着的部分：水只占画面最底下两成左右，就只画那两成。
##
## 用法：kit.water(水面多高, 从 z 几, 到 z 几)，加进布景。布景里别的东西不用改。

const SHADER: Shader = preload("res://rooms/film/shade/water.gdshader")
const LAYER: int = 8                 ## 水自己在第 4 层：倒影里不画它
const SEES: int = 1 | 2 | 16 | 32    ## 倒影里画哪几层：人和敌人、布景、草木（第 5 层）、远山和塔（第 6 层）。雨（第 3 层）不画
const STEP: float = 1.0 / 16.0       ## 那一条的高矮按画面的十六分之一取整，免得镜头一推一拉就重开一张图

var top: float = -0.55               ## 水面多高
var from_z: float = 2.7
var to_z: float = 16.0
var scale_: float = 0.5              ## 倒影那张图的细度：画面的几分之几
var planar: bool = true
var lamp_shadow: int = 0             ## 倒影里油灯的影子画多细，0 = 不画（倒影里看不出来，省六遍）
var coarse: float = 4.0              ## 倒影里的模型用多粗的，1 = 和画面里一样
var haze: Vector2 = Vector2.ZERO     ## 倒影里的远近雾：从人身后几米起，到几米全化掉。引擎的雾从镜头量起，镜头一拉远会把亭子也冲白，所以每帧跟着镜头挪
var sheet: MeshInstance3D
var mat: ShaderMaterial
var view: SubViewport
var eye: Camera3D
var env: Environment                 ## 倒影那一遍用的空气，从布景的抄一份，贵的都关掉
var _part: float = 0.0               # 这会儿那一条占画面高的几成
static var _ripple: NoiseTexture2D   # 水上的细波，几间房共用一张：引擎是当场算的，算一张停十来毫秒


func _init(top_: float = -0.55, from_: float = 2.7, to_: float = 16.0) -> void:
	top = top_
	from_z = from_
	to_z = to_
	name = "水"


func _ready() -> void:
	process_priority = 1000                  # 等镜头这一格挪完了，再摆倒影的机位
	sheet = MeshInstance3D.new()
	sheet.name = "水面"
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(160.0, to_z - from_z)
	sheet.mesh = pm
	sheet.position = Vector3(0.0, top, (from_z + to_z) * 0.5)
	sheet.layers = LAYER
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mat = ShaderMaterial.new()
	mat.shader = SHADER
	mat.set_shader_parameter("waves", _waves())
	sheet.material_override = mat
	add_child(sheet)
	var stop: GPUParticlesCollisionBox3D = GPUParticlesCollisionBox3D.new()      # 雨落到水面就停，在水面上溅起来
	stop.size = Vector3(160.0, 2.0, to_z - from_z)
	stop.position = Vector3(0.0, top - 1.0, (from_z + to_z) * 0.5)
	add_child(stop)
	_apply()


## 布景的空气抄一份给倒影用：不算体积雾、屏幕反射、暗缝、光晕，亮度原样存着不压。
func use_air(from: Environment) -> void:
	env = from.duplicate() as Environment
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1.0
	env.ssr_enabled = false
	env.ssao_enabled = false
	env.glow_enabled = false
	env.volumetric_fog_enabled = false
	if eye != null:
		eye.environment = env


func set_planar(yes: bool) -> void:
	planar = yes
	if is_inside_tree():
		_apply()


## 换档：细度、灯影、模型粗细。
func set_cost(fine: float, shadow: int, lod: float) -> void:
	scale_ = fine
	lamp_shadow = shadow
	coarse = lod
	_part = 0.0
	if view != null:
		view.positional_shadow_atlas_size = shadow
		view.mesh_lod_threshold = lod


func _apply() -> void:
	mat.set_shader_parameter("use_mirror", 1.0 if planar else 0.0)
	if planar and view == null:
		view = SubViewport.new()
		view.name = "倒影"
		view.use_hdr_2d = true
		view.msaa_3d = Viewport.MSAA_DISABLED
		view.positional_shadow_atlas_size = lamp_shadow
		view.mesh_lod_threshold = coarse
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(view)
		eye = Camera3D.new()
		eye.cull_mask = SEES
		eye.environment = env
		view.add_child(eye)
		mat.set_shader_parameter("mirror", view.get_texture())
		RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(), true)
		_part = 0.0
	elif not planar and view != null:
		mat.set_shader_parameter("mirror", null)
		view.queue_free()
		view = null
		eye = null


## 倒影那一遍显卡花了几毫秒。它是单独一张图，不算在主画面的耗时里，量帧时要加上。
func gpu() -> float:
	return RenderingServer.viewport_get_measured_render_time_gpu(view.get_viewport_rid()) if view != null else 0.0


func _process(_delta: float) -> void:
	if view == null:
		return
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null or cam.projection != Camera3D.PROJECTION_FRUSTUM:
		return
	var t: Transform3D = cam.global_transform
	# 水面最远那条边在画面里多高：从那儿到画面底就是水占的一条
	var far_edge: Vector3 = t.affine_inverse() * Vector3(t.origin.x, top, from_z)
	var half: float = cam.size * 0.5
	var edge: float = far_edge.y / maxf(-far_edge.z, 0.01) * cam.near       # 近平面上的高低
	var low: float = cam.frustum_offset.y - half
	var need: float = clampf((edge - low) / cam.size + 0.02, STEP, 1.0)
	need = minf(ceilf(need / STEP) * STEP, 1.0)
	var full: Vector2 = Vector2(get_viewport().get("size"))           # 窗口真有多少像素，不是界面用的那套坐标
	if need > _part or need < _part - STEP * 1.5:
		_part = need
	var want: Vector2i = Vector2i(maxi(int(full.x * scale_), 16), maxi(int(full.y * scale_ * _part), 8))
	if want != view.size:
		view.size = want
	# 上下翻过去的机位：站在水面底下一样深的地方，朝上看。那一条在原画面的最底下，翻过来就在最上头
	var flip: Vector3 = Vector3(1, -1, 1)
	eye.global_transform = Transform3D(Basis(t.basis.x * flip, -(t.basis.y * flip), t.basis.z * flip), Vector3(t.origin.x, 2.0 * top - t.origin.y, t.origin.z))
	var mid: float = low + cam.size * _part * 0.5
	eye.set_frustum(cam.size * _part, Vector2(cam.frustum_offset.x, -mid), cam.near, cam.far)
	mat.set_shader_parameter("mirror_vp", eye.get_camera_projection() * Projection(eye.global_transform.affine_inverse()))
	if haze != Vector2.ZERO and absf(env.fog_depth_begin - t.origin.z - haze.x) > 0.01:
		env.fog_depth_begin = t.origin.z + haze.x
		env.fog_depth_end = t.origin.z + haze.y


static func _waves() -> Texture2D:
	if _ripple != null:
		return _ripple
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = 0.012
	n.fractal_octaves = 3
	var nt: NoiseTexture2D = NoiseTexture2D.new()
	nt.width = 256
	nt.height = 256
	nt.seamless = true
	nt.generate_mipmaps = true
	nt.as_normal_map = true
	nt.bump_strength = 6.0
	nt.noise = n
	_ripple = nt
	return nt
