extends RefCounted
## 拍一段走过去的片子：从左头站一会儿，一路走到灯下站住，看镜头怎么在画框之间移、怎么在灯下切近。一张张存 png，再用 ffmpeg 拼。
##   godot --path taper --rendering-method forward_plus --rendering-driver vulkan --resolution 1280x720 --fixed-fps 60 -- --room=foot（或者 edge）--film-tier=0 --script=res://rooms/foot/walk.gd --out=<文件夹>
##     [--secs=几秒] [--fps=30] [--to=走到哪站住] [--log 只记镜头走到哪，不出图]
## 必须带 --fixed-fps 60。


func run(m: Node3D) -> void:
	var a: Dictionary = m.args
	var tree: SceneTree = m.get_tree()
	var dir: String = a.get("out", "user://")
	DirAccess.make_dir_recursive_absolute(dir)
	m.slow_ok = false
	m.sound.on = false
	m.hud.help = false
	m.room.look.visible = false
	Engine.max_fps = 0
	var step: int = 60 / int(a.get("fps", "30"))
	var to: float = float(a.get("to", "6.3"))
	var said: PackedStringArray = []
	m.hero.reset(m.room.spawn)
	m.cam.snap()
	for i: int in 24:
		await tree.physics_frame
	for i: int in int(float(a.get("secs", "18")) * 60.0):
		if i == 60:
			Input.action_press("right")
		if m.hero.position.x > to:
			Input.action_release("right")
		m.hud.visible = false
		if a.has("log"):
			RenderingServer.render_loop_enabled = false
		else:
			RenderingServer.render_loop_enabled = i % step == 0          # 要 --fixed-fps；不出图的那几格不画
			if i % step == 0:
				await RenderingServer.frame_post_draw
				m.get_viewport().get_texture().get_image().save_png(dir.path_join("%04d.png" % (i / step)))
		if i % 15 == 0:
			said.append("%.2f 秒　人 %.2f　镜头 %.2f　一屏 %.2f　画框 %d　切 %d" % [i / 60.0, m.hero.position.x, m.cam._at.x, m.cam.view, m.cam.frame, m.cam.hush])
		await tree.physics_frame
	Input.action_release("right")
	print("\n".join(said))
	tree.quit()
