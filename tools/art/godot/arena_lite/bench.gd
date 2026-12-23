extends "res://main.gd"
## 在真显卡上量帧数，数字直接写在画面上。1920×1080、4× 去锯齿、不锁帧。要有显卡才能开。
##   godot --path . res://bench.tscn                        随便看，按键写在画面底下
##   godot --path . res://bench.tscn -- --bench 结果.json   自己量一遍，约半分钟，写下结果就关
## 加 --orig 原版.pck（里面有 res://stage/原版.glb），就连没减面的原版模型一起量。
## 没显卡时试跑：加 --nomsaa --quick 0.05，去锯齿关掉、每一段缩短，只看会不会出错，数不能用。

const REACH := 4.5        ## 镜头左右最多走几米
const REST := 0.5        ## 每一段开头这几秒不算，等引擎缓过来

const STEPS: Array[Dictionary] = [
	{"id": "center", "name": "1080p，镜头不动", "sec": 5.0},
	{"id": "walk", "name": "1080p，镜头左右走", "sec": 8.0, "walk": true},
	{"id": "4k", "name": "4K，镜头不动", "sec": 4.0, "scale": 2.0},
	{"id": "orig", "name": "原版模型（没减面，没灯），1080p", "sec": 4.0, "orig": true},
]

var orig: Node3D
var big: Label
var small: Label
var foot: Label
var vps: Array[RID] = []        ## 屏幕，加上场地自己另外画的（湖面的倒影）

var _last := 0
var _ms := PackedFloat64Array()        ## 这一段每帧隔了几毫秒
var _gpu := PackedFloat64Array()        ## 其中显卡花了几毫秒
var _shown := 0        ## 上回改字的时间
var _from := 0        ## 上回改字时攒到第几帧
var _title := ""
var _auto := _has("--bench")


func _ready() -> void:
	var win := get_window()
	win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT        # 窗口被挤小了也照样按 1080p 画
	win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
	win.content_scale_size = Vector2i(1920, 1080)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var began := Time.get_ticks_msec()
	_build()
	var load_ms := Time.get_ticks_msec() - began
	if not _has("--nomsaa"):
		get_viewport().msaa_3d = Viewport.MSAA_4X
	vps = [get_viewport().get_viewport_rid()]
	for v: SubViewport in arena.find_children("*", "SubViewport", true, false):
		vps.append(v.get_viewport_rid())
	for v in vps:
		RenderingServer.viewport_set_measure_render_time(v, true)
	_panel()
	_build_orig()
	if _auto:
		await _bench(_arg("--bench"), load_ms)
		get_tree().quit()
	else:
		foot.text = "← → 左右走      1  1080p      2  4K      %sV  锁不锁帧      Esc  关" % ("3  换原版模型      " if orig else "")
		_free_title()


func _process(_delta: float) -> void:
	var now := Time.get_ticks_usec()
	if _last:
		_ms.append((now - _last) / 1000.0)
		_gpu.append(vps.reduce(func(sum: float, v: RID) -> float: return sum + RenderingServer.viewport_get_measured_render_time_gpu(v), 0.0))
	_last = now
	if now - _shown > 250000 and _ms.size() > _from:        # 一秒改四回字，改勤了看不清，也占时间
		var n := _ms.size() - _from
		var ms := (now - _shown) / 1000.0 / n
		big.text = "%d 帧" % roundi(1000.0 / ms)
		small.text = "%s\n一帧 %.2f 毫秒，其中显卡 %.2f 毫秒\n%d 万个三角面\n%s" % [
			_title, ms, _mid(_gpu.slice(_from)), roundi(_tris() / 10000.0), RenderingServer.get_video_adapter_name()]
		_shown = now
		_from = _ms.size()
		if not _auto:
			_forget()
	if not _auto:
		var way := float(Input.is_key_pressed(KEY_RIGHT) or Input.is_key_pressed(KEY_D)) - float(Input.is_key_pressed(KEY_LEFT) or Input.is_key_pressed(KEY_A))
		cam.position.x = clampf(cam.position.x + way * 4.0 * _delta, -REACH, REACH)


func _unhandled_key_input(e: InputEvent) -> void:
	if _auto or not e.pressed or e.is_echo():
		return
	match (e as InputEventKey).keycode:
		KEY_1: get_viewport().scaling_3d_scale = 1.0
		KEY_2: get_viewport().scaling_3d_scale = 2.0
		KEY_3: _swap(not orig.visible if orig else false)
		KEY_V: DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if DisplayServer.window_get_vsync_mode() == DisplayServer.VSYNC_DISABLED else DisplayServer.VSYNC_DISABLED)
		KEY_ESCAPE: get_tree().quit()
	_free_title()
	_forget()


func _free_title() -> void:
	_title = "%s，%s，%s" % [
		"原版模型（没灯）" if orig and orig.visible else "轻量版",
		"4K" if get_viewport().scaling_3d_scale > 1.0 else "1080p",
		"不锁帧" if DisplayServer.window_get_vsync_mode() == DisplayServer.VSYNC_DISABLED else "跟着屏幕锁帧"]


## 一段一段量。每量完一段就写一回文件，后面万一出错，前面的数还在
func _bench(path: String, load_ms: int) -> void:
	var out := {
		"gpu": RenderingServer.get_video_adapter_name(),
		"api": RenderingServer.get_video_adapter_api_version(),
		"driver": OS.get_video_adapter_driver_info(),
		"cpu": OS.get_processor_name(),
		"os": "%s %s" % [OS.get_distribution_name(), OS.get_version()],
		"screen": str(DisplayServer.screen_get_size()),
		"hz": DisplayServer.screen_get_refresh_rate(),
		"window": str(get_window().size),
		"load_ms": load_ms,
		"steps": [],
	}
	foot.text = "正在自己量，约半分钟，量完自动关"
	var scale := float(_arg("--quick", "1"))
	for s in STEPS:
		if s.has("orig") and orig == null:
			continue
		_title = s.name
		_swap(s.has("orig"))
		cam.position.x = 0.0
		get_viewport().scaling_3d_scale = s.get("scale", 1.0)
		await _wait(REST * scale)
		_forget()
		var t := 0.0
		var sec: float = s.sec * scale
		while t < sec or _ms.size() < 5:
			await get_tree().process_frame
			t += get_process_delta_time()
			if s.has("walk"):
				cam.position.x = REACH * sin(TAU * t / sec)
		out.steps.append(_sum(s))
		if s.id == "center":
			out["texture_mb"] = roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0)
			out["mesh_mb"] = roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0)
			get_viewport().get_texture().get_image().save_png(path.get_basename() + ".png")
		var f := FileAccess.open(path, FileAccess.WRITE)
		f.store_string(JSON.stringify(out, "\t", false))
		f.close()
	_swap(false)
	get_viewport().scaling_3d_scale = 1.0
	cam.position.x = 0.0
	set_process(false)
	big.text = "量完了"
	var lines := PackedStringArray()
	for r: Dictionary in out.steps:
		lines.append("%s：%d 帧，一帧 %.2f 毫秒，显卡 %.2f 毫秒" % [r.name, r.fps, r.ms_mean, r.gpu_ms])
	small.text = "\n".join(lines)
	foot.text = "几秒后自动关"
	await _wait(5.0 * scale)


func _sum(s: Dictionary) -> Dictionary:
	var ms := _ms.duplicate()
	var gpu := _gpu.duplicate()
	ms.sort()
	gpu.sort()
	var all := 0.0
	for m in ms:
		all += m
	return {
		"id": s.id, "name": s.name, "frames": ms.size(),
		"fps": roundi(1000.0 * ms.size() / all),
		"ms_mean": all / ms.size(), "ms_mid": ms[ms.size() / 2],
		"ms_99": ms[int(ms.size() * 0.99)], "ms_max": ms[-1],
		"gpu_ms": gpu[gpu.size() / 2], "gpu_ms_99": gpu[int(gpu.size() * 0.99)],
		"tris": _tris(),
		"draws": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
	}


func _wait(sec: float) -> void:
	await get_tree().create_timer(sec).timeout


func _forget() -> void:
	_ms.clear()
	_gpu.clear()
	_from = 0
	_shown = Time.get_ticks_usec()


func _swap(to_orig: bool) -> void:
	arena.visible = not to_orig
	if orig:
		orig.visible = to_orig


func _tris() -> int:
	return RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)


func _mid(a: PackedFloat64Array) -> float:
	a.sort()
	return a[a.size() / 2] if a.size() else 0.0


## 没减面的原版：只比画这么多面要多久，所以不打灯，正对镜头亮、侧着暗，看得出形就行
func _build_orig() -> void:
	if not _arg("--orig") or not ProjectSettings.load_resource_pack(_arg("--orig")):
		return
	var plain := Shader.new()
	plain.code = """shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
uniform vec3 col : source_color = vec3(0.5);
void fragment() { ALBEDO = col * (0.15 + 0.85 * abs(dot(NORMAL, VIEW))); }"""
	orig = (load("res://stage/原版.glb") as PackedScene).instantiate()
	for n: MeshInstance3D in orig.find_children("*", "MeshInstance3D", true, false):
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for i in n.mesh.get_surface_count():
			var m := ShaderMaterial.new()
			m.shader = plain
			var from := n.mesh.surface_get_material(i) as BaseMaterial3D
			if from:
				m.set_shader_parameter("col", from.albedo_color)
			n.set_surface_override_material(i, m)
	orig.visible = false
	add_child(orig)


func _panel() -> void:
	var font := SystemFont.new()
	font.font_names = ["Microsoft YaHei UI", "Microsoft YaHei", "WenQuanYi Zen Hei"]
	var layer := CanvasLayer.new()
	add_child(layer)
	var back := ColorRect.new()
	back.color = Color(0, 0, 0, 0.72)
	back.position = Vector2(32, 32)
	back.size = Vector2(860, 330)
	layer.add_child(back)
	big = _label(layer, font, 104, Vector2(56, 40))
	small = _label(layer, font, 30, Vector2(60, 182))
	foot = _label(layer, font, 26, Vector2(56, 1020))


func _label(to: Node, font: Font, size: int, at: Vector2) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", Color(0.93, 0.91, 0.87))
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", 6)
	l.position = at
	to.add_child(l)
	return l
