extends RefCounted
## 塌石（试验）：他一路走过来镜头一丝不动；走到车把跟前过不去，站住了，镜头再往右让一米半；人不出画，画框照不到房间外面。


func run(t: Node) -> void:
	var m: Node3D = t.main
	var cam: Camera3D = m.cam
	var h: Node3D = m.hero
	var win: Window = m.get_window()
	var was: Vector2i = win.size
	win.size = Vector2i(1920, 1080)
	m.enter_room("fall")
	var room: Node3D = m.room
	t.ok(room.stage != null and room.stage.env != null, "布景搭起来了，没有模型也搭得起来")
	t.ok(m.foes().is_empty(), "只有他一个人，没有怪", m.foes())
	for f: Dictionary in room.frames:
		var half: float = f["view"] * 16.0 / 9.0 * 0.5
		t.ok(f["x"] - half >= room.left - 0.05 and f["x"] + half <= room.right + 0.06, "画框“%s”照不到房间外面" % f["name"], [f["x"] - half, f["x"] + half])
	await t.put(-8.0)
	cam.snap()
	var at: Vector3 = cam.position
	var moved: float = 0.0
	var edge: float = 1.0
	t.hold("right")
	for i: int in 420:
		await t.ticks(1)
		if h.position.x < -3.4:
			moved = maxf(moved, cam.position.distance_to(at))
		var x: float = cam.unproject_position(h.position).x / cam.get_viewport().get_visible_rect().size.x
		edge = minf(edge, minf(x, 1.0 - x))
	t.release()
	await t.ticks(150)
	t.ok(h.position.x > -2.2 and h.position.x < -1.8, "走到车把跟前就过不去了，车把不从他身上穿过去", h.position.x)
	t.near(h.position.y, 0.0, 0.02, "脚一直在路面上")
	t.ok(moved < 0.01, "他一路走过来，镜头没动过", moved)
	t.near(cam.position.x - at.x, 1.5, 0.05, "他站住以后，镜头往右让了一米半")
	t.ok(edge > 0.02, "人没走到画外去", edge)
	win.size = was
	m.enter_room("grey")
	await t.put(0.0)
