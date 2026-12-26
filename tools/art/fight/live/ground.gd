extends Node3D
## 贴着地的：鹤站久了脚底下洇开的墨，人踩着的湿印子；嘴插进石头那一下的裂缝、扬起来的灰、蹦起来的碎石。
const Strokes: GDScript = preload("strokes.gd")
const MOST: int = 40
const INK: Color = Color(0.045, 0.042, 0.045)

var look: Node3D
var _pools: Array[Dictionary] = []           # {x, z, a, b, k, foot, age, gone}
var _mm: MultiMesh = MultiMesh.new()
var _cracks: Array[Dictionary] = []
var _chips: Array[Dictionary] = []
var _flat: ImmediateMesh = ImmediateMesh.new()
var _dust: Strokes
var _puffs: Array[Dictionary] = []


func _init(l: Node3D) -> void:
	look = l
	var p: PlaneMesh = PlaneMesh.new()
	p.size = Vector2.ONE
	_mm.transform_format = MultiMesh.TRANSFORM_3D
	_mm.use_colors = true
	_mm.mesh = p
	_mm.instance_count = MOST
	var i: MultiMeshInstance3D = MultiMeshInstance3D.new()
	i.multimesh = _mm
	i.material_override = l.paint("pool")
	i.material_override.render_priority = -1
	i.custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0)
	add_child(i)
	var x: MeshInstance3D = MeshInstance3D.new()
	x.mesh = _flat
	x.material_override = l.paint("flat")
	x.custom_aabb = i.custom_aabb
	add_child(x)
	var mat: ShaderMaterial = l.paint("stroke")
	mat.set_shader_parameter("smudge", 1.0)
	mat.set_shader_parameter("cell", 3.0)
	_dust = Strokes.new(40, mat)
	add_child(_dust)


func step() -> void:
	var f: Node3D = look.m.foes()[0] if not look.m.foes().is_empty() else null
	if f != null and f.visible:
		for k: String in ["F", "B"]:
			var a: Vector2 = f.at("ank" + k)
			var b: Vector2 = f.at("toe" + k)
			_foot("鹤" + k, (a.x + b.x) * 0.5, minf(a.y, b.y) - f.ground_y, 0.05 if k == "F" else -0.05, 0.62, 0.27, 0.95, 40.0)
	var h: Node3D = look.m.hero
	for k: String in ["R", "L"]:
		var p: Vector3 = h.figure.bone_at("toe_" + k)
		_foot("人" + k, h.position.x + p.x - 0.02 * h.facing, p.y - 0.02, p.z, 0.24, 0.16, 0.80, 5.0)
	_pools = _pools.filter(func(q: Dictionary) -> bool: return q["gone"] < 1.0)
	for i: int in MOST:
		if i >= _pools.size():
			_mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))
			continue
		var q: Dictionary = _pools[i]
		var g: float = smoothstep(0.0, 1.0, minf(q["age"] / float(q["slow"]), 1.0))
		var s: float = (0.35 + 0.65 * g) * (1.0 - 0.6 * float(q["gone"]))
		_mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(q["a"] * 2.0 * s, 1.0, q["b"] * 2.0 * s)), Vector3(q["x"], 0.006 + 0.0002 * i, q["z"])))
		_mm.set_instance_color(i, Color(1, 1, 1, float(q["k"]) * (1.0 - float(q["gone"]))))
	_flat.clear_surfaces()
	_stone()
	_smoke()


## 脚踩着不动，底下的墨慢慢洇开；脚一挪，旧的那摊干掉，新地方另起一摊。
func _foot(who: String, x: float, high: float, z: float, a: float, b: float, k: float, slow: float) -> void:
	var now: Dictionary = {}
	for q: Dictionary in _pools:
		if q["foot"] == who:
			now = q
	var fast: bool = who.begins_with("人")
	if not now.is_empty():
		if high > 0.07 or (absf(now["x"] - x) > 0.14 and not fast):
			now["foot"] = ""
			now = {}
		elif fast:
			now["x"] = x
			now["z"] = z
	if now.is_empty() and high < 0.05:
		_pools.append({"foot": who, "x": x, "z": z, "a": a, "b": b, "k": k, "slow": slow, "age": 0.0, "gone": 0.0, "dry": 0.14 if fast else 0.018})
		if _pools.size() > MOST:
			_pools.pop_front()
	for q: Dictionary in _pools:
		if q["foot"] == who:
			q["age"] += 1.0
	if who == "人L":                         # 一格只走一回
		for q: Dictionary in _pools:
			if q["foot"] == "":
				q["gone"] = minf(q["gone"] + q["dry"], 1.0)


## 嘴插进地里。
func crack(x: float) -> void:
	var r: RandomNumberGenerator = look.rng
	var L: Array[PackedVector2Array] = []
	for b: Vector2 in [Vector2(4, 150), Vector2(28, 92), Vector2(152, 104), Vector2(178, 136), Vector2(202, 74), Vector2(338, 88)]:
		var a: float = deg_to_rad(b.x + r.randf_range(-8.0, 8.0))
		var one: PackedVector2Array = [Vector2.ZERO]
		for i: int in range(1, 6):
			var u: float = (i + r.randf_range(-0.3, 0.3)) / 5.0
			one.append(Vector2(cos(a) * b.y * u / 206.0, -(sin(a) * b.y * u + r.randfn(0.0, 6.0)) * 0.22 / 26.0))
		L.append(one)
		if b.y > 90.0:
			var j: Vector2 = one[2]
			var c: float = a + (0.8 if r.randf() < 0.5 else -0.8)
			L.append(PackedVector2Array([j, j + Vector2(cos(c) * 34.0 / 206.0, -sin(c) * 34.0 * 0.25 / 26.0)]))
	_cracks.append({"x": x, "l": L, "age": 0.0})
	for i: int in 9:
		_chips.append({"p": Vector2(x + r.randfn(0.0, 0.06), 0.03), "v": Vector2(r.randfn(0.0, 1.5), r.randf_range(1.2, 4.6)), "r": r.randf_range(0.016, 0.044), "a": r.randf() * TAU, "w": r.randf_range(-0.3, 0.3), "age": 0.0, "s": r.randi()})
	for i: int in 26:
		var s: float = 1.0 if i % 2 == 0 else -1.0
		_puffs.append({"x": x + s * r.randf_range(0.02, 0.24), "y": r.randf_range(0.0, 0.05), "s": s, "l": r.randf_range(0.2, 0.62), "up": r.randf_range(0.02, 0.24), "w": r.randf_range(0.024, 0.07), "age": 0.0, "n": r.randf_range(14.0, 34.0), "seed": r.randf() * 9.0})


func _stone() -> void:
	_cracks = _cracks.filter(func(q: Dictionary) -> bool: return q["age"] < 420.0)
	_chips = _chips.filter(func(q: Dictionary) -> bool: return q["age"] < 60.0)
	if _cracks.is_empty() and _chips.is_empty():
		return
	_flat.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for q: Dictionary in _cracks:
		q["age"] += 1.0
		var grow: float = minf(q["age"] / 3.0, 1.0)
		var thin: float = 1.0 - smoothstep(300.0, 420.0, q["age"])
		for l: PackedVector2Array in q["l"]:
			for i: int in l.size() - 1:
				var a: Vector2 = l[i] * grow
				var b: Vector2 = l[i + 1] * grow
				var w0: float = lerpf(0.0085, 0.0012, i / float(l.size() - 1)) * thin
				var w1: float = lerpf(0.0085, 0.0012, (i + 1) / float(l.size() - 1)) * thin
				var P: Array[Vector3] = []
				for c: Vector3 in [Vector3(a.x, a.y, w0), Vector3(a.x, a.y, -w0), Vector3(b.x, b.y, w1), Vector3(b.x, b.y, -w1)]:
					P.append(Vector3(float(q["x"]) + c.x, 0.005, c.y + c.z * 6.0))
				for j: int in [0, 1, 2, 2, 1, 3]:
					_flat.surface_set_color(INK)
					_flat.surface_add_vertex(P[j])
	for q: Dictionary in _chips:
		q["age"] += 1.0
		var v: Vector2 = q["v"]
		v.y -= 16.0 / 60.0
		var p: Vector2 = q["p"] + v / 60.0
		if p.y < 0.012 and v.y < 0.0:
			p.y = 0.012
			v = Vector2(v.x * 0.5, -v.y * 0.3)
			q["w"] *= 0.5
		q["p"] = p
		q["v"] = v
		q["a"] += q["w"]
		var r: float = float(q["r"]) * (1.0 - smoothstep(44.0, 60.0, q["age"]))
		var ring: Array[Vector2] = []
		for i: int in 5:
			var a: float = float(q["a"]) + i * TAU / 5.0 + sin(int(q["s"]) % 100 + i * 2.3) * 0.4
			ring.append(Vector2(cos(a), 0.8 * sin(a)) * r)
		for pass_: int in (2 if float(q["r"]) > 0.028 else 1):          # 大一点的朝上那面是亮的，小的就是一粒黑
			for i: int in range(1, 4):
				for e: Vector2 in [ring[0], ring[i], ring[i + 1]]:
					_flat.surface_set_color(INK if pass_ == 0 else Color(0.42, 0.40, 0.37))
					_flat.surface_add_vertex(look.behind(p + (e if pass_ == 0 else e * 0.55 + Vector2(-r * 0.1, r * 0.3)), 0.32 + 0.01 * pass_))
	_flat.surface_end()


func _smoke() -> void:
	_puffs = _puffs.filter(func(q: Dictionary) -> bool: return q["age"] < q["n"])
	for i: int in _dust.n:
		if i >= _puffs.size():
			_dust.off(i)
			continue
		var q: Dictionary = _puffs[i]
		q["age"] += 1.0
		var k: float = q["age"] / q["n"]
		var g: float = 1.0 - pow(1.0 - k, 3.0)
		var to: Vector2 = Vector2(q["s"], q["up"]).normalized()
		var c: Vector2 = Vector2(q["x"], q["y"]) + to * float(q["l"]) * (0.25 + 0.55 * g)
		_dust.put(i, look.behind(c, 0.12), to, float(q["l"]) * (0.3 + 0.7 * g), float(q["w"]) * (0.6 + 0.7 * g), 0.62 * (1.0 - k), q["seed"], Color(0.80, 0.77, 0.70, 0.42 * (1.0 - k * k)))
