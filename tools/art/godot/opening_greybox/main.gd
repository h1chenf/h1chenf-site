extends Node2D
## 《烛城》开场可玩段：约 30 秒能走的一段，画面用已定稿的资产拼。
##   灯芯家亮着的窗（「我只能再救你一次。」）→ 翻窗落进寄居巷 → 进坡地村落、上两段石阶
##   → 出寨门走崖边路（没有战斗），河谷和针塔打开（不弹标题大字，见 06-地图与关卡）。
## 画面来源见 level.gd / backdrop.gd；这里只管流程、镜头、雨和字。没有战斗、没有声音。
##
## 操作：A/D 或 ←/→ 走，空格 跳，J 挥刀，R 重来，F1 开关雨，F2 开关前景。
## 命令行：godot --path . -- --demo            自动走一遍
##         godot --path . -- --capture 目录    自动走一遍并存关键截图

const Level: GDScript = preload("res://level.gd")
const Player: GDScript = preload("res://player.gd")
const Backdrop: GDScript = preload("res://backdrop.gd")

const VIEW: Vector2 = Vector2(640, 360)

@export_group("镜头（都可调）")
@export var hero_screen_x: float = 262.0        # 主角在画面里的横向位置（偏左，把前路让出来）
@export var cam_follow: float = 5.0
@export_group("雨和雾（都可调）")
## 雨分三层：远的细密短淡、中间的、贴着镜头的又长又快又少。[条数, 长度, 速度 px/s, 不透明度]
@export var rain_layers: Array[Vector4] = [Vector4(120, 4, 250, 0.13), Vector4(80, 8, 360, 0.20), Vector4(16, 17, 560, 0.24)]
@export var rain_color: Color = Color(0.72, 0.75, 0.82)         # 冷的浅灰雨丝（08：V 7 左右，不进极亮配额）
@export var rain_slant: float = 0.2                              # 风把雨吹斜多少（每落 1px 往左偏多少）
@export var splash_count: int = 16                               # 路面上同时有多少个溅点
@export var show_vignette: bool = true                           # 四角压暗（08 §1.2：暗角压边）
@export var show_ground_mist: bool = true                        # 脚下挡墙前面那层慢慢飘的雾
@export_group("字")
@export var show_title: bool = false                             # 06-地图与关卡 12-15：见塔时不弹标题大字

var world: Node2D
var level: Node2D
var player: CharacterBody2D
var backdrop: CanvasLayer
var rain: Node2D
var ui: CanvasLayer
var black: ColorRect
var line_label: Label
var hint_label: Label
var title: Label

var cam: Vector2 = Vector2(Level.CAM_MIN, 0.0)   # 镜头左上角（世界像素）
var state: String = "wake"
var state_t: float = 0.0
var lead: float = 0.0
var title_t: float = -1.0
var demo: bool = false
var capture_dir: String = ""
var _drops: Array[Vector3] = []     # x, y, 第几层
var _splashes: Array[Vector3] = []  # 世界 x, 在路面带里的纵向偏移, 已经活了多久
var _drips: Array[Array] = []       # [世界 x, 檐口 y, 落地 y, 周期, 相位]
var drip_node: Node2D
var mist_fg: Sprite2D
var fg2: Sprite2D
var _mist_y: float = 300.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _time: float = 0.0
var _shots: Array[Array] = []
var _done_t: float = -1.0


func _ready() -> void:
	RenderingServer.set_default_clear_color(Color.BLACK)
	var args: PackedStringArray = OS.get_cmdline_user_args()
	demo = args.has("--demo") or args.has("--capture")
	var ci: int = args.find("--capture")
	if ci >= 0 and ci + 1 < args.size():
		capture_dir = args[ci + 1]
		DirAccess.make_dir_recursive_absolute(capture_dir)
		_shots = [[240.0, "01_翻窗出来"], [700.0, "02_寄居巷"], [1120.0, "03_巷口进村"], [1400.0, "04_茶摊晒坪"],
			[1620.0, "05_送行亭"], [1830.0, "06_风雨廊桥"], [2060.0, "07_磨刀铺"], [2300.0, "08_灯笼铺寨门"], [2590.0, "09_出村"],
			[2870.0, "10_崖边路"], [3130.0, "11_见塔"], [3450.0, "12_路尽头"]]

	backdrop = Backdrop.new()
	add_child(backdrop)
	world = Node2D.new()
	add_child(world)
	level = Level.new()
	world.add_child(level)
	player = Player.new()
	player.position = Level.WINDOW
	player.visible = false
	player.control_locked = true
	player.demo = demo
	player.z_index = 5              # 夹在活动层和前景压边之间
	world.add_child(player)

	var rain_layer: CanvasLayer = CanvasLayer.new()
	rain_layer.layer = 5
	add_child(rain_layer)
	rain = Node2D.new()
	rain.draw.connect(_draw_rain)
	rain_layer.add_child(rain)
	_rng.seed = 7
	for li: int in range(rain_layers.size()):
		for i: int in range(int(rain_layers[li].x)):
			_drops.append(Vector3(_rng.randf_range(0.0, 720.0), _rng.randf_range(-20.0, 360.0), float(li)))
	for i: int in range(splash_count):
		_splashes.append(Vector3(0.0, 0.0, 9.0 + _rng.randf()))
	# 檐口滴水：画在世界里，夹在活动层和主角之间。滴水点是 paint/grade_near.py 从屋面下沿找出来的
	drip_node = Node2D.new()
	drip_node.z_index = 4
	drip_node.draw.connect(_draw_drips)
	world.add_child(drip_node)
	_load_drips()
	# 脚下的雾：挡墙前面慢慢飘的一层（只在画面最下面，不碰脚底以上的活动区）
	var mist_layer: CanvasLayer = CanvasLayer.new()
	mist_layer.layer = 4
	add_child(mist_layer)
	mist_fg = Sprite2D.new()
	mist_fg.texture = Level.load_tex("far2_mist_b")
	mist_fg.centered = false
	mist_fg.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mist_fg.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	mist_fg.region_enabled = true
	mist_fg.region_rect = Rect2(0, 0, 640, 140)
	mist_fg.position = Vector2(0, 292)
	mist_fg.modulate = Color(0.62, 0.65, 0.74, 0.55)
	mist_fg.visible = show_ground_mist
	mist_layer.add_child(mist_fg)
	# 前景压边：2D 画的松枝、草丛、路边石（paint/paint_fg.py），比活动层走得快
	var fg_layer: CanvasLayer = CanvasLayer.new()
	fg_layer.layer = 3
	add_child(fg_layer)
	fg2 = Sprite2D.new()
	fg2.texture = Level.load_tex("fg2")
	fg2.centered = false
	fg2.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	fg_layer.add_child(fg2)
	if show_vignette:
		var vg_layer: CanvasLayer = CanvasLayer.new()
		vg_layer.layer = 6
		add_child(vg_layer)
		var vg: Sprite2D = Sprite2D.new()
		vg.texture = Level.load_tex("fx_vignette")
		vg.centered = false
		vg.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		vg_layer.add_child(vg)

	_build_ui()
	player.actor.set_rim(Color(0.76, 0.78, 0.80))   # 冷灰边缘光（08 §2.1：V 7.5–8.8）
	_place_camera(true)


func _font() -> Font:
	var f: SystemFont = SystemFont.new()
	f.font_names = PackedStringArray(["SimSun", "NSimSun", "Songti SC", "Noto Serif CJK SC", "Source Han Serif SC",
		"WenQuanYi Zen Hei Sharp", "WenQuanYi Zen Hei", "Microsoft YaHei", "PingFang SC"])
	f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	return f


func _label(text: String, size: int, col: Color, rect: Rect2, align: HorizontalAlignment) -> Label:
	var l: Label = Label.new()
	l.text = text
	l.add_theme_font_override("font", _font())
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_shadow_color", Color(0.05, 0.055, 0.065))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.add_theme_constant_override("line_spacing", 6)
	l.position = rect.position
	l.size = rect.size
	l.horizontal_alignment = align
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	ui.add_child(l)
	return l


func _build_ui() -> void:
	ui = CanvasLayer.new()
	ui.layer = 10
	add_child(ui)
	black = ColorRect.new()
	black.color = Color.BLACK
	black.size = VIEW
	ui.add_child(black)
	var ink: Color = Color(0.74, 0.74, 0.71)
	line_label = _label("灯芯：「我只能再救你一次。」", 16, Color(0.90, 0.84, 0.72), Rect2(0, 318, 640, 30), HORIZONTAL_ALIGNMENT_CENTER)
	line_label.visible = false
	hint_label = _label("A / D 走    空格 跳    J 挥刀", 12, Color(0.62, 0.62, 0.60), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	hint_label.visible = false
	title = _label("烛  城", 48, Color(0.84, 0.85, 0.83), Rect2(40, 56, 300, 80), HORIZONTAL_ALIGNMENT_CENTER)
	title.modulate.a = 0.0


func _step_alpha(a: float, steps: float = 5.0) -> float:
	return roundf(clampf(a, 0.0, 1.0) * steps) / steps


func _input(e: InputEvent) -> void:
	var k: InputEventKey = e as InputEventKey
	var jb: InputEventJoypadButton = e as InputEventJoypadButton
	var any_press: bool = (k != null and k.pressed and not k.echo) or (jb != null and jb.pressed)
	if not any_press:
		return
	if k != null and k.physical_keycode == KEY_R:
		get_tree().reload_current_scene()
		return
	if k != null and k.physical_keycode == KEY_F1:
		rain.visible = not rain.visible
		return
	if k != null and k.physical_keycode == KEY_F2:
		level.front.visible = not level.front.visible
		fg2.visible = level.front.visible
		return


## 翻窗：从灯芯家亮着的那扇格窗翻出来，落到巷子里（一小段演出）。
func _vault() -> void:
	state = "vault"
	player.visible = true
	player.position = Level.WINDOW
	player.actor.frozen_pose = 2
	player.actor.play("run")
	player.actor._show()
	var tw: Tween = create_tween()
	tw.tween_property(player, "position:x", Level.START.x, 0.42)
	tw.parallel().tween_property(player, "position:y", Level.WINDOW.y - 10.0, 0.14).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(player, "position:y", Level.START.y, 0.26).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(_landed)


func _landed() -> void:
	state = "play"
	state_t = 0.0
	player.control_locked = false
	player.actor.frozen_pose = -1
	hint_label.visible = not demo


func _process(delta: float) -> void:
	state_t += delta
	match state:
		"wake":
			# 开场没有黑场字幕：直接从她亮着的窗开始（半秒淡入），画面亮了那句话才出来，说完他翻窗出来
			black.modulate.a = _step_alpha(1.0 - state_t / 0.5, 6.0)
			line_label.visible = state_t > 0.7
			if state_t > (2.4 if demo else 3.6):
				line_label.visible = false
				_vault()
		"play":
			black.modulate.a = 0.0
			if hint_label.visible and state_t > 6.0:
				hint_label.visible = false

	_time += delta
	if not show_title:
		pass
	elif title_t < 0.0 and player.position.x > Level.TITLE_X:
		title_t = 0.0
	elif title_t >= 0.0 and player.position.x < Level.TITLE_X - 400.0:
		# 往回走离开崖边路：题字收起来，别一路跟回寄居巷
		title_t = -1.0
		title.modulate.a = 0.0
	if title_t >= 0.0:
		title_t += delta
		title.modulate.a = _step_alpha(title_t / 1.6, 6.0)

	_update_rain(delta)
	_place_camera(false, delta)
	_capture_tick(delta)


## 镜头：横向跟人；纵向分三段，每段锁死一个高度（寄居巷 0 → 村子 -40 → 崖边路 -80），
## 段与段之间按主角走到哪儿平滑过渡。村子那段正好锁在据点图原本的取景上。
func _place_camera(snap: bool, delta: float = 0.0) -> void:
	var px: float = player.position.x
	lead = lerpf(lead, float(player.facing) * 18.0, 1.0 - exp(-3.0 * delta))
	var tx: float = clampf(px - hero_screen_x + lead, Level.CAM_MIN, Level.CAM_MAX)
	var ty: float = -40.0 * smoothstep(1000.0, 1200.0, px) - 40.0 * smoothstep(2710.0, 2910.0, px)
	var target: Vector2 = Vector2(tx, ty)
	cam = target if snap else cam.lerp(target, 1.0 - exp(-cam_follow * delta))
	var c: Vector2 = cam.round()
	world.position = -c
	level.scroll(c.x + VIEW.x * 0.5)
	backdrop.scroll(c.x, c.y)


func _update_rain(delta: float) -> void:
	for i: int in range(_drops.size()):
		var d: Vector3 = _drops[i]
		var L: Vector4 = rain_layers[int(d.z)]
		d.y += L.z * delta
		d.x -= L.z * delta * rain_slant
		if d.y > 366.0:
			d.y -= 390.0
			d.x += 390.0 * rain_slant
		if d.x < -10.0:
			d.x += 720.0
		_drops[i] = d
	# 溅点：落在路面那条带里，每个活 0.2 秒；离主角太近的不要（08 §2.3 干净活动区）
	for i: int in range(_splashes.size()):
		var sp: Vector3 = _splashes[i]
		sp.z += delta
		if sp.z > 0.2 + float(i % 5) * 0.05:
			sp.x = cam.x + _rng.randf_range(-10.0, 650.0)
			sp.y = _rng.randf_range(0.0, 26.0)
			sp.z = 0.0
			if absf(sp.x - player.position.x) < 16.0:
				sp.z = 0.5
		_splashes[i] = sp
	mist_fg.region_rect.position.x = roundf(cam.x * 1.15 + _time * 9.0)
	# 这层雾贴着主角脚下那段路的路沿往下，镜头升降时跟着走，永远不漫到脚面以上
	_mist_y = lerpf(_mist_y, Level.ground_y(player.position.x) - cam.y, 1.0 - exp(-4.0 * delta))
	mist_fg.position.y = roundf(_mist_y)
	fg2.position.x = -roundf((cam.x - Level.CAM_MIN) * 1.3)
	rain.queue_redraw()
	drip_node.queue_redraw()


func _draw_rain() -> void:
	for d: Vector3 in _drops:
		var L: Vector4 = rain_layers[int(d.z)]
		var col: Color = Color(rain_color.r, rain_color.g, rain_color.b, L.w)
		# 斜雨丝按 5px 一小段错开 1px，保持像素的硬边
		var n: int = int(ceil(L.y / 5.0))
		for k: int in range(n):
			var seg: float = minf(5.0, L.y - float(k) * 5.0)
			rain.draw_rect(Rect2(floorf(d.x) - float(k), floorf(d.y) + float(k) * 5.0, 1, seg), col)
	var c: Vector2 = cam.round()
	for sp: Vector3 in _splashes:
		if sp.z > 0.2:
			continue
		var p: Vector2 = Vector2(floorf(sp.x - c.x), floorf(Level.ground_y(sp.x) - 7.0 + sp.y - c.y))
		if sp.z < 0.1:
			rain.draw_rect(Rect2(p.x, p.y - 1.0, 1, 2), Color(rain_color.r, rain_color.g, rain_color.b, 0.5))
		else:
			rain.draw_rect(Rect2(p.x - 2.0, p.y - 1.0, 1, 1), Color(rain_color.r, rain_color.g, rain_color.b, 0.38))
			rain.draw_rect(Rect2(p.x + 2.0, p.y - 1.0, 1, 1), Color(rain_color.r, rain_color.g, rain_color.b, 0.38))
			rain.draw_rect(Rect2(p.x - 1.0, p.y, 3, 1), Color(rain_color.r, rain_color.g, rain_color.b, 0.22))


func _load_drips() -> void:
	var path: String = ProjectSettings.globalize_path("res://art/drips.json")
	if not FileAccess.file_exists(path):
		return
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(data) != TYPE_ARRAY:
		return
	var rows: Array = data
	for r: Variant in rows:
		var a: Array = r
		_drips.append([float(a[0]), float(a[1]), float(a[2]), _rng.randf_range(1.1, 2.6), _rng.randf()])


## 檐口滴水：一滴一滴从瓦当往下掉（不是水帘），落地溅一下。每个滴水点有自己的周期。
func _draw_drips() -> void:
	var left: float = cam.x - 8.0
	var col: Color = Color(rain_color.r, rain_color.g, rain_color.b, 0.5)
	for d: Array in _drips:
		var x: float = float(d[0])
		if x < left or x > left + 656.0:
			continue
		var y0: float = float(d[1])
		var y1: float = float(d[2])
		var ph: float = fposmod(_time / float(d[3]) + float(d[4]), 1.0) * float(d[3])
		var fall: float = sqrt(2.0 * maxf(y1 - y0, 1.0) / 900.0)
		if ph < 0.35:
			# 水珠在檐口挂着，慢慢变长
			drip_node.draw_rect(Rect2(x, y0, 1, 1.0 + floorf(ph / 0.18)), col)
		elif ph < 0.35 + fall:
			var t: float = ph - 0.35
			var y: float = y0 + 450.0 * t * t
			drip_node.draw_rect(Rect2(x, floorf(y), 1, clampf(900.0 * t * 0.035, 2.0, 7.0)), col)
		elif ph < 0.35 + fall + 0.16:
			drip_node.draw_rect(Rect2(x - 2.0, y1 - 1.0, 1, 1), col)
			drip_node.draw_rect(Rect2(x + 2.0, y1 - 1.0, 1, 1), col)
			drip_node.draw_rect(Rect2(x - 1.0, y1, 3, 1), Color(col.r, col.g, col.b, 0.3))


# ---------------- 自动走一遍 / 截图 ----------------

func _capture_tick(delta: float) -> void:
	if not demo:
		return
	if capture_dir != "":
		if state == "wake" and state_t > 1.5 and not FileAccess.file_exists(capture_dir.path_join("00_开场_亮窗.png")):
			_snap("00_开场_亮窗")
		while not _shots.is_empty() and player.position.x >= float(_shots[0][0]) and state == "play":
			var s: Array = _shots.pop_front()
			_snap(str(s[1]))
	if player.position.x > Level.END_X - 30.0:
		if _done_t < 0.0:
			_done_t = 0.0
		_done_t += delta
		if _done_t > 2.0:
			get_tree().quit(0)


func _snap(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(capture_dir.path_join(name + ".png"))
	print("[opening] ", name)
