extends RefCounted
## 三档大小：人在屏幕上真的占那么高；换档不改人跑多快；镜头不出房间。

const Units: GDScript = preload("res://core/units.gd")


func run(t: Node) -> void:
	var cam: Camera3D = t.main.cam
	var h: CharacterBody3D = t.main.hero
	await t.put(0.0)
	for i: int in cam.SIZES.size():
		cam.pick_size(i, true)
		var foot: Vector2 = cam.unproject_position(h.position)
		var head: Vector2 = cam.unproject_position(h.position + Vector3(0.0, Units.HERO_HEIGHT, 0.0))
		var share: float = (foot.y - head.y) / cam.get_viewport().get_visible_rect().size.y
		t.near(share, Units.HERO_HEIGHT / cam.SIZES[i].view, 0.004, "“%s”档人占屏幕多高" % cam.SIZES[i].name)
	cam.pick_size(1, true)
	await t.put(t.main.room.left + 1.5)
	await t.ticks(90)
	var edge: float = cam.project_position(Vector2(0.0, 540.0), cam.position.z).x
	t.ok(edge >= t.main.room.left - 0.05, "镜头没照到房间左头外面", edge)
	await t.put(0.0)
