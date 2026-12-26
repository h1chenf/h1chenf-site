extends "res://main.gd"
## 在真显卡上量帧数：1920×1080、4× 去锯齿、不锁帧。先量图上那个镜头，再从路头走到路尾，量完写下结果就关。
##   godot --path . res://bench.tscn -- --room 空壳静海 --bench 结果.json
##   godot --path . res://bench.tscn -- --room 空壳静海 --film 目录 --fps 30      不量，照这个画质录一遍
## 没显卡时试跑：加 --nomsaa --quick 0.05，去锯齿关掉、每一段缩短，只看会不会出错，数不能用。

const REST := 1.0            ## 每一段开头这几秒不算，等引擎缓过来
const STILL := 4.0            ## 镜头不动量几秒
const STROLL := 14.0            ## 从头走到尾用几秒
const BIN := 4.0            ## 路上每几米算一小段，找最慢的那段

var vps: Array[RID] = []            ## 屏幕，加上水面的倒影
var _on_air := false
var _last := 0
var _ms := PackedFloat64Array()            ## 每帧隔了几毫秒
var _gpu := PackedFloat64Array()            ## 其中显卡花了几毫秒
var _at := PackedFloat64Array()            ## 那一帧人在第几米
var _tris := 0
var _draws := 0


func _ready() -> void:
	var win := get_window()
	win.mode = Window.MODE_WINDOWED
	win.size = Vector2i(1920, 1080)
	win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT            # 窗口被挤小了也照样按 1080p 画
	win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
	win.content_scale_size = Vector2i(1920, 1080)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	if not _has("--nomsaa"):
		get_viewport().msaa_3d = Viewport.MSAA_4X
	var began := Time.get_ticks_msec()
	_build()
	if _arg("--film"):
		await _film(_arg("--film"))
		get_tree().quit()
		return
	_picture("图")
	var load_ms := Time.get_ticks_msec() - began
	vps = [get_viewport().get_viewport_rid()]
	for v: SubViewport in stage.find_children("*", "SubViewport", true, false):
		vps.append(v.get_viewport_rid())
	for v in vps:
		RenderingServer.viewport_set_measure_render_time(v, true)
	var path := _arg("--bench", "结果.json")
	var quick := float(_arg("--quick", "1"))
	var out := {
		"room": room,
		"gpu": RenderingServer.get_video_adapter_name(),
		"api": RenderingServer.get_video_adapter_api_version(),
		"driver": OS.get_video_adapter_driver_info(),
		"size": str(get_viewport().get_visible_rect().size),
		"msaa": get_viewport().msaa_3d,
		"load_ms": load_ms,
		"steps": [],
	}
	await _wait(REST * quick)
	_start()
	await _wait(STILL * quick)
	out.steps.append(_stop("图上那个镜头"))
	out["texture_mb"] = roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0)
	out["mesh_mb"] = roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0)
	get_viewport().get_texture().get_image().save_jpg(path.get_basename() + "_图.jpg", 0.9)
	went = 0.0
	_follow(1.0)
	await _wait(REST * quick)
	_start()
	var t := 0.0
	while t < STROLL * quick:
		await get_tree().process_frame
		t += get_process_delta_time()
		went = minf(t / (STROLL * quick), 1.0) * _long()
		_follow(1.0)
	out.steps.append(_stop("从头走到尾"))
	if act:            # 能动的全动起来：裙子转着升上去、门开、幕拉上、弦轮转，人来回走
		for k: String in act.want:
			act.want[k] = 1.0
		_start()
		t = 0.0
		while t < STROLL * 0.5 * quick:
			await get_tree().process_frame
			t += get_process_delta_time()
			act.step(get_process_delta_time(), t)
			went = pingpong(t * PACE, _long())
			_follow(1.0)
		out.steps.append(_stop("能动的全动起来"))
	went = _long() * 0.5
	_follow(1.0)
	await _wait(0.3)
	get_viewport().get_texture().get_image().save_jpg(path.get_basename() + "_路上.jpg", 0.9)
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify(out, "\t", false))
	f.close()
	print(JSON.stringify(out, "", false))
	get_tree().quit()


func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	if _on_air and _last:
		_ms.append((now - _last) / 1000.0)
		_gpu.append(vps.reduce(func(sum: float, v: RID) -> float: return sum + RenderingServer.viewport_get_measured_render_time_gpu(v), 0.0))
		_at.append(went)
		_tris = maxi(_tris, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
		_draws = maxi(_draws, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	_last = now


func _start() -> void:
	_ms.clear()
	_gpu.clear()
	_at.clear()
	_tris = 0
	_draws = 0
	_last = 0
	_on_air = true


func _stop(name_: String) -> Dictionary:
	_on_air = false
	var ms := _ms.duplicate()
	var gpu := _gpu.duplicate()
	ms.sort()
	gpu.sort()
	var all := 0.0
	for m in ms:
		all += m
	var bins := {}
	for i in _gpu.size():
		var b := int(_at[i] / BIN)
		if not bins.has(b):
			bins[b] = PackedFloat64Array()
		bins[b].append(_gpu[i])
	var worst := 0.0
	var where := 0.0
	for b: int in bins:
		var g: PackedFloat64Array = bins[b]
		g.sort()
		if g[g.size() / 2] > worst:
			worst = g[g.size() / 2]
			where = b * BIN
	return {
		"name": name_, "frames": ms.size(), "fps": roundi(1000.0 * ms.size() / maxf(all, 0.001)),
		"ms_mean": all / maxi(ms.size(), 1), "ms_99": ms[int(ms.size() * 0.99)], "ms_max": ms[-1],
		"gpu_ms": gpu[gpu.size() / 2], "gpu_ms_10": gpu[gpu.size() / 10], "gpu_ms_99": gpu[int(gpu.size() * 0.99)],
		"gpu_worst": worst, "gpu_worst_at": where, "tris": _tris, "draws": _draws,
	}


func _wait(sec: float) -> void:
	await get_tree().create_timer(sec).timeout
