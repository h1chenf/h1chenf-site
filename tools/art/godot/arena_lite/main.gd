extends Node3D
## 装上场地，从主镜头看一眼，量一量。跑法（没有显卡也能跑，慢一点）：
##   godot --path . -- --model 裁缝的戏台_轻量.glb [--arena needle_lake] [--man x] [--at x,y,z] [--shot 图.png] [--fine | --msaa] [--noglow] [--frames 60]
## --arena needle_lake：地底针尖黑湖，镜头和湖面用它自己的（needle_lake.gd）。--man x：在 x 处站一个比大小的黑影子（stage/主角_比大小.glb）。
## 去锯齿二选一：--fine 按两倍大小画再缩回来，没显卡时用；--msaa 用引擎自带的 4×，有显卡才能开，没显卡会卡死。

const LENS := 1152.0 / 1344.0        ## 焦距 ÷ 画面宽
const HORIZON := (569.0 - 384.0) / 1152.0        ## 地平线比画面正中低多少（× 焦距）

var arena: ArenaLite
var cam: Camera3D


func _has(key: String) -> bool:
	return OS.get_cmdline_user_args().has(key)


func _arg(key: String, other := "") -> String:
	var a := OS.get_cmdline_user_args()
	var i := a.find(key)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else other


func _ready() -> void:
	var began := Time.get_ticks_msec()
	_build()
	if _has("--fine"):
		get_window().size *= 2
		get_window().content_scale_size = get_window().size
	if _has("--msaa"):
		get_viewport().msaa_3d = Viewport.MSAA_4X
	print("装载 %d 毫秒" % (Time.get_ticks_msec() - began))
	for i in 4:
		await RenderingServer.frame_post_draw
	print("一帧 %d 个三角面，%d 次绘制；贴图 %.0f MB，网格 %.0f MB" % [
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0])
	if _arg("--shot"):
		var shot := get_viewport().get_texture().get_image()
		if _has("--fine"):
			shot.shrink_x2()
		shot.save_png(_arg("--shot"))
	var n := int(_arg("--frames", "0"))
	if n > 0:
		var ms := PackedFloat64Array()
		for i in n:
			var t := Time.get_ticks_usec()
			await RenderingServer.frame_post_draw
			ms.append((Time.get_ticks_usec() - t) / 1000.0)
		ms.sort()
		print("每帧中位 %.1f 毫秒，最长 %.1f 毫秒" % [ms[n / 2], ms[n - 1]])
	if _arg("--shot") or n > 0:
		get_tree().quit()


## 装上场地、主镜头和画面设置
func _build() -> void:
	arena = NeedleLake.new() if _lake() else ArenaLite.new()
	arena.glow = not _has("--noglow") and not _lake()
	add_child(arena)
	arena.open("res://stage", _arg("--model", "裁缝的戏台_轻量.glb"))
	var at := _arg("--at", "0,1.055,16").split_floats(",")
	cam = Camera3D.new()
	add_child(cam)
	cam.position = Vector3(at[0], at[1], at[2])
	cam.near = 0.3
	cam.far = 120.0
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.size = cam.near / LENS
	cam.frustum_offset = Vector2(0, HORIZON * cam.near)
	if _lake():
		NeedleLake.frame(cam)
		if _arg("--at"):
			cam.position = Vector3(at[0], at[1], at[2])
		if _has("--shot"):
			(arena as NeedleLake).breath = 0.0
	if _arg("--man"):
		_man(float(_arg("--man")))
	var world := WorldEnvironment.new()
	world.environment = _look()
	add_child(world)


func _lake() -> bool:
	return _arg("--arena") == "needle_lake"


## 比大小用的主角：纯黑剪影
func _man(x: float) -> void:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(0.045, 0.045, 0.05)
	var man: Node3D = (load("res://stage/主角_比大小.glb") as PackedScene).instantiate()
	add_child(man)
	man.position.x = x
	for n: MeshInstance3D in man.find_children("*", "MeshInstance3D", true, false):
		n.material_override = m


func _look() -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = NeedleLake.VOID.linear_to_srgb() if _lake() else Color.BLACK
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	if arena.glow:        # 和 look.py 的 GLOW 差不多：只有白幕、台面这种最亮的地方晕一点点
		e.glow_enabled = true
		e.glow_intensity = 0.3
		e.glow_hdr_threshold = 0.45
		e.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	return e
