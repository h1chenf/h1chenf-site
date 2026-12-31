extends Node3D
## 一盏能点能灭的灯。原点是挂着它的那一点（绳头，或者针眼搭在铁钩上的地方），要晃就转这个节点。
##
## 看样台里：lamp_stage.gd 会用。残石古亭那套房间（taper/rooms/film/）里：这个文件放 rooms/film/，shade/lamp_*.gdshader 放 rooms/film/shade/，模型贴图放 rooms/film/assets/，然后
##   var l: Node3D = Lamp.hang(kit, "cage")
##   _hang(l, 火苗要在的地方 - l.fire, 1.0, 0.030, 0.0)          # 照旧跟着风晃
##   l.lit = 1.0                                                  # 0 灭着，1 点着，晃一下、窜一下也是改它
## 立着的那盏多一根灯杆：
##   var l: Node3D = Lamp.stand(self, kit, 灯杆的脚)                 # 灯芯在脚的右边 0.735、高 2.162、往前 0.131
##   _hang(l, 灯杆的脚 + Lamp.HOOK, 1.0, 0.030, 0.0)
## 规矩（主美 12-30 过的）：
##   灯光自己不带。照亮四周的那盏 OmniLight 归房间管，每一格摆到 l.transform * l.fire 上，颜色 (1.0, 0.66, 0.30)，数照 set.gd 的 lamp、halo。
##   灯框、灯绳、灯杆不吃雾（lamp_frame.gdshader）。灯把自己跟前的雾照得很亮，框也糊一层就看不出是一圈黑托着一块亮。
##   铁框不投影子，只有雨帽投（一个看不见的锥子）。不然人身上、墙上全是转来转去的黑条。
##   房间里那盏灯照不到灯框（no_fire = 1），框上那点暖是 lamp_iron.gdshader 另外擦上去的。贴着灯的灯杆、枝子也这么办：l.near(材质, 火苗在它自己坐标里的哪儿, 三张贴图)，不然近处会亮成一片白。

const S_HORN: Shader = preload("shade/lamp_horn.gdshader")
const S_IRON: Shader = preload("shade/lamp_iron.gdshader")
const S_FRAME: Shader = preload("shade/lamp_frame.gdshader")
const S_FLAME: Shader = preload("shade/lamp_flame.gdshader")

## frame 铁框，horn 角片罩子，wick 灯芯的头，bowl 油盏在哪儿、多大，cap 雨帽（只有它投影子：[正中, 半径, 高]），body 罩子半径、火苗往下多少、往上多少
const LAMPS: Dictionary = {
	"cage": {"frame": "zc_lamp_cage", "horn": "zc_lamp_cage_horn", "wick": Vector3(0, -1.48, 0), "bowl": Vector4(-0.036, -1.545, 0.0, 0.05),
		"cap": [Vector3(0.0, -1.255, 0.0), 0.130, 0.09], "body": Vector3(0.092, -0.090, 0.120)},
	"bask": {"frame": "zc_lamp_bask", "horn": "zc_lamp_bask_horn", "wick": Vector3(0, -0.424, 0), "bowl": Vector4(0.030, -0.490, 0.0, 0.05),
		"cap": [Vector3(0.004, -0.240, 0.0), 0.148, 0.07], "body": Vector3(0.088, -0.080, 0.100)},
}

const HOOK: Vector3 = Vector3(0.735, 2.586, 0.131)          ## 灯杆（zc_lamp_post）的铁钩，从它的脚量起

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


## 残石古亭那套房间里挂一盏：kit = 那间房的 Kit（rooms/film/kit.gd）
static func hang(kit: Object, which: String, wet: float = 0.45) -> Node3D:
	var l: Node3D = new()
	l.name = "灯_" + which
	l.build(LAMPS[which], func(n: String) -> Node: return (load("%smodels/%s.glb" % [kit.DIR, n]) as PackedScene).instantiate(),
		func(n: String, _nor: bool) -> Texture2D: return kit.tex(n.left(-4), n.right(3)),
		func(n: String) -> Material: return frame(kit.tex(n, "alb"), kit.tex(n, "nor"), kit.tex(n, "arm"), wet))
	return l


## 残石古亭那套房间里立一盏：灯杆直接立在 room 的 foot 上，灯头还给你，拿 _hang 挂到 foot + HOOK，才会跟着风晃
static func stand(room: Node3D, kit: Object, foot: Vector3, wet: float = 0.45) -> Node3D:
	var l: Node3D = hang(kit, "bask", wet)
	var pole: MeshInstance3D = kit.scan("zc_lamp_post", "", wet)
	var pic: Array = ["alb", "nor", "arm"].map(func(k: String) -> Texture2D: return kit.tex("zc_lamp_post", k))
	var m: ShaderMaterial = frame(pic[0], pic[1], pic[2], wet, 0.6)          # 杆子没吃雾，照样亮度会比旁边的木头浅，压到六成
	l.near(m, HOOK + l.fire, pic[0], pic[1], pic[2])
	pole.set_surface_override_material(0, m)
	pole.position = foot
	room.add_child(pole)
	return l


## 灯框、灯杆的料子：跟别的件同一个表面，不吃雾，房间里那盏灯照不到它
static func frame(alb: Texture2D, nor: Texture2D, arm: Texture2D, wet: float = 0.45, lift: float = 1.0) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = S_FRAME
	m.set_shader_parameter("albedo_tex", alb)
	m.set_shader_parameter("normal_tex", nor)
	m.set_shader_parameter("arm_tex", arm)
	m.set_shader_parameter("base", Color.WHITE)
	m.set_shader_parameter("damp_map", 1.0)
	m.set_shader_parameter("no_fire", 1.0)
	m.set_shader_parameter("wet", wet)
	m.set_shader_parameter("lift", lift)
	return m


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
