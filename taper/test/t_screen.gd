extends RefCounted
## 屏幕不是 16 比 9 的时候（笔记本多是 16 比 10）：填了画框的房间，左右和底边露到哪儿跟 16 比 9 一模一样，只在头顶多露一条；
## 人走到两头镜头照样不动，也不会走到画外去。没填画框的房间照旧。


func run(t: Node) -> void:
	var m: Node3D = t.main
	var win: Window = m.get_window()
	var was: Vector2i = win.size
	var many: int = 0
	for id: String in DirAccess.get_directories_at("res://rooms/"):
		if not FileAccess.file_exists("res://rooms/%s/%s_room.gd" % [id, id]):
			continue
		m.enter_room(id)
		if m.room.frames.is_empty():
			continue
		many += 1
		var off: PackedStringArray = []
		for f: Dictionary in m.room.frames:
			var x: float = clampf(f["x"], f["from"] + 1.0, f["to"] - 1.0)
			await t.put(x, m.room.height(x))
			win.size = Vector2i(1920, 1080)
			m.cam.snap()
			var plain: Rect2 = _sees(m)
			win.size = Vector2i(2560, 1600)
			m.cam.snap()
			var tall: Rect2 = _sees(m)
			if absf(plain.position.x - tall.position.x) > 0.03 or absf(plain.end.x - tall.end.x) > 0.03:
				off.append("%s：左右本来 %.2f 到 %.2f，现在 %.2f 到 %.2f" % [f["name"], plain.position.x, plain.end.x, tall.position.x, tall.end.x])
			if absf(plain.position.y - tall.position.y) > 0.01 or tall.end.y - plain.end.y < 0.6:
				off.append("%s：底边本来 %.2f，现在 %.2f；顶上本来 %.2f，现在 %.2f" % [f["name"], plain.position.y, tall.position.y, plain.end.y, tall.end.y])
		t.ok(off.is_empty(), "%s：16 比 10 的屏幕上，左右、底边跟 16 比 9 一样，头顶多一条" % id, off)
	t.ok(many >= 4, "填了画框的房间都量到了", many)

	# 最容易露馅的是只有一个画面的房间：走到换房间的地方，镜头也不许动
	win.size = Vector2i(2560, 1600)
	m.enter_room("shore")
	await t.put(0.0)
	m.cam.snap()
	var at: Vector3 = m.cam.position
	var moved: float = 0.0
	var edge: float = 1.0
	for dir: String in ["left", "right"]:
		t.hold(dir)
		for i: int in 600:
			await t.ticks(1)
			moved = maxf(moved, m.cam.position.distance_to(at))
			var s: float = m.cam.unproject_position(m.hero.position).x / m.cam.get_viewport().get_visible_rect().size.x
			edge = minf(edge, minf(s, 1.0 - s))
		t.release()
	t.ok(moved < 0.005 and edge > 0.01, "16 比 10 的屏幕上从头走到尾，镜头不动，人不出画", [moved, edge])

	m.enter_room("grey")
	await t.put(0.0)
	m.cam.snap()
	t.near(_sees(m).size.x / m.cam.view, 1.6, 0.01, "没填画框的房间照旧：屏幕多宽就露多宽")
	win.size = was
	m.enter_room("grey")
	await t.put(0.0)


## 他走的那一面（z 0）上，画面露到哪儿。引擎自带的 project_ray_normal 不认取景框的偏移，照投影自己反着算。
func _sees(m: Node3D) -> Rect2:
	var back: Projection = m.cam.get_camera_projection().inverse()
	var p: PackedVector3Array = []
	for c: Vector2 in [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1)]:
		var q: Vector4 = back * Vector4(c.x, c.y, 0.5, 1.0)
		var from: Vector3 = m.cam.global_position
		var ray: Vector3 = m.cam.global_transform.basis * (Vector3(q.x, q.y, q.z) / q.w)
		p.append(from - ray * (from.z / ray.z))
	return Rect2(p[0].x, p[2].y, p[1].x - p[0].x, p[3].y - p[2].y)
