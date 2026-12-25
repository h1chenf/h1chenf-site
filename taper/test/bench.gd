extends RefCounted
## 量帧：假人和鹤一场接一场地打，量每一帧显卡花几毫秒、处理器花几毫秒、一秒能出多少帧。写成文本，也印出来。
##   godot --path taper --resolution 1920x1080 -- --bench=30 [--out=写到哪]
## 要能渲染，不能用 --headless。在用户电脑上要借“隐藏桌面运行.ps1”跑，屏幕上不弹窗口。

const Bot: GDScript = preload("res://test/bot.gd")
const WARM: int = 90                 ## 头几帧在编着色器、读图，不算

var m: Node3D
var _bot: Bot
var _games: int = 0


func run(main: Node3D) -> void:
	m = main
	var tree: SceneTree = m.get_tree()
	var secs: float = maxf(float(m.args["bench"]), 5.0)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var view: RID = m.get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	tree.physics_frame.connect(_think)
	for i: int in WARM:
		await tree.process_frame
	var gpu: Array[float] = []
	var cpu: Array[float] = []
	var all: Array[float] = []
	var from: int = Time.get_ticks_usec()
	var last: int = from
	while last - from < secs * 1000000.0:
		await tree.process_frame
		var now: int = Time.get_ticks_usec()
		all.append((now - last) / 1000.0)
		last = now
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
		cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(view) + RenderingServer.get_frame_setup_time_cpu()
			+ Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0)
	tree.physics_frame.disconnect(_think)
	var size: Vector2i = m.get_window().size
	var out: PackedStringArray = ["《烛城》打鹤那间，量帧",
		"显卡：%s（%s）" % [RenderingServer.get_video_adapter_name(), RenderingServer.get_video_adapter_api_version()],
		"画面：%d×%d，打了 %.0f 秒、%d 场，一共 %d 帧" % [size.x, size.y, secs, _games, all.size()],
		"显卡一帧：平时 %.2f 毫秒，一百帧里最慢的那帧 %.2f 毫秒" % [_at(gpu, 0.5), _at(gpu, 0.99)],
		"处理器一帧：平时 %.2f 毫秒，一百帧里最慢的那帧 %.2f 毫秒" % [_at(cpu, 0.5), _at(cpu, 0.99)],
		"不锁帧的时候，一帧 %.2f 毫秒（一秒 %.0f 帧），一百帧里最慢的那帧 %.2f 毫秒" % [_at(all, 0.5), 1000.0 / maxf(_at(all, 0.5), 0.001), _at(all, 0.99)]]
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


## 每一格假人按一回键；打完了，歇一秒再来一场。
func _think() -> void:
	if _bot == null or m.won > 60 or (_bot.h.dead and m._fall < 0) or not is_instance_valid(_bot.e):
		if _bot != null:
			_bot.done()
			m.home()
		_games += 1
		_bot = Bot.new(m.hero, m.foes()[0], "poke" if _games % 2 == 1 else "fight")
	_bot.think()
