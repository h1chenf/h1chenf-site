extends Node2D
## 濡墨鹤的画面（12-17）：照 oil/crane.gd 现在的动作、第几帧、朝向、位置，把烘好的图集画到油画那层。
##   本体：crane_figure.gdshader（墨剪影 + 干笔吃边 + 雾边，和原来那张静止的鹤同一套参数）；挨刀提亮一下；
##         檐口线以上不画（悬针倒挂时身子藏进檐影，只垂下颈和喙）；死后从上往下化成墨，脚下洇开一摊。
##   倒影：crane_reflect.gdshader（同主角的 hero_reflect.gdshader，只是透明度要从图集的编码里拆出来）。
##   地上的墨：ink_stain.gdshader（贴地的四边形，边是笔触噪声，不是正圆）：滴墨落点、急啄扎地、落墨炸开、拖笔的墨痕、死后那一摊。
##   飞起来的墨点、水花：一粒粒带拖尾的墨珠（顺着速度拉长），落地变成小墨渍。
##   金芒（点墨出手前喙尖一点，能架的预警，docs/08 vfx_parry_gold）、斩颈刀光（一道月牙，vfx_blade_edge）。
## 层次：倒影 → 地上的墨 → 鹤 →（oil_room 里接着画黑雨线、主角、刀光、火花）→ front（墨点、金芒、刀光、悬针滴墨）。
## oil_room.gd 每帧调 layout()；位置都按油画米（x 横、z 高）算，经 oil_room 的 project 投到屏幕。

const ArtCache: GDScript = preload("res://art_cache.gd")
const INK: Color = Color(0.03, 0.031, 0.036)
const WATER: Color = Color(0.40, 0.41, 0.42)       # 水花：比雾色略暗的灰（湿石台上溅起来的雨水）
const GOLD: Color = Color(1.0, 0.86, 0.44)         # docs/08 vfx_parry_gold：只给能架的预警
const BLADE: Color = Color(0.88, 0.87, 0.82)       # docs/08 vfx_blade_edge：处决斩线
const POOL_W: float = 1.5                          # 死后那一摊墨最宽（半宽，米）

var crane: Node2D = null                    # oil/crane.gd
var room: Node3D = null                     # oil/oil_room.gd（投影、镜头）
var body: Sprite2D
var refl: Sprite2D
var stains: Node2D                          # 地上的墨（ink_stain.gdshader）
var front: Node2D                           # oil_room 把它加在主角和刀光后面

var _ppm: float = 100.0
var _py: float = -1.0
var _clip: String = ""
var _parts: Array = []                      # 墨点 / 水花 {x z vx vz life r ink}
var _stains: Array = []                     # 地上的墨 {x w d seed age life fade a grow}
var _drops: Array = []                      # 悬针滴下的墨 {x z vz}
var _glints: Array = []                     # {x z age}
var _cuts: Array = []                       # {x z d age}
var _trail_on: bool = false
var _trail_last: float = 0.0
var _pool: Dictionary = {}                  # 死后那一摊
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var ink: RefCounted = preload("res://feel/ink.gd").new()      # 12-22 新手感：顺着刀甩出去的墨丝


func _ready() -> void:
	_rng.seed = 4217
	var noise: Texture2D = room.tex("brush_noise")
	refl = Sprite2D.new()
	refl.centered = false
	refl.region_enabled = true
	refl.flip_v = true
	var rm: ShaderMaterial = ShaderMaterial.new()
	rm.shader = preload("res://oil/shaders/crane_reflect.gdshader")
	rm.set_shader_parameter("noise_tex", noise)
	rm.set_shader_parameter("fade_px", 80.0)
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
	var tint: Array = crane.D.get("tint", [1.0, 1.0, 1.0])
	m.set_shader_parameter("tint", Vector3(tint[0], tint[1], tint[2]))
	m.set_shader_parameter("edge_range", float(crane.D.get("edge_px", 24)))
	m.set_shader_parameter("keep_shading", 0.30)
	# 鹤的腿只有 6–8px 粗，吃 3px 会瘦一半（同原来那张）；12-18 起图集打包时已经过笔锋化（inkify：飞白、毛边、拖笔淡墨），
	# 边不用再吃，吃了淡墨会被吃没
	m.set_shader_parameter("edge_eat", 0.0 if bool(crane.D.get("ink", false)) else 1.0)
	m.set_shader_parameter("rim_px", 6.0)
	m.set_shader_parameter("rim_amount", 0.14)
	m.set_shader_parameter("noise_scale", 0.005)
	body.material = m
	add_child(body)
	front = Node2D.new()
	front.draw.connect(_draw_front)


## 油画米 → 屏幕
func _s(x: float, z: float) -> Vector2:
	return room.project(room.B(x, _py, z))


func layout(clip_y: float) -> void:
	_py = float(room.S["play_y"])
	_ppm = room._ppm
	stains.queue_redraw()
	front.queue_redraw()
	var visible_now: bool = crane.state != "gone"
	body.visible = visible_now
	refl.visible = visible_now
	if not visible_now:
		return
	if crane.clip != _clip:
		_clip = crane.clip
		var tx: Texture2D = ArtCache.tex("oil/art/crane/" + _clip)
		body.texture = tx
		refl.texture = tx
	var fr: Dictionary = crane.frame_data()
	if fr.is_empty():
		return
	var r: Array = fr["r"]
	var o: Array = fr["o"]
	var rect: Rect2 = Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
	var cs: float = _ppm / float(crane.D["px_per_m"])
	var sx: float = -float(crane.facing)
	var root: Vector2 = _s(crane.oil_x(), 0.0) + Vector2(sin(room.clock * 75.0) * 0.03 * _ppm * crane.wobble, 0.0)     # 挨刀抖一下
	root.x += float(crane.body.jolt) * _ppm      # 12-22 新手感：停顿里左右颤、被打歪
	body.rotation = float(crane.body.lean)
	refl.rotation = -float(crane.body.lean)
	body.region_rect = rect
	body.offset = Vector2(-float(o[0]), -float(o[1]))
	body.position = root
	body.scale = Vector2(cs * sx, cs)
	refl.region_rect = rect
	refl.offset = Vector2(-float(o[0]), -(rect.size.y - float(o[1])))
	refl.position = root
	refl.scale = Vector2(cs * sx, cs)
	var m: ShaderMaterial = body.material
	m.set_shader_parameter("flash", clampf(crane.flash / 0.09, 0.0, 1.0))
	m.set_shader_parameter("cut_y", _s(crane.oil_x(), float(crane.D.get("eave_z", 3.7))).y)
	m.set_shader_parameter("boil", float(crane.frame / 3))
	m.set_shader_parameter("frame_org", rect.position + Vector2(float(o[0]), float(o[1])))
	m.set_shader_parameter("dissolve", crane.melt)
	m.set_shader_parameter("top_y", root.y - float(o[1]) * cs)
	m.set_shader_parameter("bot_y", root.y)
	var rmat: ShaderMaterial = refl.material
	rmat.set_shader_parameter("clip_y", clip_y)
	rmat.set_shader_parameter("strength", 0.42 * (1.0 - crane.melt))


# ---------------- 特效 ----------------

func _process(delta: float) -> void:
	if crane == null:
		return
	for e: Dictionary in crane.fxq:
		_spawn(e)
	crane.fxq.clear()
	_dots(ink.tick(delta))
	# 拖笔：喙尖贴地划过的地方一段段留下墨痕（每走 0.12 米一块拉长的墨渍）
	if _trail_on:
		var tx: float = crane.kp("tip").x
		if absf(tx - _trail_last) > 0.12:
			_stain(tx, 0.16, 0.05, 0.75, 2.6)
			_trail_last = tx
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
	for c: Dictionary in _cuts:
		c["age"] += delta
	_cuts = _cuts.filter(func(c: Dictionary) -> bool: return float(c["age"]) < 0.4)
	for d: Dictionary in _drops:
		d["vz"] -= 9.8 * delta
		d["z"] += d["vz"] * delta
		if d["z"] <= 0.0:
			_burst(float(d["x"]), 0.02, 6, 1.2, true, 0.0, 0.5, 0.012)
			_stain(float(d["x"]), 0.16, 0.08, 0.9, 2.4)
	_drops = _drops.filter(func(d: Dictionary) -> bool: return float(d["z"]) > 0.0)
	# 死后那一摊：跟着化墨慢慢洇开，人走了也留在石台上
	if crane.melt > 0.0:
		if _pool.is_empty():
			var cx: float = crane.oil_x()
			if not crane.frame_data().is_empty():
				# 塌下去的身子在哪，墨就在哪洇开：髋、喙尖、前脚的中间
				cx = (crane.kp("hips").x * 2.0 + crane.kp("tip").x + crane.kp("ankF").x) / 4.0
			_pool = {"x": cx, "w": POOL_W, "d": 0.55, "seed": _rng.randf(), "age": 0.0, "life": INF, "fade": 0.0, "a": 0.85, "grow": 0.0}
			_stains.append(_pool)
		_pool["grow"] = 0.25 + 0.75 * smoothstep(0.0, 1.0, crane.melt)


func _stain(x: float, w: float, d: float, a: float, life: float) -> void:
	_stains.append({"x": x, "w": w, "d": d, "seed": _rng.randf(), "age": 0.0, "life": life, "fade": minf(life * 0.6, 1.6), "a": a, "grow": 1.0})


## 一蓬墨点（或水花）：从 (x, z) 往上半圈甩出去，dir 是往哪边偏（+1 右 −1 左）。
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
		"drop":
			_drops.append({"x": x, "z": z, "vz": d})        # d = 甩出来的初速（往下为负）
		"strike":
			_burst(x, 0.02, 12, 2.4, true, 0.0, 0.8, 0.02)
			_stain(x, 0.42, 0.22, 0.9, 5.0)
		"stuck":
			_burst(x, 0.02, 8, 1.6, true, 0.0, 0.7, 0.016)
		"pop":
			_burst(x, maxf(z, 0.02), 12, 2.2, true, d * 0.3, 0.9, 0.018)
		"dip":
			_burst(x, 0.02, 9, 1.4, false, 0.0, 0.8, 0.014)
		"flick":
			_burst(x, z, 14, 3.0, true, d, 0.6, 0.018)
		"trail_on":
			_trail_on = true
			_trail_last = x
			_stain(x, 0.2, 0.07, 0.8, 2.6)
		"trail_off":
			_trail_on = false
		"kick":
			_burst(x, z, 6, 1.6, false, d, 0.5, 0.014)
		"slide":
			_burst(x, 0.02, 12, 1.8, false, d, 0.5, 0.014)
		"land", "kneel":
			_burst(x, 0.02, 14, 2.0, false, 0.0, 0.7, 0.015)
		"burst":
			_burst(x, 0.05, 26, 3.2, true, 0.0, 0.9, 0.022)
			_stain(x, 0.85, 0.4, 0.85, 6.0)
		"neck_down":
			_burst(x, 0.02, 10, 1.6, false, 0.0, 0.6, 0.014)
		"hit":
			_burst(x, z, 9, 2.2, true, d * 0.8, 0.7, 0.016)
		"slice":
			_slice(e)                         # 12-22 新手感：墨顺着刀走的方向甩
		"cut":
			_cuts.append({"x": x, "z": z, "d": d if d != 0.0 else 1.0, "age": 0.0})
			_burst(x, z, 22, 3.4, true, d * 0.7, 0.8, 0.02)


# ---------------- 画 ----------------

## 12-22 新手感：一刀甩出去的墨（feel/ink.gd）。p = 1 轻刀、2 重刀、3 砍死；(vx, vz) 是刀走的方向。
func _slice(e: Dictionary) -> void:
	_dots(ink.throw(Vector2(float(e["x"]), float(e["z"])), Vector2(float(e["vx"]), float(e["vz"])), int(e["p"])))
	if int(e["p"]) >= 2:                  # 重刀：地上再甩一道
		for i: int in range(3 if int(e["p"]) == 2 else 5):
			_stain(float(e["x"]) + signf(float(e["vx"])) * (0.4 + 0.42 * i + _rng.randf_range(-0.1, 0.1)), 0.24 - 0.03 * i, 0.07, 0.8, 4.0)


func _dots(list: Array) -> void:
	for q: Array in list:
		_parts.append({"x": q[0].x, "z": maxf(q[0].y, 0.02), "vx": q[1].x, "vz": q[1].y, "life": q[3], "r": q[2], "ink": true})


## 地上的墨：每块一个贴地的四边形（四角按地面投影），参数借顶点颜色传给 ink_stain.gdshader。
func _draw_stains() -> void:
	if _stains.is_empty():
		# 还没有墨的时候画一粒看不见的：显卡头一次用一个着色器要现编译，让它在进门的雨雾里编好，不等到见血那一下
		var no: Color = Color(0.0, 0.0, 0.0, 0.0)
		stains.draw_polygon(PackedVector2Array([Vector2(0, 0), Vector2(2, 0), Vector2(2, 2), Vector2(0, 2)]), PackedColorArray([no, no, no, no]),
			PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]))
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


## 一粒墨珠：头圆、顺着速度拖一条细尾巴（飞得越快越长），小的就是一个点。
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
	# 尾巴往里收：先收到一半粗，再收成尖
	pts.append(p - f * (tail * 0.3) + n * (r * 0.5))     # 头的弧从 −n 侧经前面绕到 +n 侧，尾巴接着从 +n 侧收到尖再回 −n 侧
	pts.append(p - f * tail)
	pts.append(p - f * (tail * 0.3) - n * (r * 0.5))
	front.draw_colored_polygon(pts, col)


func _draw_front() -> void:
	ink.draw(front, func(q: Vector2) -> Vector2: return _s(q.x, q.y), _ppm, Color(INK, 0.95))
	for p: Dictionary in _parts:
		var col: Color = INK if p["ink"] else WATER
		col.a = 0.95 if p["ink"] else 0.6
		var r: float = maxf(float(p["r"]) * _ppm, 0.8) * clampf(float(p["life"]) / 0.15, 0.3, 1.0)
		_bead(_s(float(p["x"]), float(p["z"])), Vector2(float(p["vx"]), -float(p["vz"])) * _ppm, r, col)
	# 悬针滴下的墨：一颗拉长的墨珠，落点就是急啄扎下来的地方
	for d: Dictionary in _drops:
		var rr: float = maxf(0.028 * _ppm, 2.0)
		_bead(_s(float(d["x"]), float(d["z"])), Vector2(0.0, -float(d["vz"])) * _ppm, rr, INK)
	# 金芒：四角星，先亮后收（能架的预警）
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
	# 斩颈刀光：一道月牙，从主角那边斜着往下划过颈（弧的正中落在颈上），刀头粗、刀尾细，很快收掉
	for cut: Dictionary in _cuts:
		var k2: float = float(cut["age"]) / 0.4
		var dd: float = float(cut["d"])
		var rad: float = 1.1 * _ppm
		var thick: float = 0.12 * _ppm * (1.0 - k2 * 0.7)
		var mid: float = -0.96 if dd > 0.0 else PI + 0.96      # 弧心在颈的左下（朝右砍）/ 右下（朝左砍），切线朝下斜 35°
		var ctr: Vector2 = _s(float(cut["x"]), float(cut["z"])) - Vector2(cos(mid), sin(mid)) * rad
		var outer: PackedVector2Array = PackedVector2Array()
		var inner: PackedVector2Array = PackedVector2Array()
		var n_seg: int = 20
		for i: int in range(n_seg + 1):
			var u: float = float(i) / float(n_seg)
			var ang: float = mid + dd * (-0.6 + 1.2 * u)
			var dir: Vector2 = Vector2(cos(ang), sin(ang))
			var th: float = thick * pow(sin(u * PI), 0.8) * (0.3 + 0.7 * u)
			outer.append(ctr + dir * rad)
			inner.append(ctr + dir * (rad - th))
		inner.reverse()
		var c5: Color = BLADE
		c5.a = clampf(1.0 - k2, 0.0, 1.0) * 0.95
		front.draw_colored_polygon(outer + inner, c5)
