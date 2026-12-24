class_name ArenaLite
extends Node3D
## 轻量场地：装上模型，按材质名换上着色器。光已经烘在图里，场景里一盏灯都不用放。
##
## 主角、BOSS 的灯自己打，照不到场地，场地也不会给他们投影子。
## 模型旁边有 场地.json（pack.py 写的）就照它定雾、颜色、镜头，下面这几个默认值不管用。

## 雾的颜色（线性）、从几米开始、再走多远淡掉一半，和 tailor_stage/look.py 的 FOG 一致
@export var fog := Vector3(0.0354, 0.0400, 0.0495)
@export var fog_start := 18.0
@export var fog_half := 30.0
## 一片片薄雾的颜色（线性）
@export var air := Vector3(0.1595, 0.1801, 0.2233)
## 画面开没开晕光（Environment 的 glow）。引擎换算颜色的次数不一样，最暗的地方要多垫一点
@export var glow := true
## 整场压暗：1 = 原样，0 = 全黑。灯灭的时候用
@export_range(0.0, 1.0) var dim := 1.0:
	set(v):
		dim = v
		for m: ShaderMaterial in _mats.values():
			m.set_shader_parameter("dim", v)

## 场地.json 的内容；没有这个文件就是空的
var table := {}

var _mats: Dictionary[String, ShaderMaterial] = {}


## dir 里要有一个 .glb 和 图0.png、图1.png……
func open(dir: String, model: String) -> void:
	if FileAccess.file_exists(dir + "/场地.json"):
		table = JSON.parse_string(FileAccess.get_file_as_string(dir + "/场地.json"))
	if table.has("fog"):
		fog = _v(table["fog"]["color"])
		fog_start = table["fog"]["start"]
		fog_half = table["fog"]["half"]
	var i := 0
	while ResourceLoader.exists("%s/图%d.png" % [dir, i]):
		_mats["图%d" % i] = _mat("baked")
		_mats["图%d" % i].set_shader_parameter("tex", load("%s/图%d.png" % [dir, i]))
		i += 1
	_colored("air", table.get("air", {"雾片": [air.x, air.y, air.z]}))
	for n: String in table.get("flat", {}):
		var c: Array = table["flat"][n]
		var over: bool = maxf(maxf(c[0], c[1]), c[2]) > 1.0        # 比白还亮的，等雾片画完再画
		_colored("window" if over else "flat", {n: c})
		_mats[n].render_priority = 100 if over else 0
	_mats["线"] = _mat("thread")
	_mats["火"] = _mat("flame")
	_mats["玻璃"] = _mat("glass")
	if table.has("mirror"):        # 镜子一样的地，见 stage/mirror.gdshader
		var q: Dictionary = table["mirror"]
		_mats["镜面"] = _mat("mirror")
		_mats["镜面"].set_shader_parameter("ground", load(dir + "/地.png"))
		_mats["镜面"].set_shader_parameter("glass", load(dir + "/倒影.png"))
		_mats["镜面"].set_shader_parameter("home", _v(table["camera"]["at"]))
		_mats["镜面"].set_shader_parameter("frame", Vector4(q["half"], q["low"], q["high"], q["near"]))
		_mats["镜面"].set_shader_parameter("stops", _v(q["stops"]))
	var more: Dictionary = table.get("shader", {})        # 场地自己要改的：{材质名: {参数: 数}}
	for n: String in more:
		for k: String in more[n]:
			_mats[n].set_shader_parameter(k, _v(more[n][k]))
	dim = dim
	var root: Node = (load("%s/%s" % [dir, model]) as PackedScene).instantiate()
	add_child(root)
	for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for s in n.mesh.get_surface_count():
			var kind := n.mesh.surface_get_material(s).resource_name
			n.set_surface_override_material(s, _mats[kind])
			if kind == "线":
				n.lod_bias = 128.0        # 引擎会按远近自动减面，线一减就没了


## 把镜头摆成场地的主镜头，再往右挪 dx 米。画面多高都行，宽按主镜头的来。
func aim(cam: Camera3D, dx := 0.0) -> void:
	var c: Dictionary = table["camera"]
	cam.transform = Transform3D(_v(c["right"]), _v(c["up"]), _v(c["back"]), _v(c["at"]) + Vector3(dx, 0, 0))
	cam.near = 0.3
	cam.far = 150.0
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.size = cam.near * float(c["wide"])
	cam.frustum_offset = Vector2(c["shift"][0], c["shift"][1]) * cam.near


## 画面设置：只有晕光，没有灯。数在 场地.json 的 glow 里
func world() -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color.BLACK
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	e.glow_enabled = glow
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	var g: Dictionary = table.get("glow", {"glow_intensity": 0.3, "glow_hdr_threshold": 0.45})
	for k: String in g:
		e.set(k, g[k])
	return e


## json 里的数变成引擎的：三个一组是 Vector3，四个一组是 Vector4，一个就是它自己
func _v(a: Variant) -> Variant:
	if a is Array:
		return Vector4(a[0], a[1], a[2], a[3]) if a.size() == 4 else Vector3(a[0], a[1], a[2])
	return a


func _colored(shader: String, colors: Dictionary) -> void:
	for n: String in colors:
		_mats[n] = _mat(shader)
		_mats[n].set_shader_parameter("col", _v(colors[n]))


func _mat(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	var here: String = (get_script() as Script).resource_path.get_base_dir()
	m.shader = load("%s/stage/%s.gdshader" % [here, shader])
	m.set_shader_parameter("toe", Vector2(0.048, 8.5) if glow else Vector2(0.030, 11.0))
	if shader != "glass":
		m.set_shader_parameter("fog", fog)
		m.set_shader_parameter("fog_start", fog_start)
		m.set_shader_parameter("fog_half", fog_half)
	return m
