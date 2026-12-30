extends SceneTree
## 漂箱子会不会动的自检，不开窗口：godot --headless --path stage --script res://afloat_check.gd -- <模型文件夹> [只查哪几口]
## 模型在哪儿够高，跟 afloat.gd 那张表对不对得上；人从一米二高落上去，坐到水面就停；人走了浮回来，水底下没做的那截不许晃出水面。

const Afloat: Script = preload("res://afloat.gd")
var bad: int = 0


class Man extends CharacterBody3D:
	func _init() -> void:
		var c: CollisionShape3D = CollisionShape3D.new()
		var s: CapsuleShape3D = CapsuleShape3D.new()
		s.radius = 0.2
		s.height = 1.6
		c.shape = s
		c.position.y = 0.8
		add_child(c)
		floor_snap_length = 0.17

	func _physics_process(delta: float) -> void:
		velocity = Vector3(0, -0.5 if is_on_floor() else velocity.y - 28.58 * delta, 0)
		move_and_slide()


func _initialize() -> void:
	_run()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	for name_: String in Afloat.BOXES:
		if args.size() < 2 or name_ in args:
			await _one(args[0].path_join(name_ + ".glb"), name_)
	print("全部通过" if bad == 0 else "有 %d 处不对" % bad)
	quit(mini(bad, 1))


func _ok(yes: bool, what: String) -> void:
	bad += 0 if yes else 1
	print(("  ✓ " if yes else "  ✗ ") + what)


func _wait(sec: float) -> void:
	for i: int in int(sec * 60.0):
		await physics_frame


func _one(path: String, name_: String) -> void:
	print(name_)
	var doc: GLTFDocument = GLTFDocument.new()
	var st: GLTFState = GLTFState.new()
	if doc.append_from_file(path, st) != OK:
		_ok(false, "打不开 " + path)
		return
	var b: AnimatableBody3D = Afloat.new()
	b.build(name_, doc.generate_scene(st), 0.0)
	root.add_child(b)
	var lids: Array = b.set_["lids"]
	for q: Array in lids:
		var top: Array = _lid(b, q)
		_ok(absf(top[0] - q[4]) < 0.014, "扳平了以后盖子高 %.3f，表上写 %.3f" % [top[0], q[4]])
		_ok(absf(top[1] - q[2]) < 0.035 and absf(top[2] - q[3]) < 0.035, "盖子半长半宽 %.2f × %.2f，表上写 %.2f × %.2f" % [top[1], top[2], q[2], q[3]])
	await _wait(4.0)
	var rest: Array = b.set_["rest"]
	var free: Vector3 = b._now
	_ok(absf(free.y) < 0.03 and absf(free.x - rest[1]) < 2.0 and absf(free.z - rest[2]) < 2.5, "没人的时候上下 %.3f 米，歪 %.1f°、%.1f°" % [free.y, free.x, free.z])
	var on: Array = lids[-1]                                 # 两口一起的那只站矮的那口
	var m: Man = Man.new()
	m.position = Vector3(on[0] * cos(deg_to_rad(rest[0])), 1.2, 0.0)
	root.add_child(m)
	var low: float = 9.0
	var still: float = 0.0
	var lost: int = 0
	var gap: float = 0.0
	var cut: PackedVector3Array = _cut(b)
	var peep: float = _top(b, cut)
	for i: int in 180:
		await physics_frame
		low = minf(low, m.position.y)
		if b.held and absf(m.position.y) > 0.03:
			still = i / 60.0
		lost += 1 if i > 60 and not m.is_on_floor() else 0
		gap = maxf(gap, _torn(b))
		peep = maxf(peep, _top(b, cut))
	_ok(absf(m.position.y) < 0.03, "人站住以后，脚离水面 %.3f 米" % m.position.y)
	_ok(low < -0.015 and low > -0.10, "落上去那一下最深沉到 %.3f 米" % low)
	_ok(still < 1.6 and lost == 0, "从半空算起 %.2f 秒坐稳，站着的时候没离过地" % still)
	m.position.x += 0.28
	await _wait(1.5)
	var tip: float = (b.global_transform.basis * Vector3.RIGHT).y
	_ok(m.is_on_floor() and tip < -0.01 and m.position.y < 0.01 and m.position.y > -0.08, "往右头挪二十八厘米，右头往下歪 %.1f°，脚离水面 %.3f 米" % [rad_to_deg(asin(-tip)), m.position.y])
	m.queue_free()
	var high: float = -9.0
	for i: int in 420:
		await physics_frame
		high = maxf(high, b._now.y)
		gap = maxf(gap, _torn(b))
		peep = maxf(peep, _top(b, cut))
	_ok(high > 0.01 and high < 0.09 and absf(b._now.y) < 0.03, "人走了浮回来，最高冒过头 %.3f 米，七秒后差 %.3f 米" % [high, b._now.y])
	_ok(cut.size() > 100 and peep < -0.015, "箱身的底边，晃得最高的一回还在水底下 %.3f 米（四面一共 %d 处）" % [-peep, cut.size()])
	if b.set_.has("tail"):
		_ok(gap < 0.002, "漂着的那截跟箱子最多错开 %.3f 米" % gap)
	b.queue_free()
	await _wait(0.1)


## 盖子有多高、半长、半宽，照网格量：朝上的点里取当中那个高度
func _lid(b: AnimatableBody3D, q: Array) -> Array:
	var ys: Array[float] = []
	var hx: float = 0.0
	var hz: float = 0.0
	for m: MeshInstance3D in b._look.find_children("*", "MeshInstance3D", true, false):
		var a: Array = m.mesh.surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		for i: int in v.size():
			var p: Vector3 = b._look.basis * v[i]
			if (b._look.basis * n[i]).y > 0.95 and absf(p.y - q[4]) < 0.03 and absf(p.x - q[0]) < q[2] + 0.05 and absf(p.z - q[1]) < q[3] + 0.05:
				ys.append(p.y)
				hx = maxf(hx, absf(p.x - q[0]))
				hz = maxf(hz, absf(p.z - q[1]))
	ys.sort()
	return [ys[ys.size() / 2] if not ys.is_empty() else -9.0, hx, hz]


## 接着箱子的那头跟箱子错开多远
func _torn(b: AnimatableBody3D) -> float:
	if not b.set_.has("tail"):
		return 0.0
	var near: Vector3 = b.set_["tail"][0]
	return (b._tail.global_transform * near).distance_to(b.global_transform * (b._look.basis * near))


## 沉在水里的板没有做到底。箱子四面的板，每隔两厘米取一处最低的地方（扳平了的位置）：这些点一露出水面，箱子就像悬着
func _cut(b: AnimatableBody3D) -> PackedVector3Array:
	var low: Dictionary = {}
	for m: MeshInstance3D in b._look.find_children("*", "MeshInstance3D", true, false):
		var a: Array = m.mesh.surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var x: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for i: int in x.size():
			var p: Vector3 = b._look.basis * v[x[i]]
			var q: Vector3 = b._look.basis * v[x[i + 1 if i % 3 < 2 else i - 2]]
			for t: int in int(p.distance_to(q) / 0.01) + 1:
				var o: Vector3 = p.move_toward(q, t * 0.01)
				for n: int in b.set_["lids"].size():
					var d: Array = b.set_["lids"][n]
					var side: Vector2 = Vector2((o.x - d[0]) / d[2], (o.z - d[1]) / d[3])
					var ends: bool = absf(side.x) > absf(side.y)                 # 左右两头的板，还是前后的板
					var out: float = absf(side.x) if ends else absf(side.y)
					var col: int = roundi((o.z - d[1] if ends else o.x - d[0]) / 0.02)
					if out > 1.06 or out < 0.84 or absf(col * 0.02) + 0.01 > 0.84 * (d[3] if ends else d[2]):
						continue                                      # 不挨着四面的板：里头垫的、伸出去的竿子；四个角上只有盖子的边，也不算
					var k: Vector4i = Vector4i(n, 0 if ends else 1, int(signf(side.x if ends else side.y)), col)
					if not low.has(k) or low[k].y > o.y:
						low[k] = o
	return PackedVector3Array(low.values())


func _top(b: AnimatableBody3D, cut: PackedVector3Array) -> float:
	var y: float = -9.0
	for p: Vector3 in cut:
		y = maxf(y, (b.global_transform * p).y)
	return y
