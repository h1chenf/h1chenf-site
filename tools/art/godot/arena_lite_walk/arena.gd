class_name ArenaLite
extends Node3D
## 轻量场地：装上模型，按材质名换上着色器。光已经烘在图里，场景里一盏灯都不用放。
##
## 主角、BOSS 的灯自己打，照不到场地，场地也不会给他们投影子。

## 雾的颜色（线性）、从几米开始、再走多远淡掉一半，和 tailor_stage/look.py 的 FOG 一致
@export var fog := Vector3(0.0354, 0.0400, 0.0495)
@export var fog_start := 18.0
@export var fog_half := 30.0
## 一片片薄雾的颜色（线性）
@export var air := Vector3(0.1595, 0.1801, 0.2233)
## 半透明的线、雾片身后一般有多亮（线性）：暗的场地 0.02 上下，全白的场地 0.45。用来把混透明的深浅校准
@export var behind := 0.0
## 画面开没开晕光（Environment 的 glow）。引擎换算颜色的次数不一样，最暗的地方要多垫一点
@export var glow := true
## 整场压暗：1 = 原样，0 = 全黑。灯灭的时候用
@export_range(0.0, 1.0) var dim := 1.0:
	set(v):
		dim = v
		for m: ShaderMaterial in _mats.values():
			m.set_shader_parameter("dim", v)

## 模型旁边那份 .json 里写的：雾、天、镜头、人走的路。没有就是空的
var view: Dictionary = {}

var _mats: Dictionary[String, ShaderMaterial] = {}
var _one_side: Shader


## dir 里要有一个 .glb 和 图0.png、图1.png……；旁边有同名的 .json 就照它设雾
func open(dir: String, model: String) -> void:
	var note := "%s/%s.json" % [dir, model.get_basename()]
	if FileAccess.file_exists(note):
		view = JSON.parse_string(FileAccess.get_file_as_string(note))
	if view.has("fog"):
		fog = _v3(view["fog"])
		fog_start = view["fog_start"]
		fog_half = view["fog_half"]
	glow = view.get("glow", glow)
	behind = view.get("behind", behind)
	var i := 0
	while ResourceLoader.exists("%s/图%d.png" % [dir, i]):
		_mats["图%d" % i] = _mat("baked")
		_mats["图%d" % i].set_shader_parameter("tex", load("%s/图%d.png" % [dir, i]))
		if view.has("mirror"):        # 照得出倒影的地面
			_mats["图%d映" % i] = _shine(dir, view["mirror"])
			_mats["图%d映" % i].set_shader_parameter("tex", load("%s/图%d.png" % [dir, i]))
		i += 1
	_mats["雾片"] = _mat("air")
	_mats["雾片"].set_shader_parameter("col", air)
	var airs: Dictionary = view.get("air", {})
	for k: String in airs:        # 不止一种雾片的场地
		_mats[k] = _mat("air")
		_mats[k].set_shader_parameter("col", _v3(airs[k]))
		if k in view.get("under", []):        # 永远在线后头的那几片先画。引擎按整件的远近排半透明的先后，排反了，线一到洞口就断
			_mats[k].render_priority = -1
	_mats["条"] = _mat("bars")
	_mats["线"] = _mat("thread")
	_mats["火"] = _mat("flame")
	_mats["玻璃"] = _mat("glass")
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


func _v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func _mat(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	var here: String = (get_script() as Script).resource_path.get_base_dir()
	m.shader = load("%s/stage/%s.gdshader" % [here, shader])
	if shader == "baked" and view.get("one_side", false):        # 每个面都朝对了的场地：背面不画，省一半
		if not _one_side:
			_one_side = Shader.new()
			_one_side.code = m.shader.code.replace("cull_disabled", "cull_back").replace("\"color.gdshaderinc\"", "\"%s/stage/color.gdshaderinc\"" % here)
		m.shader = _one_side
	m.set_shader_parameter("toe", Vector2(0.048, 8.5) if glow else Vector2(0.030, 11.0))
	if behind > 0.0 and shader in ["air", "thread"]:
		m.set_shader_parameter("behind", behind)
	if shader in ["baked", "shine", "bars", "air", "thread"]:
		m.set_shader_parameter("fog", fog)
		m.set_shader_parameter("fog_start", fog_start)
		m.set_shader_parameter("fog_half", fog_half)
	return m


## 磨光的地面：旁边那面墙摊平成的一长条，和墙脚线在平面上怎么走
func _shine(dir: String, m: Dictionary) -> ShaderMaterial:
	var out := _mat("shine")
	var line := PackedVector2Array()
	for p: Array in m["line"]:
		line.append(Vector2(p[0], -p[1]))
	out.set_shader_parameter("strip", load("%s/%s" % [dir, m["img"]]))
	out.set_shader_parameter("line", line)
	out.set_shader_parameter("along", PackedFloat32Array(m["along"]))
	out.set_shader_parameter("count", line.size())
	for k: String in ["tall", "gloss", "rough", "deep"]:
		if not m.has(k):
			continue
		out.set_shader_parameter(k, m[k])
	return out
