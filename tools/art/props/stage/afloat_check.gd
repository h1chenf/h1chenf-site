extends SceneTree
## 漂箱子会不会动的自检，不开窗口：godot --headless --path stage --script res://afloat_check.gd -- <模型文件夹>
## 模型在哪儿够高，跟 afloat.gd 那张表对不对得上；人从一米二高落上去，坐到水面就停；人走了浮回来。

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
	var dir: String = OS.get_cmdline_user_args()[0]
	for name_: String in Afloat.BOXES:
		await _one(dir.path_join(name_ + ".glb"), name_)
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
	for i: int in 180:
		await physics_frame
		low = minf(low, m.position.y)
		if b.held and absf(m.position.y) > 0.03:
			still = i / 60.0
		lost += 1 if i > 60 and not m.is_on_floor() else 0
		gap = maxf(gap, _torn(b))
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
	_ok(high > 0.01 and high < 0.09 and absf(b._now.y) < 0.03, "人走了浮回来，最高冒过头 %.3f 米，七秒后差 %.3f 米" % [high, b._now.y])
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
