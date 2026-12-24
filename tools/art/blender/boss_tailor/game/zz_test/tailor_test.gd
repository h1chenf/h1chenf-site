extends Node
## 云端试打裁缝（不给用户装）。 godot --headless --path . --fixed-fps 60 -- --tailor <做什么> [参数…]
##   shots 目录 招:tick,tick…:距离:阶段 …   主角站着不动，把这一招放一遍，在这些格上存图（要 xvfb 真渲染）
##         jing=看多宽,看哪儿,主角站哪（米，0 = 台子正中）：镜头钉住不动；kong：每张另存一张没有她的，拼图时好抠
##   pian 目录 招 从台上哪儿起（米，0 = 正中） 从第几格 到第几格 隔几格   把一段动作单独拍成片子：主角不出场，镜头跟着她，一格一张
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
		"pian":
			_film()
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
	var jing: PackedStringArray = []
	for a: String in _args:
		if a.begins_with("jing="):
			jing = a.substr(5).split(",")
			p.position.x = b._m2px(float(jing[2]))
			main.room.oil.want_view = Vector3(float(jing[0]), float(jing[1]), 99.0)
	for k: int in range(2, _args.size()):
		if not _args[k].contains(":"):
			continue
		var q: PackedStringArray = _args[k].split(":")          # 招:tick,tick:她离主角几米:第几阶段:主角这段时间里走几米（正 = 往右）
		var gap: float = float(q[2]) if q.size() > 2 else 2.2
		b.enter(int(q[3]) if q.size() > 3 else 1)
		b.facing = -1 if gap > 0.0 else 1                       # 距离写负的 = 她在主角左边，朝右
		p._set_facing(-b.facing if not jing.is_empty() else 1)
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
			img.save_png(dir.path_join("%s_%s.png" % [q[0], s.pad_zeros(3)]))
			if _args.has("kong"):
				main.room.oil.crane_view.visible = false
				await RenderingServer.frame_post_draw
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_png(dir.path_join("%s_%s_kong.png" % [q[0], s.pad_zeros(3)]))
				main.room.oil.crane_view.visible = true
			RenderingServer.render_loop_enabled = false      # 不存图的那些格不渲，快很多
			print("[tailor] ", q[0], " ", s, " px ", snappedf(b.oil_x(), 0.01), " 主角 ", snappedf(main.room.oil.hero_x, 0.01))
		p.position.x = home
	get_tree().quit()


## [第几格, 多少]，中间慢起慢停地过去。
const VIEW: Array = [[0, 7.8], [282, 8.0], [480, 10.2], [880, 11.6], [1120, 12.2], [1240, 9.8], [1400, 8.4], [1600, 8.2]]      # 取多宽，米
const HOUSE: Array = [[0, 0.66], [290, 0.66], [402, 1.0], [1276, 1.0], [1400, 0.66]]      # 场灯
const LIFT: Array = [[300, 0.0], [380, 0.22], [470, 0.0], [1092, 0.0], [1120, 0.42], [1156, 0.0], [1276, 0.0], [1364, -0.42], [1440, -0.42], [1520, 0.0]]      # 裙子跟着她起、跟着她屈膝，米
const OPEN: Array = [[480, 0.0], [560, 0.34], [720, 0.34], [752, 0.75], [800, 0.1], [1100, 0.1], [1124, 0.6], [1180, 0.5], [1200, 0.0]]      # 裙摆撑开几成


func _along(k: Array, t: float) -> float:
	for i: int in range(1, k.size()):
		if t < float(k[i][0]):
			return lerpf(float(k[i - 1][1]), float(k[i][1]), smoothstep(float(k[i - 1][0]), float(k[i][0]), t))
	return float(k[-1][1])


## 台上的裙子陪着她跳：她转多少，它们转多少；一拍一起伏；离她远的晚一点点，像水纹。她一停，全停。
func _company(b: Node2D, oil: Node, t: float) -> void:
	for n: String in oil.gowns:
		var g: Node3D = oil.gowns[n]
		var h: Array = oil.HOME[n]
		var late: float = 1.6 * Vector2(g.at.x - b.shown_x(), g.at.y * 0.5).length()
		var u: float = t - late * _along([[290, 0.0], [350, 1.0], [1150, 1.0], [1190, 0.0], [1276, 0.0], [1330, 1.0]], t)      # 八音盒停、合剪那两下是一齐停的
		var turn: float = 1.4 * minf(u, 240.0) + 24.0 * smoothstep(240.0, 282.0, u) + 360.0 * clampf((u - 480.0) / 120.0, 0.0, 2.0)
		turn += 720.0 * smoothstep(716.0, 800.0, u) + 360.0 * smoothstep(1150.0, 1200.0, u)
		var beat: float = clampf((u - 480.0) / 30.0, 0.0, 1.0) * (1.0 - clampf((u - 716.0) / 20.0, 0.0, 1.0))
		g.yaw = float(h[4]) - turn
		g.flare = _along(OPEN, u)
		g.at.z = float(_rest[n]) + (_along(LIFT, u) + 0.09 * beat * (1.0 - cos(TAU * (u - 480.0) / 60.0))) * g.size
		if t > 872.0 and t < 1150.0 and not _swept.has(n) and absf(b.shown_x() - g.at.x) < 0.35:      # 她从底下过去，带起一阵风
			_swept[n] = true
			g._lag_v.x -= 9.0 / (1.0 + 0.12 * g.at.y)


var _rest: Dictionary = {}
var _swept: Dictionary = {}


func _film() -> void:
	var dir: String = _args[1]
	DirAccess.make_dir_recursive_absolute(dir)
	var b: Node2D = boss()
	var oil: Node = main.room.oil
	var a: int = int(_args[4])
	var z: int = int(_args[5])
	var step: int = int(_args[6])
	b.passive = true
	RenderingServer.render_loop_enabled = false
	oil.hero.self_modulate.a = 0.0
	oil.hero_refl.self_modulate.a = 0.0
	b.facing = 1
	b.px = b._m2px(float(_args[3]))
	main.player.position.x = b._m2px(0.0)
	b._idle()
	b.perform(_args[2], 0.0)
	for n: String in oil.gowns:
		_rest[n] = oil.gowns[n].at.z
	oil.want_view = Vector3(_along(VIEW, 0.0), b.shown_x() + 0.6, 99.0)
	oil.snap_to_player()
	while str(b.clip["name"]) == _args[2] and int(b.tf) <= z and int(b.tf) < int(b.clip["n"]) - 1:
		var t: int = int(b.tf + 0.01)
		oil.want_view = Vector3(_along(VIEW, b.tf), b.shown_x() + 0.6, 2.6)
		oil.house = _along(HOUSE, b.tf)
		_company(b, oil, b.tf)
		var on: bool = t >= a and (t - a) % step == 0
		RenderingServer.render_loop_enabled = on or t >= a - 2 and t < a
		if on:
			var path: String = dir.path_join("%05d.jpg" % t)
			RenderingServer.frame_post_draw.connect(func() -> void: get_viewport().get_texture().get_image().save_jpg(path, 0.95), CONNECT_ONE_SHOT)
		await get_tree().physics_frame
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
