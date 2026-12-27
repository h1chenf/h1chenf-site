extends "res://rooms/loom/loom_room.gd"
## 裁缝戏台的另外两种画法：黑白片、一道光。戏台、裙子、裁缝的打法全用原来的，只换明暗和颜色。
## 黑白片：拱窗外头整片是白的雾，台上全是黑影。一道光：台上是暗的，只有一道光从破了的顶上斜着落到台中间，进了光才看得清。

const Two: Dictionary[String, Shader] = {
	"paint": preload("res://rooms/twolook/paint.gdshader"), "stone": preload("res://rooms/twolook/stone.gdshader"), "cloth": preload("res://rooms/twolook/cloth.gdshader"),
	"metal": preload("res://rooms/twolook/metal.gdshader"), "beam": preload("res://rooms/twolook/beam.gdshader"), "drift": preload("res://rooms/twolook/drift.gdshader"),
	"lines": preload("res://rooms/twolook/lines.gdshader"),
}
const PUPPET: Shader = preload("res://rooms/twolook/puppet.gdshader")
const LENS: Shader = preload("res://rooms/twolook/lens.gdshader")
## 那道光：落在台上哪儿、从哪边来、脚下半宽几米。
const FOOT: Vector2 = Vector2(0.9, 0.0)
const FROM: Vector2 = Vector2(-0.469, 0.883)
const WIDE: float = 1.7

var home_dir: String = ""
var look: Dictionary = {}


func tex(n: String) -> Texture2D:
	return load(n if n.begins_with("res://") else home_dir + n + ".webp") as Texture2D


func wear2(id: String, shader: String, order: int, set_: Dictionary) -> ShaderMaterial:
	var m: ShaderMaterial = paint(Two[shader])
	m.render_priority = order
	for k: String in set_:
		m.set_shader_parameter(k, set_[k])
	skin[id] = m
	return m


## 那道光在哪，要照得着的样子都得知道。
func in_shaft(m: ShaderMaterial) -> ShaderMaterial:
	m.set_shader_parameter("shaft_foot", FOOT)
	m.set_shader_parameter("shaft_dir", FROM)
	m.set_shader_parameter("shaft_wide", WIDE)
	m.set_shader_parameter("shaft_on", look["shaft"])
	return m


func populate() -> void:
	super()
	for n: Node in get_children():
		if n is Tailor:
			_dress(n)


func _dress(her: Node3D) -> void:
	for m: ShaderMaterial in [her.figure.skin] + her.figure.steel:
		m.shader = PUPPET
		for k: String in ["dark", "pale_col", "skim"]:
			m.set_shader_parameter(k, look["her"][k])
		m.set_shader_parameter("catch_", look["her"]["catch_"])
		in_shaft(m)
	her.figure.shade = look["her"]["shade"]
	her.strings.material_override = in_shaft(wear2("lines", "lines", 0, {"lift": look["lines"]}))


func _sky() -> void:
	card(Vector4(-92.0, 92.0, -26.0, 44.0), -230.0, wear("sky", "card", -40, {"paint": tex("sky")}))
	card(Vector4(-20.0, 20.0, -3.2, 2.2), -15.9, wear2("spill", "drift", -12, {"tint": look["mist"], "dense": look["mist_far"], "foot": -0.6, "tall": 2.6, "pace": 0.03}))


func _stage() -> void:
	var near: Texture2D = tex("front")
	put_mesh("front", wear2("front", "paint", 0, {"scroll": near, "far_range": Vector2(-6.0, 20.0), "plane": 0.0, "wind": 0.05}))
	glass = {"plan": tex("marble"), "plan_box": Vector4(-16.0, 16.0, -2.5, 15.5), "plane": 0.0, "grain": load("res://rooms/town/art/grain.webp"), "strong": look["mirror"], "dark": look["ink"]}
	put_mesh("floor", in_shaft(wear2("ground", "stone", -5, {"plan": tex("marble"), "scroll": near, "sky": tex("sky"), "shine": look["shine"], "amb": look["amb"], "pool": look["pool"], "mirror": look["shaft_mirror"]})))
	for side: float in [-1.0, 1.0]:
		card(Vector4(minf(side * 7.3, side * 26.0), maxf(side * 7.3, side * 26.0), -0.02, 24.0), -5.0, wear2("behind", "metal", 0, {"dark": look["behind"], "skim": Vector3.ZERO}))
	card(Vector4(-9.2, 9.2, -0.1, 3.6), -1.1, wear2("lane", "drift", -4, {"tint": look["mist"], "dense": look["mist_near"], "foot": 0.0, "tall": 3.1, "pace": 0.04, "big": 5.0, "sides": look["mist_sides"]}))
	if look["shaft"] > 0.0:
		card(Vector4(-11.0, 11.0, -0.05, 15.0), -0.55, in_shaft(wear2("beam", "beam", -3, {"strong": look["beam"]})))
	_lens()


func _hung() -> void:
	var grain: Texture2D = load("res://rooms/town/art/grain.webp") as Texture2D
	var c: Dictionary = look["cloth"]
	for n: String in GOWNS:
		var q: Array = GOWNS[n]
		var g: MeshInstance3D = put_mesh("gown_" + n, null)
		var b: AABB = g.mesh.get_aabb()
		g.material_override = in_shaft(wear2("gown_" + n, "cloth", 0, {"grain": grain, "gone": clampf(q[1] * look["gone"], 0.0, 0.85), "thin": q[2], "foot": b.position.y, "head": b.end.y, "air": look["air"]}.merged(c)))
		g.position.y = q[0]
	for n: String in ["box", "wheel", "cords"]:
		put_mesh(n, in_shaft(wear2(n, "metal", 0, look["metal"])))


func _lens() -> void:
	var l: CanvasLayer = CanvasLayer.new()
	l.layer = 0
	var r: ColorRect = ColorRect.new()
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = LENS
	m.set_shader_parameter("dark", look["corners"])
	m.set_shader_parameter("grain", look["grain"])
	m.set_shader_parameter("drain", look["drain"])
	m.set_shader_parameter("punch", look["punch"])
	r.material = m
	l.add_child(r)
	add_child(l)
