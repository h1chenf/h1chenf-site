class_name Stage
extends Node3D
## 戏台：一份模型，几套画法。换画法只换材质和笔画，模型、镜头都不动。有哪几套见 looks/looks.gd。

const TEX := ["图0", "图1", "图2", "图3"]
const FOG := {fog = Vector3(0.0354, 0.0400, 0.0495), fog_start = 18.0, fog_half = 30.0}

var root: Node3D
var parts: Array[MeshInstance3D] = []
var pens: Dictionary = {}                        ## 笔画名 → 那一份的网格（挂在场地里那一件底下，跟着它走）
var fill: Dictionary = {}                        ## "shader/料子" → 材质


func _ready() -> void:
	root = (load("res://data/stage.scn") as PackedScene).instantiate()
	add_child(root)
	for n: MeshInstance3D in root.get_children():
		parts.append(n)


func wear(look: Dictionary, pen: ShaderMaterial = null) -> void:
	for n in parts:
		var mesh := n.mesh as ArrayMesh
		for s in mesh.get_surface_count():
			n.set_surface_override_material(s, _mat(look.mats, mesh.surface_get_name(s)))
	var want: String = look.get("pens", "")
	if want != "" and not pens.has(want):
		_hang(want)
	for k: String in pens:
		for m: MeshInstance3D in pens[k]:
			m.visible = k == want
			m.material_override = pen


func _hang(file: String) -> void:
	var book: StrokeBook = load("res://data/%s.res" % file)
	var out: Array[MeshInstance3D] = []
	for k: String in book.meshes:
		var to: Node = root.get_node_or_null(NodePath(k))
		var m := MeshInstance3D.new()
		m.mesh = book.meshes[k]
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.extra_cull_margin = 1.0
		(to if to else root).add_child(m)
		out.append(m)
	pens[file] = out


func _mat(mats: Dictionary, kind: String) -> ShaderMaterial:
	var file: String = mats.get("贴图" if kind in TEX else kind, "none")
	var key := file + "/" + kind
	if fill.has(key):
		return fill[key]
	var m := ShaderMaterial.new()
	m.shader = load("res://looks/%s.gdshader" % file)
	m.set_shader_parameter("toe", Vector2(0.030, 11.0))
	if kind in TEX:
		m.set_shader_parameter("tex", load("res://data/%s.png" % kind))
	if kind == "雾片":
		m.set_shader_parameter("col", Vector3(0.1595, 0.1801, 0.2233))
	for k: String in FOG:
		m.set_shader_parameter(k, FOG[k])
	fill[key] = m
	return m
