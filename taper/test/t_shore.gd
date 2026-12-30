extends RefCounted
## 崖脚前一间（试验）：一个画面从头用到尾，镜头不动、人不出画；往左走到台阶脚、往右走到口子边上，两头都停得住；
## 他从树和石头跟前走过去，身后一直垫着自己带亮的雾，不会糊进黑里。


func run(t: Node) -> void:
	var m: Node3D = t.main
	var cam: Camera3D = m.cam
	var h: Node3D = m.hero
	var win: Window = m.get_window()
	var was: Vector2i = win.size
	win.size = Vector2i(1920, 1080)
	m.enter_room("shore")
	var room: Node3D = m.room
	t.ok(room.stage != null and room.stage.env != null, "布景搭起来了，没有模型也搭得起来")
	t.ok(m.foes().is_empty(), "只有他一个人，没有怪", m.foes())
	var f: Dictionary = room.frames[0]
	var half: float = f["view"] * 16.0 / 9.0 * 0.5
	t.ok(room.frames.size() == 1 and f["x"] - half >= room.left and f["x"] + half <= room.right, "就一个画面，照不到房间外面", f)
	await t.put(-2.0)
	cam.snap()
	var at: Vector3 = cam.position
	var moved: float = 0.0
	var gap: float = 0.0
	var edge: float = 1.0
	var ends: PackedFloat32Array = []
	for dir: String in ["left", "right"]:
		t.hold(dir)
		for i: int in 600:
			await t.ticks(1)
			moved = maxf(moved, cam.position.distance_to(at))
			gap = maxf(gap, absf(h.position.y - room.height(h.position.x)))
			var s: float = cam.unproject_position(h.position).x / cam.get_viewport().get_visible_rect().size.x
			edge = minf(edge, minf(s, 1.0 - s))
		t.release()
		ends.append(h.position.x)
	t.ok(ends[0] < -2.8 and ends[0] > -4.0, "往左走得到换回台阶那间的地方，再过去走不动", ends[0])
	t.ok(ends[1] > 9.2 and ends[1] < 9.8, "往右走得到换到断墙那间的地方，再过去走不动", ends[1])
	t.ok(moved < 0.005, "从头走到尾，镜头一动不动", moved)
	t.ok(gap < 0.03, "脚一直贴着路", gap)
	t.ok(edge > 0.01, "人没走到画外去", edge)
	# 石头挡住了逆光：树和大石头跟前那八米，每一处身后都得有一块自己带亮的雾
	var bare: PackedFloat32Array = []
	for k: int in 80:
		var x: float = 1.6 + 0.1 * k
		var lit: bool = false
		for n: String in room.stage.GLIMMER:
			var v: FogVolume = room.stage.get_node(n) as FogVolume
			lit = lit or (v.position.z < 0.0 and absf(x - v.position.x) < v.size.x * 0.5 - 0.2)
		if not lit:
			bare.append(x)
	t.ok(bare.is_empty(), "树和石头跟前，身后处处有雾衬着", bare)
	# 这几块雾薄，要知道镜头在哪、远近分几格，才量得匀；不报给它，站着不动也一秒十二下地忽明忽暗
	var told: Array = room.stage._puffs.map(func(f: ShaderMaterial) -> bool: return f.get_shader_parameter("eye") == m.cam.global_position and f.get_shader_parameter("cells") == 64.0)
	t.ok(told.size() == room.stage._fogs().size() and not false in told, "镜头在哪、雾分几格，每块雾都知道", told)
	win.size = was
	m.enter_room("grey")
	await t.put(0.0)
