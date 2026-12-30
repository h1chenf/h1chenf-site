extends RefCounted
## 底图用：在给定的地方拍一张游戏里的真画面，同时把镜头的位置、取景框和一串已知点落在屏幕哪儿都写下来，好核对底图上的框。由 make.sh 用 --script 带起来。
## --at=名字:房间:左右[:脸朝哪];…  --out=文件夹  --tag=镜头写进 cam_哪个.json
func run(m: Node3D) -> void:
	m.slow_ok = false
	m.picks.keep = false
	m.hud.help = false
	var h: CharacterBody3D = m.hero
	h.pad.ghost = true
	var note: Array = []
	RenderingServer.render_loop_enabled = false           # 只在要拍的那几帧画，要配 --fixed-fps 60
	for at: String in (m.args["at"] as String).split(";", false):
		var p: PackedStringArray = at.split(":")
		m.enter_room(p[1])
		for f: Node in m.get_tree().get_nodes_in_group("foe"):
			f.queue_free()                                      # 只拍地方，不拍怪
		await m.get_tree().process_frame
		var x: float = float(p[2])
		h.reset(Vector2(x, m.room.height(x) + 0.02), int(p[3]) if p.size() > 3 else 1)
		m.cam.snap()
		for i: int in 20: await m.get_tree().physics_frame
		m.cam.snap()
		m.cam.step(0.0)
		RenderingServer.render_loop_enabled = true
		for i: int in 2:
			await m.get_tree().process_frame
			await RenderingServer.frame_post_draw
		m.get_viewport().get_texture().get_image().save_png("%s/%s.png" % [m.args["out"], p[0]])
		RenderingServer.render_loop_enabled = false
		var c: Camera3D = m.cam
		var o: Vector3 = m.room.origin
		var pts: Array = []
		for q: Vector3 in [Vector3(0, 0, 0), Vector3(-6, 4, -5), Vector3(6, 1, -10), Vector3(3, 6, -25), Vector3(-8, 0, 1.6)]:
			var w: Vector3 = Vector3(c.position.x, h.position.y, 0.0) + q
			var s: Vector2 = c.unproject_position(w)
			pts.append([w.x + o.x, w.y + o.y, w.z + o.z, s.x, s.y])
		var size: Vector2 = m.get_viewport().get_visible_rect().size
		note.append({"name": p[0], "room": p[1], "hero": [h.position.x + o.x, h.position.y + o.y, o.z], "cam": [c.position.x + o.x, c.position.y + o.y, c.position.z + o.z],
			"tilt": c.rotation.x, "view": c.view, "open": c.open, "size": c.size, "near": c.near, "off": [c.frustum_offset.x, c.frustum_offset.y], "screen": [size.x, size.y], "pts": pts})
	var f: FileAccess = FileAccess.open("%s/cam_%s.json" % [m.args["out"], m.args["tag"]], FileAccess.WRITE)
	f.store_string(JSON.stringify(note, "\t"))
	f.close()
	m.get_tree().quit()
