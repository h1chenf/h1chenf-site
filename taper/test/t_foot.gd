extends RefCounted
## 崖脚（试验）和它带来的“画框”运镜：人在画框里走，镜头钉住；走出去才移到下一个，不过头，不把人丢在画外；灯下站住一下一下切近，一动就退；没写画框的房间照旧跟着人。


func run(t: Node) -> void:
	var m: Node3D = t.main
	var cam: Camera3D = m.cam
	var h: Node3D = m.hero
	var win: Window = m.get_window()
	var was: Vector2i = win.size
	win.size = Vector2i(1920, 1080)            # 画框是照 16 比 9 摆的，不开窗口时画面是方的，得先摆成一样
	m.enter_room("foot")
	var room: Node3D = m.room
	t.ok(room.stage != null and room.stage.env != null and room.stage.sun != null, "布景搭起来了，没有模型也搭得起来")
	t.ok(m.foes().is_empty(), "只有他一个人，没有怪", m.foes())
	var half: float = 16.0 / 9.0 * 0.5
	for i: int in room.frames.size():
		var f: Dictionary = room.frames[i]
		t.ok(float(f["x"]) - f["view"] * half >= room.left - 0.05 and float(f["x"]) + f["view"] * half <= room.right + 0.05, "画框“%s”照不到房间外面" % f["name"])
		t.ok(i == 0 or room.frames[i - 1]["to"] == f["from"], "画框一个挨一个，中间没有缝")
	# 在头一个画框里走，镜头一动不动
	await t.put(-15.0)
	cam.snap()
	t.near(cam.position.x, room.frames[0]["x"], 0.01, "进门镜头正对头一个画框")
	var moved: float = 0.0
	var at: float = cam.position.x
	t.hold("right")
	while h.position.x < -7.0:
		await t.ticks(1)
		moved = maxf(moved, absf(cam.position.x - at))
	t.ok(moved < 0.001, "人在画框里走，镜头不动", moved)
	# 一路走到灯下：镜头只往右，不倒着走；人一直在画里
	var back: float = 0.0
	var edge: float = 1.0
	var last: float = cam.position.x
	for i: int in 900:
		if h.position.x > 6.2:
			t.release()
		await t.ticks(1)
		back = maxf(back, last - cam.position.x)
		last = cam.position.x
		var sx: float = cam.unproject_position(h.position).x / cam.get_viewport().get_visible_rect().size.x
		edge = minf(edge, minf(sx, 1.0 - sx))
		if cam.hush > 0:
			break
	t.release()
	t.ok(back < 0.001, "镜头一路往右，不来回", back)
	t.ok(edge > 0.08, "人没走到画外去", edge)
	t.ok(cam.hush == 1 and cam.view == float(room.hush["views"][0]), "灯下站住，一下子切近", [cam.hush, cam.view])
	await t.ticks(cam.HUSH_HOLD + 2)
	t.ok(cam.hush == 2 and cam.view == float(room.hush["views"][1]), "再切一下", [cam.hush, cam.view])
	t.near(cam.position.x, room.hush["x"], 0.01, "两下切在同一根轴上")
	t.hold("left")
	await t.ticks(12)
	t.release()
	t.ok(cam.hush == 0 and cam.view < 9.0, "一动就不切了，慢慢退，不是跳回去", [cam.hush, cam.view])
	# 走出画框、前头没有下一幅：镜头稳稳追上他，左右上下都不一下子甩过去
	var all: Array[Dictionary] = room.frames
	await t.put(0.0)
	cam.snap()
	var lone: Array[Dictionary] = [all[cam.frame].merged({"y": 1.0}, true)]
	room.frames = lone
	cam.snap()
	t.hold("right")
	t.hold("run")
	var where: Vector2 = cam._at
	var speed: Vector2 = Vector2.ZERO
	var jolt: Vector2 = Vector2.ZERO
	for i: int in 150:
		await t.ticks(1)
		var v: Vector2 = (cam._at - where) * 60.0
		jolt = jolt.max((v - speed).abs())
		speed = v
		where = cam._at
	t.release()
	t.ok(cam.frame == -1 and jolt.x < 3.0 and jolt.y < 1.0, "走出画框，镜头稳稳追上，不甩过去", [cam.frame, jolt])
	room.frames = all
	cam.snap()
	await t.put(0.0)
	# 硬要看哪一种镜头的时候，画框让开
	cam.force = cam.CLOSE
	await t.ticks(2)
	t.ok(cam.frame == -1, "硬要特写，画框让开")
	cam.force = cam.PLAY
	win.size = was
	m.enter_room("grey")
	await t.put(0.0)
	t.ok(cam.frame == -1 and cam.hush == 0, "没写画框的房间照旧跟着人")
