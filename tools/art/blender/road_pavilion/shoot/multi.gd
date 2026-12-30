extends RefCounted
## 连着拍几张：--list=名字:人站哪:哪种镜头:脸朝哪,…（0 平时 1 特写 2 看景）  不交
func run(m: Node3D) -> void:
	var tree: SceneTree = m.get_tree()
	m.slow_ok = false
	m.sound.on = false
	m.room.look.visible = false
	Engine.max_fps = 0
	await tree.physics_frame
	await tree.process_frame
	var had: Array = m.room.sights.duplicate()
	for q: String in str(m.args["list"]).split(",", false):
		var a: PackedStringArray = q.split(":")
		m.set_physics_process(true)
		m.hero.reset(Vector2(float(a[1]), 0.0))
		m.hero.facing = int(a[3]) if a.size() > 3 else 1
		m.cam.force = int(a[2])
		m.room.sights.assign([] if int(a[2]) == 0 else had)
		m.cam.snap()
		RenderingServer.render_loop_enabled = false
		for i: int in 30:
			await tree.physics_frame
		RenderingServer.render_loop_enabled = true
		for i: int in 14:
			await tree.physics_frame
		m.set_physics_process(false)
		m.hud.visible = false
		if m.args.has("view"):
			m.cam.view = float(m.args["view"])
			m.cam._at = m.cam._goal()
			m.cam._at.x += float(m.args.get("dx", "0"))
			m.cam._place()
		for i: int in 2:
			await RenderingServer.frame_post_draw
		m.get_viewport().get_texture().get_image().save_png("%s/%s.png" % [OS.get_environment("OUTD"), a[0]])
		print("拍好了 ", a[0], " 镜头 x ", snappedf(m.cam.position.x, 0.01), " 一屏 ", m.cam.view, " 三角面 ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	tree.quit()
