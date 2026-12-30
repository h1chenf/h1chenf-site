extends "res://main.gd"
## 看灯用的看样台：别的跟 main.gd 一样，多认一种件。
##   items：{"lamp": "cage" 或 "bask", "at": 挂着的那一点, "turn": …, "models": 文件夹, "tex": 文件夹}
##   shots："lit"：0 灭着，1 点着；不写就看有没有 "lamp"（有 = 点着）

const Lamp: GDScript = preload("res://lamp.gd")
const S_FRAME: Shader = preload("res://shade/lamp_frame.gdshader")
var hung: Array[Node3D] = []


func _put(it: Dictionary) -> void:
	if not it.has("lamp"):
		super._put(it)
		return
	var l: Node3D = Lamp.new()
	var tex: String = it["tex"]
	l.build(Lamp.LAMPS[it["lamp"]], func(n: String) -> Node: return _glb(str(it["models"]).path_join(n + ".glb")),
		func(n: String, nor: bool) -> Texture2D: return _tex(_find(tex, n.get_slice("|", 0).trim_suffix("_alb").trim_suffix("_nor").trim_suffix("_arm"), n.right(3)), nor),
		func(n: String) -> Material:
			var m: ShaderMaterial = _skin({"glb": str(it["models"]).path_join(n + ".glb"), "tex": tex, "mat": n, "damp": 1, "wet": it.get("wet", 0.45), "lift": it.get("lift", 1.0)}, n)
			m.shader = S_FRAME
			m.set_shader_parameter("no_fire", 1.0)
			return m)
	var at: Array = it["at"]
	var turn: Array = it.get("turn", [0, 0, 0])
	l.position = Vector3(at[0], at[1], at[2])
	l.rotation_degrees = Vector3(turn[1], turn[0], turn[2])
	add_child(l)
	hung.append(l)
	# 贴着这盏灯的东西（灯杆）："near": "zc_lamp_post"，写它的 name
	for g: MeshInstance3D in get_tree().get_nodes_in_group("件"):
		if it.has("near") and str(g.get_parent().name) == str(it["near"]):
			var m: ShaderMaterial = g.get_surface_override_material(0)
			m.shader = S_FRAME
			l.near(m, g.global_transform.affine_inverse() * l.to_global(l.fire), m.get_shader_parameter("albedo_tex"), m.get_shader_parameter("normal_tex"), m.get_shader_parameter("arm_tex"), float(it.get("near_power", 1.0)))


func _aim(s: Dictionary) -> void:
	for l: Node3D in hung:
		l.lit = float(s.get("lit", 1.0 if s.has("lamp") else 0.0))
	super._aim(s)
