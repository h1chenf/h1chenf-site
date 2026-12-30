extends RefCounted
## 崖边路和下崖的台阶（试验）：在灯边歇脚镜头不换画；走过灯退一档；顺着十七级台阶走下去、走回来脚都贴着，镜头高低不动，人不出画。


func run(t: Node) -> void:
	var m: Node3D = t.main
	var cam: Camera3D = m.cam
	var h: Node3D = m.hero
	var win: Window = m.get_window()
	var was: Vector2i = win.size
	win.size = Vector2i(1920, 1080)
	m.enter_room("edge")
	var room: Node3D = m.room
	t.ok(room.stage != null and room.stage.env != null, "布景搭起来了，没有模型也搭得起来")
	t.ok(m.foes().is_empty(), "只有他一个人，没有怪", m.foes())
	var half: float = 16.0 / 9.0 * 0.5
	for f: Dictionary in room.frames:
		t.ok(float(f["x"]) - f["view"] * half >= room.left - 0.05 and float(f["x"]) + f["view"] * half <= room.right + 0.06, "画框“%s”照不到房间外面" % f["name"])
	await t.put(0.0)
	cam.snap()
	t.hold("right")
	while h.position.x < 1.7:
		await t.ticks(1)
	t.release()
	t.ok(cam.frame == 0 and cam.view == 10.5, "在灯边走动，还是崖边路那一幅", [cam.frame, cam.view])
	var low: float = 0.0
	var gap: float = 0.0
	var edge: float = 1.0
	for dir: String in ["right", "left"]:
		t.hold(dir)
		var y0: float = cam.position.y
		for i: int in 900:
			await t.ticks(1)
			if (dir == "right" and h.position.x > 10.5) or (dir == "left" and h.position.x < 3.4):
				break
			if dir == "left":
				low = maxf(low, absf(cam.position.y - y0))          # 已经退到位了，来回上台阶高低一丝不动
			gap = maxf(gap, absf(h.position.y - room.height(h.position.x)))
			var s: Vector2 = cam.unproject_position(h.position) / cam.get_viewport().get_visible_rect().size
			edge = minf(edge, minf(minf(s.x, 1.0 - s.x), 1.0 - s.y))
		t.release()
		await t.ticks(90)
		if dir == "right":
			t.near(h.position.y, -3.2, 0.03, "一路走到台阶底下")
			t.near(cam.view, 14.0, 0.05, "退到看景那一档，停住了")
	t.near(h.position.y, 0.0, 0.03, "又走回台阶顶上")
	t.ok(gap < 0.06, "上下台阶，脚一直贴着", gap)
	t.ok(low < 0.01, "人上下台阶，镜头高低不动", low)
	t.ok(edge > 0.03, "人没走到画外去", edge)
	win.size = was
	m.enter_room("grey")
	await t.put(0.0)
