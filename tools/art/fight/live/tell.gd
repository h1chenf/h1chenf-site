extends Node3D
## 敌人要出手，尖上先亮一下：金的架得住，是一个正的十字；红的架不住，是一个斜的叉。除了架住那一下，颜色就这么一点。
const Strokes: GDScript = preload("strokes.gd")
const GOLD: PackedColorArray = [Color("ffe39a"), Color("ffc860"), Color("f2943e")]
const RED: PackedColorArray = [Color("ff9a78"), Color("f0452a"), Color("a81c14")]
const LIFE: int = 25
const RAYS: Array[Vector3] = [Vector3(90, 100, 7), Vector3(-90, 92, 7), Vector3(0, 74, 5.5), Vector3(180, 132, 7), Vector3(45, 28, 3), Vector3(135, 32, 3), Vector3(-45, 28, 3), Vector3(-135, 32, 3)]

var look: Node3D
var where: Callable
var red: bool
var age: int = -1
var at: Vector2
var _s: Strokes
var _bits: Array[Vector4] = []
var _m: ImmediateMesh = ImmediateMesh.new()
var _glow: MeshInstance3D = MeshInstance3D.new()


func _init(l: Node3D, w: Callable, r: bool) -> void:
	look = l
	where = w
	red = r
	var mat: ShaderMaterial = l.paint("stroke")
	mat.render_priority = 2
	_s = Strokes.new(80, mat)
	add_child(_s)
	for i: int in 80:
		_bits.append(Vector4(l.rng.randf() * TAU, 1.0 - pow(l.rng.randf(), 0.5), l.rng.randf_range(12.0, 40.0) / 206.0, l.rng.randf_range(2.0, 4.5) / 206.0))
	var x: MeshInstance3D = MeshInstance3D.new()
	x.mesh = _m
	x.material_override = l.paint("flat")
	x.custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0)
	add_child(x)
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2.ONE * 1.5
	_glow.mesh = q
	_glow.material_override = l.paint("glow")
	add_child(_glow)


func power() -> float:
	return sin(clampf((age + 1.0) / LIFE, 0.0, 1.0) * PI)


func step() -> bool:
	age += 1
	if age >= LIFE:
		return false
	at = where.call()
	var e: float = power()
	var pal: PackedColorArray = RED if red else GOLD
	for i: int in 80:
		var b: Vector4 = _bits[i]
		var r: float = (14.0 + 74.0 * b.y) / 206.0 * (0.5 + 0.5 * e)
		var to: Vector2 = Vector2(cos(b.x), sin(b.x))
		_s.put(i, look.behind(at + to * (r + b.z * 0.5 * e), -0.30), to, b.z * (0.4 + 0.6 * e), b.w, (0.78 - 0.4 * b.y) * minf(e * 1.3, 1.0) if e > b.y * 0.55 else 0.0, i * 1.618, pal[clampi(int(b.y * 3.0), 0, 2)])
	_m.clear_surfaces()
	_m.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for pass_: int in 2:
		var tone: Color = (pal[1] if pass_ == 0 else pal[0].lightened(0.35))
		for r: Vector3 in RAYS:
			var a: float = deg_to_rad(r.x + (45.0 if red else 0.0))
			var l: float = r.y / 206.0 * e * (0.8 if red else 1.0)
			var w: float = r.z / 412.0 * (1.8 if pass_ == 0 else 1.0) * (0.4 + 0.6 * e)
			var d: Vector2 = Vector2(cos(a), sin(a))
			var s: Vector2 = Vector2(-d.y, d.x) * w
			for q: int in 6:
				var u0: float = q / 6.0
				var u1: float = (q + 1) / 6.0
				var s0: Vector2 = s * pow(1.0 - u0, 1.6) + Vector2.ZERO
				var s1: Vector2 = s * pow(1.0 - u1, 1.6)
				for p: Vector2 in [d * l * u0 + s0, d * l * u0 - s0, d * l * u1 + s1, d * l * u1 + s1, d * l * u0 - s0, d * l * u1 - s1]:
					_m.surface_set_color(tone)
					_m.surface_add_vertex(look.behind(at + p, 0.36 + 0.02 * pass_))
	_m.surface_end()
	_glow.position = look.behind(at, -0.28)
	(_glow.material_override as ShaderMaterial).set_shader_parameter("tint", Color(pal[1], 0.34 * e))
	return true
