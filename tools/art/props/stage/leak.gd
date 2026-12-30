extends Node3D
## 接漏的一溜：记名册的人屋里漏雨，他拿手边的东西一处一处接着。从左到右是锅、石臼、抽屉、木盆、缸底、碗，一样一户，占地 3.3 米长、0.6 米宽，地要平。
## 五处各滴各的，快慢不一样；头顶最吵的那一处，他拿一根浅色麻线牵到锅里，水顺着线走，不出声。锅满了，从磕掉的那口往外淌。
## 原点在一溜的正中、地上。人从跟前走过去。
##
## 新工程残石古亭那套房间里：python3 tools/art/props/into_room.py leak --to <仓库>，引擎导入一遍，然后
##   var d: Node3D = Leak.put(kit)                # kit = 那间房的 Kit
##   d.roof = 2.9                                 # 水从多高掉下来（屋顶、横梁），默认 2.9，线的上头也在那儿
##   d.position = Vector3(6.0, 0.0, -0.9)
##   add_child(d)
## 声音接 dripped(哪一件, 砸在哪儿)：铁、石头、木头、陶各响各的。线牵着的那一处不发这个信号，它就该没有声音。
## 规矩（主美 12-30 定的）：引水的线是浅色的麻绳，黑线只留给他手上那根。

signal dripped(which: String, at: Vector3)

const Drop: GDScript = preload("drop.gd")
const S_POOL: Shader = preload("shade/pool.gdshader")
const S_DROP: Shader = preload("shade/drop.gdshader")

## 谁摆在哪儿（左右、前后）；水面多高、多大（圆的写半径，方的写长宽和转几度）；几秒一滴、滴在水面上哪儿、溅多大
const ROW: Dictionary = {
	"zc_leak_pot": {"at": Vector2(-1.75, -0.02), "top": 0.328, "wide": 0.164, "every": 0.0, "spot": Vector2(0.02, 0.0)},
	"zc_leak_mortar": {"at": Vector2(-1.30, 0.16), "top": 0.202, "wide": 0.104, "every": 2.7, "spot": Vector2(-0.02, 0.01), "splash": 0.9},
	"zc_leak_drawer": {"at": Vector2(-0.70, -0.06), "top": 0.110, "box": Vector2(0.490, 0.338), "yaw": -0.32, "every": 1.9, "spot": Vector2(-0.10, 0.02), "splash": 0.8},
	"zc_leak_basin": {"at": Vector2(0.02, -0.08), "top": 0.118, "wide": 0.218, "every": 1.15, "spot": Vector2(0.05, -0.02), "splash": 1.15},
	"zc_leak_base": {"at": Vector2(0.44, 0.16), "top": 0.112, "wide": 0.158, "every": 3.4, "spot": Vector2(-0.02, 0.0), "splash": 1.0},
	"zc_leak_bowl": {"at": Vector2(1.02, 0.04), "top": 0.096, "wide": 0.085, "every": 4.6, "spot": Vector2(0.01, 0.0), "splash": 0.7},
}
## 引水的线：上头系着的那点、下头进锅的那点（照 leak_cord.cpp，原点在锅正中的地上）
const HIGH: Vector3 = Vector3(1.930, 2.480, 0.0)
const LOW: Vector3 = Vector3(0.020, 0.352, 0.0)
const BEADS: int = 4

var roof: float = 2.9
var drops: Array[MeshInstance3D] = []
var _pools: Dictionary[String, ShaderMaterial] = {}
var _line: Array[Vector3] = []
var _beads: Array[Dictionary] = []


## scan = 拿一件来的函数（套名 -> Node3D，已经穿好料子）
func build(scan: Callable) -> void:
	for n: String in ROW:
		var q: Dictionary = ROW[n]
		var p: Node3D = scan.call(n)
		p.position = Vector3(q["at"].x, 0.0, q["at"].y)
		add_child(p)
		_pools[n] = _pool(p, q)
	var cord: Node3D = scan.call("zc_leak_cord")
	cord.position = Vector3(ROW["zc_leak_pot"]["at"].x, 0.0, ROW["zc_leak_pot"]["at"].y)
	add_child(cord)
	_path()
	var s: ShaderMaterial = ShaderMaterial.new()          # 顺着线往下溜的几颗水：都是挂着的样子，只管挪地方
	s.shader = S_DROP
	s.set_shader_parameter("since", -1.0)
	s.set_shader_parameter("hang", 1.0)
	s.set_shader_parameter("fat", 0.0046)
	s.set_shader_parameter("down", 0.1)
	for i: int in BEADS:
		var b: MeshInstance3D = MeshInstance3D.new()
		b.mesh = Drop._ball()
		b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b.custom_aabb = AABB(Vector3.ONE * -0.05, Vector3.ONE * 0.1)
		b.set_surface_override_material(0, s)
		b.add_to_group("件")
		cord.add_child(b)
		_beads.append({"node": b, "far": _len() * i / BEADS, "fast": 0.6})


func _ready() -> void:
	for n: String in ROW:
		var q: Dictionary = ROW[n]
		if q["every"] <= 0.0:
			continue
		var d: MeshInstance3D = Drop.new()
		d.down = roof - q["top"]
		d.every = q["every"]
		d.splash = q["splash"]
		d.pool = _pools[n]
		d.at_pool = q["spot"].rotated(-float(q.get("yaw", 0.0)))
		d.position = Vector3(q["at"].x + q["spot"].x, roof, q["at"].y + q["spot"].y)
		d.hit.connect(func(at: Vector3) -> void: dripped.emit(n, at))
		add_child(d)
		drops.append(d)


func _pool(p: Node3D, q: Dictionary) -> ShaderMaterial:
	var m: MeshInstance3D = MeshInstance3D.new()
	var s: ShaderMaterial = ShaderMaterial.new()
	s.shader = S_POOL
	if q.has("box"):
		var plane: PlaneMesh = PlaneMesh.new()
		plane.size = q["box"]
		m.mesh = plane
		m.rotation.y = q["yaw"]
		s.set_shader_parameter("wide", 0.0)
	else:
		m.mesh = _disc(q["wide"])
		s.set_shader_parameter("wide", q["wide"])
	m.position.y = q["top"] + 0.0016
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.set_surface_override_material(0, s)
	m.layers = 3
	m.add_to_group("件")
	p.add_child(m)
	return s


static func _disc(r: float) -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in 28:
		for v: Vector3 in [Vector3.ZERO, Vector3(cos(TAU * i / 28.0), 0, sin(TAU * i / 28.0)) * r, Vector3(cos(TAU * (i + 1) / 28.0), 0, sin(TAU * (i + 1) / 28.0)) * r]:
			st.set_normal(Vector3.UP)
			st.set_uv(Vector2.ZERO)
			st.add_vertex(v)
	return st.commit()


func _path() -> void:                                    # 跟 leak_cord.cpp 里那根线同一串点
	var c: Array[Vector3] = [HIGH + Vector3(-0.020, -0.004, 0.022), HIGH.lerp(LOW, 0.16) + Vector3(0.006, -0.010, 0.010), HIGH.lerp(LOW, 0.42) + Vector3(0.014, -0.026, 0.004),
		HIGH.lerp(LOW, 0.70) + Vector3(0.012, -0.022, 0.0), HIGH.lerp(LOW, 0.90) + Vector3(0.004, -0.008, 0.0), LOW, LOW + Vector3(-0.004, -0.030, 0.0)]
	for i: int in c.size() - 1:
		for j: int in 8:
			_line.append(c[i].cubic_interpolate(c[i + 1], c[maxi(i - 1, 0)], c[mini(i + 2, c.size() - 1)], j / 8.0))
	_line.append(c[-1])


func _len() -> float:
	var s: float = 0.0
	for i: int in _line.size() - 1:
		s += _line[i].distance_to(_line[i + 1])
	return s


func _along(far: float) -> Vector3:
	for i: int in _line.size() - 1:
		var l: float = _line[i].distance_to(_line[i + 1])
		if far <= l:
			return _line[i].lerp(_line[i + 1], far / maxf(l, 1e-5))
		far -= l
	return _line[-1]


## 全停在一滴松手以后第几秒，一处比一处晚一点（拍照用），-99 = 照常滴
func hold(sec: float) -> void:
	set_process(sec < -90.0)
	for i: int in drops.size():
		drops[i].hold(sec - 0.13 * i if sec > -90.0 else sec)
	for i: int in _beads.size():
		(_beads[i]["node"] as Node3D).position = _along(_len() * fposmod(i / float(BEADS) + 0.13, 1.0)) - Vector3(0, 0.0085, 0)


func light(k: float, skyline: float = 1000.0) -> void:
	for d: MeshInstance3D in drops:
		d.light(k, skyline)


func _process(delta: float) -> void:
	var whole: float = _len()
	for b: Dictionary in _beads:
		b["fast"] = minf(b["fast"] + 0.42 * delta, 1.15)
		b["far"] += b["fast"] * delta
		if b["far"] >= whole:                             # 溜进锅里：只起一圈小的，不出声
			b["far"] = 0.0
			b["fast"] = randf_range(0.18, 0.34)
			_pools["zc_leak_pot"].set_shader_parameter("hit", Vector4(LOW.x, 0.0, 0.0, 0.4))
			_soft = 0.0
		(b["node"] as Node3D).position = _along(b["far"]) - Vector3(0, 0.0085, 0)
	_soft += delta
	_pools["zc_leak_pot"].set_shader_parameter("hit", Vector4(LOW.x, 0.0, _soft, 0.4))


var _soft: float = 99.0


## 残石古亭那套房间里摆一溜
static func put(kit: Object, wet: float = 0.5) -> Node3D:
	var d: Node3D = new()
	d.name = "接漏的一溜"
	d.build(func(n: String) -> Node3D: return kit.scan(n, "", wet))
	return d
