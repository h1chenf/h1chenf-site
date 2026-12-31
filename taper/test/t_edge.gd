extends RefCounted
## 崖边路和下崖的台阶（试验）：在灯边歇脚镜头不换画；走过灯退一档；顺着十七级台阶走下去、走回来脚都贴着，镜头高低不动，人不出画。
## 台阶底下那段路跟崖脚前一间是同一段，两边摆的东西对得上。

const Shore: GDScript = preload("res://rooms/shore/shore_set.gd")
const Edge: GDScript = preload("res://rooms/edge/edge_set.gd")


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
	var fog: String = ((room.stage.get_node("水上的雾") as FogVolume).material as ShaderMaterial).shader.code
	t.ok(fog.contains("float up = OBJECT_POSITION.y") and not fog.contains("float up = 1000.0") and fog.contains("min(-SDF, up)"), "水上那层雾的顶一起一伏，不是一条直线")
	for q: Array in Shore.THINGS:
		if not q[0] in ["zc_slab_end", "zc_fence_slump"]:
			continue
		var at: Vector3 = (q[1] as Vector3) + Vector3(13.0, -3.2, 0.0)
		var here: bool = false
		for e: Array in Edge.THINGS:
			here = here or ((q[0] as String).split(":")[0] == e[0] and at.distance_to(e[2]) < 0.02)
		t.ok(here, "台阶底下那段路，崖脚前一间摆了 %s，这边同一处也有" % q[0], at)
	# 底下那段路照崖脚前一间的单子铺，件件错开 13 米、低 3.2 米；没拿齐就都用老路面，不许一半一半
	var laid: Array = room.stage.get_children().filter(func(n: Node) -> bool: return n is Node3D and n.position.y < -3.0 and Shore.WAYS.any(func(w: Array) -> bool: return absf(n.position.x - w[1] - 13.0) < 0.001) and absf(n.position.z - 0.75) < 0.4)
	var full: bool = Shore.WAYS.all(func(w: Array) -> bool: return room.stage._have(w[0]))
	var old: bool = room.stage.find_children("road_low*", "MeshInstance3D", true, false).any(func(n: Node) -> bool: return not n.is_queued_for_deletion())
	t.ok(laid.size() == (Shore.WAYS.size() if full else 0) and not (full and old), "底下那段路一截一个样，跟崖脚前一间铺的一样", [laid.size(), full, old])
	t.ok(room.stage.SHORE == Vector3(13.0, -3.2, 0.0), "台阶底下那条水岸，跟崖脚前一间是同一条，也在同一处", room.stage.SHORE)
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
	# 远山、崖、水岸、近处的黑石头，正式的件拿来了就要摆上，自己垒的顶着的那块要撤掉，不能叠在一起
	var due: Dictionary[String, Array] = {"edge": [["zc_far_d", "cliff_left"], ["zc_shore_f", ""]], "shore": [["zc_far_e", "cliff_left"], ["zc_shore_f", "under"]],
		"foot": [["zc_far_f", "cliff"], ["zc_shore_d", "bank"], ["zc_shore_e", "mud"], ["zc_toe_b", ""], ["zc_toe_c", ""]], "fall": [["zc_fall_b", "cliff_far"], ["zc_shore_g", "mud"], ["zc_toe_d", ""]]}
	for id: String in due:
		m.enter_room(id)
		await t.ticks(2)
		var wrong: PackedStringArray = []
		for q: Array in due[id]:
			if not m.room.stage._have(q[0]):
				continue
			if m.room.stage.get_node_or_null(q[0]) == null:
				wrong.append("没摆 " + q[0])
			if q[1] != "" and m.room.stage.find_child(q[1], true, false) != null:
				wrong.append("没撤 " + q[1])
		t.ok(wrong.is_empty(), "%s：远山、崖、水岸摆的是正式的件，顶着的撤了" % id, wrong)
	m.enter_room("grey")
	await t.put(0.0)
