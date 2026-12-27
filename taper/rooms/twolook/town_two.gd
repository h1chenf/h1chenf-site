extends "res://rooms/town/town_room.gd"
## 开局小镇的另外两种画法：黑白片、一道光（用户 12-27 在“同一条街”上挑的）。模型、路、镜头全用 rooms/town/ 的，只换明暗和颜色。
## 街面的贴图是照着模型一路一路打光算出来的，天、谷、云、水面照见的东西各有一份；两种画法各自的数在 look 里。
## 沿街留了五盏灯，站在哪一盏跟前，一屏里就只有那一盏是亮的。

const Two: Dictionary[String, Shader] = {
	"paint": preload("res://rooms/twolook/paint.gdshader"), "far": preload("res://rooms/twolook/far.gdshader"), "floor": preload("res://rooms/twolook/floor.gdshader"),
	"halo": preload("res://rooms/twolook/halo.gdshader"), "rain2": preload("res://rooms/twolook/rain.gdshader"), "drift": preload("res://rooms/twolook/drift.gdshader"),
}
const LENS: Shader = preload("res://rooms/twolook/lens.gdshader")
const Cast: GDScript = preload("res://rooms/twolook/cast.gd")
## 灯：在哪（左右、高、往里），比别的强几倍。巷口的窗、桥上那张桌子、灯笼铺门口、路边的灯杆、崖边。隔得开，站在哪一盏跟前，一屏里就只有那一盏亮。
const LAMPS: Array[Vector4] = [Vector4(-5.03, 4.57, -1.42, 0.55), Vector4(18.56, 2.34, -1.14, 0.70), Vector4(29.83, 3.92, -1.85, 0.75), Vector4(43.90, 4.62, -2.62, 1.0), Vector4(60.30, 4.64, -2.60, 1.0)]
const FEET: Array[float] = [0.0, 1.35, 1.35, 2.35, -1.0]        ## 每盏灯脚下的地多高
const DESK: int = 1                               ## 桌上那盏是第几盏
const HALO: Vector2 = Vector2(17.0, 12.0)         ## 光晕那张卡多大

var home_dir: String = ""                         ## 这种画法的贴图放在哪
var look: Dictionary = {}                         ## 这种画法的数
var _casts: Dictionary = {}


func tex(n: String) -> Texture2D:
	return load(n if n.begins_with("res://") else home_dir + n + ".webp") as Texture2D


func lit(m: ShaderMaterial) -> ShaderMaterial:
	m.set_shader_parameter("lamps", LAMPS.size())
	m.set_shader_parameter("lamp_at", LAMPS)
	m.set_shader_parameter("lamp_col", look["lamp_col"])
	m.set_shader_parameter("breath", look["breath"])
	return m


func wear2(id: String, shader: String, order: int, set_: Dictionary) -> ShaderMaterial:
	var m: ShaderMaterial = paint(Two[shader])
	m.render_priority = order
	for k: String in set_:
		m.set_shader_parameter(k, set_[k])
	skin[id] = m
	return m


func _street() -> void:
	var front: Texture2D = tex("front")
	for n: String in ["front", "fore"]:
		put_mesh(n, lit(wear2(n, "paint", 0, {"scroll": front})))
	var grain: Texture2D = load("res://rooms/town/art/grain.webp") as Texture2D
	glass = {"plan": tex("plan"), "grain": grain, "strong": look["mirror"], "dark": look["ink"]}
	put_mesh("ground", lit(wear2("ground", "floor", -5, {"plan": tex("plan"), "scroll": front, "sky": tex("heaven"), "sky_box": SKY, "sky_z": SKY_Z, "sky_band": look["sky_band"], "shine": look["shine"], "streak": look["streak"]})))
	put_mesh("back", wear2("back", "far", -10, {"scroll": tex("back"), "fade": tex("back_fade")}))
	# 寨门右边那堵断墙前头少铺了一块地，墙脚底下漏得见后头的雾，拿一条暗的挡上
	var shade: ShaderMaterial = paint(preload("res://look/silhouette.gdshader"))
	shade.set_shader_parameter("tint", look["mist"] * 0.25)
	card(Vector4(39.3, 41.6, 1.7, 2.43), -3.62, shade)
	_lamps()
	_mist()


## 灯在雨雾里照亮的那一团。桌上那盏是小油灯，模型里没有，这儿摆一盏。
func _lamps() -> void:
	for i: int in LAMPS.size():
		var l: Vector4 = LAMPS[i]
		var z: float = minf(l.z + 0.34, -0.36)
		card(Vector4(l.x - HALO.x * 0.5, l.x + HALO.x * 0.5, l.y - HALO.y * 0.5, l.y + HALO.y * 0.5), z, lit(wear2("halo%d" % i, "halo", -3, {"only": float(i), "foot": FEET[i], "strong": look["halo"], "core": 0.0 if i == 0 else look["core"], "hot": look["hot"]})))
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = _oil_lamp()
	m.material_override = paint(preload("res://look/silhouette.gdshader"))
	m.position = Vector3(LAMPS[DESK].x, 2.075, LAMPS[DESK].z)
	add_child(m)


## 一盏小铜油灯：座、细脖子、浅碟。只是个黑影。
func _oil_lamp() -> ArrayMesh:
	var side: PackedVector2Array = [Vector2(0.055, 0.0), Vector2(0.058, 0.012), Vector2(0.022, 0.030), Vector2(0.012, 0.075), Vector2(0.016, 0.110), Vector2(0.012, 0.150), Vector2(0.030, 0.172), Vector2(0.066, 0.196), Vector2(0.070, 0.204), Vector2(0.0, 0.204)]
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in side.size() - 1:
		for k: int in 12:
			var a: float = TAU * k / 12.0
			var b: float = TAU * (k + 1) / 12.0
			var p: Array[Vector3] = []
			for q: Vector2 in [Vector2(i, a), Vector2(i + 1, a), Vector2(i + 1, b), Vector2(i, b)]:
				var s: Vector2 = side[int(q.x)]
				p.append(Vector3(s.x * cos(q.y), s.y, s.x * sin(q.y)))
			for v: int in [0, 1, 2, 0, 2, 3]:
				st.add_vertex(p[v])
	return st.commit()


## 人和屋之间慢慢飘的一层薄雾，照着路面的高低分三段铺。
func _mist() -> void:
	for i: int in ROAD.size():
		var r: Vector3 = ROAD[i]
		card(Vector4(r.x - 3.0, r.y + 3.0, r.z - 0.2, r.z + 3.6), -0.75, wear2("drift%d" % i, "drift", -4, {"tint": look["mist"], "dense": look["mist_dense"] * (1.6 if i == 0 else 1.0), "foot": r.z, "tall": 2.7, "base": 0.09, "pace": 0.045}))


func _far() -> void:
	_hang(card(SKY, SKY_Z, wear("sky", "card", -40, {"paint": tex("heaven")})))
	for i: int in CLOUDS.size():
		var from: Rect2 = CLOUDS[i][0]
		var at: Vector2 = CLOUDS[i][1]
		var half: Vector2 = CLOUDS[i][2] * 0.5
		_hang(card(Vector4(at.x - half.x, at.x + half.x, at.y - half.y, at.y + half.y), SKY_Z + 5.0 + i, wear("cloud%d" % i, "card", -36 + i,
			{"paint": tex("clouds"), "sail": 9.0, "strength": 0.86, "part": Vector4(from.position.x, from.position.y, from.size.x, from.size.y)})))
	card(Vector4(-60.0, 130.0, -9.0, 14.0), -150.0, wear("peaks", "card", -28, {"paint": tex("peaks")}))
	card(Vector4(-18.0, 98.0, -15.0, 9.0), -45.0, wear("valley", "card", -24, {"paint": tex("valley")}))
	card(Vector4(-24.0, 96.0, -14.0, 5.5), -26.0, wear("mist", "mist", -20, {"dense": look["valley_dense"], "low": look["valley_low"], "high": look["valley_high"], "pace": 0.022}))
	card(Vector4(-14.0, 90.0, -8.0, 22.0), -9.0, lit(wear2("rain_far", "rain2", -8, {"size": 0.85, "strong": look["rain"], "cold": look["rain_col"], "near_lamp": look["rain_lamp"]})))
	card(Vector4(-14.0, 90.0, -8.0, 18.0), 4.0, lit(wear2("rain_near", "rain2", 40, {"size": 1.5, "strong": look["rain"] * 0.8, "sparse": 0.80, "cold": look["rain_col"], "near_lamp": look["rain_lamp"] * 0.5})))
	_lens()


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


## 灯底下照得出影子：每个人只算离他最近的那盏。
func _process(delta: float) -> void:
	super(delta)
	if look["cast"] <= 0.0:
		return
	for n: Node3D in _people():
		if not _casts.has(n):
			_casts[n] = Cast.new(n.figure, -4, {"plan": tex("plan"), "lamps": LAMPS.size(), "lamp_at": LAMPS})
			add_child(_casts[n])
		var near: Vector4 = LAMPS[0]
		for l: Vector4 in LAMPS:
			if absf(l.x - n.position.x) < absf(near.x - n.position.x):
				near = l
		var y: float = floor_under(n.position)
		var gone: float = n.figure.faded if "faded" in n.figure else 0.0
		_casts[n].follow(near, maxf(y, -50.0), 0.0 if y == -INF else look["cast"] * (1.0 - gone), delta)
	for n: Variant in _casts.keys():
		if not is_instance_valid(n) or n not in _people():
			_casts[n].queue_free()
			_casts.erase(n)
