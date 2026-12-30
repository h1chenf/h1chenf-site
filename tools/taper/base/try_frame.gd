extends RefCounted
## 排画框用：在现在的灰模里，照给定的画框拍一张，看切在哪儿。给了水面，就再从水底下反着拍一张（名字后头加“_倒”），上下翻过来就是倒影。
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path taper --fixed-fps 60 --resolution 1920x1080 -- --room=grey --script=$PWD/tools/taper/base/try_frame.gd --out=文件夹 "--at=名字:房间:人x:正中x:一屏:镜头照多高的地摆[:水面多高];…"
## 左右、高低照那间房自己的原点（晒坪、廊桥的 x 是底图减 16，高低减 6）。镜头照多高的地摆 = 路面高，脚在三成；再加一成的一屏，脚就到两成。
func run(m: Node3D) -> void:
	m.slow_ok = false
	m.picks.keep = false
	m.hud.help = false
	var h: CharacterBody3D = m.hero
	h.pad.ghost = true
	RenderingServer.render_loop_enabled = false           # 只在要拍的那几帧画，要配 --fixed-fps 60
	for at: String in (m.args["at"] as String).split(";", false):
		var p: PackedStringArray = at.split(":")
		m.enter_room(p[1])
		for f: Node in m.get_tree().get_nodes_in_group("foe"):
			f.queue_free()                                      # 只拍地方，不拍怪
		await m.get_tree().process_frame
		var x: float = float(p[2])
		h.reset(Vector2(x, m.room.height(x) + 0.02), 1)
		m.cam.snap()
		for i: int in 20: await m.get_tree().physics_frame
		m.set_physics_process(false)                          # 钉住，不让镜头自己走
		m.set_process(false)
		m.room.left = -INF
		m.room.right = INF
		m.cam.view = float(p[4])
		m.cam._at = Vector2(float(p[3]), float(p[5]))
		m.cam.open = 0.0
		for flip: bool in ([false, true] if p.size() > 6 else [false]):
			m.cam._place()
			if flip:
				m.cam.position.y = 2.0 * float(p[6]) - m.cam.position.y
				m.cam.rotation.x = -m.cam.rotation.x
			RenderingServer.render_loop_enabled = true
			for i: int in 2:
				await m.get_tree().process_frame
				await RenderingServer.frame_post_draw
			m.get_viewport().get_texture().get_image().save_png("%s/%s%s.png" % [m.args["out"], p[0], "_倒" if flip else ""])
			RenderingServer.render_loop_enabled = false
		m.set_physics_process(true)
		m.set_process(true)
	m.get_tree().quit()
