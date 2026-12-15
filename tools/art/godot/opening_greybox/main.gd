extends Node2D
## 《烛城》开场可玩段：约 30 秒能走的一段，画面用已定稿的资产拼。
##   题词 → 灯芯家亮着的窗（「我只能再救你一次。」）→ 翻窗落进寄居巷 → 进坡地村落、上两段石阶
##   → 出寨门走崖边路（没有战斗），河谷和针塔打开，亮题。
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
@export_group("雨")
@export var rain_count: int = 150
@export var rain_color: Color = Color(0.67, 0.69, 0.72, 0.30)   # 同据点图：浅灰雨丝，三成不透明

var world: Node2D
var level: Node2D
var player: CharacterBody2D
var backdrop: CanvasLayer
var rain: Node2D
var ui: CanvasLayer
var black: ColorRect
var epigraph: Label
var line_label: Label
var hint_label: Label
var title: Label

var cam: Vector2 = Vector2(Level.CAM_MIN, 0.0)   # 镜头左上角（世界像素）
var state: String = "intro"
var state_t: float = 0.0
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
		_shots = [[240.0, "01_翻窗出来"], [700.0, "02_寄居巷"], [1120.0, "03_巷口进村"], [1420.0, "04_茶摊晒坪"],
			[1700.0, "05_送行亭廊桥"], [1960.0, "06_磨刀铺"], [2140.0, "07_上街寨门"], [2420.0, "08_出村"],
			[2700.0, "09_崖边路"], [2960.0, "10_见塔亮题"], [3280.0, "11_路尽头"]]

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
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 7
	for i: int in range(rain_count):
		_drops.append(Vector3(rng.randf_range(0.0, 700.0), rng.randf_range(-20.0, 360.0), float(i % 3)))

	_build_ui()
	player.actor.set_rim(Color(0.62, 0.65, 0.69))   # 冷灰边缘光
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
	epigraph = _label("莫怪这座城终年落雨。\n人死了，影子便贴上白塔，\n活人忘去一分，它便能往上走一寸，\n直到走进塔顶那盏火里。\n\n你若来送行，看过一眼便走吧。\n留得久了，人走不了，影子也走不了。",
		16, ink, Rect2(0, 0, 640, 360), HORIZONTAL_ALIGNMENT_CENTER)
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
		return
	if state == "intro":
		if state_t > 0.6:
			_set_state("wake")
		get_viewport().set_input_as_handled()


func _set_state(s: String) -> void:
	state = s
	state_t = 0.0
	if s == "wake":
		epigraph.visible = false
		line_label.visible = true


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
		"intro":
			black.modulate.a = 1.0
			if state_t > (2.5 if demo else 14.0):
				_set_state("wake")
		"wake":
			# 黑屏淡开，镜头停在她亮着的窗上；那句话说完，他翻窗出来
			black.modulate.a = _step_alpha(1.0 - state_t / 1.2, 6.0)
			if state_t > (2.2 if demo else 3.4):
				line_label.visible = false
				_vault()
		"play":
			black.modulate.a = 0.0
			if hint_label.visible and state_t > 6.0:
				hint_label.visible = false

	if title_t < 0.0 and player.position.x > Level.TITLE_X:
		title_t = 0.0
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
	var ty: float = -40.0 * smoothstep(1000.0, 1200.0, px) - 40.0 * smoothstep(2540.0, 2740.0, px)
	var target: Vector2 = Vector2(tx, ty)
	cam = target if snap else cam.lerp(target, 1.0 - exp(-cam_follow * delta))
	var c: Vector2 = cam.round()
	world.position = -c
	level.scroll(c.x + VIEW.x * 0.5)
	backdrop.scroll(c.x, c.y)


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
	for d: Vector3 in _drops:
		rain.draw_rect(Rect2(floorf(d.x), floorf(d.y), 1, 4.0 + d.z * 2.0), rain_color)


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
