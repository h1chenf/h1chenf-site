extends Node2D
## 洇影通用的画面（12-17 批量）：照 oil/foes/foe.gd 现在的动作、第几帧、朝向、位置，把烘好的图集画到油画那层。
## 和濡墨鹤的 crane_view.gd 同一套画法：
##   本体：crane_figure.gdshader（墨剪影 + 干笔吃边 + 雾边、挨刀提亮、死后从上往下化墨）；
##   倒影：crane_reflect.gdshader；地上的墨：ink_stain.gdshader；
##   front 层（oil_room 加在主角和刀光后面）：飞溅的墨点 / 水花、金芒（能架的预警，docs/08 vfx_parry_gold）。

const ArtCache: GDScript = preload("res://art_cache.gd")
const INK: Color = Color(0.03, 0.031, 0.036)
const WATER: Color = Color(0.40, 0.41, 0.42)
const GOLD: Color = Color(1.0, 0.86, 0.44)

var foe: Node2D = null
var room: Node3D = null
var body: Sprite2D
var refl: Sprite2D
var stains: Node2D
var front: Node2D
var edge_eat: float = 1.6                   # 干笔吃边（贴图像素）：细肢体的怪调小，免得被吃瘦

var _ppm: float = 100.0
var _py: float = -1.0
var _clip: String = ""
var _parts: Array = []
var _stains: Array = []
var _glints: Array = []
var _pool: Dictionary = {}
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var ink: RefCounted = preload("res://feel/ink.gd").new()      # 12-22 新手感：顺着刀甩出去的墨丝


func _ready() -> void:
	_rng.seed = foe.get_instance_id() % 100000
	var noise: Texture2D = room.tex("brush_noise")
	refl = Sprite2D.new()
	refl.centered = false
	refl.region_enabled = true
	refl.flip_v = true
	var rm: ShaderMaterial = ShaderMaterial.new()
	rm.shader = preload("res://oil/shaders/crane_reflect.gdshader")
	rm.set_shader_parameter("noise_tex", noise)
	rm.set_shader_parameter("fade_px", 70.0)
	refl.material = rm
	add_child(refl)
	stains = Node2D.new()
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = preload("res://oil/shaders/ink_stain.gdshader")
	sm.set_shader_parameter("noise_tex", noise)
	stains.material = sm
	stains.draw.connect(_draw_stains)
	add_child(stains)
	body = Sprite2D.new()
	body.centered = false
	body.region_enabled = true
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://oil/shaders/crane_figure.gdshader")
	m.set_shader_parameter("noise_tex", noise)
	var tint: Array = foe.D.get("tint", [1.0, 1.0, 1.0])
	m.set_shader_parameter("tint", Vector3(tint[0], tint[1], tint[2]))
	m.set_shader_parameter("edge_range", float(foe.D.get("edge_px", 24)))
	m.set_shader_parameter("keep_shading", 0.30)
	m.set_shader_parameter("edge_eat", edge_eat)
	# 亮部留下来（封条 V 2.2–3.0、核光 6.5–8.0 按 08；鹤不用这个，压成三成）
	m.set_shader_parameter("bright_keep", float(foe.get("view_bright_keep")) if foe.get("view_bright_keep") != null else 0.85)
	m.set_shader_parameter("rim_px", 6.0)
	m.set_shader_parameter("rim_amount", 0.14)
	m.set_shader_parameter("noise_scale", 0.005)
	body.material = m
	add_child(body)
	front = Node2D.new()
	front.draw.connect(_draw_front)
	for c: String in foe.D.get("clips", {}):
		ArtCache.tex("oil/art/foes/%s/%s" % [foe.foe_name, c])


func _s(x: float, z: float) -> Vector2:
	return room.project(room.B(x, _py, z))


func layout(clip_y: float) -> void:
	_py = float(room.S["play_y"])
	_ppm = room._ppm
	stains.queue_redraw()
	front.queue_redraw()
	var visible_now: bool = foe.state != "gone" and not (foe.hidden_until_risen and foe.state == "wait")
	body.visible = visible_now
	refl.visible = visible_now
	if not visible_now:
		return
	if foe.clip != _clip:
		_clip = foe.clip
		var tx: Texture2D = ArtCache.tex("oil/art/foes/%s/%s" % [foe.foe_name, _clip])
		body.texture = tx
		refl.texture = tx
	var fr: Dictionary = foe.frame_data()
	if fr.is_empty():
		return
	var r: Array = fr["r"]
	var o: Array = fr["o"]
	var rect: Rect2 = Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
	var cs: float = _ppm / float(foe.D["px_per_m"])
	var sx: float = -float(foe.facing)
	var xm: float = (foe.position.x - foe.X0_PX) / foe.PX_PER_M - 9.4
	var root: Vector2 = _s(xm, 0.0) + Vector2(sin(room.clock * 75.0) * 0.03 * _ppm * foe.wobble, 0.0)
	# 12-22 新手感：砍中时左右颤（jolt）、被打歪、飞起来、翻倒（feel_pose：转多少、抬多高、绕哪儿转）
	var fp: Array = foe.feel_pose()
	root.x += float(foe.body.jolt) * _ppm
	var ang: float = float(fp[0])
	var up: Vector2 = Vector2(0.0, float(fp[1]) * _ppm)
	var piv: Vector2 = Vector2(0.0, float(fp[2]) * _ppm)
	body.region_rect = rect
	body.offset = Vector2(-float(o[0]), -float(o[1]))
	body.position = root - up - piv + piv.rotated(ang)
	body.rotation = ang
	body.scale = Vector2(cs * sx, cs)
	refl.region_rect = rect
	refl.offset = Vector2(-float(o[0]), -(rect.size.y - float(o[1])))
	refl.position = root + up + piv - piv.rotated(-ang)
	refl.rotation = -ang
	refl.scale = Vector2(cs * sx, cs)
	var m: ShaderMaterial = body.material
	m.set_shader_parameter("flash", clampf(foe.flash / 0.09, 0.0, 1.0))
	m.set_shader_parameter("boil", float(foe.frame / 3))
	m.set_shader_parameter("frame_org", rect.position + Vector2(float(o[0]), float(o[1])))
	m.set_shader_parameter("dissolve", foe.melt)
	m.set_shader_parameter("top_y", root.y - float(o[1]) * cs)
	m.set_shader_parameter("bot_y", root.y)
	var rmat: ShaderMaterial = refl.material
	rmat.set_shader_parameter("clip_y", clip_y)
	rmat.set_shader_parameter("strength", 0.40 * (1.0 - foe.melt))


func _process(delta: float) -> void:
	if foe == null:
		return
	for e: Dictionary in foe.fxq:
		_spawn(e)
	foe.fxq.clear()
	_dots(ink.tick(delta))
	for p: Dictionary in _parts:
		p["life"] -= delta
		p["vz"] -= 9.8 * delta
		p["x"] += p["vx"] * delta
		p["z"] += p["vz"] * delta
		if p["z"] <= 0.0:
			p["life"] = 0.0
			if p["ink"]:
				_stain(float(p["x"]), float(p["r"]) * 2.6, float(p["r"]) * 1.4, 0.8, 3.0)
	_parts = _parts.filter(func(p: Dictionary) -> bool: return float(p["life"]) > 0.0)
	for s: Dictionary in _stains:
		s["age"] += delta
	_stains = _stains.filter(func(s: Dictionary) -> bool: return float(s["age"]) < float(s["life"]))
	for g: Dictionary in _glints:
		g["age"] += delta
	_glints = _glints.filter(func(g: Dictionary) -> bool: return float(g["age"]) < 0.42)
	if foe.melt > 0.0:
		if _pool.is_empty():
			_pool = {"x": (foe.position.x - foe.X0_PX) / foe.PX_PER_M - 9.4, "w": float(foe.get("pool_w")) if foe.get("pool_w") != null else 0.8,
				"d": 0.4, "seed": _rng.randf(), "age": 0.0, "life": INF, "fade": 0.0, "a": 0.85, "grow": 0.0}
			_stains.append(_pool)
		_pool["grow"] = 0.25 + 0.75 * smoothstep(0.0, 1.0, foe.melt)


func _stain(x: float, w: float, d: float, a: float, life: float) -> void:
	_stains.append({"x": x, "w": w, "d": d, "seed": _rng.randf(), "age": 0.0, "life": life, "fade": minf(life * 0.6, 1.6), "a": a, "grow": 1.0})


func _burst(x: float, z: float, n: int, spd: float, ink: bool, dir: float = 0.0, up: float = 0.6, size: float = 0.018) -> void:
	for i: int in range(n):
		var a: float = _rng.randf_range(0.2, PI - 0.2)
		var v: float = _rng.randf_range(spd * 0.35, spd)
		_parts.append({"x": x, "z": z, "vx": cos(a) * v + dir * spd * 0.6, "vz": sin(a) * v * up + spd * 0.2,
			"life": _rng.randf_range(0.6, 1.2), "r": _rng.randf_range(size * 0.45, size * 1.3), "ink": ink})


func _spawn(e: Dictionary) -> void:
	var x: float = float(e["x"])
	var z: float = float(e["z"])
	var d: float = float(e["d"])
	match str(e["n"]):
		"glint":
			_glints.append({"x": x, "z": z, "age": 0.0})
		"hit":
			_burst(x, z, 8, 2.0, true, d * 0.8, 0.7, 0.016)
		"die":
			_burst(x, z, 16, 2.6, true, d * 0.5, 0.8, 0.02)
		"slice":
			_slice(e)                         # 12-22 新手感：墨顺着刀走的方向甩
		"thud":
			_burst(x, 0.02, 14, 2.2, false, 0.0, 0.7, 0.015)
			_burst(x, 0.05, 10, 2.0, true, 0.0, 0.6, 0.018)
			_stain(x, 0.45, 0.2, 0.85, 5.0)
		"land", "stamp":
			_burst(x, 0.02, 10, 1.6, false, 0.0, 0.6, 0.014)
		"slam":
			_burst(x, 0.02, 16, 2.6, true, 0.0, 0.8, 0.02)
			_stain(x, 0.5, 0.22, 0.9, 5.0)
		"splash":
			_burst(x, 0.02, 12, 1.8, false, d, 0.7, 0.015)
		"burst":
			_burst(x, maxf(z, 0.05), 22, 3.0, true, 0.0, 0.9, 0.02)
			_stain(x, 0.7, 0.32, 0.85, 5.0)
		"spit":
			_burst(x, z, 10, 2.6, true, d, 0.5, 0.016)
		"drip":
			_burst(x, z, 4, 0.6, true, 0.0, 0.3, 0.014)
		"sweep":
			_stain(x, 0.3, 0.1, 0.8, 2.6)
			_burst(x, 0.02, 8, 1.6, false, d, 0.5, 0.014)


## 12-22 新手感：一刀甩出去的墨（feel/ink.gd）。p = 1 轻刀、2 重刀、3 砍死；(vx, vz) 是刀走的方向。
func _slice(e: Dictionary) -> void:
	_dots(ink.throw(Vector2(float(e["x"]), float(e["z"])), Vector2(float(e["vx"]), float(e["vz"])), int(e["p"])))
	if int(e["p"]) >= 2:                  # 重刀：地上再甩一道
		for i: int in range(3 if int(e["p"]) == 2 else 5):
			_stain(float(e["x"]) + signf(float(e["vx"])) * (0.4 + 0.42 * i + _rng.randf_range(-0.1, 0.1)), 0.24 - 0.03 * i, 0.07, 0.8, 4.0)


func _dots(list: Array) -> void:
	for q: Array in list:
		_parts.append({"x": q[0].x, "z": maxf(q[0].y, 0.02), "vx": q[1].x, "vz": q[1].y, "life": q[3], "r": q[2], "ink": true})


func _draw_stains() -> void:
	for s: Dictionary in _stains:
		var x: float = float(s["x"])
		var w: float = float(s["w"])
		var dd: float = float(s["d"])
		var a: float = float(s["a"])
		var left: float = float(s["life"]) - float(s["age"])
		if float(s["fade"]) > 0.0:
			a *= clampf(left / float(s["fade"]), 0.0, 1.0)
		if a <= 0.0:
			continue
		var pts: PackedVector2Array = PackedVector2Array([
			room.project(room.B(x - w, _py - dd, 0.0)), room.project(room.B(x + w, _py - dd, 0.0)),
			room.project(room.B(x + w, _py + dd, 0.0)), room.project(room.B(x - w, _py + dd, 0.0))])
		var c: Color = Color(float(s["seed"]), float(s["grow"]), 0.0, a)
		stains.draw_polygon(pts, PackedColorArray([c, c, c, c]),
			PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]))


func _bead(p: Vector2, v: Vector2, r: float, col: Color) -> void:
	var sp: float = v.length()
	if sp < 1.0 or r < 1.4:
		front.draw_circle(p, maxf(r, 0.7), col)
		return
	var f: Vector2 = v / sp
	var n: Vector2 = f.orthogonal()
	var tail: float = clampf(sp * 0.022, r * 1.5, r * 7.0)
	var pts: PackedVector2Array = PackedVector2Array()
	for k: int in range(9):
		var a: float = -PI * 0.5 + PI * float(k) / 8.0
		pts.append(p + (f * cos(a) + n * sin(a)) * r)
	pts.append(p - f * (tail * 0.3) + n * (r * 0.5))
	pts.append(p - f * tail)
	pts.append(p - f * (tail * 0.3) - n * (r * 0.5))
	front.draw_colored_polygon(pts, col)


func _draw_front() -> void:
	if foe.has_method("draw_extra"):
		foe.call("draw_extra", self)          # 子类自己画的东西（飞出去的墨弹、绷直的缆绳……），用 _s / _bead / front 画
	ink.draw(front, func(q: Vector2) -> Vector2: return _s(q.x, q.y), _ppm, Color(INK, 0.95))
	for p: Dictionary in _parts:
		var col: Color = INK if p["ink"] else WATER
		col.a = 0.95 if p["ink"] else 0.6
		var r: float = maxf(float(p["r"]) * _ppm, 0.8) * clampf(float(p["life"]) / 0.15, 0.3, 1.0)
		_bead(_s(float(p["x"]), float(p["z"])), Vector2(float(p["vx"]), -float(p["vz"])) * _ppm, r, col)
	for g: Dictionary in _glints:
		var k: float = float(g["age"]) / 0.42
		var e: float = sin(clampf(k, 0.0, 1.0) * PI)
		var c4: Color = GOLD
		c4.a = clampf(e * 1.3, 0.0, 1.0)
		var p4: Vector2 = _s(float(g["x"]), float(g["z"]))
		var L: float = (0.10 + 0.22 * e) * _ppm
		var w: float = maxf(0.012 * _ppm, 1.2)
		front.draw_colored_polygon(PackedVector2Array([p4 + Vector2(-L, 0), p4 + Vector2(0, -w), p4 + Vector2(L, 0), p4 + Vector2(0, w)]), c4)
		front.draw_colored_polygon(PackedVector2Array([p4 + Vector2(0, -L * 0.7), p4 + Vector2(w, 0), p4 + Vector2(0, L * 0.7), p4 + Vector2(-w, 0)]), c4)
		front.draw_circle(p4, w * 1.6, c4)
