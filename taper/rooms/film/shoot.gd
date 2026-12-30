extends RefCounted
## 拍图：云端和不想弹窗口的时候用。用法（要能渲染，不能 --headless）：
##   godot --path taper --rendering-method forward_plus --resolution 1920x1080 -- --room=film --script=res://rooms/film/shoot.gd --out=<文件夹>
##     [--wait=格数] [--hero=x] [--foe=x] [--nofoe] [--panel] [--clean] [--act=attack,parry…] [--lead=提前几格按] [--cam=0|1|2]
##     [--sun=x,y,z] [--fire] [--measure] [--name=文件名] [--strip=张数] [--every=隔几格] [--at=x,x,…] [--spark]
## --clean 收掉界面只留画面；--panel 留着渲染开关那张表；--measure 把每样效果量一遍写成文本。
## --strip 连着拍：出招以后每隔几格拍一张，每张另存一张“人、刀、敌人各占哪儿”的图（<名字>_01_位.png），
##   拿 tools/taper/film/see.py 量这一刻看不看得清；--at 站到这几个地方各来一遍，--act 里写了几招就每招单独来一遍；
##   --spark 在头一张的时候当作架住了一下，炸一点火星。

func run(m: Node3D) -> void:
	var a: Dictionary = m.args
	var tree: SceneTree = m.get_tree()
	var dir: String = a.get("out", "user://")
	DirAccess.make_dir_recursive_absolute(dir)
	m.slow_ok = false
	m.sound.on = false
	var look: Node = m.room.look
	look.visible = a.has("panel")
	if a.has("clean"):
		m.hud.help = false
	if a.has("cam"):
		m.cam.force = int(a["cam"])
	if a.has("sun"):                         # 逆光从哪儿照过来：x,y,z（朝着人脚下照）
		var q: PackedFloat64Array = a["sun"].split_floats(",")
		m.room.stage.sun.look_at_from_position(Vector3(q[0], q[1], q[2]), Vector3(-1.0, 0.0, 2.0))
	if a.has("fire"):
		look.style["火光带出本色"] = true
		look.apply()
	await tree.physics_frame
	if a.has("hero"):
		m.hero.reset(Vector2(float(a["hero"]), 0.0))
	if a.has("foe") and not m.foes().is_empty():
		m.foes()[0].position.x = float(a["foe"])
	if a.has("nofoe"):
		for f: Node in m.foes():
			f.queue_free()
	m.cam.snap()
	var acts: PackedStringArray = a.get("act", "").split(",", false)
	var n: int = int(a.get("wait", "40"))
	for i: int in n:
		if i == n - int(a.get("lead", "8")) and not acts.is_empty():
			m.hero.pad.ghost = true
			for act: String in acts:
				m.hero.pad.press(act)
		await tree.physics_frame
	if a.has("clean"):
		m.hud.visible = false
		m.set_physics_process(false)
	if a.has("strip"):
		await _strip(m, dir, a)
		tree.quit()
		return
	if a.has("measure"):
		await look.measure()
		var f: FileAccess = FileAccess.open(dir.path_join("量帧.txt"), FileAccess.WRITE)
		f.store_string("\n".join(look.report) + "\n")
		f.close()
		print("\n".join(look.report))
	for i: int in 3:
		await RenderingServer.frame_post_draw
	var img: Image = m.get_viewport().get_texture().get_image()
	img.save_png(dir.path_join(a.get("name", "film") + ".png"))
	print("拍好了 ", dir.path_join(a.get("name", "film") + ".png"), "　", RenderingServer.get_current_rendering_method(), "　", RenderingServer.get_video_adapter_name(),
		"　三角面 ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"　画了 ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " 次",
		"　显存 ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576, " MB")
	tree.quit()


func _strip(m: Node3D, dir: String, a: Dictionary) -> void:
	if not a.has("at"):
		await _take(m, dir, a, a.get("name", "strip"))
		return
	for x: String in a["at"].split(",", false):
		for act: String in a.get("act", "attack").split(",", false):
			m.set_physics_process(true)
			m.hero.reset(Vector2(float(x), 0.0))
			m.cam.snap()
			for k: int in 6:
				await m.get_tree().physics_frame
			m.cam.snap()
			m.hero.pad.ghost = true
			m.hero.pad.press(act)
			for k: int in int(a.get("lead", "8")):
				await m.get_tree().physics_frame
			await _take(m, dir, a, "%s_%s_%s" % [a.get("name", "strip"), act, x])


func _take(m: Node3D, dir: String, a: Dictionary, name_: String) -> void:
	var tree: SceneTree = m.get_tree()
	for i: int in int(a["strip"]):
		if i == 0 and a.has("spark"):
			m.hero.parried.emit(Vector2(m.hero.position.x + 0.55 * m.hero.face, m.hero.position.y + 1.25))
		m.set_physics_process(false)             # 停在这一格，把两张都拍了再往下走
		for k: int in 2:
			await RenderingServer.frame_post_draw
		m.get_viewport().get_texture().get_image().save_png(dir.path_join("%s_%02d.png" % [name_, i + 1]))
		var mask: Image = await _where(m)
		mask.save_png(dir.path_join("%s_%02d_位.png" % [name_, i + 1]))
		print("拍好了 %s_%02d" % [name_, i + 1])
		m.set_physics_process(true)
		for k: int in int(a.get("every", "4")):
			await tree.physics_frame


## 人、刀、敌人各占画面哪儿：红 = 主角的身子，绿 = 刀，蓝 = 敌人。前头挡着的东西不管，挡住了也算这儿该看得见。
func _where(m: Node3D) -> Image:
	const BIT: int = 1 << 19
	var main_vp: Window = m.get_window()
	var had: Array[Array] = []               # [网格, 原来的材质, 原来的层]
	var paint: Callable = func(x: GeometryInstance3D, c: Color) -> void:
		had.append([x, x.material_override, x.layers])
		var flat: StandardMaterial3D = StandardMaterial3D.new()
		flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		flat.albedo_color = c
		flat.cull_mode = BaseMaterial3D.CULL_DISABLED
		x.material_override = flat
		x.layers = BIT
	for x: Node in m.hero.figure.find_children("*", "MeshInstance3D", true, false):
		paint.call(x, Color.GREEN if "sword" in x.name else Color.RED)
	for f: Node in m.foes():
		for x: Node in f.find_children("*", "MeshInstance3D", true, false):
			paint.call(x, Color.BLUE)
	var vp: SubViewport = SubViewport.new()
	vp.size = main_vp.size
	vp.world_3d = m.get_world_3d()
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	m.add_child(vp)
	var eye: Camera3D = Camera3D.new()
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	eye.environment = env
	eye.cull_mask = BIT
	vp.add_child(eye)
	eye.global_transform = m.cam.global_transform
	eye.set_frustum(m.cam.size, m.cam.frustum_offset, m.cam.near, m.cam.far)
	for k: int in 2:
		await RenderingServer.frame_post_draw
	var img: Image = vp.get_texture().get_image()
	vp.queue_free()
	for q: Array in had:
		q[0].material_override = q[1]
		q[0].layers = q[2]
	return img
