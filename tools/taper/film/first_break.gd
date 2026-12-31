extends RefCounted
## 每次开游戏头一回碎开，那几格比后来几回长多少（技术美术）。哪间房都行，第一章照平时的画法跑：
##   godot --path taper --audio-driver Dummy --resolution 1920x1080 -- --room=cliff --script=<这个文件> --out=<文件夹> --name=<这一回的名字>
## 加 --warm：开头先不给人看地碎一回，再量，看先备一回省不省得掉那一下。
## 不限帧、不等屏幕，量的是一整帧从头到尾几毫秒。什么都不往 user:// 里写，带 --script 本来就不存档。

const LAPS: int = 6                  # 碎几回，头一回跟后来的比

var tree: SceneTree


func run(m: Node3D) -> void:
	tree = m.get_tree()
	m.visible = true
	m.sound.on = false
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	await _go(90)
	m.set_physics_process(false)
	var s: Node3D = m.shards
	var who: Node3D = m.hero.figure
	if m.args.has("warm"):
		s.shatter(who, m.cam, 1.0, Vector2.ZERO)
		s.sheet.visible = true
		await _go(3)
		s.clear()
		await _go(30)
	var calm: Array[float] = await _go(120)
	calm.sort()
	var say: PackedStringArray = ["%s，%s，%s%s" % [RenderingServer.get_current_rendering_method(), RenderingServer.get_video_adapter_name(), m.room_id, "，开头先备过一回" if m.args.has("warm") else ""],
		"平时一整帧居中 %.1f 毫秒，最长 %.1f" % [calm[60], calm[-1]]]
	for lap: int in LAPS:
		s.shatter(who, m.cam, 1.0, Vector2.ZERO)
		var got: Array[float] = []
		for k: int in 40:
			got.append_array(await _go(1))
			s.step(1.0)
		say.append("第 %d 回碎开：头六格 %s，四十格里最长的 %.1f" % [lap + 1, "、".join(got.slice(0, 6).map(func(x: float) -> String: return "%.1f" % x)), got.max()])
		s.clear()
		who.visible = true
		await _go(30)
	print("\n".join(say))
	var dir: String = m.args.get("out", "")
	if dir != "":
		DirAccess.make_dir_recursive_absolute(dir)
		var f: FileAccess = FileAccess.open(dir.path_join(m.args.get("name", "first_break") + ".txt"), FileAccess.WRITE)
		f.store_string("\n".join(say) + "\n")
		f.close()
	tree.quit()


func _go(n: int) -> Array[float]:
	var out: Array[float] = []
	for i: int in n:
		var t0: int = Time.get_ticks_usec()
		await tree.process_frame
		out.append((Time.get_ticks_usec() - t0) / 1000.0)
	return out
