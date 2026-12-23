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
## 画面开没开晕光（Environment 的 glow）。引擎换算颜色的次数不一样，最暗的地方要多垫一点
@export var glow := true
## 整场压暗：1 = 原样，0 = 全黑。灯灭的时候用
@export_range(0.0, 1.0) var dim := 1.0:
	set(v):
		dim = v
		for m: ShaderMaterial in _mats.values():
			m.set_shader_parameter("dim", v)

var _mats: Dictionary[String, ShaderMaterial] = {}


## dir 里要有一个 .glb 和 图0.png、图1.png……
func open(dir: String, model: String) -> void:
	var i := 0
	while ResourceLoader.exists("%s/图%d.png" % [dir, i]):
		_mats["图%d" % i] = _mat("baked")
		_mats["图%d" % i].set_shader_parameter("tex", load("%s/图%d.png" % [dir, i]))
		i += 1
	_mats["雾片"] = _mat("air")
	_mats["雾片"].set_shader_parameter("col", air)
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


func _mat(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	var here: String = (get_script() as Script).resource_path.get_base_dir()
	m.shader = load("%s/stage/%s.gdshader" % [here, shader])
	m.set_shader_parameter("toe", Vector2(0.048, 8.5) if glow else Vector2(0.030, 11.0))
	if shader in ["baked", "air", "thread"]:
		m.set_shader_parameter("fog", fog)
		m.set_shader_parameter("fog_start", fog_start)
		m.set_shader_parameter("fog_half", fog_half)
	return m
