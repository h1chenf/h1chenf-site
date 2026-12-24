extends RefCounted
## 照着求解器算好的结果，把这一杆放给人看：球在哪、滚到哪个朝向、掉进袋里那一下怎么滚下去。
## 朝向按角速度一小步一小步转，所以号码、母球上的红点是真的在滚、在转，加了什么塞看得出来。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Solver: GDScript = preload("res://billiards/sim/solver.gd")
const Model: GDScript = preload("res://billiards/look/table_model.gd")

const R: float = Spec.R
const STEP: float = 1.0 / 240.0
const NET_Y: float = Model.NET + 0.014 + R     # 掉进网兜里停在多高

var solver: RefCounted
var clock: float = 0.0
var where: Array[Vector3] = []                 # 每颗球现在在哪（场景坐标）
var turn: Array[Quaternion] = []
var down: PackedByteArray = PackedByteArray()  # 0 在台上，1 正往袋里掉，2 躺在网兜里了

var _seg: PackedInt32Array = PackedInt32Array()
var _fall_v: Array[Vector3] = []
var _spin: Array[Vector3] = []
var _hole: PackedInt32Array = PackedInt32Array()
var _drop_at: PackedFloat64Array = PackedFloat64Array()
var _in_net: Array = [0, 0, 0, 0, 0, 0]
var _next: int = 0


func _init(count: int) -> void:
	for i: int in count:
		where.append(Vector3.ZERO)
		turn.append(Quaternion.IDENTITY)
		_fall_v.append(Vector3.ZERO)
		_spin.append(Vector3.ZERO)
	down.resize(count)
	_seg.resize(count)
	_hole.resize(count)
	_drop_at.resize(count)


## 按局面把球摆好（没在放的时候）。不在台上的球原来在网兜里就还在网兜里
func lay(at: Array) -> void:
	solver = null
	for i: int in at.size():
		var p: PackedFloat64Array = at[i]
		if p.size() == 2:
			if down[i] == 2:
				_in_net[_hole[i]] = maxi(0, int(_in_net[_hole[i]]) - 1)
			down[i] = 0
			where[i] = Spec.to_world(p[0], p[1], R)
		elif down[i] == 0:
			down[i] = 2
			where[i] = Vector3(0, -5, 0)


func scatter_turns(rng: RandomNumberGenerator) -> void:
	for i: int in turn.size():                     # 号码朝上斜一点，新摆的球一眼认得出是几号
		turn[i] = Quaternion.from_euler(Vector3(rng.randf_range(-1.25, -0.55), rng.randf_range(-0.7, 0.7), rng.randf_range(-0.4, 0.4)))
	_in_net = [0, 0, 0, 0, 0, 0]
	down.fill(0)


func begin(s: RefCounted) -> void:
	solver = s
	clock = 0.0
	_next = 0
	_seg.fill(0)


func done() -> bool:
	if solver == null:
		return true
	if clock < solver.end_time:
		return false
	for i: int in down.size():
		if down[i] == 1:
			return false
	return true


## 往后放 dt 秒。回来的是这段时间里发生的事（撞球、吃库、进袋），配音效用
func step(dt: float) -> Array:
	var said: Array = []
	if solver == null:
		return said
	var left: float = dt
	while left > 1e-9:
		var d: float = minf(left, STEP)
		left -= d
		clock += d
		while _next < solver.events.size() and float(solver.events[_next].t) <= clock:
			var e: Dictionary = solver.events[_next]
			_next += 1
			if int(e.kind) == Solver.E_STATE:
				continue
			said.append(e)
			if int(e.kind) == Solver.E_POCKET:
				_start_fall(int(e.a), int(e.b))
		for i: int in solver.n:
			if down[i] == 0:
				_roll(i, d)
			elif down[i] == 1:
				_fall(i, d)
	return said


func _roll(i: int, d: float) -> void:
	var q: PackedFloat64Array = solver.track[i]
	var k: int = _seg[i]
	while k + Solver.STRIDE < q.size() and q[k + Solver.STRIDE] <= clock:
		k += Solver.STRIDE
	_seg[i] = k
	if int(q[k + 1]) == Solver.DOWN:
		return
	var p: PackedFloat64Array = Solver.pose_in(q, k, clock)
	where[i] = Spec.to_world(p[0], p[1], R)
	_turn(i, Vector3(p[4], p[6], -p[5]), d)


func _turn(i: int, w: Vector3, d: float) -> void:
	var a: float = w.length()
	if a > 1e-6:
		turn[i] = (Quaternion(w / a, a * d) * turn[i]).normalized()


# ───────────── 滚进袋里 ─────────────

func _start_fall(i: int, hole: int) -> void:
	var q: PackedFloat64Array = solver.track[i]
	var k: int = q.size() - Solver.STRIDE
	down[i] = 1
	_hole[i] = hole
	_drop_at[i] = clock
	where[i] = Spec.to_world(q[k + 2], q[k + 3], R)
	_fall_v[i] = Vector3(q[k + 4], 0.0, -q[k + 5])
	_spin[i] = Vector3(q[k + 8], q[k + 10], -q[k + 9])


## 球心刚过袋口圆：绕着袋口边沿翻下去，撞后墙，落进网兜。只是给人看的，物理早就算完了
func _fall(i: int, d: float) -> void:
	var c: Vector2 = Model.hole_at(_hole[i])
	var r: float = Model.hole_r(_hole[i])
	var p: Vector3 = where[i]
	var v: Vector3 = _fall_v[i]
	v.y -= 9.81 * d
	p += v * d
	var q: Vector2 = Vector2(p.x - c.x, p.z - c.y)
	var l: float = q.length()
	if l > 1e-6:
		var out: Vector3 = Vector3(q.x / l, 0.0, q.y / l)
		var inside: bool = q.dot(-c) > 0.25 * l * c.length()       # 靠台面这边：只有台呢那道边沿挡着；靠外那边：整面后墙
		if inside and p.y > 0.0:
			var edge: Vector3 = Vector3(c.x, 0.0, c.y) + out * r
			var off: Vector3 = p - edge
			if off.length() < R:
				var n: Vector3 = off.normalized()
				p = edge + n * R
				v -= n * minf(v.dot(n), 0.0)
		elif l > r - R:
			var n: Vector3 = -out
			p = Vector3(c.x, p.y, c.y) + out * (r - R)
			var into: float = v.dot(n)
			if into < 0.0:
				v -= n * into * 1.3
				v.y *= 0.9
	var floor_y: float = NET_Y + 0.030 * mini(int(_in_net[_hole[i]]), 3)
	if p.y < floor_y:
		p.y = floor_y
		v = Vector3(v.x * 0.5, -v.y * 0.2, v.z * 0.5)
		_spin[i] *= 0.6
	where[i] = p
	_fall_v[i] = v
	_turn(i, _spin[i], d)
	if clock - _drop_at[i] > 0.75:
		down[i] = 2
		_in_net[_hole[i]] = int(_in_net[_hole[i]]) + 1
