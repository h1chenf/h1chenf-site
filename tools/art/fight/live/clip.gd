extends RefCounted
## 拍一段打鹤。人和鹤的动作、判定全是游戏里的，这里只排：鹤哪一格出哪一招，人哪一格按什么键。
##   --plates=<夹>   plates.py 出的底图     --out=<夹或 .mkv>   写到哪儿
##   --at=56,73      只存这几格的图         --from= --to=       只录这一段（分几份一起录，拼起来一格不差）
##   --log           不画，把每一格发生的事印出来（配 --headless）

const LAST: int = 700                ## 一共多少格

var m: Node3D
var h: Node3D
var f: Node3D
var look: Node3D
var bot: RefCounted                  # 只借它的 eta()：这一下还有几格碰到人
var i: int = 0
var said: PackedStringArray = []
var _part: int = 0                   # 排到第几段、这一段过了几格
var _n: int = 0


func run(main: Node3D) -> void:
	m = main
	var a: Dictionary = m.args
	m.slow_ok = false
	m.set_physics_process(false)
	m.sound.on = false
	h = m.hero
	f = m.foes()[0]
	seed(3)
	f._rng.seed = 3
	bot = (load("res://test/bot.gd") as GDScript).new(h, f, "mix")
	h.reset(Vector2(-2.88, 0.0))
	f.position.x = 1.70
	f.facing = -1
	f.passive = true
	f._play("idle", "idle")
	for k: String in ["进门照面", "鹤上檐"]:
		m.cam.on[k] = false
	m.cam.snap()
	var quiet: bool = a.has("log")
	if quiet:
		h.parried.connect(func(_p: Vector2) -> void: _say("架住 嘴尖离人 %.2f" % ((f.at("tip").x - h.position.x) * h.facing)))
		h.struck.connect(func(_f: Node3D, hit: Dictionary) -> void: _say("砍中 %s %s %s" % [hit["part"], hit["kind"], "重" if hit["heavy"] else ""]))
		h.was_hit.connect(func() -> void: _say("挨了一下"))
	else:
		look = (load((get_script() as Script).resource_path.get_base_dir() + "/look.gd") as GDScript).new()
		m.add_child(look)
		m.get_viewport().scaling_3d_scale = float(a.get("ss", "2"))
		look.dress(m, a["plates"])
	var want: Array = Array(str(a["at"]).split(",")).map(func(s: String) -> int: return int(s)) if a.has("at") else []
	var from: int = int(a.get("from", "0"))
	var to: int = int(want.max()) + 1 if not want.is_empty() else int(a.get("to", str(LAST)))
	var pipe: Dictionary = {}
	RenderingServer.render_loop_enabled = false
	for n: int in 40:                        # 开头先站一会儿，墨丝搭好、脚底的墨洇开
		await m.get_tree().physics_frame
		m.tick()
		if look != null:
			look.step()
	while i < to:
		_act()
		await m.get_tree().physics_frame
		m.tick()
		if look != null:
			look.step()
		if quiet:
			_watch()
		elif i in want or (want.is_empty() and i >= from):
			RenderingServer.render_loop_enabled = true
			await RenderingServer.frame_post_draw
			var im: Image = m.get_viewport().get_texture().get_image()
			if not want.is_empty():
				im.save_png("%s/%03d.png" % [a["out"], i])
				RenderingServer.render_loop_enabled = false
			else:
				im.convert(Image.FORMAT_RGB8)
				if pipe.is_empty():
					pipe = OS.execute_with_pipe("ffmpeg", ["-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % [im.get_width(), im.get_height()], "-r", "60", "-i", "-",
						"-c:v", "libx264", "-preset", "ultrafast", "-qp", "6", "-pix_fmt", "yuv444p", a["out"]])
				(pipe["stdio"] as FileAccess).store_buffer(im.get_data())
		i += 1
	if not pipe.is_empty():
		(pipe["stdio"] as FileAccess).close()
		while OS.is_process_running(pipe["pid"]):
			OS.delay_msec(50)
	m.get_tree().quit()


# ---------------- 排的这一段 ----------------

func _hold(side: int) -> void:
	h.pad.fake["left"] = side < 0
	h.pad.fake["right"] = side > 0


func _crane(clip: String) -> void:
	f._play(clip, clip)


func _act() -> void:
	f.stagger = 0.0
	f._legs.clear()
	f._pend_hebu = false
	var soon: float = bot.eta()
	var stuck: int = int(f.t) if f.state == "dianmo_stuck" else -1
	match _part:
		0:                                       # 走进来；鹤刺过来，架住
			_hold(1 if i < 38 else 0)
			if i == 24:
				_crane("dianmo")
			if soon >= 0.0 and soon <= 4.0:
				h.pad.press("parry")
			if stuck >= 0:
				_go(1)
		1:                                       # 嘴卡在地里：上去连砍三刀，它一挣出来就往后闪开
			_hold(1 if _n > 8 and _n < 26 else (-1 if _n > 112 and _n < 118 else (1 if _n > 134 and _n < 138 else 0)))
			if _n in [26, 44, 62]:
				h.pad.press("attack")
			if _n == 114:
				h.pad.press("dodge")
			if f.state == "idle":
				_go(2)
		2:                                       # 拖笔，红的，架不住：迎着跑两步，从它头上跳过去，落在它背后
			if _n == 1:
				_crane("tuobi")
			_hold(1 if f.t > 46.0 and f.t < 97.0 else 0)
			h.pad.fake["run"] = true
			if soon >= 0.0 and soon <= 7.0:
				h.pad.press("jump")
			if f.t > 101.0:
				h.pad.fake["run"] = false
				_go(3)
		3:                                       # 回身砍它后腿两刀，它还没收回来就退开
			if _n in [6, 24]:
				h.pad.press("attack")
			_hold(-1 if _n < 30 else (1 if _n > 48 else 0))
			if _n == 50:
				h.pad.press("dodge")
			if f.state == "idle":
				_go(4)
		4:                                       # 鹤回过身，又刺：再架一次，这回在右边
			_hold(1 if h.position.x < f.position.x + 3.0 else (-1 if h.facing > 0 else 0))
			if _n == 1:
				_crane("turn")
			if f.state == "idle" and _n > 4:
				_crane("dianmo")
			if soon >= 0.0 and soon <= 4.0:
				h.pad.press("parry")
			if stuck >= 0:
				_go(5)
		5:                                       # 上去接着砍
			_hold(-1 if _n > 8 and _n < 26 else 0)
			if _n in [26, 44, 62]:
				h.pad.press("attack")
	_n += 1


func _go(part: int) -> void:
	_part = part
	_n = 0


# ---------------- 印给自己看 ----------------

func _say(what: String) -> void:
	print("%4d  %s" % [i, what])


var _last: String = ""


func _watch() -> void:
	var now: String = "鹤 %s %.2f %s" % [f.state, f.position.x, "右" if f.facing > 0 else "左"]
	if f.state != _last:
		_last = f.state
		_say(now + "   人 %.2f" % h.position.x)
	if i % 20 == 0:
		_say("人 %.2f,%.2f %s 招%s   鹤 %.2f t%d 隔 %.2f" % [h.position.x, h.position.y, "右" if h.facing > 0 else "左", h.mv.get("id", "-"), f.position.x, int(f.t), absf(f.position.x - h.position.x)])
