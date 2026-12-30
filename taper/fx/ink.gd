extends Node3D
## 墨：顺着刀甩出去的、敌人出招溅起来的、滴下来的、落在地上的。灰模里只有黑的一种，没有刀光。
## 唯一有颜色的是金芒（docs/08 的 vfx_parry_gold）：架得住的招出手前，尖上亮一点；架住的那一格，碰上的地方闪一下。
## 谁要溅墨，叫一声 get_tree().call_group("ink", "splash", …)，不用认得这个文件。长度是米，快慢是米每秒。

const MOST: int = 320                ## 最多同时飞多少点
const SPOTS: int = 72                ## 地上最多留多少块
const GOLD: Color = Color(1.0, 0.86, 0.44)
const GLINT: int = 25                ## 金芒亮几格
const Z: float = 0.25                ## 都在人前面一点
const Warm: GDScript = preload("res://look/warm.gd")

var ground: Callable = func(_x: float) -> float: return 0.0          ## 这儿的地有多高，main 换房间的时候给

var _dots: MultiMesh
var _p: PackedVector3Array = []
var _v: PackedVector3Array = []
var _s: PackedFloat32Array = []      # 多粗
var _g: PackedFloat32Array = []      # 往下掉多快
var _life: PackedFloat32Array = []
var _next: int = 0
var _flying: bool = false            # 这一格有没有墨在飞

var _spots: MultiMesh
var _spot: Array[Dictionary] = []    # {x, y, w, d, age, life, grow}
var _drops: Array[Dictionary] = []   # 悬着滴下来的：{at, vy, floor}
var _stars: Array[Dictionary] = []   # 金芒：{where, on, age, life, big, now, node}
var _spark: ArrayMesh                # 金芒的样子：四个尖角，横的长一点
var _gold: StandardMaterial3D = StandardMaterial3D.new()
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _init() -> void:
	add_to_group("ink")
	_p.resize(MOST)
	_v.resize(MOST)
	_s.resize(MOST)
	_g.resize(MOST)
	_life.resize(MOST)
	var ball: SphereMesh = SphereMesh.new()
	ball.radius = 0.5
	ball.height = 1.0
	ball.radial_segments = 8
	ball.rings = 4
	_dots = _many(ball, MOST)
	var flat: SphereMesh = SphereMesh.new()
	flat.radius = 0.5
	flat.height = 1.0
	flat.radial_segments = 24
	flat.rings = 6
	_spots = _many(flat, SPOTS)
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q: int in 4:
		var tip: Vector2 = Vector2.from_angle(q * PI * 0.5) * (1.0 if q % 2 == 0 else 0.7)
		var side: Vector2 = tip.orthogonal().normalized() * 0.055
		for v: Vector2 in [tip, side, -side]:
			st.add_vertex(Vector3(v.x, v.y, 0.0))
	_spark = st.commit()
	_gold.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_gold.cull_mode = BaseMaterial3D.CULL_DISABLED
	_gold.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_gold.albedo_color = GOLD
	add_child(Warm.new(_gold))
	clear()


func _many(m: Mesh, n: int) -> MultiMesh:
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = m
	mm.instance_count = n
	var i: MultiMeshInstance3D = MultiMeshInstance3D.new()
	i.multimesh = mm
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = preload("res://look/silhouette.gdshader")
	i.material_override = mat
	i.custom_aabb = AABB(Vector3(-500, -50, -5), Vector3(1000, 100, 10))
	i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF       # 这么小的点看不见影子，投影子的灯却要一盏一盏把它们各画几遍
	add_child(i)
	return mm


## 有几粒画几粒，没有的时候也留一粒（大小是零，看不见）：一粒都不画，头一回溅墨那一格显卡要现编着色器，会卡一下。
func _few() -> void:
	_dots.visible_instance_count = MOST if _flying else 1
	_spots.visible_instance_count = maxi(_spot.size(), 1)


func clear() -> void:
	var none: Transform3D = Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO)
	for i: int in MOST:
		_life[i] = 0.0
		_dots.set_instance_transform(i, none)
	for i: int in SPOTS:
		_spots.set_instance_transform(i, none)
	_spot.clear()
	_drops.clear()
	_flying = false
	_few()
	for q: Dictionary in _stars:
		q["node"].queue_free()
	_stars.clear()


# ---------------- 溅 ----------------

func _dot(at: Vector2, v: Vector2, thick: float, ticks: float, fall: float) -> void:
	var j: int = _next
	_next = (_next + 1) % MOST
	_p[j] = Vector3(at.x, at.y, Z)
	_v[j] = Vector3(v.x, v.y, 0.0)
	_s[j] = thick
	_life[j] = ticks
	_g[j] = fall


## 一刀带出去的：power 0 轻刀、1 重刀、2 砍死。
func slash(at: Vector2, dir: int, power: int) -> void:
	for i: int in [9, 16, 34][power]:
		var a: float = _rng.randf_range(-0.35, 0.75)
		_dot(at, Vector2(cos(a) * dir, sin(a)) * _rng.randf_range(2.0, [5.5, 7.5, 9.0][power]),
			_rng.randf_range(0.02, [0.055, 0.075, 0.10][power]), _rng.randf_range(14.0, [30.0, 30.0, 46.0][power]), 20.0)


## 一蓬，往上半圈甩开。lean 往哪边偏（1 右、-1 左），up 往上冲几成，thick 多粗。
func splash(at: Vector2, n: int, fast: float, lean: float = 0.0, up: float = 0.6, thick: float = 0.036) -> void:
	for i: int in n:
		var a: float = _rng.randf_range(0.2, PI - 0.2)
		var v: float = _rng.randf_range(fast * 0.35, fast)
		_dot(at, Vector2(cos(a) * v + lean * fast * 0.6, sin(a) * v * up + fast * 0.2), thick * _rng.randf_range(0.45, 1.3), _rng.randf_range(36.0, 72.0), 9.8)


## 飞着的东西碎了掉渣：从 size 这么大的一块里随手掉 n 粒，跟着它的去势 v 走，落得快。
func crumble(at: Vector2, size: Vector2, v: Vector2, n: int) -> void:
	for i: int in n:
		var off: Vector2 = Vector2(_rng.randf_range(-0.5, 0.5), _rng.randf_range(-0.5, 0.5)) * size
		_dot(at + off, v * _rng.randf_range(0.6, 1.1) + Vector2(_rng.randf_range(-0.7, 0.7), _rng.randf_range(-0.8, 0.3)),
			_rng.randf_range(0.03, 0.11), _rng.randf_range(30.0, 50.0), 20.0)


## 主角碎开：身子那么大的一团影屑，先往外挣一下，再散着落。
func shatter(foot: Vector3, face: int) -> void:
	for i: int in 90:
		var h: float = _rng.randf()
		var at: Vector2 = Vector2(foot.x + _rng.randf_range(-0.2, 0.2) * (1.2 - h), foot.y + h * 1.7)
		var out: Vector2 = Vector2(_rng.randf_range(-1.0, 1.0) - face * 0.5, _rng.randf_range(-0.2, 1.0))
		_dot(at, out * _rng.randf_range(0.8, 3.4), _rng.randf_range(0.03, 0.13), _rng.randf_range(26.0, 60.0), 6.0)


## 地上留一块：左右 wide、前后 deep，留几格（0 = 一直在）。grow 从这么大慢慢洇开到全。
func stain(x: float, y: float, wide: float, deep: float, ticks: float, grow: float = 1.0) -> void:
	if _spot.size() >= SPOTS:
		_spot.pop_front()
	_spot.append({"x": x, "y": y, "w": wide, "d": deep, "age": 0.0, "life": ticks, "grow": grow})


## 从高处滴下来的一大滴，落地溅开。vy 是甩出来的初速，往下是负的。
func drip(at: Vector2, vy: float, ground: float) -> void:
	_drops.append({"at": at, "vy": vy, "floor": ground})


## 金芒，跟着某个点走。where 返回那个点这会儿在哪。on 返回这一招还算不算数：被打断了马上灭，不然人都飞出去了还亮着，会骗人去架。
func glint(where: Callable, on: Callable = Callable()) -> void:
	_star(where, GLINT, 0.36, false)
	_stars[-1]["on"] = on


## 架住了：碰上的那一点闪一下，一出来就最亮，很快没了。
func clash(at: Vector2) -> void:
	_star(func() -> Vector2: return at, 9.0, 0.62, true)


func _star(where: Callable, life: float, big: float, now: bool) -> void:
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = _spark
	m.material_override = _gold.duplicate()
	add_child(m)
	_stars.append({"where": where, "age": 0.0, "life": life, "big": big, "now": now, "node": m})
	_shine(_stars[-1])


# ---------------- 走 ----------------

## 走 rate 格。慢镜里一次不到一格，墨跟着慢。
func step(rate: float = 1.0) -> void:
	var dt: float = rate / 60.0
	_flying = false
	for i: int in MOST:
		if _life[i] <= 0.0:
			continue
		_flying = true
		_life[i] -= rate
		_v[i].y -= _g[i] * dt
		_v[i] *= pow(0.965, rate)
		_p[i] += _v[i] * dt
		if _v[i].y < 0.0 and _life[i] > 0.0 and _p[i].y < ground.call(_p[i].x):
			_life[i] = 0.0
			if _s[i] > 0.028:
				stain(_p[i].x, ground.call(_p[i].x), _s[i] * 2.6, _s[i] * 3.0, 150.0)
		var k: float = _s[i] * clampf(_life[i] / 8.0, 0.0, 1.0)
		var long: float = 1.0 + _v[i].length() * 0.35       # 飞得快的拉长一点
		var b: Basis = Basis(Vector3.BACK, atan2(_v[i].y, _v[i].x)).scaled_local(Vector3(k * long, k, k))
		_dots.set_instance_transform(i, Transform3D(b, _p[i]))
	for d: Dictionary in _drops:
		d["vy"] -= 9.8 * dt
		d["at"].y += d["vy"] * dt
		if d["at"].y > d["floor"]:
			_dot(d["at"], Vector2(0.0, d["vy"]), 0.056, 1.6, 0.0)         # 每格补一粒，连起来就是拉长的一滴
		else:
			splash(Vector2(d["at"].x, d["floor"] + 0.02), 6, 1.2, 0.0, 0.5, 0.026)
			stain(d["at"].x, d["floor"], 0.36, 0.5, 144.0)
	_drops = _drops.filter(func(d: Dictionary) -> bool: return d["at"].y > d["floor"])
	_step_spots(rate)
	_few()
	for q: Dictionary in _stars:
		if q.has("on") and q["on"].is_valid() and not q["on"].call():
			q["life"] = minf(q["life"], q["age"] + 2.0)
		q["age"] += rate
		if q["age"] >= q["life"]:
			q["node"].queue_free()
		else:
			_shine(q)
	_stars = _stars.filter(func(q: Dictionary) -> bool: return q["age"] < q["life"])


func _step_spots(rate: float) -> void:
	_spot = _spot.filter(func(q: Dictionary) -> bool: return q["life"] <= 0.0 or q["age"] < q["life"])
	for i: int in SPOTS:
		if i >= _spot.size():
			_spots.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))
			continue
		var q: Dictionary = _spot[i]
		q["age"] += rate
		var k: float = lerpf(q["grow"], 1.0, smoothstep(0.0, 96.0, q["age"]))
		if q["life"] > 0.0:
			k *= sqrt(clampf((q["life"] - q["age"]) / minf(q["life"] * 0.6, 96.0), 0.0, 1.0))       # 干的时候往里收
		_spots.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(q["w"] * k, 0.012, q["d"] * k)), Vector3(q["x"], q["y"] + 0.004, 0.05)))


func _shine(q: Dictionary) -> void:
	var k: float = clampf((q["age"] + 1.0) / q["life"], 0.0, 1.0)
	var e: float = 1.0 - k * k if q["now"] else sin(k * PI)
	var at: Vector2 = q["where"].call()
	q["node"].position = Vector3(at.x, at.y, Z + 0.1)
	q["node"].scale = Vector3.ONE * q["big"] * (0.33 + 0.67 * e)
	q["node"].material_override.albedo_color.a = clampf(e * 1.4, 0.0, 1.0)
