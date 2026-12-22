extends SceneTree
## 云端看游戏里的真画面用（不进游戏）。平时用 look.py 叫它，截完顺手拼成逐格图。单独跑：
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path 工程 --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 60 --script shoot.gd -- 输出目录 房间 剧本 [起点 x 或 -] [从第几个 tick 到第几个 隔几个截一张]
## 房间：luobiying（像素） / kaichang（像素） / canting（油画）。
## 剧本：逗号隔开的“tick 数 方向 跑不跑 按键”，按键在这一段开头按：k 影穿、j 刀、w 跳、l 架刀、- 没有。例：10 0 0 -,50 1 1 -,40 0 0 -,30 1 1 k
## 每个 tick 存一张主角周围的画面（像素房间 200×112，油画房间 720×420），文件名 = 第几个 tick；同时记下放的是哪一段第几格。

var main: Node
var p: CharacterBody2D
var a: PackedStringArray
var n: int = 0
var step: int = 0
var plan: Array = []
var log_: PackedStringArray = PackedStringArray()


func _initialize() -> void:
	a = OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(a[0])
	for s: String in a[2].split(","):
		var q: PackedStringArray = s.strip_edges().split(" ", false)
		for i: int in range(int(q[0])):
			plan.append([float(q[1]), q[2] == "1", q[3] if i == 0 else "-"])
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
		main._enter_room(a[1])
		if main.enemy != null:
			main.enemy.passive = true
		for f: Node2D in main.room.foes:
			f.passive = true
		p.position = Vector2(float(a[3]) if a.size() > 3 and a[3] != "-" else {"luobiying": 3700.0, "canting": 4860.0, "kaichang": 1000.0}[a[1]], 299.0 if a[1] == "kaichang" else 329.0)
		p.velocity = Vector2.ZERO
		main._place_camera(true)
		step = 1
		n = 0
	elif step == 1 and n > 40:
		step = 2
		n = 0
	elif step == 2:
		if n > 1:
			_snap(n - 2)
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
			"l":
				p.do_parry()
	return false


func _snap(t: int) -> void:
	if a.size() > 6 and (t < int(a[4]) or t > int(a[5]) or (t - int(a[4])) % int(a[6]) != 0):
		return
	RenderingServer.force_draw(false, 1.0 / 60.0)
	var img: Image = main.view_canvas().get_texture().get_image()
	var at: Vector2
	var half: Vector2
	if main.oil_mode:
		at = main.room.oil.hero.position + Vector2(0.0, -110.0)
		half = Vector2(360.0, 210.0)
	else:
		at = (p.get_global_transform_with_canvas().origin + Vector2(0.0, -30.0)).round()
		half = Vector2(100.0, 56.0)
	var r: Rect2i = Rect2i(Vector2i(at - half), Vector2i(half * 2.0)).intersection(Rect2i(Vector2i.ZERO, img.get_size()))
	img.get_region(r).save_png("%s/%04d.png" % [a[0], t])
	var l: RefCounted = p.get("loco")               # 老版本没有这一套：记图集里的动作
	var on: bool = l != null and l.active
	log_.append("%d %s %d x=%.2f 画=%.2f 朝=%d/%d %s" % [t, l.clip() if on else p.actor.anim, l.id - int(l.clips[l._of[l.id]][1]) if on else p.actor.pose_i,
		p.position.x, p.position.x + p.actor.position.x, p.facing, p.actor.facing, r])
