extends SceneTree
## 画图标：游戏里那颗 9 号球，底是透明的。
## godot --path game -s ../tools/billiards/pack/make_icon.gd -- <绝对路径/icon.png>（要能渲染，不能加 --headless）
const Stage: GDScript = preload("res://billiards/look/stage.gd")

func _initialize() -> void:
	_go.call_deferred()

func _go() -> void:
	var v: SubViewport = SubViewport.new()
	v.size = Vector2i(1024, 1024)
	v.transparent_bg = true
	v.own_world_3d = true
	v.msaa_3d = Viewport.MSAA_4X
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(v)
	var s: Node3D = Stage.new()
	v.add_child(s)
	for c: Node in s.get_children():
		if c is Node3D and not s.balls.has(c):
			c.visible = false
		if c is WorldEnvironment:
			c.environment = null
	s.set_ball(9, Vector3(0, 0.25, 0), Quaternion.from_euler(Vector3(-0.12, 0.10, 0.10)), true, false)
	s.flush()
	var cam: Camera3D = Camera3D.new()
	cam.fov = 12.0
	cam.near = 0.02
	v.add_child(cam)
	cam.look_at_from_position(Vector3(0.0, 0.36, 0.29), Vector3(0, 0.25, 0), Vector3.UP)
	cam.make_current()
	for _k: int in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var im: Image = v.get_texture().get_image()
	im.resize(256, 256, Image.INTERPOLATE_LANCZOS)
	var c: float = 127.5                               # 沿着圆再修一圈，边上看不出是多边形
	for y: int in 256:
		for x: int in 256:
			var q: Color = im.get_pixel(x, y)
			q.a *= clampf(113.0 - Vector2(x - c, y - c).length() + 0.5, 0.0, 1.0)
			im.set_pixel(x, y, q)
	im.save_png(OS.get_cmdline_user_args()[0])
	quit()
