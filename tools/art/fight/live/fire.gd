extends Node3D
## 刀架住的那一下。火星炸开，照到哪儿哪儿有颜色；几格就过去，颜色自己退干净。
##   雾里往外炸的色粉：底下几大笔抹开的，上头一根根干的
##   正中一团白金色、几根长短不齐的芒
##   火星：受着重力往下弯，头亮、尾巴红，碰到地弹一下
## 都在人和鹤后头，所以他们是压在火光上的两块黑。

const Strokes: GDScript = preload("strokes.gd")
const PALE: PackedColorArray = [Color("ffe9ae"), Color("ffcf72"), Color("fba94e"), Color("f0843c"), Color("e3744a"), Color("c8583c"), Color("8f3a2c")]
const HEAT: PackedColorArray = [Color("fff6dc"), Color("ffdf8e"), Color("ffb03c"), Color("f27a24"), Color("cf4a1c"), Color("8c2413")]
const DEEP: float = -0.45            ## 在打架那个面后头多远
const RAYS: Array[Vector3] = [Vector3(99, 170, 7), Vector3(64, 100, 5.5), Vector3(30, 200, 8), Vector3(6, 92, 5), Vector3(-20, 150, 6), Vector3(-55, 86, 5), Vector3(-82, 118, 6.5),
	Vector3(128, 66, 4.5), Vector3(158, 52, 4), Vector3(-128, 52, 4), Vector3(46, 66, 4), Vector3(-6, 58, 4), Vector3(80, 62, 4)]
const LIFE: int = 74

var look: Node3D
var at: Vector2                      ## 碰上的那一点
var face: int = 1                    ## 人朝哪边：火星多半往对面飞
var age: int = -1
var rng: RandomNumberGenerator
var _mist: Strokes
var _dry: Strokes
var _bits: Array[Dictionary] = []    # 雾里的笔触
var _sparks: Array[Dictionary] = []
var _flat: ImmediateMesh = ImmediateMesh.new()
var _near: ImmediateMesh = ImmediateMesh.new()
var _glow: Array[MeshInstance3D] = []


func _init(l: Node3D, where: Vector2, f: int) -> void:
	look = l
	at = where
	face = f
	rng = l.rng
	var soft: ShaderMaterial = l.paint("stroke")
	soft.set_shader_parameter("smudge", 1.0)
	soft.set_shader_parameter("cell", 5.0)
	soft.set_shader_parameter("over_floor", false)
	soft.render_priority = 1
	var hard: ShaderMaterial = l.paint("stroke")
	hard.set_shader_parameter("over_floor", false)
	hard.render_priority = 2
	_mist = Strokes.new(85, soft)
	_dry = Strokes.new(330, hard)
	add_child(_mist)
	add_child(_dry)
	for k: int in 85 + 330:
		_bits.append(_bit(k < 85))
	for m: ImmediateMesh in [_flat, _near]:
		var i: MeshInstance3D = MeshInstance3D.new()
		i.mesh = m
		i.material_override = l.paint("flat")
		i.custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0)
		add_child(i)
	for q: Array in [[0.95, Color(1.0, 0.62, 0.24, 0.62)], [2.6, Color(1.0, 0.66, 0.34, 0.20)]]:
		var g: MeshInstance3D = MeshInstance3D.new()
		var mesh: QuadMesh = QuadMesh.new()
		mesh.size = Vector2.ONE * float(q[0]) * 2.0
		g.mesh = mesh
		g.material_override = l.paint("glow")
		g.material_override.render_priority = 3
		g.set_meta("tint", q[1])
		add_child(g)
		_glow.append(g)
	for k: int in 130:
		_sparks.append(_spark(k > 110))


## 朝哪边炸得远：往对面、往上最远，人背后最近。a 是朝右的角度。
func _reach(deg: float) -> float:
	var x: float = fposmod(deg, 360.0)
	var k: Array[float] = [0, 40, 80, 115, 150, 190, 230, 270, 320, 360]
	var v: Array[float] = [1.10, 1.40, 1.02, 0.82, 0.66, 0.52, 0.45, 0.52, 0.90, 1.10]
	for i: int in range(1, k.size()):
		if x <= k[i]:
			return lerpf(v[i - 1], v[i], (x - k[i - 1]) / (k[i] - k[i - 1]))
	return 1.0


func _beta(b: float) -> float:       # 多半靠近 0
	return 1.0 - pow(rng.randf(), 1.0 / b)


func _bit(wide: bool) -> Dictionary:
	var a: float = rng.randf() * 360.0
	if a > 170.0 and rng.randf() < 0.45:
		a = rng.randf_range(-40.0, 110.0)
	var q: float = _beta(1.9)
	var r: float = ((20.0 + 310.0 * q) if wide else (46.0 + 354.0 * q)) / 206.0 * _reach(a)
	var l: float = (rng.randf_range(90.0, 230.0) if wide else rng.randf_range(30.0, 120.0)) / 206.0 * (0.55 + 0.7 * q)
	return {"a": deg_to_rad(a), "q": q, "r": r, "l": l, "w": (rng.randf_range(14.0, 34.0) if wide else rng.randf_range(2.2, 6.5)) / 206.0,
		"p": (0.62 if wide else 0.74) * lerpf(1.05, 0.42, q) * rng.randf_range(0.8, 1.15), "c": q * 5.2 + rng.randfn(0.0, 0.6), "s": rng.randf() * 7.0,
		"go": rng.randf_range(7.0, 16.0) + 9.0 * (1.0 - q) + (0.0 if wide else rng.randf_range(0.0, 14.0)), "die": rng.randf_range(12.0, 30.0), "o": lerpf(1.0, 0.55, q) * (0.42 if wide else 0.92)}


func _spark(front: bool) -> Dictionary:
	var u: float = rng.randf()
	var a: float = deg_to_rad(rng.randfn(40.0, 24.0) if u < 0.50 else (rng.randfn(-42.0, 22.0) if u < 0.84 else rng.randfn(105.0, 16.0)))
	var v: float = minf(1.6 + 2.4 * (-log(maxf(rng.randf(), 0.001)) - log(maxf(rng.randf(), 0.001))), 13.0)
	return {"p": at + Vector2(rng.randfn(0.0, 0.03), rng.randfn(0.0, 0.03)), "v": Vector2(cos(a) * v * face, sin(a) * v), "n": rng.randf_range(12.0, 38.0), "age": 0.0,
		"w": rng.randf_range(0.0055, 0.0125), "h": rng.randf_range(0.0, 0.25), "front": front, "dt": rng.randf_range(0.8, 1.9)}


## 这一处火还有多亮：头几格满着，然后退下去。
func power() -> float:
	if age < 0:
		return 0.0
	var k: float = clampf((age - look.HOLD) / (look.FIRE_LIFE - look.HOLD), 0.0, 1.0)
	return pow(1.0 - k, 1.7)


func step() -> bool:
	age += 1
	if age > LIFE:
		return false
	var grown: float = 1.0 - exp(-(age + 1.0) / 2.3)
	for i: int in _bits.size():
		var b: Dictionary = _bits[i]
		var set_: Strokes = _mist if i < 85 else _dry
		var j: int = i if i < 85 else i - 85
		var fade: float = 1.0 - smoothstep(0.0, 1.0, (age - float(b["go"])) / float(b["die"]))
		if fade <= 0.0:
			set_.off(j)
			continue
		var r: float = float(b["r"]) * (0.35 + 0.65 * grown) + 0.004 * age * float(b["q"])
		var to: Vector2 = Vector2(cos(b["a"]) * face, sin(b["a"]))
		var c: float = clampf(float(b["c"]) + 3.2 * smoothstep(3.0, 34.0, float(age)), 0.0, 5.99)
		var tone: Color = PALE[int(c)].lerp(PALE[int(c) + 1], c - int(c))
		tone.a = float(b["o"]) * (1.0 if i >= 85 else fade)
		set_.put(j, look.behind(at + to * r, DEEP), to, float(b["l"]) * (0.5 + 0.5 * grown), float(b["w"]), float(b["p"]) * (0.25 + 0.75 * fade) - (0.0 if i < 85 else 0.35 * (1.0 - fade)), b["s"], tone)
	_flat.clear_surfaces()
	_near.clear_surfaces()
	_star()
	_fly()
	for i: int in 2:
		var g: MeshInstance3D = _glow[i]
		var t: Color = g.get_meta("tint")
		t.a *= pow(maxf(1.0 - maxf(age - 8.0, 0.0) / (18.0 if i == 0 else 34.0), 0.0), 2.0)
		g.visible = t.a > 0.004
		g.position = look.behind(at, DEEP + 0.02)
		(g.material_override as ShaderMaterial).set_shader_parameter("tint", t)
	return true


func _star() -> void:
	var k: float = 1.0 if age < 10 else maxf(1.0 - (age - 9.0) / 15.0, 0.0)
	if k <= 0.0:
		return
	k = pow(k, 0.8) * (0.75 if age == 0 else 1.0)
	_flat.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for pass_: int in 2:                     # 先垫一层粗一点的金，再压白的
		var tone: Color = Color("ffc860") if pass_ == 0 else Color("fff4d2")
		var fat: float = 1.9 if pass_ == 0 else 1.0
		var z: float = DEEP + 0.04 + 0.02 * pass_
		for r: Vector3 in RAYS:
			var a: float = deg_to_rad(r.x)
			var l: float = r.y / 206.0 * k * rng.randf_range(0.86, 1.10) * (1.03 if pass_ == 0 else 1.0)
			var w: float = r.z / 412.0 * fat * (0.5 + 0.5 * k)
			var d: Vector2 = Vector2(cos(a) * face, sin(a))
			var s: Vector2 = Vector2(-d.y, d.x)
			var last: Array[Vector2] = []
			for q: int in 7:
				var u: float = q / 6.0
				var h: Vector2 = s * (w * pow(1.0 - u, 1.3) + 0.0008)
				var c: Vector2 = at + d * l * u
				if q > 0:
					_tri(_flat, [last[0], last[1], c + h, c + h, last[1], c - h], tone, z)
				last = [c + h, c - h]
		var ring: PackedVector2Array = []
		for q: int in 26:
			var a: float = q * TAU / 26.0
			ring.append(at + Vector2(cos(a) * 0.082, sin(a) * 0.104) * k * (1.0 + 0.30 * sin(q * 2.7 + age) * sin(q * 1.3)) * (1.28 if pass_ == 0 else 1.0))
		for q: int in 26:
			_tri(_flat, [at, ring[q], ring[(q + 1) % 26]], tone, z)
	_flat.surface_end()


func _tri(m: ImmediateMesh, pts: Array, tone: Color, z: float) -> void:
	for p: Vector2 in pts:
		m.surface_set_color(tone)
		m.surface_add_vertex(look.behind(p, z))


func _fly() -> void:
	for front: bool in [false, true]:
		var m: ImmediateMesh = _near if front else _flat
		var any: bool = false
		for q: Dictionary in _sparks:
			if q["front"] != front or q["age"] >= q["n"]:
				continue
			if not any:
				m.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
				any = true
			q["age"] += 1.0
			var v: Vector2 = q["v"]
			var from: Vector2 = q["p"]
			v *= 0.955
			v.y -= 20.0 / 60.0
			var p: Vector2 = from + v / 60.0
			if p.y < 0.01:
				p.y = 0.01
				v = Vector2(v.x * 0.6, -v.y * 0.34)
			q["v"] = v
			q["p"] = p
			var k: float = float(q["age"]) / float(q["n"])
			var back: Vector2 = p - v / 60.0 * float(q["dt"])
			var d: Vector2 = (p - back).normalized()
			var s: Vector2 = Vector2(-d.y, d.x) * float(q["w"]) * (1.0 - 0.55 * k)
			var hot: float = clampf(float(q["h"]) + k * 0.75, 0.0, 0.99) * 5.0
			var head: Color = HEAT[int(hot)].lerp(HEAT[mini(int(hot) + 1, 5)], hot - int(hot))
			var end: Color = HEAT[mini(int(hot) + 2, 5)]
			var mid: Vector2 = back.lerp(p, 0.55)
			var z: float = 0.40 if front else DEEP + 0.10
			_tri(m, [back, mid + s * 0.6, mid - s * 0.6], end, z)
			_tri(m, [mid + s * 0.6, mid - s * 0.6, p + s, p + s, mid - s * 0.6, p - s], head, z)
		if any:
			m.surface_end()


## 嘴从刀上滑下去，一路刮出来几粒。
func scrape(p: Vector2, side: float) -> void:
	for i: int in 2:
		var q: Dictionary = _spark(true)
		q["p"] = p
		q["v"] = Vector2(side * rng.randf_range(0.3, 2.4), rng.randf_range(0.6, 3.6))
		q["n"] = rng.randf_range(6.0, 14.0)
		_sparks.append(q)
