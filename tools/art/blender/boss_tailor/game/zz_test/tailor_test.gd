extends Node
## 云端试打裁缝（不给用户装）。 godot --headless --path . --fixed-fps 60 -- --tailor <做什么> [参数…]
##   shots 目录 招 tick,tick…  [朝向]   主角站着不动，把这一招放一遍，在这些格上存图（要 xvfb 真渲染）
##   cue 目录 哪一段:第几格,第几格 …        把整场演出里的一段从头演，主角站着不动，在这些格上存图
##   后面加 tu：照房间的图清单先备齐再进门，退出时报有没有哪张图漏了登记（漏了的会在打的时候现读，画面顿一下）

const ArtCache: GDScript = preload("res://art_cache.gd")
const Rooms: GDScript = preload("res://rooms.gd")
const Show = preload("res://boss/tailor/stage/tailor_show.gd")

var main: Node = null
var _go: bool = false
var _args: PackedStringArray
var _t: int = 0
var _bot: Node = null
var _slow: float = 0.0                       # 慢镜、顿帧在 main 里按真实时间算；不开窗口时跑得比真实快很多，这里换成按格子数算
var _slow_k: float = 1.0


func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	_args = a.slice(a.find("--tailor") + 1)


func boss() -> Node2D:
	return main.enemy


func _physics_process(_d: float) -> void:
	if not _go:
		if main.state != "play":
			main.state_t += 0.2
			return
		_go = true
		_enter()
		return
	_t += 1
	_time()
	if _args[0] == "shots" or _args[0] == "cue":
		main.player._invuln = 999.09                 # 站着当靶子：打不着，也不一明一暗


func _time() -> void:
	var now: int = Time.get_ticks_msec()
	if main._slow_until > now and main._slow_until < now + 50000:
		_slow = float(main._slow_until - now) / 1000.0 * 60.0
		_slow_k = main._slow_scale
	if main._stop_until > now and main._stop_until < now + 50000:
		main._stop_until = 0
	_slow -= 1.0
	main._slow_until = now + 100000 if _slow > 0.0 else 0
	main._slow_scale = _slow_k


func _enter() -> void:
	if _args.has("tu"):                          # 查图：照房间的清单先备齐再进门，退出时看有没有哪张漏了登记、临时现解
		while not ArtCache.pump(Rooms.art_of("tailor_test"), 1000.0):
			OS.delay_msec(5)
		ArtCache.late.clear()
	var t0: int = Time.get_ticks_msec()
	Show.met = not _args.has("kai") and not (_args[0] == "cue" and _args[2].begins_with("open"))      # 开场那一长段，点了名才演
	main._enter_room("tailor_test")
	print("[tailor] 进门花了 %d 毫秒" % (Time.get_ticks_msec() - t0))
	var p: CharacterBody2D = main.player
	p.position = Vector2(main.room.oil.X0_PX + 9.4 * 34.285714, 330.0)
	p.velocity = Vector2.ZERO
	p.use_ai_axis = true
	p.ai_axis = 0.0
	main._place_camera(true)
	main.hint_label.visible = false
	match _args[0]:
		"shots":
			_shots()
		"cue":
			_cues()
		_:
			_bot = load("res://zz_test/tailor_bot.gd").new()
			_bot.main = main
			_bot.args = _args
			add_child(_bot)


func _shots() -> void:
	var dir: String = _args[1]
	DirAccess.make_dir_recursive_absolute(dir)
	var b: Node2D = boss()
	var p: CharacterBody2D = main.player
	b.passive = true
	RenderingServer.render_loop_enabled = false
	for k: int in range(2, _args.size()):
		if _args[k] == "tu":
			continue
		var q: PackedStringArray = _args[k].split(":")          # 招:tick,tick:她离主角几米:第几阶段:主角这段时间里走几米（正 = 往右）
		var gap: float = float(q[2]) if q.size() > 2 else 2.2
		b.enter(int(q[3]) if q.size() > 3 else 1)
		b.facing = -1
		b.px = p.position.x + gap * 34.285714
		b._idle()
		main.room.oil.snap_to_player()
		for i: int in range(3):
			await get_tree().physics_frame
		b.strike(q[0])
		var home: float = p.position.x
		var far: float = float(q[4]) * 34.285714 if q.size() > 4 else 0.0
		for s: String in q[1].split(","):
			while b.tf < float(s) - 0.01 and str(b.clip["name"]) == q[0]:
				await get_tree().physics_frame
				p.position.x = home + far * clampf(b.tf / 34.0, 0.0, 1.0)
			RenderingServer.render_loop_enabled = true
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var img: Image = get_viewport().get_texture().get_image()
			RenderingServer.render_loop_enabled = false      # 不存图的那些格不渲，快很多
			img.save_png(dir.path_join("%s_%s.png" % [q[0], s.pad_zeros(3)]))
			print("[tailor] ", q[0], " ", s, " px ", snappedf(b.oil_x(), 0.01), " 主角 ", snappedf(main.room.oil.hero_x, 0.01))
		p.position.x = home
	get_tree().quit()


## 演出的一段：从头演，隔几格存一张。
func _cues() -> void:
	var dir: String = _args[1]
	DirAccess.make_dir_recursive_absolute(dir)
	RenderingServer.render_loop_enabled = false
	for k: int in range(2, _args.size()):
		if not _args[k].contains(":"):
			continue
		var q: PackedStringArray = _args[k].split(":")          # 哪一段:第几格,第几格:主角离她几米
		var b: Node2D = boss()
		var p: CharacterBody2D = main.player
		var gap: float = float(q[2]) if q.size() > 2 and q[0] != "tai" else 2.4
		var show: Node = b.book
		if q[0] != "open":
			b.stand_at(1.2, -1)
			p.position.x = b._m2px(1.2 - gap)
			p._set_facing(1)
			show.cue = "fight"
			b._idle()
		else:
			p.position.x = b._m2px(b.shown_x() - 6.3)
			p._set_facing(1)
		main.room.oil.snap_to_player()
		await get_tree().physics_frame
		match q[0]:
			"open":
				show.poke()
			"cut1", "cut2", "cut3":
				var n: int = int(q[0].right(1))
				show.jump(n)
				b.stand_at(1.2, -1)
				b.hp = b.max_hp * float(b.fight["acts"][n - 1])
				b._cut()
			"crowd":
				b.enter(3)
				show.done("jinjin3")
			"fall":
				b.enter(4)
				b.hp = 0.0
				b._fall()
			"tai":                               # 空台子：看灯光对不对
				b.passive = true
				main.room.oil.want_view = Vector3(18.8, 0.0, 99.0)
				if q.size() > 2:                    # tai:4:1000 只开第一盏
					for g: Node3D in main.room.oil.gowns.values():
						g.mat.set_shader_parameter("rig", Vector4(float(q[2][0]), float(q[2][1]), float(q[2][2]), float(q[2][3])))
			_:
				b.enter(2 if q[0] in ["wu1", "wu3"] else 4)
				b.strike(q[0])
		var t0: int = _t
		for s: String in q[1].split(","):
			while _t - t0 < int(s):
				await get_tree().physics_frame
			RenderingServer.render_loop_enabled = true
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var img: Image = get_viewport().get_texture().get_image()
			RenderingServer.render_loop_enabled = false
			img.save_jpg(dir.path_join("%s_%s.jpg" % [q[0], s.pad_zeros(4)]), 0.92)
			print("[tailor] ", q[0], " ", s, " ", show.cue, " ", b.clip["name"], " ", snappedf(b.tf, 0.1), " x ", snappedf(b.shown_x(), 0.01))
	get_tree().quit()


func _exit_tree() -> void:
	if _args.has("tu"):
		print("[tailor] 漏了登记、临时现解的图：", "没有" if ArtCache.late.is_empty() else "、".join(ArtCache.late))
