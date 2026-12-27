extends "res://rooms/room.gd"
## 送行驿门口那条街：同一条街、同一个人、同一只倾担，三套画法，按 1、2、3 当场换。
## 近处（屋、街、车、树、崖）是真的模型，颜色是画好的长卷贴回去的，见 near.gdshader；远处（山、烛塔、谷里的屋）一层一张卡；
## 雾、水、灯、倒影、树和灯笼的晃是现算的。三套只换画和下面 LOOKS 里的数，模型、碰撞、打法是同一份。

const ART: String = "res://rooms/street/art/"
const Mirror: GDScript = preload("res://rooms/street/mirror.gd")
const Qingdan: GDScript = preload("res://foes/qingdan/qingdan.gd")
const FIGURE: Shader = preload("res://rooms/street/figure.gdshader")
const SHADERS: Dictionary[String, Shader] = {
	"near": preload("res://rooms/street/near.gdshader"), "sky": preload("res://rooms/street/sky.gdshader"), "card": preload("res://rooms/street/card.gdshader"),
	"water": preload("res://rooms/street/water.gdshader"), "glow": preload("res://rooms/street/glow.gdshader"), "wisp": preload("res://rooms/street/wisp.gdshader"),
	"lens": preload("res://rooms/street/lens.gdshader"), "edge": preload("res://rooms/street/edge.gdshader"),
}
## 远处那几张卡的底稿是从“平时”那个镜头站在街当中拍的：镜头离人多远、多高，左右、上下看到多斜（正切）。
const EYE: Vector2 = Vector2(29.729207, 3.736757)
const SLANT: Vector4 = Vector4(-0.40, 0.40, -0.26, 0.215)
## 从远到近：名字、离镜头多远（米）、第几个画。太远的按比例缩到跟前摆，看着一样大、走起来错开得也一样。
const FAR: Array[Array] = [["hills3", 3190.0, -48], ["tower", 2290.0, -46], ["hills2", 1490.0, -44], ["hills1", 610.0, -42], ["town", 320.0, -40],
	["row3", 132.0, -38], ["row2", 109.0, -36], ["row1", 84.0, -34], ["row0", 62.0, -32]]
const REACH: float = 370.0           ## 卡最远摆到这儿，镜头只看得到 400 米
const BOAT: Array[float] = [0.410816, 0.496327, 0.860777, 0.906497]          ## 船在那张底稿上的左、右、上、下
const BOAT_AWAY: float = 88.9
const LAMP: Vector3 = Vector3(-5.80, 1.84, -1.0)
const LAMP_HOOK: float = 2.27        ## 门口那盏灯挂在多高
const STEPS: Array[Vector2] = [Vector2(6.0, 0.0), Vector2(8.3, 1.5)]      ## 石阶按坡走
const FOE_AT: float = 1.4            ## 倾担站在哪，脚能到的左右两头
const FOE_ROOM: Vector2 = Vector2(-4.2, 4.2)

const LOOKS: Array[Dictionary] = [
	{
		"id": "line", "name": "勾线剪影",
		"near": {"haze": Vector3(7.0, 6.0, 0.0), "low": Vector4(-0.6, 5.2, 3.2, 0.16), "mid_x": Vector3(-7.2, -4.2, 0.4), "wall": Vector4(0.25, 1.3, 3.0, 0.12), "wall_else": 0.6, "yard": Vector2(0.16, 6.0), "mist": Color(0.545, 0.570, 0.605), "lost": Color(0.470, 0.495, 0.525), "pool": Vector4(1.0, 1.0, 1.0, 0.0)},
		"sky": {"cloud": 0.11, "grain": Vector2(0.55, 1.5), "band": 0.9},
		"card": {"flow": 0.22},
		"water": {"near_col": Color(0.330, 0.350, 0.378), "far_col": Color(0.425, 0.447, 0.478), "rip": 0.045, "dark": Color(0.235, 0.252, 0.275), "boat": Vector4(0.0, 0.0, 0.0, 0.55)},
		"wisp": {"dense": 0.26, "mist": Color(0.560, 0.585, 0.620)},
		"glow": {"halo": Vector3(0.42, 0.17, 0.055)}, "lens": {"edge": 0.62, "from_to": Vector2(0.40, 1.02), "grit": 0.022},
		"hero": {"tint": Color(0.043, 0.049, 0.056)}, "mirror": {"dark": Color(0.095, 0.105, 0.120), "shine": Color(0.47, 0.42, 0.34), "strong": 0.95},
		"foe": {"tint": Color(0.078, 0.086, 0.098), "pale": 0.0, "sky": Color(0, 0, 0), "lamp_k": 0.0, "paper": Color(0.98, 0.89, 0.68), "rim": Color(0.88, 0.68, 0.42), "paper_off": Color(0.15, 0.16, 0.175),
			"bleed": [[0.008, 0.55], [0.020, 0.26], [0.042, 0.09]], "bleed_look": {"stain": Color(0.115, 0.125, 0.140)}},
		"foe_glow": {"halo": Vector3(0.30, 0.060, 0.010)}, "foe_lamp": 0.30,
		"edge": {"thick": 2.8, "ink": Color(0.085, 0.094, 0.107), "mist": Color(0.40, 0.42, 0.45)},
	},
	{
		"id": "fog", "name": "雾里三维",
		"near": {"haze": Vector3(-3.0, 71.0, 0.0), "low": Vector4(-0.6, 6.5, 3.0, 0.14), "mid_x": Vector3(-7.2, -4.2, 0.6), "wall": Vector4(0.4, 2.7, 4.6, 0.10), "wall_else": 0.25, "yard": Vector2(0.25, 6.5), "mist": Color(0.62, 0.62, 0.62), "lost": Color(0.58, 0.58, 0.58), "pool": Vector4(0.84, 0.84, 0.84, 0.95)},
		"sky": {"cloud": 0.10, "grain": Vector2(0.6, 1.3), "band": 0.7},
		"card": {"flow": 0.22},
		"water": {"near_col": Color(0.49, 0.49, 0.49), "far_col": Color(0.57, 0.57, 0.57), "rip": 0.05, "dark": Color(0.36, 0.36, 0.36), "boat": Vector4(0.0, 0.0, 0.0, 0.5)},
		"wisp": {"dense": 0.24, "mist": Color(0.70, 0.70, 0.70)},
		"glow": {"halo": Vector3(0.30, 0.10, 0.030), "behind": 0.30}, "lens": {"edge": 0.55, "from_to": Vector2(0.45, 1.05), "grit": 0.045},
		"hero": {"tint": Color(0.055, 0.055, 0.055)}, "mirror": {"dark": Color(0.13, 0.13, 0.13), "shine": Color(0.84, 0.74, 0.60), "strong": 0.9},
		"foe": {"tint": Color(0.070, 0.070, 0.070), "pale": 0.055, "sky": Color(0.030, 0.030, 0.030), "lamp_k": 0.10, "paper": Color(0.90, 0.80, 0.66), "rim": Color(0.74, 0.62, 0.48), "paper_off": Color(0.17, 0.17, 0.17)},
		"foe_glow": {"halo": Vector3(0.22, 0.045, 0.006), "behind": 0.35}, "foe_lamp": 0.22,
	},
	{
		"id": "real", "name": "写实三维",
		"near": {"haze": Vector3(3.0, 45.0, 0.0), "low": Vector4(0.0, 6.5, 2.4, 0.08), "mid_x": Vector3(-7.2, -4.2, 0.6), "wall": Vector4(0.4, 2.7, 4.6, 0.08), "wall_else": 0.0, "yard": Vector2(0.0, 6.0), "mist": Color(0.48, 0.52, 0.545), "lost": Color(0.42, 0.46, 0.485), "pool": Vector4(0.74, 0.74, 0.755, 0.95)},
		"sky": {"cloud": 0.10, "grain": Vector2(0.5, 1.4), "band": 0.6},
		"card": {"flow": 0.18},
		"water": {"near_col": Color(0.445, 0.475, 0.505), "far_col": Color(0.515, 0.550, 0.585), "rip": 0.04, "dark": Color(0.23, 0.25, 0.27), "boat": Vector4(0.0, 0.0, 0.0, 0.5)},
		"wisp": {"dense": 0.18, "mist": Color(0.47, 0.51, 0.54)},
		"glow": {"halo": Vector3(0.24, 0.060, 0.012), "behind": 0.11}, "lens": {"edge": 0.34, "from_to": Vector2(0.45, 1.05), "grit": 0.030},
		"hero": {"tint": Color(0.038, 0.040, 0.044), "sky": Color(0.030, 0.036, 0.044), "lamp": 0.34}, "mirror": {"dark": Color(0.060, 0.066, 0.075), "shine": Color(0.98, 0.90, 0.70), "strong": 0.95},
		"foe": {"tint": Color(0.040, 0.043, 0.048), "pale": 0.045, "sky": Color(0.042, 0.050, 0.060), "lamp_k": 0.34, "paper": Color(1.0, 0.95, 0.80), "rim": Color(0.95, 0.78, 0.52), "paper_off": Color(0.17, 0.18, 0.19)},
		"foe_glow": {"halo": Vector3(0.26, 0.050, 0.008), "behind": 0.20}, "foe_lamp": 0.24,
	},
]

var skin: Dictionary[String, ShaderMaterial] = {}
var _pics: Dictionary[String, Texture2D] = {}   # 三套的图进门就全读好，按键换画法才不卡
var _cards: Array[Array] = []        # [那张卡, 离镜头多远]，0 是天：永远在最后头
var _mirrors: Dictionary = {}
var _foe_glow: MeshInstance3D
var _hero: Node3D
var _hero_was: Shader


func _init() -> void:
	title = "送行驿门口（三套画法）"
	left = -14.5
	right = 14.5
	spawn = Vector2(-4.4, 0.0)
	sights = [Rect2(10.8, 1.2, 4.0, 4.0)]


func build() -> void:
	solid(Rect2(-17.0, -8.0, 23.0, 8.0))
	rise(STEPS[0], STEPS[1], 17.0)
	solid(Rect2(-17.0, 0.0, 2.6, 24.0))
	solid(Rect2(14.4, 1.5, 2.6, 24.0))
	_near()
	_far()
	for l: Dictionary in LOOKS:
		for k: String in ["front", "from_left", "from_right", "plain", "sky", "boat"] + FAR.map(func(f: Array) -> String: return f[0]):
			_pic("%s_%s" % [l["id"], k])
	_hero = get_tree().get_first_node_in_group("cam").target
	_hero_was = _hero.figure.ink.shader
	_hero.figure.ink.shader = FIGURE
	relook(look)


func populate() -> void:
	var foe: Node3D = Qingdan.new()
	foe.left = FOE_ROOM.x
	foe.right = FOE_ROOM.y
	put(foe, Vector2(FOE_AT, 0.0))
	_dress_foe(foe)


func _exit_tree() -> void:
	if _hero != null and is_instance_valid(_hero):
		_hero.figure.ink.shader = _hero_was


func dress_solid(_b: StaticBody3D, _r: Rect2, _z_back: float, _z_front: float) -> void:
	pass


# ---------------- 搭 ----------------

func _skin(id: String, shader: String, order: int) -> ShaderMaterial:
	var m: ShaderMaterial = paint(SHADERS[shader])
	m.render_priority = order
	if shader in ["near", "sky", "card", "water", "wisp", "edge"]:
		m.set_shader_parameter("noise", _pic("noise"))
	skin[id] = m
	return m


func _pic(n: String) -> Texture2D:
	if not _pics.has(n):
		_pics[n] = load(ART + n + ".webp") as Texture2D
	return _pics[n]


func _quad(m: ShaderMaterial, wide: float, high: float, at: Vector3) -> MeshInstance3D:
	var i: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(wide, high)
	i.mesh = q
	i.material_override = m
	i.position = at
	i.extra_cull_margin = 200.0
	add_child(i)
	return i


func _near() -> void:
	var i: MeshInstance3D = MeshInstance3D.new()
	i.mesh = load(ART + "near.res") as Mesh
	i.material_override = _skin("near", "near", 0)
	skin["near"].set_shader_parameter("wet", _pic("wet"))
	i.extra_cull_margin = 4.0
	add_child(i)
	_skin("edge", "edge", 0)
	_quad(_skin("lamp", "glow", -10), 6.4, 6.4, LAMP + Vector3(0.0, 0.0, 0.30))
	skin["lamp"].set_shader_parameter("hang", Vector4(LAMP.x, LAMP_HOOK, LAMP.z, 1.0))
	_foe_glow = _quad(_skin("foe_lamp", "glow", -9), 6.4, 6.4, Vector3.ZERO)       # 倾担提的那盏，跟着它走，光在它身后
	skin["foe_lamp"].set_shader_parameter("shade", Vector2.ZERO)
	skin["foe_lamp"].set_shader_parameter("ahead", -0.30)
	var lens: MeshInstance3D = _quad(_skin("lens", "lens", 100), 1.0, 1.0, Vector3.ZERO)
	lens.extra_cull_margin = 16000.0
	# 屋后头、桥底下慢慢飘的两片
	_quad(_skin("wisp_mid", "wisp", -28), 46.0, 9.0, Vector3(0.0, 2.6, -8.2))
	_quad(_skin("wisp_far", "wisp", -33), 90.0, 15.0, Vector3(0.0, -1.5, -52.0))


func _far() -> void:
	_cards.append([_quad(_skin("sky", "sky", -50), 1.0, 1.0, Vector3.ZERO), 0.0])
	for f: Array in FAR:
		_cards.append([_quad(_skin(f[0], "card", f[2]), 1.0, 1.0, Vector3.ZERO), f[1]])
	# 河：平平的一片，从拱洞里看下去；船停在上头
	var w: MeshInstance3D = _quad(_skin("water", "water", -30), 130.0, 95.0, Vector3(0.0, -15.0, -78.0))
	w.rotation.x = -PI * 0.5
	var b: Array = BOAT
	var c: Vector2 = Vector2((b[0] + b[1]) * 0.5, (b[2] + b[3]) * 0.5)
	var half: Vector2 = Vector2(b[1] - b[0], b[3] - b[2])
	var span: Vector2 = Vector2(SLANT.y - SLANT.x, SLANT.w - SLANT.z)
	_quad(_skin("boat", "card", -29), half.x * span.x * BOAT_AWAY, half.y * span.y * BOAT_AWAY,
		Vector3((SLANT.x + c.x * span.x) * BOAT_AWAY, EYE.y + (SLANT.w - c.y * span.y) * BOAT_AWAY, EYE.x - BOAT_AWAY))


# ---------------- 换画法 ----------------

func relook(i: int) -> void:
	look = i
	var l: Dictionary = LOOKS[i]
	var id: String = l["id"]
	for k: String in ["front", "from_left", "from_right"]:
		skin["near"].set_shader_parameter(k, _pic("%s_%s" % [id, k]))
	skin["near"].set_shader_parameter("plain", _pic(id + "_plain"))
	for k: String in ["near", "sky"]:
		skin[k].set_shader_parameter("sky", _pic(id + "_sky"))
	for f: Array in FAR + [["boat"]]:
		skin[f[0]].set_shader_parameter("paint", _pic("%s_%s" % [id, f[0]]))
		_set_all(skin[f[0]], l["card"] if f[0] != "boat" else {})
	for k: String in ["near", "sky", "water", "lens"]:
		_set_all(skin[k], l[k])
	skin["near"].next_pass = skin["edge"] if l.has("edge") else null
	_set_all(skin["edge"], l.get("edge", {}))
	var water: Vector4 = l["water"]["boat"]
	skin["water"].set_shader_parameter("boat", Vector4(_boat_x(), BOAT_AWAY - EYE.x, 2.75, water.w))
	_set_all(skin["lamp"], l["glow"])
	_set_all(skin["foe_lamp"], l["foe_glow"])
	for k: String in ["wisp_mid", "wisp_far"]:
		_set_all(skin[k], l["wisp"])
	skin["wisp_mid"].set_shader_parameter("dense", float(l["wisp"]["dense"]) * 0.7)
	_dress(_hero.figure.ink, l["hero"])
	for n: Variant in _mirrors:
		_mirrors[n].wear(l["mirror"])
	for foe: Node in get_tree().get_nodes_in_group("foe"):
		_dress_foe(foe)


func _boat_x() -> float:
	return (SLANT.x + (BOAT[0] + BOAT[1]) * 0.5 * (SLANT.y - SLANT.x)) * BOAT_AWAY


func _set_all(m: ShaderMaterial, d: Dictionary) -> void:
	for k: String in d:
		m.set_shader_parameter(k, d[k])


func _dress(m: ShaderMaterial, d: Dictionary) -> void:
	m.set_shader_parameter("tint", d["tint"])
	m.set_shader_parameter("sky", d.get("sky", Color(0, 0, 0)))
	m.set_shader_parameter("lamp", Vector4(LAMP.x, LAMP.y - 0.2, LAMP.z, float(d.get("lamp", 0.0))))


func _dress_foe(foe: Node3D) -> void:
	if "figure" in foe and foe.figure.has_method("wear"):
		var d: Dictionary = LOOKS[look]["foe"].duplicate(true)
		d["lamp"] = Vector4(LAMP.x, LAMP.y - 0.2, LAMP.z, float(d["lamp_k"]))
		d.erase("lamp_k")
		if d.has("bleed_look"):
			d["bleed_look"]["noise"] = _pic("noise")
		foe.figure.wear(d)


func looks() -> PackedStringArray:
	return LOOKS.map(func(l: Dictionary) -> String: return l["name"])


# ---------------- 每一帧 ----------------

func _process(_delta: float) -> void:
	var c: Camera3D = get_viewport().get_camera_3d()
	if c == null:
		return
	var eye: Vector3 = c.global_position
	var span: Vector2 = Vector2(SLANT.y - SLANT.x, SLANT.w - SLANT.z)
	var up: float = (SLANT.z + SLANT.w) * 0.5
	for card: Array in _cards:
		var away: float = card[1]
		var at: Vector3
		var s: float = 1.0
		if away <= 0.0:
			away = REACH + 10.0
			at = eye + Vector3(0.0, up * away, -away)
		else:
			at = Vector3(0.0, EYE.y + up * away, EYE.x - away)
			s = minf(1.0, REACH / (eye.z - at.z))
			at = eye + (at - eye) * s
		card[0].position = at
		card[0].scale = Vector3(span.x * away * s, span.y * away * s, 1.0)
	_reflect()
	_lantern()


## 地里头照得出人：主角和敌人各配一份倒影，敌人换新的，倒影跟着换。
func _reflect() -> void:
	var people: Array[Node3D] = [_hero]
	for n: Node in get_tree().get_nodes_in_group("foe"):
		if "figure" in n and not n.is_queued_for_deletion():
			people.append(n)
	for n: Node3D in people:
		if not _mirrors.has(n):
			_mirrors[n] = Mirror.new(n.figure, -5, {"wet": _pic("wet"), "noise": _pic("noise")})
			_mirrors[n].wear(LOOKS[look]["mirror"])
			add_child(_mirrors[n])
		var y: float = floor_under(n.position)
		_mirrors[n].visible = y > -INF
		if y > -INF:
			_mirrors[n].follow(y, n.figure.faded if "faded" in n.figure else 0.0)
	for n: Variant in _mirrors.keys():
		if not is_instance_valid(n) or n not in people:
			_mirrors[n].queue_free()
			_mirrors.erase(n)


## 这个人脚下那块平地有多高；石阶上没有平地，照不出来，给 -INF。
func floor_under(p: Vector3) -> float:
	var best: float = -INF
	for r: Rect2 in solids:
		if p.x >= r.position.x and p.x <= r.end.x and r.end.y <= p.y + 0.12:
			best = maxf(best, r.end.y)
	return best


## 倾担提的那盏灯：照亮脚边的地，自己外头一小圈光。
func _lantern() -> void:
	var l: Vector4 = Vector4.ZERO
	for n: Node in get_tree().get_nodes_in_group("foe"):
		if "figure" in n and n.figure.has_method("lantern"):
			l = n.figure.lantern()
	_foe_glow.visible = l.w > 0.01
	_foe_glow.position = Vector3(l.x, l.y, l.z - 0.30)
	skin["foe_lamp"].set_shader_parameter("strong", l.w)
	skin["near"].set_shader_parameter("lamp", Vector4(l.x, l.y, l.z, l.w * float(LOOKS[look]["foe_lamp"])))
