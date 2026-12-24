extends SceneTree
## 装进游戏以后，照剧本按键，一帧帧存整幅画面（不进游戏，in_game.py 叫它）。
##   -- 输出目录 房间 剧本 [从哪开始，离正中几米] [隔几个 tick 存一张] [3D 画几倍大] [存多宽]
## 剧本：逗号隔开的“tick 数 方向 跑不跑 按键”，按键在这一段开头按：k 影穿、j 刀、w 跳、o 开雾门、- 没有。
## 没有显卡时引擎自带的去锯齿会卡死，所以关掉；画布是 1920 宽，存小一点就当去锯齿了。

var main: Node
var p: CharacterBody2D
var a: PackedStringArray
var n: int = 0
var step: int = 0
var saved: int = 0
var wide: int = 1280
var plan: Array = []
var log_: PackedStringArray = PackedStringArray()


func _initialize() -> void:
	a = OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(a[0])
	for s: String in a[2].split(","):
		var q: PackedStringArray = s.strip_edges().split(" ", false)
		for i: int in range(int(q[0])):
			plan.append([float(q[1]), q[2] == "1", q[3] if i == 0 else "-"])
	wide = int(a[6]) if a.size() > 6 else 1280
	root.size = Vector2i(1920, 1080)
	change_scene_to_file("res://screen.tscn")


func _process(_d: float) -> bool:
	n += 1
	if main == null:
		if current_scene != null and current_scene.get("canvas") != null and current_scene.canvas.get_child_count() > 0:
			var m: Node = current_scene.canvas.get_child(0)
			if m.get("player") != null and m.get("ui") != null:
				main = m
				p = main.player
				RenderingServer.render_loop_enabled = false
				n = 0
		return false
	if step == 0 and n > 5:
		main.state = "play"
		main.black.modulate.a = 0.0
		p.visible = true
		p.control_locked = false
		p.use_ai_axis = true
		p.ai_axis = 0.0
		var t: int = Time.get_ticks_msec()
		main._enter_room(a[1])
		print("换进这间用了 %d 毫秒" % (Time.get_ticks_msec() - t))
		var v: Viewport = main.get_viewport()
		v.msaa_3d = Viewport.MSAA_DISABLED
		v.scaling_3d_scale = float(a[5]) if a.size() > 5 else 1.0
		p.facing = -1
		p.position = Vector2(main.room.oil.X0_PX + 320.0 + float(a[3]) * 34.285714, main.room.oil.GROUND_PX - 1.0)
		p.velocity = Vector2.ZERO
		main._place_camera(true)
		step = 1
		n = 0
	elif step == 1:
		p.ai_axis = -1.0 if n < 4 else 0.0        # 先朝左站好
		if n > 60:
			p.position.x = main.room.oil.X0_PX + 320.0 + float(a[3]) * 34.285714
			main._place_camera(true)
			step = 2
			n = 0
	elif step == 2:
		if n > 1:
			_save(n - 2)
		if n - 1 >= plan.size():
			var f: FileAccess = FileAccess.open(a[0] + "/log.txt", FileAccess.WRITE)
			f.store_string("\n".join(log_))
			f.close()
			quit()
			return true
		var k: Array = plan[n - 1]
		p.ai_axis = k[0]
		p.ai_run = k[1]
		match k[2]:
			"k":
				p.do_dodge()
			"j":
				p.do_attack()
			"w":
				p.do_jump()
			"o":
				main.room.oil.open_gate()
	return false


func _save(t: int) -> void:
	var o: Node3D = main.room.oil
	log_.append("%d %s 人 %.3f 镜头 %.3f 往里 %.3f 推 %.3f 门 %.2f 脚在屏幕 %s" % [t, o._anim, o.hero_x, o.cam_x, o.gone, o.push_t, o.gate, o.hero.position])
	if t % (int(a[4]) if a.size() > 4 else 1) != 0:
		return
	var ms: int = Time.get_ticks_msec()
	RenderingServer.force_draw(false, 1.0 / 60.0)
	var i: Image = main.view_canvas().get_texture().get_image()
	if wide != i.get_width():
		i.resize(wide, wide * 9 / 16, Image.INTERPOLATE_LANCZOS)
	i.save_jpg("%s/%04d.jpg" % [a[0], saved], 0.95)
	if saved % 40 == 0:
		print("第 %d 张 %d 毫秒" % [saved, Time.get_ticks_msec() - ms])
	saved += 1
