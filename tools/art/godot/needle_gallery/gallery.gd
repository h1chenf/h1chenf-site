class_name NeedleGallery
extends Node3D
## 巨针线轴长廊。装上模型，按材质名换着色器；再管转镜头。光都烘在图里，场景里一盏灯都不用放。
##
## swing：0 = 进门看到的，概念图上的角度；1 = 侧面。转的时候靠镜头那排慢慢隐掉，地面跟着换成照侧面烘的那份；
## 随后近处两枚针和左边那只线轴也从照图上角度烘的换成照侧面烘的。
##
## 坐标：X 顺着廊往右跑，地面 y = 0，人跑在 z = LANE 那条线上。一格一米。

const LANE := 1.6
const SIDE_FROM := 9.333        ## 侧面的镜头最左、最右停在哪（米），一共三屏
const SIDE_TO := 46.667
const SIDE_BACK := 16.0        ## 侧面的镜头离人多远
const PIC_AT := Vector3(0.0, 1.6, -0.8)
const PIC_TAN := Vector4(0.76667, 0.72667, 0.53889, 0.31444)        ## 往左、右、上、下各看到多宽（正切）
const SIDE_TAN := Vector4(0.58333, 0.58333, 0.47083, 0.19583)
const SIDE_HIGH := 2.05

@export_range(0.0, 1.0) var swing := 0.0:
	set(v):
		swing = v
		_near(smoothstep(0.06, 0.38, v))        # 镜头 0.31 的时候穿过那一排，得赶在前头隐掉
		_swap(smoothstep(0.30, 0.75, v))
## 风多大：线摆多少，蜡屑飘多快
@export_range(0.0, 3.0) var wind := 1.0:
	set(v):
		wind = v
		for m: ShaderMaterial in _windy:
			m.set_shader_parameter("wind", v)

var _here: String = (get_script() as Script).resource_path.get_base_dir()
var _mats := {"近": [], "图": [], "侧": []}        ## 转镜头时要隐掉、换掉的几组
var _parts := {"近": [], "图": [], "侧": []}
var _windy: Array[ShaderMaterial] = []


## dir 里要有 model 这个 .glb、图0.png 起的几张、地.png、映.png 和 天.png
func open(dir: String, model: String) -> void:
	var root: Node = (load("%s/%s" % [dir, model]) as PackedScene).instantiate()
	add_child(root)
	var mats := {}
	for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var kind := n.mesh.surface_get_material(0).resource_name
		var group := String(n.name).get_slice("_", 0)
		var key := "%s/%s" % [kind, group if group in _parts else ""]
		if not mats.has(key):
			mats[key] = _mat(dir, kind, group)
			if group in _parts:
				_mats[group].append(mats[key])
		if group in _parts:
			_parts[group].append(n)
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if kind in ["线", "碎屑", "地_图"]:
			n.mesh = _whole(n.mesh)
		if kind in ["线", "碎屑"]:
			n.extra_cull_margin = 6.0        # 着色器里会摆、会飘，别按原地裁掉
		n.material_override = mats[key]
	var sky := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radius = 260.0        # 和 weather.py 里的天一样大
	ball.height = 520.0
	sky.mesh = ball
	sky.material_override = _mat(dir, "天", "")
	sky.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sky.custom_aabb = AABB(Vector3.ONE * -1000.0, Vector3.ONE * 2000.0)
	add_child(sky)
	swing = swing
	wind = wind


## 按 swing 把镜头摆好。x：侧面时镜头对着长廊哪里（米）。lift：人跳起来时镜头跟着抬多高。
func aim(cam: Camera3D, x := SIDE_FROM, lift := 0.0) -> void:
	var s := swing * swing * (3.0 - 2.0 * swing)
	var mid := Vector2(lerpf(SIDE_FROM, clampf(x, SIDE_FROM, SIDE_TO), s), LANE)
	var d := Vector2(PIC_AT.x, PIC_AT.z) - Vector2(SIDE_FROM, LANE)
	var a0 := atan2(-d.y, d.x)
	var a := lerpf(a0, 1.5 * PI, s)
	var r := lerpf(d.length(), SIDE_BACK, s)
	cam.position = Vector3(mid.x + r * cos(a), lerpf(PIC_AT.y, SIDE_HIGH + lift, s), mid.y - r * sin(a))
	cam.rotation = Vector3(0.0, a - 1.5 * PI + (PI - a0) * (1.0 - s), 0.0)
	var t := PIC_TAN.lerp(SIDE_TAN, s)
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.near = 0.2
	cam.far = 400.0
	cam.size = cam.near * (t.x + t.y)
	cam.frustum_offset = cam.near * Vector2(t.y - t.x, t.z - t.w) * 0.5


## 导入时引擎会自动做几级减面：线的两个点叠在一处，一减就没了；图上那份地面的贴图是投影上去的，一减石缝和倒影就歪。重新装一份不带减面的。
func _whole(mesh: Mesh) -> ArrayMesh:
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(0))
	return m


func _mat(dir: String, kind: String, group: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	var file: String = {"线": "thread", "火": "flame", "碎屑": "fleck", "天": "sky", "地": "floor", "地_图": "floor_top"}.get(kind, "baked_fade" if group in _parts else "baked")
	m.shader = load("%s/stage/%s.gdshader" % [_here, file])
	if file in ["baked", "baked_fade", "sky", "floor", "floor_top"]:
		m.set_shader_parameter("tex", load("%s/%s.png" % [dir, "地" if kind == "地_图" else kind]))
	if file == "floor":
		m.set_shader_parameter("strip", load("%s/映.png" % dir))
		m.set_shader_parameter("sky", load("%s/天.png" % dir))
	if group == "侧":
		m.set_shader_parameter("flip", true)
	if kind == "地_图":
		m.render_priority = -1
	if file in ["thread", "fleck"]:
		_windy.append(m)
	return m


func _near(gone: float) -> void:
	_fade("近", gone, gone < 1.0)
	for m: ShaderMaterial in _windy:
		m.set_shader_parameter("turned", gone)


func _swap(gone: float) -> void:
	_fade("图", gone, gone < 1.0)
	_fade("侧", gone, gone > 0.0)


func _fade(group: String, gone: float, on: bool) -> void:
	for m: ShaderMaterial in _mats[group]:
		m.set_shader_parameter("gone", gone)
	for n: MeshInstance3D in _parts[group]:
		n.visible = on
