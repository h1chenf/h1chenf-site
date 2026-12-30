extends Node3D
## 一盏能点能灭的灯。原点是挂着它的那一点（绳头，或者针眼搭在铁钩上的地方），要晃就转这个节点。
##
## 用法：var l := Lamp.new(); l.build(LAMPS["cage"], 模型文件夹, 贴图文件夹, 铁的材质); add_child(l); l.lit = 1.0
##   铁的材质由用它的房间给：和别的件同一个表面，另写 no_fire = 1（房间里那盏灯照不到它），不吃雾（lamp_frame.gdshader）。这里只在上头加一层被罩子擦亮的暖。
##   灯光自己不带：照亮四周的那盏 OmniLight 归房间管，摆在 l.to_global(l.fire) 上，颜色 (1.0, 0.66, 0.30)。
##   贴着灯的灯杆、枝子，也写 no_fire = 1，再用 l.near(材质, 模型, 贴图…) 盖一层暖，不然近处会亮成一片白。

const S_HORN: Shader = preload("res://shade/lamp_horn.gdshader")
const S_IRON: Shader = preload("res://shade/lamp_iron.gdshader")
const S_FLAME: Shader = preload("res://shade/lamp_flame.gdshader")

## frame 铁框，horn 角片罩子，wick 灯芯的头，bowl 油盏在哪儿、多大，cap 雨帽（只有它投影子：[正中, 半径, 高]），body 罩子半径、火苗往下多少、往上多少
const LAMPS: Dictionary = {
	"cage": {"frame": "zc_lamp_cage", "horn": "zc_lamp_cage_horn", "wick": Vector3(0, -1.48, 0), "bowl": Vector4(-0.036, -1.545, 0.0, 0.05),
		"cap": [Vector3(0.0, -1.255, 0.0), 0.130, 0.09], "body": Vector3(0.092, -0.090, 0.120)},
	"bask": {"frame": "zc_lamp_bask", "horn": "zc_lamp_bask_horn", "wick": Vector3(0, -0.424, 0), "bowl": Vector4(0.030, -0.490, 0.0, 0.05),
		"cap": [Vector3(0.004, -0.240, 0.0), 0.148, 0.07], "body": Vector3(0.088, -0.080, 0.100)},
}

var fire: Vector3                     ## 火苗当中，在自己的坐标里
var lit: float = 0.0: set = _light
var _glow: Array[ShaderMaterial] = []
var _flame: MeshInstance3D


## load_ = 打开 .glb 的函数（路径 -> 场景），pic = 打开贴图的函数（路径, 是不是凹凸 -> 贴图），iron = 给铁上料子的函数（套名 -> 材质）
func build(k: Dictionary, load_: Callable, pic: Callable, iron: Callable) -> void:
	fire = k["wick"] + Vector3(0, 0.030, 0)
	for part: String in ["frame", "horn"]:
		var scene: Node = load_.call(k[part])
		for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			var c: MeshInstance3D = MeshInstance3D.new()
			c.name = str(m.name)
			c.mesh = m.mesh
			c.layers = 3
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF          # 铁条不投影子，不然人身上、墙上全是转来转去的黑条
			c.add_to_group("件")
			add_child(c)
			c.set_surface_override_material(0, _horn(k, pic) if part == "horn" else _lick(k, pic, iron.call(k["frame"])))
		scene.free()
	var cap: MeshInstance3D = MeshInstance3D.new()          # 只有雨帽投影子：正好挡住往上的光，枝子底下不发白
	var cone: CylinderMesh = CylinderMesh.new()
	cone.top_radius = 0.015
	cone.bottom_radius = k["cap"][1]
	cone.height = k["cap"][2]
	cone.radial_segments = 16
	cone.rings = 1
	cap.mesh = cone
	cap.position = k["cap"][0]
	cap.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	add_child(cap)
	_flame = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(0.034, 0.072)
	q.center_offset = Vector3(0, 0.034, 0)
	_flame.mesh = q
	var fm: ShaderMaterial = ShaderMaterial.new()
	fm.shader = S_FLAME
	_flame.material_override = fm
	_flame.position = k["wick"]
	_flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_flame)
	_glow.append(fm)
	_light(lit)


func _light(v: float) -> void:
	lit = v
	for m: ShaderMaterial in _glow:
		m.set_shader_parameter("on", v)
	if _flame != null:
		_flame.visible = v > 0.01


func _horn(k: Dictionary, pic: Callable) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = S_HORN
	m.set_shader_parameter("albedo_tex", pic.call(k["horn"] + "_alb", false))
	m.set_shader_parameter("normal_tex", pic.call(k["horn"] + "_nor", true))
	m.set_shader_parameter("arm_tex", pic.call(k["horn"] + "_arm", false))
	m.set_shader_parameter("fire", fire)
	m.set_shader_parameter("bowl", k["bowl"])
	_glow.append(m)
	return m


func _lick(k: Dictionary, pic: Callable, base: Material) -> Material:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = S_IRON
	m.set_shader_parameter("albedo_tex", pic.call(k["frame"] + "_alb", false))
	m.set_shader_parameter("normal_tex", pic.call(k["frame"] + "_nor", true))
	m.set_shader_parameter("arm_tex", pic.call(k["frame"] + "_arm", false))
	m.set_shader_parameter("cage", 1.0)
	m.set_shader_parameter("power", 0.10)
	m.set_shader_parameter("fire", fire)
	m.set_shader_parameter("body", k["body"])
	_glow.append(m)
	base.next_pass = m
	return base


## 给贴着灯的东西盖一层暖：base = 它自己的材质（no_fire = 1），at = 火苗在它自己坐标里的哪儿，三张贴图。灯灭了这层自己就没了。
func near(base: ShaderMaterial, at: Vector3, alb: Texture2D, nor: Texture2D, arm: Texture2D, power: float = 1.0) -> void:
	base.set_shader_parameter("no_fire", 1.0)
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = S_IRON
	m.set_shader_parameter("albedo_tex", alb)
	m.set_shader_parameter("normal_tex", nor)
	m.set_shader_parameter("arm_tex", arm)
	m.set_shader_parameter("fire", at)
	m.set_shader_parameter("cage", 0.0)
	m.set_shader_parameter("power", power)
	m.set_shader_parameter("on", lit)
	base.next_pass = m
	_glow.append(m)
