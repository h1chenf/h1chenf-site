extends RefCounted
## 量帧：假人和这间房的敌人一场接一场地打（没有敌人的房间，就从头走到尾），量画一帧显卡、处理器各花几毫秒，
## 走一格（脑子、动作、判定）花几毫秒，一秒能出多少帧。写成文本，也印出来。
##   godot --path taper --resolution 1920x1080 -- --bench=30 [--room=哪间] [--look=第几套画法，从 0 数] [--out=写到哪]
## 要能渲染，不能用 --headless。在用户电脑上要借“隐藏桌面运行.ps1”跑，屏幕上不弹窗口。

## 哪间房用哪种假人；头一场、第二场各怎么打，往后轮着来
const BOTS: Dictionary[String, GDScript] = {"crane": preload("res://test/bot.gd"), "loom": preload("res://test/bot_tailor.gd"), "street": preload("res://test/bot_qingdan.gd")}
const KINDS: Dictionary[String, Array] = {"crane": ["poke", "fight"], "loom": ["mix", "hack"], "street": ["poke", "fight"]}
const WARM: int = 90                 ## 头几帧在编着色器、读图，不算

var m: Node3D
var _bot: RefCounted
var _games: int = 0
var _tick: Array[float] = []         # 每走一格花几毫秒
var _x: float = 0.0
var _still: int = 0                  # 走不动几格了


func run(main: Node3D) -> void:
	m = main
	var tree: SceneTree = m.get_tree()
	var secs: float = maxf(float(m.args["bench"]), 5.0)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var view: RID = m.get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	if m.args.has("look"):
		m.room.relook(int(m.args["look"]))
	m.set_physics_process(false)             # 改由这里叫，好掐表
	tree.physics_frame.connect(_think)
	for i: int in WARM:
		await tree.process_frame
	_tick.clear()
	var gpu: Array[float] = []
	var cpu: Array[float] = []
	var all: Array[float] = []
	var worst: Array = [0.0, ""]             # 最慢的那一帧，在干什么
	var from: int = Time.get_ticks_usec()
	var last: int = from
	while last - from < secs * 1000000.0:
		await tree.process_frame
		var now: int = Time.get_ticks_usec()
		all.append((now - last) / 1000.0)
		last = now
		if all[-1] > worst[0]:
			worst = [all[-1], "第 %.1f 秒，%s" % [(now - from) / 1000000.0, _doing()]]
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
		cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(view) + RenderingServer.get_frame_setup_time_cpu())
	tree.physics_frame.disconnect(_think)
	var size: Vector2i = m.get_window().size
	var looks: PackedStringArray = m.room.looks()
	var out: PackedStringArray = ["《烛城》%s%s，量帧" % [m.room.title, "" if looks.is_empty() else "，%s" % looks[m.room.look]],
		"显卡：%s（%s）" % [RenderingServer.get_video_adapter_name(), RenderingServer.get_video_adapter_api_version()],
		"画面：%d×%d，跑了 %.0f 秒、%d 趟，一共 %d 帧" % [size.x, size.y, secs, _games, all.size()],
		"显卡画一帧：平时 %.2f 毫秒，一百帧里最慢的那帧 %.2f 毫秒" % [_at(gpu, 0.5), _at(gpu, 0.99)],
		"处理器画一帧：平时 %.2f 毫秒，一百帧里最慢的那帧 %.2f 毫秒" % [_at(cpu, 0.5), _at(cpu, 0.99)],
		"处理器走一格：平时 %.2f 毫秒，一百格里最慢的那格 %.2f 毫秒" % [_at(_tick, 0.5), _at(_tick, 0.99)],
		"不锁帧的时候，一帧 %.2f 毫秒（一秒 %.0f 帧），一百帧里最慢的那帧 %.2f 毫秒" % [_at(all, 0.5), 1000.0 / maxf(_at(all, 0.5), 0.001), _at(all, 0.99)],
		"最慢的一帧 %.2f 毫秒（%s）" % worst]
	print("\n".join(out))
	var f: FileAccess = FileAccess.open(m.args.get("out", "user://量帧.txt"), FileAccess.WRITE)
	if f != null:
		f.store_string("\r\n".join(out) + "\r\n")
		f.close()
	tree.quit()


## 从小到大排，排在 k 这个位置的数。
func _at(list: Array[float], k: float) -> float:
	var s: Array[float] = list.duplicate()
	s.sort()
	return s[mini(int(s.size() * k), s.size() - 1)] if not s.is_empty() else 0.0


## 这会儿在干什么：敌人放到哪段动作（倒下了没有动作可说）；没有敌人，就说人走到哪了。
func _doing() -> String:
	if m.foes().is_empty():
		return "走到 %.0f 米" % m.hero.position.x
	return m.foes()[0].bar().get("name", "它倒下了")


## 每一格假人按一回键，再走这一格；打完了，歇一秒再来一场。
func _think() -> void:
	if BOTS.has(m.room_id):
		_fight()
	else:
		_walk()
	var from: int = Time.get_ticks_usec()
	m._physics_process(1.0 / 60.0)
	_tick.append((Time.get_ticks_usec() - from) / 1000.0)


func _fight() -> void:
	if _bot == null or m.won > 60 or (_bot.h.dead and m._fall < 0) or not is_instance_valid(_bot.e):
		if _bot != null:
			_bot.done()
			m.home()
		_games += 1
		_bot = BOTS[m.room_id].new(m.hero, m.foes()[0], KINDS[m.room_id][(_games - 1) % 2])
	_bot.think()


## 一直往右走，走不动了从头再来。
func _walk() -> void:
	var x: float = m.hero.position.x
	_still = _still + 1 if absf(x - _x) < 0.004 else 0
	_x = x
	if _games == 0 or _still > 60:
		_games += 1
		_still = 0
		m.hero.pad.ghost = true
		m.hero.pad.fake["right"] = true
		m.hero.reset(m.room.spawn)
		m.cam.snap()
