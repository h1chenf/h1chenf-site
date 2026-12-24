class_name NeedleLake
extends ArenaLite
## 地底针尖黑湖：装上烘好的石头和蜡，再加一片湖面。雾、薄雾、光晕都在着色器里算，见 stage/needle_air.gdshaderinc。
##
## 只有一屏：镜头停在 EYE，人走 z = 0 这条线，x 在 ±9 以内。镜头小幅晃动、推近都行，倒影会跟着。

## 镜头停在哪；焦距 ÷ 画面宽；地平线比画面正中低多少（× 焦距）
const EYE := Vector3(0, 1.9, 11.1111)
const LENS := 800.0 / 1344.0
const HORIZON := (505.0 - 384.0) / 800.0
## 洞里没东西挡着的地方是什么颜色（线性）
const VOID := Color(0.0062, 0.0080, 0.0115)
const LAKE_LAYER := 1 << 1            ## 湖面单独一层，水底下的镜头不看它
const DOWN := Vector2(-0.03, 0.42)            ## 倒影要看多高到多高（每米远抬高几米）。画面里水面只占下面一条，不用整屏都画

## 倒影画多细：1 = 和屏幕一样
@export_range(0.2, 1.0) var mirror_scale := 0.6
## 针尖的光晕一呼一吸，差多少、几秒一次。0 = 不动
@export var breath := 0.05
@export var breath_time := 5.0

var _mirror: SubViewport
var _below: Camera3D
var _lake: ShaderMaterial
var _clock := 0.0


func open(dir: String, model: String) -> void:
	super(dir, model)
	for m: ShaderMaterial in _mats.values():
		m.set_shader_parameter("puff", load("%s/水_薄雾.png" % dir))
	_lake = _mat("needle_lake")
	_mats["湖面"] = _lake
	for q: Array in [["puff", "水_薄雾"], ["line", "水_线"], ["crack", "水_裂"], ["slope", "水_斜"], ["veil", "水_雾"]]:
		_lake.set_shader_parameter(q[0], load("%s/%s.png" % [dir, q[1]]))
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(520, 250)
	var water := MeshInstance3D.new()
	water.name = "湖面"
	water.mesh = sheet
	water.material_override = _lake
	water.position = Vector3(0, 0, -115)
	water.layers = LAKE_LAYER
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(water)
	_mirror = SubViewport.new()
	_mirror.name = "倒影"
	_mirror.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_mirror)
	_below = Camera3D.new()
	_below.projection = Camera3D.PROJECTION_FRUSTUM
	_below.keep_aspect = Camera3D.KEEP_WIDTH
	_below.cull_mask = 0xFFFFF & ~LAKE_LAYER
	_mirror.add_child(_below)
	_lake.set_shader_parameter("mirror", _mirror.get_texture())


func _mat(shader: String) -> ShaderMaterial:
	return super("needle_rock" if shader == "baked" else shader)


func _process(delta: float) -> void:
	_clock += delta
	for m: ShaderMaterial in _mats.values():
		m.set_shader_parameter("breath", 1.0 + breath * sin(_clock * TAU / breath_time))
	var cam := get_viewport().get_camera_3d()
	if cam == null or _below == null:
		return
	var wide := int(get_viewport().get_visible_rect().size.x * mirror_scale)
	_mirror.size = Vector2i(wide, int(wide * LENS * (DOWN.y - DOWN.x)))
	_below.near = cam.near
	_below.far = cam.far
	_below.size = cam.near / LENS
	_below.frustum_offset = Vector2(0, (DOWN.x + DOWN.y) * 0.5 * cam.near)
	# 把镜头照着水面翻下去：位置上下反，朝向也跟着反
	var at := cam.global_position * Vector3(1, -1, 1)
	var ahead := -cam.global_basis.z * Vector3(1, -1, 1)
	_below.look_at_from_position(at, at + ahead, cam.global_basis.y * Vector3(-1, 1, -1))
	_lake.set_shader_parameter("mirror_eye", at)
	# 引擎的 get_camera_projection() 在按宽度定画面时算错（4.7.2），自己算
	var half := cam.near / LENS * 0.5
	var lens := Projection.create_frustum(-half, half, DOWN.x * cam.near, DOWN.y * cam.near, cam.near, cam.far)
	_lake.set_shader_parameter("mirror_view", lens * Projection(_below.global_transform.affine_inverse()))


## 看这一屏该怎么摆镜头
static func frame(cam: Camera3D) -> void:
	cam.position = EYE
	cam.near = 0.3
	cam.far = 400.0
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.size = cam.near / LENS
	cam.frustum_offset = Vector2(0, HORIZON * cam.near)
