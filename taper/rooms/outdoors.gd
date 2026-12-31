extends "res://rooms/room.gd"
## 外头的房间：身后是同一片真的地（world/world.gd），脚踩的路写成一串点，碰撞和看得见的路面都照它搭，不会对不上。
## origin 填这间房的原点在地图上哪儿；路、口子、看景的地方都照房间自己的坐标写。

const World: GDScript = preload("res://world/world.gd")
const BODY: Vector2 = preload("res://hero/nums.gd").BODY
const FRONT: float = 1.6             ## 路在人前面切开，断面在这儿
const BACK: float = -2.6
const STEEP: float = 0.4             ## 比这陡的坡画成台阶
const TREAD: float = 0.28            ## 一级台阶多深
const EDGE: Color = Color(0.46, 0.49, 0.52)                      ## 路面、断面的颜色，和屋里那几间的地一样（look/ground.gdshader）
const STONE: Color = Color(0.095, 0.105, 0.120)

var world: World
var _line: PackedVector2Array = []
var _treads: Array[Vector3] = []     # 从左到右一级一级的石面：[左边, 右边, 多高]
var _ends: PackedFloat64Array = []   # 各级的右边


func lay_world() -> void:
	kept = true
	far = World.FAR
	world = World.new()
	add_child(world)
	world.lay(origin, Vector2(left, right) + Vector2(origin.x, origin.x))


## 一条路：从左到右一串点。
func road(at: PackedVector2Array) -> void:
	ground(at)
	pave(at)


## 走到头了：到 x 这儿拦住，dir = 往哪边走不动（-1 左、1 右）。这里只管拦，看得见的东西在地图里：城门、屋墙、落石、关着的门。
func stop(x: float, dir: int) -> void:
	solid(Rect2(x - 14.0 if dir < 0 else x, height(x) - 1.0, 14.0, 25.0))


func dress_solid(_b: StaticBody3D, _r: Rect2, _z_back: float, _z_front: float) -> void:
	pass


func height(x: float) -> float:
	for i: int in range(1, _line.size()):
		if x <= _line[i].x:
			return lerpf(_line[i - 1].y, _line[i].y, clampf(inverse_lerp(_line[i - 1].x, _line[i].x, x), 0.0, 1.0))
	return _line[-1].y


func stairs(from: float, to: float) -> bool:
	for i: int in range(1, _line.size()):
		if _line[i - 1].x < to and _line[i].x > from and absf(_slant(_line[i - 1], _line[i])) > STEEP:
			return true
	return false


func tread(x: float) -> Vector3:
	var t: Vector3 = _treads[mini(_ends.bsearch(x), _treads.size() - 1)]
	return t if not is_nan(t.z) else Vector3(t.x, t.y, height(x))          # 缓坡不分级，踩哪儿是哪儿


func along(x: float, by: float) -> float:
	var left_: float = by
	var i: int = 1
	while i < _line.size() - 1 and _line[i].x <= x:
		i += 1
	while true:
		var a: Vector2 = _line[i - 1]
		var b: Vector2 = _line[i]
		var long: float = a.distance_to(b) / (b.x - a.x)              # 往右一米，路面走了几米
		var end: float = ((b.x if by > 0.0 else a.x) - x) * long
		if absf(left_) <= absf(end) or (i == _line.size() - 1 if by > 0.0 else i == 1):
			return x + left_ / long
		left_ -= end
		x = b.x if by > 0.0 else a.x
		i += 1 if by > 0.0 else -1
	return x


## 碰撞。引擎是一块一块算的：走到两块的接头上，脚容易绊在后一块的边上；块太长、一块上的角太多、或者太扁，又会偶尔漏算一格，人陷下去。
## 所以平地八米一块，叠着一米，两头斜着埋下去；坡上每个往上拱的角，用一块整个包住，尖就是那个角，两条边顺着两边的路，底下再垂一个深角。
## 往下兜着弯的路（吊桥、水沟），当中那几截两头都不拱，没有哪个角包着它，就自己来一块，两头顺着坡埋进旁边那块底下。
## 一截至少六十公分；坡要么正好平，要么跟旁边那截至少差一百比二，差得再少，引擎会把两个面当成一个，又漏。
## 两边的底角都压低一厘米，埋在旁边那块里，没有一条边露在外面。改了这儿，跑一遍 walk 那条自检，它在坡上一厘米一厘米地试。
func ground(line: PackedVector2Array) -> void:
	_line = line
	_treads.clear()
	var steps: PackedVector2Array = _stepped(line)
	for i: int in range(1, steps.size()):
		if steps[i].x - steps[i - 1].x < 0.001:
			continue
		var y: float = steps[i].y if is_equal_approx(steps[i].y, steps[i - 1].y) else NAN
		if not _treads.is_empty() and is_equal_approx(_treads[-1].z, y):
			_treads[-1].y = steps[i].x
		else:
			_treads.append(Vector3(steps[i - 1].x, steps[i].x, y))
	_ends = _treads.map(func(t: Vector3) -> float: return t.y)
	for i: int in range(1, line.size()):
		grade = maxf(grade, absf(_slant(line[i - 1], line[i])))
	var at: PackedVector2Array = _under_feet(line)
	for i: int in range(1, at.size()):
		if is_equal_approx(at[i].y, at[i - 1].y):
			var a: float = at[i - 1].x + (0.5 if _bulge(at, i - 1) else 0.0)                    # 坡顶头上那一截归坡那一块，让开
			var b: float = at[i].x - (0.5 if _bulge(at, i) else 0.0)
			while a < b:                                         # 两个坡顶当中不到一米的平地，两边那两块已经包住了
				var to: float = minf(a + 8.0, b)
				var y: float = at[i].y
				_block([Vector2(a - 0.4, y - 0.1), Vector2(a, y), Vector2(to, y), Vector2(to + 0.4, y - 0.1), Vector2(to + 0.4, y - 2.0), Vector2(a - 0.4, y - 2.0)])
				if to >= b:
					break
				a = to - 1.0
		elif not _bulge(at, i - 1) and not _bulge(at, i):
			var way: Vector2 = (at[i] - at[i - 1]).normalized()
			_block([at[i - 1] - way * _past(at, i - 1, -1), at[i] + way * _past(at, i, 1), at[i] + Vector2(0.4, -2.0), at[i - 1] + Vector2(-0.4, -2.0)])
		if _bulge(at, i):
			var l: Vector2 = _reach(at, i, -1)
			var r: Vector2 = _reach(at, i, 1)
			_block([l, at[i], r, (l + r) * 0.5 + (r - l).normalized().orthogonal() * 2.0])


## 第 i 个角是不是往上拱的。
func _bulge(at: PackedVector2Array, i: int) -> bool:
	return i > 0 and i < at.size() - 1 and _slant(at[i - 1], at[i]) > _slant(at[i], at[i + 1])


## 包住第 i 个角的那一块，往 dir 那边伸到哪：平地上伸一米二；坡脚伸进平地底下；坡那头也是个拱的角，就伸过半道半米。那一截短，伸到头为止，不然从那头冒出来绊脚。
func _reach(at: PackedVector2Array, i: int, dir: int) -> Vector2:
	var to: Vector2 = at[i + dir]
	var way: Vector2 = (to - at[i]).normalized()
	var long: float = at[i].distance_to(to)
	if is_equal_approx(to.y, at[i].y):
		return at[i] + way * minf(1.2, long) - Vector2(0.0, 0.012)
	if _bulge(at, i + dir):
		return at[i] + way * minf(long * 0.5 + 0.5, long) - Vector2(0.0, 0.012)
	return to + way * _past(at, i + dir, dir)


## 过了第 i 个角，往 dir 那边再埋多长：六十公分，旁边那截短就到它头为止。
func _past(at: PackedVector2Array, i: int, dir: int) -> float:
	var on: int = i + dir
	return minf(0.6, at[i].distance_to(at[on])) if on >= 0 and on < at.size() else 0.6


## 身子是个方块，上坡先碰着坡的是前头那个角，人就比坡高出一截。把坡往前挪半个身子，两脚中间正好踩在画出来的路上。
func _under_feet(line: PackedVector2Array) -> PackedVector2Array:
	var out: PackedVector2Array = [line[0]]
	for i: int in range(1, line.size() - 1):
		var a: float = signf(line[i].y - line[i - 1].y) * BODY.x * 0.5
		var b: float = signf(line[i + 1].y - line[i].y) * BODY.x * 0.5
		out.append(line[i] + Vector2(a if a != 0.0 else b, 0.0))
		if a < 0.0 and b > 0.0:                             # 沟底：两边的坡各往外让，中间留出站的地方
			out.append(line[i] + Vector2(b, 0.0))
	out.append(line[-1])
	return out


func _slant(a: Vector2, b: Vector2) -> float:
	return (b.y - a.y) / (b.x - a.x)


## 侧面是这个样子的一块，前后各一米厚。
func _block(side: PackedVector2Array) -> void:
	var mid: Vector2 = Vector2.ZERO
	for p: Vector2 in side:
		mid += p / side.size()
	var pts: PackedVector3Array = []
	for p: Vector2 in side:
		pts.append(Vector3(p.x - mid.x, p.y - mid.y, -1.0))
		pts.append(Vector3(p.x - mid.x, p.y - mid.y, 1.0))
	var c: ConvexPolygonShape3D = ConvexPolygonShape3D.new()
	c.points = pts
	var s: CollisionShape3D = CollisionShape3D.new()
	s.shape = c
	var b: StaticBody3D = StaticBody3D.new()
	b.add_child(s)
	b.position = Vector3(mid.x, mid.y, 0.0)
	add_child(b)


## 看得见的路：顶上一层湿亮的石板，前头是切开的断面，顶边一条亮线。陡的几截画成台阶，台阶的尖正好挨着坡。
## thick = 断面往下多厚，木板的台子填薄的，底下是空的。
func pave(at: PackedVector2Array, thick: float = 14.0) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 5
	var line: PackedVector2Array = _stepped(at)
	var rows: Array = [[0.0, EDGE], [0.025, EDGE], [0.06, STONE * 1.35], [2.6, STONE * 0.8], [14.0, STONE * 0.5]]
	for i: int in line.size() - 1:
		var a: Vector2 = line[i]
		var b: Vector2 = line[i + 1]
		var flat: bool = absf(b.y - a.y) < 0.6 * absf(b.x - a.x)
		var z: float = FRONT
		while z > BACK + 0.01:                               # 石板一排一排，深浅差一点点
			var to: float = maxf(z - 1.4, BACK)
			_quad(st, [Vector3(a.x, a.y, z), Vector3(b.x, b.y, z), Vector3(b.x, b.y, to), Vector3(a.x, a.y, to)], (STONE.lerp(EDGE, 0.42) if flat else STONE * 1.5) * rng.randf_range(0.90, 1.08))
			z = to
		if b.x - a.x < 0.001:
			continue
		for k: int in rows.size() - 1:
			var y0: float = minf(rows[k][0], thick)
			var y1: float = minf(rows[k + 1][0], thick)
			if y1 > y0:
				_shade(st, [Vector3(a.x, a.y - y0, FRONT), Vector3(b.x, b.y - y0, FRONT), Vector3(b.x, b.y - y1, FRONT), Vector3(a.x, a.y - y1, FRONT)], [rows[k][1], rows[k][1], rows[k + 1][1], rows[k + 1][1]])
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.material_override = world.ink
	world.add_child(m)


## 陡的坡换成一级一级，平的切成一块块石板。
func _stepped(at: PackedVector2Array) -> PackedVector2Array:
	var out: PackedVector2Array = [at[0]]
	for i: int in at.size() - 1:
		var a: Vector2 = at[i]
		var b: Vector2 = at[i + 1]
		var steep: bool = absf(_slant(a, b)) > STEEP
		var n: int = maxi(roundi((b.x - a.x) / (TREAD if steep else 1.3)), 1)
		for k: int in range(1, n + 1):
			var p: Vector2 = a.lerp(b, float(k) / n)
			if steep:
				out.append(Vector2(p.x, out[-1].y) if b.y > a.y else Vector2(out[-1].x, p.y))
			out.append(p)
	return out


func _quad(st: SurfaceTool, c: PackedVector3Array, col: Color) -> void:
	_shade(st, c, [col, col, col, col])


## 点上的颜色开过方再存（见 world/world.gdshader），位置换成地图上的。
func _shade(st: SurfaceTool, c: PackedVector3Array, col: Array) -> void:
	for i: int in [0, 1, 2, 0, 2, 3]:
		var k: Color = col[i]
		st.set_color(Color(sqrt(k.r), sqrt(k.g), sqrt(k.b)))
		st.add_vertex(c[i] + origin)
