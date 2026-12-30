extends Node
## 几种画面，按键来回切。数字键点名，Q / E 前后换，A / D 挪镜头，H 收起角上的字，Esc 退出。
##   godot --path . -- [--look 名字] [--cam 镜头x] [--shot 图.png] [--size 1920x1080]
##   --bench 数.json   每种画面停着量、挪着量，写出帧数
##   --roll 目录       每种画面录两段：slow 每格挪四分之一像素（查线抖不抖），run 照主角跑的快慢挪（压成视频看）
##   --tone 目录       不带雾，从三个镜头位置各拍一张，给 strokes.py 当明暗的底

const LENS := 1152.0 / 1344.0                    ## 焦距 ÷ 画面宽
const HORIZON := (569.0 - 384.0) / 1152.0        ## 地平线比画面正中低多少（× 焦距）
const WIDTH := 18.67                             ## 人走的那条线上，一屏多宽（米）
const REACH := 3.0                               ## 镜头左右能挪多远（米）
const RUN := 4.5                                 ## 挪镜头多快（米/秒）
const STOPS := [-3.0, 0.0, 3.0]

var stage: Stage
var cam: Camera3D
var view: SubViewport
var screen: TextureRect
var label: Label
var list: Array[Dictionary] = []
var now := 0
var fixed := Vector2i.ZERO                       ## --size 给的画面大小；没给就跟窗口走
var busy := false                                ## 正在量、正在录，不听键盘


func _has(k: String) -> bool:
	return OS.get_cmdline_user_args().has(k)


func _arg(k: String, other := "") -> String:
	var a := OS.get_cmdline_user_args()
	var i := a.find(k)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else other


func _ready() -> void:
	view = SubViewport.new()
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	screen = TextureRect.new()
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	screen.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	screen.texture = view.get_texture()
	add_child(screen)
	label = Label.new()
	label.position = Vector2(24, 18)
	label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	label.add_theme_constant_override("outline_size", 6)
	add_child(label)
	stage = Stage.new()
	view.add_child(stage)
	cam = Camera3D.new()
	cam.near = 0.3
	cam.far = 120.0
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.size = cam.near / LENS
	cam.frustum_offset = Vector2(0, HORIZON * cam.near)
	view.add_child(cam)
	cam.position = Vector3(float(_arg("--cam", "0")), 1.055, 16.0)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	var we := WorldEnvironment.new()
	we.environment = env
	view.add_child(we)
	if _has("--size"):
		var q := _arg("--size").split("x")
		fixed = Vector2i(int(q[0]), int(q[1]))
	list = Looks.live()
	if _has("--look"):
		var one := Looks.named(_arg("--look"))
		if one.is_empty():
			push_error("没有这种画面：" + _arg("--look"))
			get_tree().quit(1)
			return
		list = [one]
	busy = _has("--tone") or _has("--shot") or _has("--bench") or _has("--roll")
	get_tree().root.size_changed.connect(_fit)
	wear(0)
	if _has("--tone"):
		_tone(_arg("--tone"))
	elif _has("--shot"):
		await _settle()
		view.get_texture().get_image().save_png(_arg("--shot"))
		get_tree().quit()
	elif _has("--bench"):
		_bench(_arg("--bench"))
	elif _has("--roll"):
		_roll(_arg("--roll"))


func wear(i: int) -> void:
	now = posmod(i, list.size())
	stage.wear(list[now])
	_fit()
	label.text = "%d / %d　%s\n数字键点名　Q E 前后换　A D 挪镜头　H 收起这行字　Esc 退出" % [now + 1, list.size(), list[now].name]


## 画面渲多大：平常跟窗口走，像素画法有自己的高度，放大时不许糊
func _fit() -> void:
	var s := fixed if fixed != Vector2i.ZERO else get_tree().root.size
	var h: int = list[now].get("size", 0)
	view.size = Vector2i(roundi(float(s.x) * h / s.y), h) if h > 0 else s
	screen.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if h > 0 else CanvasItem.TEXTURE_FILTER_LINEAR


func _process(dt: float) -> void:
	if busy:
		return
	var go := float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A))
	cam.position.x = clampf(cam.position.x + go * RUN * dt, -REACH, REACH)


func _unhandled_key_input(e: InputEvent) -> void:
	var k := e as InputEventKey
	if busy or not k.pressed or k.echo:
		return
	var n := k.physical_keycode - KEY_1
	if n >= 0 and n < list.size():
		wear(n)
	elif k.physical_keycode == KEY_Q:
		wear(now - 1)
	elif k.physical_keycode == KEY_E:
		wear(now + 1)
	elif k.physical_keycode == KEY_H:
		label.visible = not label.visible
	elif k.physical_keycode == KEY_ESCAPE:
		get_tree().quit()


func _settle(n := 3) -> void:
	for i in n:
		await RenderingServer.frame_post_draw


# ---- 量帧 ----

func _bench(out: String) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var span := float(_arg("--sec", "4"))
	var id := view.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(id, true)
	var rows: Array[Dictionary] = []
	for i in list.size():
		wear(i)
		for x: float in STOPS:
			cam.position.x = x
			rows.append(await _time("停在 %+.0f 米" % x, id, span, false))
		rows.append(await _time("来回挪", id, span * 2.0, true))
	var f := FileAccess.open(out, FileAccess.WRITE)
	f.store_string(JSON.stringify({gpu = RenderingServer.get_video_adapter_name(), api = RenderingServer.get_video_adapter_api_version(),
		texture_mb = roundf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1e6),
		mesh_mb = roundf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1e6), rows = rows}, "\t"))
	f.close()
	get_tree().quit()


## 帧时间按墙上的钟算；显卡时间是 Godot 自己量的，只算 3D 那一层
func _time(what: String, id: RID, span: float, pan: bool) -> Dictionary:
	await _settle(20)
	var ms: Array[float] = []
	var gpu: Array[float] = []
	var t0 := Time.get_ticks_usec()
	var last := t0
	while last - t0 < span * 1e6 or ms.size() < 3:
		if pan:
			cam.position.x = REACH * sin((last - t0) / 1e6 * RUN / REACH)
		await RenderingServer.frame_post_draw
		var t := Time.get_ticks_usec()
		ms.append((t - last) / 1000.0)
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(id))
		last = t
	var sum := 0.0
	for v in ms:
		sum += v
	ms.sort()
	gpu.sort()
	return {look = list[now].name, what = what, size = "%dx%d" % [view.size.x, view.size.y], frames = ms.size(),
		ms_mean = sum / ms.size(), ms_99 = _at(ms, 0.99), ms_max = ms[-1], gpu_mid = _at(gpu, 0.5), gpu_99 = _at(gpu, 0.99),
		tris = RenderingServer.viewport_get_render_info(id, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),
		draws = RenderingServer.viewport_get_render_info(id, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)}


func _at(sorted: Array[float], q: float) -> float:
	return sorted[mini(int(sorted.size() * q), sorted.size() - 1)]


# ---- 录 ----

func _roll(dir: String) -> void:
	label.hide()
	for i in list.size():
		wear(i)
		var px := WIDTH / view.size.x
		for part: Array in [["slow", int(_arg("--slow", "24")), px / 4.0], ["run", int(_arg("--run", "120")), RUN / 60.0]]:
			var to := "%s/%s/%s" % [dir, list[i].name, part[0]]
			DirAccess.make_dir_recursive_absolute(to)
			cam.position.x = -REACH if part[0] == "run" else 0.0
			await _settle()
			for k: int in part[1]:
				await RenderingServer.frame_post_draw
				view.get_texture().get_image().save_png("%s/%04d.png" % [to, k])
				cam.position.x = minf(cam.position.x + part[2], REACH)
				await RenderingServer.frame_post_draw
	get_tree().quit()


func _tone(dir: String) -> void:
	fixed = Vector2i(3840, 2160)
	wear(0)
	for m: ShaderMaterial in stage.fill.values():
		m.set_shader_parameter("fog_start", 1000.0)
		m.set_shader_parameter("col", Vector3.ZERO)
	for n in stage.parts:
		if str(n.name).begins_with("雾") or n.name == &"落光":
			n.hide()
	for x: float in STOPS:
		cam.position.x = x
		await _settle()
		var im := view.get_texture().get_image()
		im.shrink_x2()
		im.save_png("%s/tone_%d.png" % [dir, int(x)])
	get_tree().quit()
