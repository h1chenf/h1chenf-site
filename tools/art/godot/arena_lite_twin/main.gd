extends Node3D
## 装上场地看一眼、走一遍、量一量。没有显卡也能跑，慢一点：
##   godot --path . -- --model 云上风廊_轻量.glb                      直接开：左右方向键走，按住 Shift 走慢点（场地带着路才行）
##   godot --path . -- --model … --shot 图.png [--fine | --msaa]      从主镜头出一张图
##       [--cam 镜头_走一] 换一个镜头   [--at x,y,z] 主镜头挪到这里   [--go 38.5] 人沿路走到第几米   [--noglow] [--frames 60] 量每帧多少毫秒
##   godot --path . -- --model … --film 目录 --from 0 --to 105 --fps 15 [--pace 6]      沿路走一遍，一帧一帧存下来；pace：每秒走几米
## 去锯齿二选一：--fine 按两倍大小画再缩回来，没显卡时用；--msaa 用引擎自带的 4×，有显卡才能开，没显卡会卡死。

const LENS := 1152.0 / 1344.0        ## 焦距 ÷ 画面宽（场地没带镜头的时候用）
const HORIZON := (569.0 - 384.0) / 1152.0        ## 地平线比画面正中低多少（× 焦距）
const PACE := 4.4        ## 跑起来每秒几米

var arena: ArenaLite
var cam: Camera3D
var hero: MeshInstance3D
var shade: MeshInstance3D
var went := 0.0        ## 人沿路走了几米
var foot: Array = []
var eye: Array = []
var look: Array = []
var step := 0.5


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
	if _has("--msaa") or _free():
		get_viewport().msaa_3d = Viewport.MSAA_4X
	if _free() and not foot.is_empty():        # 给人自己走的：全屏，从主镜头开始，人从左边跑进来
		get_window().mode = Window.MODE_FULLSCREEN
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)
		_hint("← →  走        Shift  慢走        Esc  关")
		went = 6.0
		_follow(1.0)
	print("装载 %d 毫秒" % (Time.get_ticks_msec() - began))
	if _arg("--go"):
		went = float(_arg("--go"))
		_follow(0.0)
	for i in 4:
		await RenderingServer.frame_post_draw
	print("一帧 %d 个三角面，%d 次绘制；贴图 %.0f MB，网格 %.0f MB" % [
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0])
	if _arg("--shot"):
		_shoot(_arg("--shot"))
	if _arg("--film"):
		await _film(_arg("--film"))
	var n := int(_arg("--frames", "0"))
	if n > 0:
		var ms := PackedFloat64Array()
		for i in n:
			var t := Time.get_ticks_usec()
			await RenderingServer.frame_post_draw
			ms.append((Time.get_ticks_usec() - t) / 1000.0)
		ms.sort()
		print("每帧中位 %.1f 毫秒，最长 %.1f 毫秒" % [ms[n / 2], ms[n - 1]])
	if _arg("--shot") or _arg("--film") or n > 0:
		get_tree().quit()


## 装上场地、镜头、天和人
func _build() -> void:
	arena = ArenaLite.new()
	arena.glow = not _has("--noglow")
	add_child(arena)
	arena.open("res://stage", _arg("--model", _model()))
	cam = Camera3D.new()
	add_child(cam)
	cam.near = 0.3
	cam.far = 120.0
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	_stand()
	var world := WorldEnvironment.new()
	world.environment = _look()
	add_child(world)
	if arena.view.has("path"):
		_road(arena.view["path"])


## 没说是哪个模型：stage/ 里有哪个就用哪个
func _model() -> String:
	for f in DirAccess.get_files_at("res://stage"):
		if f.trim_suffix(".import").ends_with(".glb"):
			return f.trim_suffix(".import")
	return ""


func _shoot(path: String) -> void:
	var shot := get_viewport().get_texture().get_image()
	if _has("--fine"):
		shot.shrink_x2()
	if path.ends_with(".jpg"):
		shot.save_jpg(path, 0.93)
	else:
		shot.save_png(path)


## Blender 的坐标换成 Godot 的
func _turn(v: Array) -> Vector3:
	return Vector3(v[0], v[2], -v[1])


## 镜头站到 --cam 点名的那个，没点名就是主镜头。场地没带镜头的，按 --at 站，平着往前看
func _stand() -> void:
	var cams: Dictionary = arena.view.get("cameras", {})
	var lens := LENS
	var shift := Vector2(0, HORIZON * LENS)
	if cams.is_empty():
		cam.position = Vector3(0, 1.055, 16)
	else:
		var c: Dictionary = cams[_arg("--cam", cams.keys()[0])]
		var t: Array = c["turn"]
		cam.transform = Transform3D(Basis(_turn([t[0][0], t[1][0], t[2][0]]), _turn([t[0][1], t[1][1], t[2][1]]), _turn([t[0][2], t[1][2], t[2][2]])), _turn(c["at"]))
		lens = c["lens"]
		shift = Vector2(c["shift"][0], c["shift"][1])
		cam.far = 1500.0
	if _arg("--at"):
		var at := _arg("--at").split_floats(",")
		cam.position = Vector3(at[0], at[1], at[2])
	cam.size = cam.near / lens
	cam.frustum_offset = shift * cam.near / lens


# ---------------- 沿路走 ----------------

func _road(p: Dictionary) -> void:
	foot = p["foot"].map(_turn)
	eye = p["eye"].map(_turn)
	look = p["look"].map(_turn)
	step = p["step"]
	if not ResourceLoader.exists("res://stage/人_跑.png"):
		return
	hero = MeshInstance3D.new()
	var q := QuadMesh.new()        # 一格 480×400 像素，一米 205.7 像素，脚在 (300, 384)
	q.size = Vector2(480, 400) / 205.714
	q.center_offset = Vector3((240.0 - 300.0) / 205.714, (384.0 - 200.0) / 205.714, 0)
	hero.mesh = q
	var m := ShaderMaterial.new()
	m.shader = load("res://stage/hero.gdshader")
	m.set_shader_parameter("tex", load("res://stage/人_跑.png"))
	m.set_shader_parameter("toe", Vector2(0.030, 11.0))
	hero.material_override = m
	add_child(hero)
	hero.visible = _has("--go") or _has("--film") or not _has("--shot")
	shade = MeshInstance3D.new()
	var p2 := PlaneMesh.new()
	p2.size = Vector2(1.25, 0.72)
	shade.mesh = p2
	var m2 := ShaderMaterial.new()
	m2.shader = load("res://stage/foot.gdshader")
	shade.material_override = m2
	add_child(shade)
	went = 11.0
	_place()


func _on(a: Array, u: float) -> Vector3:
	var x := clampf(u / step, 0.0, a.size() - 1.001)
	return (a[int(x)] as Vector3).lerp(a[int(x) + 1], x - int(x))


func _follow(dir: float) -> void:
	went = clampf(went, 0.0, (foot.size() - 1) * step)
	cam.position = _on(eye, went)
	cam.look_at(cam.position + _on(look, went), Vector3.UP)
	if hero:
		_place()
		hero.rotation = Vector3(0, atan2(cam.position.x - hero.position.x, cam.position.z - hero.position.z), 0)
		var m := hero.material_override as ShaderMaterial
		m.set_shader_parameter("cell", float(int(went / 2.6 * 18.0) % 18))
		if dir != 0.0:
			m.set_shader_parameter("flip", 0.0 if dir > 0.0 else 1.0)


## 人和脚下的影子放到路上。影子顺着坡斜过去，上楼梯也贴着
func _place() -> void:
	hero.position = _on(foot, went)
	var ahead := (_on(foot, went + 0.6) - _on(foot, went - 0.6)).normalized()
	var side := ahead.cross(Vector3.UP).normalized()
	shade.transform = Transform3D(Basis(ahead, side.cross(ahead), side), hero.position + Vector3(0, 0.05, 0))
	shade.visible = hero.visible


## 直接开着看，不是出图、录像、量帧
func _free() -> bool:
	return not (_arg("--shot") or _arg("--film") or _arg("--frames"))


func _hint(text: String) -> void:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", 22)
	l.add_theme_color_override("font_color", Color(0.12, 0.13, 0.18))
	var c := CanvasLayer.new()
	add_child(c)
	c.add_child(l)
	l.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 28)
	create_tween().tween_property(l, "modulate:a", 0.0, 2.0).set_delay(8.0)


func _unhandled_key_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		get_tree().quit()


func _process(dt: float) -> void:
	if foot.is_empty() or not _free():
		return
	var dir := Input.get_axis("ui_left", "ui_right")
	if dir != 0.0:
		went += dir * dt * (PACE * 0.4 if Input.is_key_pressed(KEY_SHIFT) else PACE)
		_follow(dir)


func _film(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var from := float(_arg("--from", "0"))
	var to := minf(float(_arg("--to", "999")), (foot.size() - 1) * step)
	var fps := float(_arg("--fps", "15"))
	var pace := float(_arg("--pace", str(PACE)))
	var n := int((to - from) / pace * fps) + 1
	for i in range(int(_arg("--skip", "0")), n, int(_arg("--every", "1"))):
		went = from + i * pace / fps
		_follow(1.0)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		_shoot("%s/%04d.jpg" % [dir, i])


func _look() -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color.BLACK
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	if arena.view.has("sky"):
		var s := PanoramaSkyMaterial.new()
		s.panorama = load("res://stage/%s" % arena.view["sky"])
		e.sky = Sky.new()
		e.sky.sky_material = s
		e.background_mode = Environment.BG_SKY
		e.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
		e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	if arena.glow and not _has("--noglow"):        # 和 look.py 的 GLOW 差不多：只有白幕、台面这种最亮的地方晕一点点
		e.glow_enabled = true
		e.glow_intensity = 0.3
		e.glow_hdr_threshold = 0.45
		e.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	return e
