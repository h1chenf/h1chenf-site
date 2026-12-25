extends Node3D
## 参考线：母球走到哪、碰到哪颗球（虚影球）、碰完两颗球往哪走。用同一个求解器算，所以加塞、抬尾、带偏都算在里头。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Solver: GDScript = preload("res://billiards/sim/solver.gd")
const Model: GDScript = preload("res://billiards/look/table_model.gd")

enum { SHORT, LONG, OFF }
const NAMES: PackedStringArray = ["短", "长", "关"]
const MOST: int = 150                          # 最多往后算这么多件事：慢慢拱进球堆时会轻碰好几百下，全算完画面要顿一下
const PALE: Color = Color(0.86, 0.84, 0.77)

var _mesh: ImmediateMesh = ImmediateMesh.new()
var _ghost: MeshInstance3D = MeshInstance3D.new()
var _drew: bool = false


func _ready() -> void:
	var line: MeshInstance3D = MeshInstance3D.new()
	line.mesh = _mesh
	line.material_override = _mat("hint")
	add_child(line)
	_ghost.mesh = Model.ball()
	_ghost.material_override = _mat("ghost")
	_ghost.visible = false
	add_child(_ghost)


func _mat(name: String) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://billiards/look/shade/" + name + ".gdshader")
	return m


func clear() -> void:
	_mesh.clear_surfaces()
	_ghost.visible = false


## s 是已经 strike() 过、还没 run() 的求解器
func show_for(s: RefCounted, mode: int, wide: float = 1.0) -> void:
	clear()
	if mode == OFF:
		return
	s.run(0 if mode == LONG else 1, 2.2 if mode == LONG else 6.0, MOST)
	var hit: Dictionary = {}
	for e: Dictionary in s.events:
		var kind: int = e.kind
		if kind == Solver.E_BALL and (int(e.a) == 0 or int(e.b) == 0):
			hit = e
			break
		if kind == Solver.E_POCKET and int(e.a) == 0:
			break
	_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	_drew = false
	var w: float = 0.0011 * wide
	if hit.is_empty():
		# 没碰着球：短线只画到第一次吃库
		var end: float = s.end_time
		if mode == SHORT:
			for e: Dictionary in s.events:
				if int(e.a) == 0 and int(e.kind) != Solver.E_STATE:
					end = e.t
					break
		_path(s, 0, 0.0, end, 9.0 if mode == SHORT else 3.0, w, 0.30, 0.12)
	else:
		var t: float = hit.t
		var other: int = int(hit.b) if int(hit.a) == 0 else int(hit.a)
		_path(s, 0, 0.0, t, 9.0, w, 0.30, 0.30)
		var p: PackedFloat64Array = s.pose_at(0, t)
		_ghost.position = Spec.to_world(p[0], p[1], Spec.R)
		_ghost.visible = true
		if mode == SHORT:
			_ray(s, other, t, 0.15, w * 1.25, 0.62)
			_ray(s, 0, t, 0.075, w, 0.34)
		else:
			_path(s, other, t, s.end_time, 1.6, w * 1.25, 0.55, 0.0)
			_path(s, 0, t, s.end_time, 1.0, w, 0.32, 0.0)
	if not _drew:                                      # 空着收尾引擎会报错，垫一个看不见的点
		_ribbon(Vector3.ZERO, Vector3(0.0001, 0, 0), 0.0, 0.0, 0.0)
	_mesh.surface_end()


## 碰完那一刻往哪走，画一小截
func _ray(s: RefCounted, i: int, t: float, most: float, w: float, a: float) -> void:
	var p: PackedFloat64Array = s.pose_at(i, t)
	var v: Vector2 = Vector2(p[2], p[3])
	if v.length() < 0.02:
		return
	var from: Vector3 = Spec.to_world(p[0], p[1], 0.0014)
	var dir: Vector3 = Vector3(v.x, 0, -v.y).normalized()
	_ribbon(from + dir * Spec.R, from + dir * (Spec.R + most), w, a, a * 0.15)


func _path(s: RefCounted, i: int, from: float, to: float, most: float, w: float, a0: float, a1: float) -> void:
	var q: PackedFloat64Array = s.track[i]
	var last: Vector3 = Vector3.INF
	var run: float = 0.0
	var pts: PackedVector3Array = PackedVector3Array()
	for k: int in range(0, q.size(), Solver.STRIDE):
		var t0: float = maxf(q[k], from)
		var t1: float = minf(q[k + Solver.STRIDE] if k + Solver.STRIDE < q.size() else to, to)
		if t1 < t0 or int(q[k + 1]) == Solver.DOWN:
			continue
		var parts: int = 10 if int(q[k + 1]) == Solver.SLIDE else 2
		for j: int in parts + 1:
			var p: PackedFloat64Array = Solver.pose_in(q, k, lerpf(t0, t1, float(j) / parts))
			var at: Vector3 = Spec.to_world(p[0], p[1], 0.0014)
			if last != Vector3.INF:
				var step: float = last.distance_to(at)
				if step < 0.0004:
					continue
				if run + step > most:
					at = last.lerp(at, (most - run) / step)
					run = most
				else:
					run += step
			pts.append(at)
			last = at
			if run >= most:
				break
		if run >= most:
			break
	var gone: float = 0.0
	for k: int in pts.size() - 1:
		var next: float = gone + pts[k].distance_to(pts[k + 1])
		_ribbon(pts[k], pts[k + 1], w, lerpf(a0, a1, gone / maxf(run, 0.001)), lerpf(a0, a1, next / maxf(run, 0.001)))
		gone = next


func _ribbon(a: Vector3, b: Vector3, w: float, a0: float, a1: float) -> void:
	var side: Vector3 = (b - a).cross(Vector3.UP).normalized() * w
	var ca: Color = Color(PALE, a0)
	var cb: Color = Color(PALE, a1)
	for v: Array in [[a - side, ca], [a + side, ca], [b + side, cb], [a - side, ca], [b + side, cb], [b - side, cb]]:
		_mesh.surface_set_color(v[1])
		_mesh.surface_add_vertex(v[0])
	_drew = true
