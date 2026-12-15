extends Node2D
## 《烛城》开场灰盒：约 30 秒能走的一段。
##   题词 → 修锁铺醒来 → 翻窗 → 寄居巷 → 坡地村落 → 出村栈道，雾散见针塔，亮题。
## 这是 docs/08 §6 的 Stage 1 Blockout：只验证尺度、镜头、视差、明暗大块和能不能走通，
## 资产全是色块占位。没有战斗、没有声音。
##
## 操作：A/D 或 ←/→ 走，空格 跳（在窗边 = 翻窗），J 挥刀，R 重来，F1 开关雨，F2 开关前景。
## 命令行：godot --path . -- --demo            自动走一遍
##         godot --path . -- --capture 目录    自动走一遍并存关键截图

const Level: GDScript = preload("res://level.gd")
const Player: GDScript = preload("res://player.gd")
const Backdrop: GDScript = preload("res://backdrop.gd")
const Pal: GDScript = preload("res://palette.gd")

const VIEW: Vector2 = Vector2(640, 360)
const BASE_CAM_Y: float = 196.0                 # 巷子地面（y=316）落在画面第 300 行时的相机中心

@export_group("镜头（都可调）")
@export var ground_row: float = 300.0           # 平时地面在画面第几行
@export var road_ground_row: float = 262.0      # 栈道上把人抬高，露出脚下的谷
@export var road_lead_px: float = 84.0          # 栈道上人靠左，把右边让给塔
@export var cam_follow: float = 5.0
@export_group("雨")
@export var rain_count: int = 110
@export var rain_color: Color = Color(0.50, 0.535, 0.57)   # 只比雨雾亮一档，不抢活动区

var world: Node2D
var level: Node2D
var player: CharacterBody2D
var backdrop: CanvasLayer
var fg: Node2D
var rain: Node2D
var ui: CanvasLayer
var black: ColorRect
var epigraph: Label
var line_label: Label
var hint_label: Label
var title: Label

var cam: Vector2 = Vector2(262, 196)
var is_out: bool = false
var state: String = "intro"
var state_t: float = 0.0
var floor_y: float = 300.0
var lead: float = 0.0
var title_t: float = -1.0
var demo: bool = false
var capture_dir: String = ""
var _drops: Array[Vector3] = []     # x, y, 速度档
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
		_shots = [[150.0, "01_修锁铺"], [470.0, "02_寄居巷"], [860.0, "03_巷子低处"], [1240.0, "04_巷尾空壳"],
			[1600.0, "05_村口茶摊"], [1990.0, "06_送行亭"], [2200.0, "07_风雨廊桥"], [2590.0, "08_上街寨门"],
			[2900.0, "09_上栈道"], [3200.0, "10_见塔亮题"], [3600.0, "11_路尽头"]]

	backdrop = Backdrop.new()
	add_child(backdrop)
	world = Node2D.new()
	add_child(world)
	level = Level.new()
	world.add_child(level)
	player = Player.new()
	player.position = Vector2(96, 300)
	player.control_locked = true
	player.demo = demo
	world.add_child(player)

	var fg_layer: CanvasLayer = CanvasLayer.new()
	fg_layer.layer = 5
	add_child(fg_layer)
	fg = Node2D.new()
	fg.draw.connect(_draw_fg)
	fg_layer.add_child(fg)
	rain = Node2D.new()
	rain.draw.connect(_draw_rain)
	fg_layer.add_child(rain)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 7
	for i: int in range(rain_count):
		_drops.append(Vector3(rng.randf_range(0.0, 700.0), rng.randf_range(-20.0, 360.0), float(i % 3)))

	_build_ui()
	player.actor.set_rim(Color(0.86, 0.77, 0.62))   # 屋里是暖灰边缘光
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
	epigraph = _label("莫怪这座城终年落雨。\n人死了，影子便贴上白塔，\n活人忘去一分，它便能往上走一寸，\n直到走进塔顶那盏火里。\n\n你若来送行，看过一眼便走吧。\n留得久了，人走不了，影子也走不了。",
		16, ink, Rect2(0, 0, 640, 360), HORIZONTAL_ALIGNMENT_CENTER)
	line_label = _label("灯芯：「我只能再救你一次。」", 16, Color(0.86, 0.80, 0.68), Rect2(0, 316, 640, 30), HORIZONTAL_ALIGNMENT_CENTER)
	line_label.visible = false
	hint_label = _label("A / D 走    空格 跳    J 挥刀    窗边按空格翻出去", 12, Color(0.55, 0.55, 0.53), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	hint_label.visible = false
	title = _label("烛  城", 48, Color(0.84, 0.85, 0.83), Rect2(60, 70, 300, 80), HORIZONTAL_ALIGNMENT_CENTER)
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
		fg.visible = not fg.visible
		return
	if state == "intro":
		if state_t > 0.6:
			_set_state("wake")
		get_viewport().set_input_as_handled()
		return
	var is_jump: bool = (k != null and k.physical_keycode in [KEY_SPACE, KEY_W, KEY_UP, KEY_K]) or (jb != null and jb.button_index == JOY_BUTTON_A)
	if state == "play" and not is_out and is_jump and _at_window():
		_vault()
		get_viewport().set_input_as_handled()


func _at_window() -> bool:
	return player.position.x > Level.WINDOW_X - 34.0 and player.is_on_floor()


func _set_state(s: String) -> void:
	state = s
	state_t = 0.0
	if s == "wake":
		epigraph.visible = false
		line_label.visible = true
	elif s == "play":
		player.control_locked = false
		hint_label.visible = not demo


## 翻窗：一小段演出（不靠物理钻窗洞）。落地那一瞬屋外豁然打开。
func _vault() -> void:
	state = "vault"
	player.control_locked = true
	player.velocity = Vector2.ZERO
	player.actor.frozen_pose = 2
	player.actor.play("run")
	player.actor._show()
	var sill: Vector2 = Vector2(Level.WINDOW_X + 4.0, 268.0)
	var land: Vector2 = Vector2(Level.SHOP_OUT_X, Level.ALLEY_Y)
	var tw: Tween = create_tween()
	tw.tween_property(player, "position", sill, 0.22).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(player, "position", land, 0.20).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tw.tween_callback(_landed)


func _landed() -> void:
	is_out = true
	state = "play"
	state_t = 0.0
	player.control_locked = false
	player.actor.frozen_pose = -1
	player.actor.set_rim(Color(0.80, 0.80, 0.78))   # 屋外换冷灰边缘光
	line_label.visible = false


func _process(delta: float) -> void:
	state_t += delta
	match state:
		"intro":
			black.modulate.a = 1.0
			if state_t > (2.5 if demo else 14.0):
				_set_state("wake")
		"wake":
			black.modulate.a = _step_alpha(1.0 - state_t / 1.2, 6.0)
			if state_t > (1.4 if demo else 2.2):
				_set_state("play")
		"play":
			black.modulate.a = 0.0
			if line_label.visible and state_t > 3.5:
				line_label.visible = false
			if hint_label.visible and is_out and state_t > 6.0:
				hint_label.visible = false
			if demo and not is_out and _at_window() and player.position.x > Level.WINDOW_X - 10.0:
				_vault()

	# 雾散见塔 + 亮题
	var px: float = player.position.x
	backdrop.tower_veil = 0.5 * (1.0 - smoothstep(2760.0, Level.TITLE_X, px))
	if title_t < 0.0 and px > Level.TITLE_X:
		title_t = 0.0
	if title_t >= 0.0:
		title_t += delta
		title.modulate.a = _step_alpha(title_t / 1.6, 6.0)

	_update_rain(delta)
	_place_camera(false, delta)
	_capture_tick(delta)


func _place_camera(snap: bool, delta: float = 0.0) -> void:
	# 铺子按剖面画在雨巷里（不把屋外压黑：12-15 用户否过“黑乎乎的小屋”），镜头全程同一套跟随
	if player.is_on_floor():
		floor_y = player.position.y
	var road: float = smoothstep(2700.0, 2960.0, player.position.x)
	lead = lerpf(lead, float(player.facing) * 22.0, 1.0 - exp(-3.0 * delta))
	var row: float = lerpf(ground_row, road_ground_row, road)
	# 屋里地板比巷子高 16px，镜头按巷子地面算，翻窗落地时画面不跳
	var gy: float = Level.ALLEY_Y if not is_out else floor_y
	var target: Vector2 = Vector2(player.position.x + lead + road_lead_px * road, gy - (row - VIEW.y * 0.5))
	target.x = clampf(target.x, 262.0, Level.END_X + 60.0 - 320.0)
	cam = target if snap else cam.lerp(target, 1.0 - exp(-cam_follow * delta))
	var c: Vector2 = cam.round()
	world.position = VIEW * 0.5 - c
	backdrop.scroll(c, BASE_CAM_Y)
	fg.position = Vector2(-roundf(c.x * 1.25), 0.0)


func _draw_fg() -> void:
	# 前景压边：只放在画面最上沿和最下沿，不进 0–96px 的活动带（08 §2.3）。
	# 坐标是「世界 x × 1.25」，比可玩层滑得快。
	var dark: Color = Pal.c("fg_frame")
	for wx: float in [520.0, 900.0, 1200.0, 1560.0, 1960.0, 2380.0]:
		var x: float = wx * 1.25
		fg.draw_colored_polygon(PackedVector2Array([
			Vector2(x - 70, -2), Vector2(x + 62, -2), Vector2(x + 74, 14), Vector2(x + 56, 20), Vector2(x - 50, 8)]), dark)
		fg.draw_rect(Rect2(x + 52, 20, 2, 8), dark)
		fg.draw_rect(Rect2(x + 49, 28, 8, 11), dark)            # 檐角吊着的灯笼剪影
	# 栈道段：上沿一根探出来的松枝，下沿几块近石
	for wx: float in [2960.0, 3420.0]:
		var x: float = wx * 1.25
		fg.draw_colored_polygon(PackedVector2Array([
			Vector2(x - 120, -2), Vector2(x + 40, -2), Vector2(x + 96, 26), Vector2(x + 30, 16), Vector2(x - 40, 22), Vector2(x - 100, 8)]), dark)
	for wx: float in [640.0, 1380.0, 2240.0, 2840.0, 3180.0, 3560.0]:
		var x: float = wx * 1.25
		fg.draw_colored_polygon(PackedVector2Array([
			Vector2(x - 60, 362), Vector2(x - 30, 344), Vector2(x + 10, 338), Vector2(x + 50, 350), Vector2(x + 70, 362)]), dark)


func _update_rain(delta: float) -> void:
	for i: int in range(_drops.size()):
		var d: Vector3 = _drops[i]
		var sp: float = 300.0 + d.z * 70.0
		d.y += sp * delta
		d.x -= sp * delta * 0.18
		if d.y > 366.0:
			d.y -= 390.0
			d.x += 70.0
		if d.x < -10.0:
			d.x += 700.0
		_drops[i] = d
	rain.queue_redraw()


func _draw_rain() -> void:
	# 雨不下进屋里：落在铺子剖面里的雨点不画
	var room: Rect2 = Rect2(Level.SHOP.position + world.position - Vector2(10, 62), Level.SHOP.size + Vector2(20, 70))
	for d: Vector3 in _drops:
		var x: float = floorf(d.x)
		var y: float = floorf(d.y)
		if room.has_point(Vector2(x, y)):
			continue
		var l: float = 3.0 + d.z * 2.0
		rain.draw_rect(Rect2(x, y, 1, l), rain_color)
		if d.z > 1.5:
			rain.draw_rect(Rect2(x - 1, y + l, 1, 3), rain_color)


# ---------------- 自动走一遍 / 截图 ----------------

func _capture_tick(delta: float) -> void:
	if not demo:
		return
	if capture_dir != "":
		if state == "intro" and state_t > 1.0 and not FileAccess.file_exists(capture_dir.path_join("00_题词.png")):
			_snap("00_题词")
		while not _shots.is_empty() and player.position.x >= float(_shots[0][0]) and state == "play":
			var s: Array = _shots.pop_front()
			_snap(str(s[1]))
	if player.position.x > Level.END_X - 40.0:
		if _done_t < 0.0:
			_done_t = 0.0
		_done_t += delta
		if _done_t > 2.0:
			get_tree().quit(0)


func _snap(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(capture_dir.path_join(name + ".png"))
	print("[greybox] ", name)
