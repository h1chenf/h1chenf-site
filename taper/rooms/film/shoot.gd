extends RefCounted
## 拍图：云端和不想弹窗口的时候用。用法（要能渲染，不能 --headless）：
##   godot --path taper --rendering-method forward_plus --resolution 1920x1080 -- --room=film --script=res://rooms/film/shoot.gd --out=<文件夹>
##     [--wait=格数] [--hero=x] [--panel] [--clean] [--act=attack,parry…] [--lead=提前几格按] [--cam=0|1|2] [--view=一屏装下几米高]
##     [--sun=x,y,z] [--fire] [--measure] [--name=文件名] [--strip=张数] [--every=隔几格] [--at=x,x,…] [--spark] [--shots] [--stroll=秒] [--play] [--quick]
## --clean 收掉界面只留画面；--panel 留着渲染开关那张表。
## 量帧的三样都写进 量帧.txt：--measure 每样效果量一遍；--shots 三种镜头、几个位置各量一回，各拍一张；--stroll 他从这头走到那头来回走这么多秒，边走边砍、跳、闪，记每一帧。
## --strip 连着拍：出招以后每隔几格拍一张，每张另存一张“人和刀各占哪儿”的图（<名字>_01_位.png），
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
	look.visible = a.has("panel") or not a.has("clean")
	look.table = a.has("panel")
	if a.has("clean"):
		m.hud.help = false
	if a.has("cam"):
		_lens(m, int(a["cam"]))
	if a.has("sun"):                         # 逆光从哪儿照过来：x,y,z（朝着人脚下照）
		var q: PackedFloat64Array = a["sun"].split_floats(",")
		m.room.stage.sun.look_at_from_position(Vector3(q[0], q[1], q[2]), Vector3(-1.0, 0.0, 2.0))
	if a.has("fire"):
		look.style["火光带出本色"] = true
		look.apply()
	await tree.physics_frame
	await tree.process_frame
	var born: float = Time.get_ticks_msec() / 1000.0          # 程序开起来到这会儿几秒
	if a.has("hero"):
		m.hero.reset(Vector2(float(a["hero"]), 0.0))
	m.cam.snap()
	var acts: PackedStringArray = a.get("act", "").split(",", false)
	var n: int = int(a.get("wait", "40"))
	var soft: bool = "llvmpipe" in RenderingServer.get_video_adapter_name()      # 云端软件渲染一格要几秒：等的时候不画，只画最后二十格让雾攒匀
	if soft:
		Engine.max_fps = 0                   # 平时限六十帧，不画的时候也跟着限；云端用不着，放开了等得快
	for i: int in n:
		if soft:
			RenderingServer.render_loop_enabled = i >= n - 20
		if i == n - int(a.get("lead", "8")) and not acts.is_empty():
			m.hero.pad.ghost = true
			for act: String in acts:
				m.hero.pad.press(act)
		await tree.physics_frame
	if a.has("clean"):
		m.hud.visible = false
		m.set_physics_process(false)
	if a.has("view"):                        # 跟别的图对着比的时候用：硬定一屏装下几米高，三种镜头之外的也行
		m.set_physics_process(false)
		m.cam.view = float(a["view"])
		m.cam._at = m.cam._goal()
		m.cam._place()
		for i: int in 20:                    # 镜头一挪，雾要重新攒几帧才匀
			await RenderingServer.frame_post_draw
	if a.has("strip"):
		await _strip(m, dir, a)
		tree.quit()
		return
	if a.has("measure") or a.has("shots") or a.has("stroll"):
		var say: PackedStringArray = look.heading()
		say.append("从双击到布景站好、画出第一帧：%.1f 秒" % born)
		if a.has("measure"):
			await look.measure()
			say.append_array(look.report.slice(look.heading().size() - 1))
		if a.has("shots"):
			say.append_array(await _shots(m, dir))
		if a.has("stroll"):
			say.append_array(await _stroll(m, float(a["stroll"]), a.has("play")))
		var f: FileAccess = FileAccess.open(dir.path_join("量帧.txt"), FileAccess.WRITE)
		f.store_string("\n".join(say) + "\n")
		f.close()
		print("\n".join(say))
	for i: int in 3:
		await RenderingServer.frame_post_draw
	var img: Image = m.get_viewport().get_texture().get_image()
	img.save_png(dir.path_join(a.get("name", "film") + ".png"))
	print("拍好了 ", dir.path_join(a.get("name", "film") + ".png"), "　", RenderingServer.get_current_rendering_method(), "　", RenderingServer.get_video_adapter_name(),
		"　三角面 ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"　画了 ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " 次",
		"　显存 ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576, " MB")
	tree.quit()


## 硬要哪一种镜头，-1 = 交还给游戏自己挑。人站在看景的地方镜头会自己拉远，要拍“平时”得先把那一块收起来。
func _lens(m: Node3D, shot: int) -> void:
	m.cam.force = maxi(shot, 0)
	m.room.sights = m.room.SIGHTS.duplicate() if shot != m.cam.PLAY else []


## 停住这一格。游戏每走一格都会把界面重新亮出来，--clean 的时候停住了还得再收一次。
func _hold(m: Node3D) -> void:
	m.set_physics_process(false)
	m.hud.visible = not m.args.has("clean")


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
			m.hero.parried.emit(Vector2(m.hero.position.x + 0.55 * m.hero.facing, m.hero.position.y + 1.25))
		_hold(m)                                 # 停在这一格，把两张都拍了再往下走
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


## 三种镜头、几个站的地方，各量一回、各拍一张。
func _shots(m: Node3D, dir: String) -> PackedStringArray:
	var look: Node = m.room.look
	var say: PackedStringArray = ["", "平时这样开着，站在哪儿、用哪种镜头："]
	look.rush(true)
	for q: Array in [[0, -0.95], [1, 0.4], [2, -0.95], [0, -9.0], [0, 9.0]]:
		m.set_physics_process(true)
		_lens(m, q[0])
		m.hero.reset(Vector2(q[1], 0.0))
		m.cam.snap()
		for k: int in 4:
			await m.get_tree().physics_frame
		_hold(m)
		var v: Vector3 = await look.sample()
		var name_: String = "%s_%s" % [m.cam.SHOTS[q[0]]["name"], str(q[1])]
		say.append("%s，x = %.1f：显卡 %.2f 毫秒，最慢 %.2f，整帧 %.2f，三角面 %d，画了 %d 次" % [m.cam.SHOTS[q[0]]["name"], q[1], v.x, v.y, v.z,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
		await RenderingServer.frame_post_draw
		m.get_viewport().get_texture().get_image().save_png(dir.path_join(name_ + ".png"))
	look.rush(false)
	_lens(m, -1)
	return say


## 他一个人从这头走到那头，来回走，边走边砍、跳、闪，每一帧都记。平常是不限帧地量显卡；--play 照玩的时候那样等屏幕、限帧，看会不会卡。
func _stroll(m: Node3D, secs: float, play: bool) -> PackedStringArray:
	const LATE: float = 25.0             # 一帧超过一格半，人就要跳一下，看得出来
	const LOOP: int = 240                # 四秒一轮，轮里第几格按什么
	const DO: Dictionary[int, String] = {30: "attack", 50: "attack", 72: "attack", 130: "jump", 185: "dodge", 215: "parry"}
	var look: Node = m.room.look
	var pad: RefCounted = m.hero.pad
	var gpu: Array[float] = []
	var whole: Array[float] = []
	var cpu: Array[float] = []
	var think: Array[float] = []
	var steps: Array[int] = [0, 0, 0]    # 一帧里走了零格、一格、不止一格的各有几帧
	var bad: Dictionary[int, Array] = {} # 第几秒卡过 → [几帧, 最长的一帧, 那几帧里显卡最慢的, 排画面最慢的]
	var late: int = 0
	var stood: Dictionary[int, int] = {} # 每一秒画了几帧
	_lens(m, -1)
	m.home()
	m.slow_ok = true
	m.set_physics_process(true)
	pad.ghost = true
	if not play:
		look.rush(true)
	for k: int in 60:
		await m.get_tree().process_frame
	var from: int = Time.get_ticks_usec()
	var last: int = from
	var tick: int = Engine.get_physics_frames()
	var side: String = "right"
	var n: int = 0
	while last - from < secs * 1000000.0:
		await m.get_tree().process_frame
		var now: int = Time.get_ticks_usec()
		var ms: float = (now - last) / 1000.0
		var sec: int = int((now - from) / 1000000.0)
		whole.append(ms)
		gpu.append(look.gpu_frame())
		var c: Vector2 = look.cpu_frame()
		cpu.append(c.x)
		think.append(c.y)
		stood[sec] = stood.get(sec, 0) + 1
		steps[clampi(Engine.get_physics_frames() - tick, 0, 2)] += 1
		if ms > LATE:
			late += 1
			var q: Array = bad.get_or_add(sec, [0, 0.0, 0.0, 0.0])
			q[0] += 1
			q[1] = maxf(q[1], ms)
			q[2] = maxf(q[2], gpu[-1])
			q[3] = maxf(q[3], c.x)
		last = now
		if Engine.get_physics_frames() == tick:
			continue
		tick = Engine.get_physics_frames()
		if m.hero.position.x > m.room.right - 2.0:
			side = "left"
		elif m.hero.position.x < m.room.left + 2.0:
			side = "right"
		pad.fake = {"left": side == "left", "right": side == "right"} as Dictionary[String, bool]
		n += 1
		if DO.has(n % LOOP):
			pad.press(DO[n % LOOP])
	if not play:
		look.rush(false)
	pad.ghost = false
	pad.fake.clear()
	var say: PackedStringArray = ["", ("照玩的时候那样走 " if play else "来回走 ") + "%.0f 秒，一共 %d 帧：显卡 %.2f 毫秒，一百帧里最慢的 %.2f，最慢的一帧 %.2f；整帧 %.2f，一百帧里最慢的 %.2f，最慢的一帧 %.2f" % [secs, gpu.size(),
		look.mid(gpu), look.mid(gpu, 0.99), look.mid(gpu, 1.0), look.mid(whole), look.mid(whole, 0.99), look.mid(whole, 1.0)],
		"处理器：排画面 %.2f 毫秒（一百帧里最慢的 %.2f）；逻辑和物理每秒最慢的那一格 %.2f 毫秒（最慢的一秒 %.2f）" % [look.mid(cpu), look.mid(cpu, 0.99), look.mid(think), look.mid(think, 0.99)],
		"屏幕一秒刷 %.0f 回。一帧里没走格的 %d 帧，走一格的 %d 帧，走了不止一格的 %d 帧" % [DisplayServer.screen_get_refresh_rate(), steps[0], steps[1], steps[2]],
		"卡得看得出来的（一帧超过 %.0f 毫秒）：%d 帧" % [LATE, late]]
	for q: int in bad:
		say.append("第 %d 秒：%d 帧，最长 %.0f 毫秒（那几帧里显卡最慢 %.1f，排画面最慢 %.1f），这一秒画了 %d 帧" % [q, bad[q][0], bad[q][1], bad[q][2], bad[q][3], stood[q]])
	return say
