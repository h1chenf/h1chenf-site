extends Node3D
## 砍中了：墨顺着刀炸开一团干笔，再甩出去几条长的、几点小的，落下来就断。没有颜色。
## 和架住那一下是同一种炸法，只是黑的：看颜色就知道刚才是架住了还是砍中了。
const Strokes: GDScript = preload("strokes.gd")
const INK: Color = Color(0.052, 0.047, 0.050)
const MOST: int = 96
const KEEP: int = 9                  ## 一条墨拖着多少格的路

var look: Node3D
var _all: Array[Dictionary] = []
var _bits: Array[Dictionary] = []
var _s: Strokes
var _m: ImmediateMesh = ImmediateMesh.new()


func _init(l: Node3D) -> void:
	look = l
	var mat: ShaderMaterial = l.paint("stroke")
	mat.set_shader_parameter("cell", 2.6)
	mat.set_shader_parameter("head", 0.16)
	mat.render_priority = 4
	_s = Strokes.new(MOST, mat)
	add_child(_s)
	var x: MeshInstance3D = MeshInstance3D.new()
	x.mesh = _m
	x.material_override = l.paint("flat")
	x.custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0)
	add_child(x)


## at 砍在哪，dir 往哪边打，big 多大一下（1 是平常一刀），up 往上挑多少度
func fling(at: Vector2, dir: float, big: float, up: float = 18.0) -> void:
	var r: RandomNumberGenerator = look.rng
	for i: int in int(24.0 * big):
		var near: float = pow(r.randf(), 0.7)            # 0 紧挨着刀口，1 炸得最远
		var a: float = deg_to_rad(up + r.randfn(0.0, 24.0)) if r.randf() < 0.80 else deg_to_rad(180.0 + r.randfn(0.0, 40.0))
		_bits.append({"at": at, "to": Vector2(cos(a) * dir, sin(a)), "r": (0.06 + 0.50 * near) * big, "l": r.randf_range(0.12, 0.36) * big * (0.6 + 0.5 * near),
			"w": r.randf_range(0.010, 0.030) * (1.25 - 0.7 * near), "p": lerpf(1.25, 0.62, near), "s": r.randf() * 9.0, "age": 0.0, "n": r.randf_range(8.0, 17.0)})
	while _bits.size() > MOST:
		_bits.pop_front()
	for i: int in int(15.0 * big):
		var fat: bool = i < int(5.0 * big)
		var a: float = deg_to_rad(up + r.randfn(6.0, 27.0))
		var v: float = (r.randf_range(4.5, 9.0) if fat else r.randf_range(2.5, 10.0)) * sqrt(big)
		_all.append({"t": PackedVector2Array([at + Vector2(r.randfn(0.0, 0.05), r.randfn(0.0, 0.07))]), "v": Vector2(cos(a) * v * dir, sin(a) * v), "w": r.randf_range(0.008, 0.015) if fat else r.randf_range(0.0035, 0.008),
			"age": 0.0, "n": r.randf_range(16.0, 30.0), "s": r.randf() * TAU, "z": r.randf_range(0.30, 0.42), "keep": KEEP if fat else 4})


func step() -> void:
	_burst()
	_drops()


## 炸开的干笔：两三格冲到头，然后越来越干，断成一截一截没了。
func _burst() -> void:
	_bits = _bits.filter(func(q: Dictionary) -> bool: return q["age"] < q["n"])
	for i: int in MOST:
		if i >= _bits.size():
			_s.off(i)
			continue
		var q: Dictionary = _bits[i]
		q["age"] += 1.0
		var go: float = 1.0 - exp(-float(q["age"]) / 1.7)
		var dry: float = smoothstep(0.25, 1.0, float(q["age"]) / float(q["n"]))
		_s.put(i, look.behind(q["at"] + q["to"] * float(q["r"]) * (0.35 + 0.65 * go), 0.30), q["to"], float(q["l"]) * (0.4 + 0.6 * go), float(q["w"]), float(q["p"]) * (1.0 - 0.85 * dry), q["s"], INK)


func _drops() -> void:
	_m.clear_surfaces()
	_all = _all.filter(func(q: Dictionary) -> bool: return q["age"] < q["n"])
	var pts: PackedVector3Array = []
	for q: Dictionary in _all:
		q["age"] += 1.0
		var v: Vector2 = q["v"] * 0.93
		v.y -= 15.0 / 60.0
		q["v"] = v
		var t: PackedVector2Array = q["t"]
		var p: Vector2 = t[-1] + v / 60.0
		if p.y > 0.02:
			t.append(p)
		if t.size() > int(q["keep"]) or p.y <= 0.02:
			t.remove_at(0)
		q["t"] = t
		var n: int = t.size()
		if n < 2:
			q["age"] = 999.0
			continue
		var fat: float = float(q["w"]) * (1.0 - smoothstep(0.5, 1.0, float(q["age"]) / float(q["n"])))
		var last: Array[Vector2] = []
		for i: int in n:                                 # 尾巴细得像线，到头上鼓成一滴
			var u: float = i / (n - 1.0)
			var d: Vector2 = (t[mini(i + 1, n - 1)] - t[maxi(i - 1, 0)]).normalized()
			var s: Vector2 = Vector2(-d.y, d.x) * fat * (0.10 + 0.90 * pow(u, 2.6)) * (1.0 + 0.18 * sin(float(q["s"]) + i * 1.9))
			if i > 0:
				_quad(pts, last[0], last[1], t[i] + s, t[i] - s, q["z"])
			last = [t[i] + s, t[i] - s]
		var to: Vector2 = (t[n - 1] - t[n - 2]).normalized()
		var side: Vector2 = (last[0] - last[1]) * 0.5
		for i: int in range(1, 5):                       # 头是圆的
			var a: float = i / 4.0 * PI * 0.5
			var c: Vector2 = t[n - 1] + to * side.length() * 1.3 * sin(a)
			var s: Vector2 = side * cos(a)
			_quad(pts, last[0], last[1], c + s, c - s, q["z"])
			last = [c + s, c - s]
	if pts.is_empty():
		return
	_m.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for p: Vector3 in pts:
		_m.surface_set_color(INK)
		_m.surface_add_vertex(p)
	_m.surface_end()


func _quad(pts: PackedVector3Array, a: Vector2, b: Vector2, c: Vector2, d: Vector2, z: float) -> void:
	for e: Vector2 in [a, b, c, c, b, d]:
		pts.append(look.behind(e, z))
