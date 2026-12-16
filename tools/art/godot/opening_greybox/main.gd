extends Node2D
## 《烛城》开场可玩段：约 30 秒能走的一段，画面用已定稿的资产拼。
##   灯芯家亮着的窗 → 翻窗落进寄居巷 → 进坡地村落、上两段石阶
##   → 出寨门走崖边路（没有战斗），河谷和针塔自然显露。
##   → 12-16 灰盒：塌方前顺台阶下崖，空寨坡入口的残墙上，首遇洇影「落壁影」（luobiying.gd）。
## 画面来源见 level.gd / backdrop.gd；这里只管流程、镜头、雨、字、顿帧和死了重来。没有声音。
##
## 操作：A/D 或 ←/→ 走，空格 跳，J 挥刀，K / Shift 影穿，L 架刀，R 重来，F1 开关雨，F2 开关前景。
## 命令行：godot --path . -- --demo            自动走一遍（到台阶口为止，不进战斗）
##         godot --path . -- --capture 目录    自动走一遍并存关键截图
##         godot --headless --path . -- --selftest   不开窗口，自动打一遍落壁影并检查（selftest.gd）

const Level: GDScript = preload("res://level.gd")
const Player: GDScript = preload("res://player.gd")
const Backdrop: GDScript = preload("res://backdrop.gd")
const Luobiying: GDScript = preload("res://luobiying.gd")
const SelfTest: GDScript = preload("res://selftest.gd")
const Palette: GDScript = preload("res://palette.gd")

const Rain: GDScript = preload("res://rain_valley.gd")
const VIEW: Vector2 = Vector2(640, 360)

@export_group("镜头（都可调）")
@export var hero_screen_x: float = 262.0        # 主角在画面里的横向位置（偏左，把前路让出来）
@export var cam_follow: float = 5.0
@export_group("雨")
@export var rain_count: int = 568
@export_range(0.1,2.0) var rain_speed: float = 1.0

var world: Node2D
var level: Node2D
var player: CharacterBody2D
var backdrop: CanvasLayer
var rain: Node2D
var ui: CanvasLayer
var black: ColorRect
var hint_label: Label
var enemy: Node2D
var hp_hud: Node2D
var fight_label: Label
var death_label: Label
var end_label: Label
var deaths: int = 0
var _fight_shown: bool = false

# 顿帧 / 慢镜 / 震屏（按真实时间算，不受 time_scale 影响）
var _stop_until: int = 0
var _slow_until: int = 0
var _slow_scale: float = 1.0
var _shake: float = 0.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


var cam: Vector2 = Vector2(Level.CAM_MIN, 0.0)   # 镜头左上角（世界像素）
var state: String = "wake"
var state_t: float = 0.0
var lead: float = 0.0

var demo: bool = false
var capture_dir: String = ""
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
			[2870.0, "10_崖边路"], [3130.0, "11_见塔"], [3290.0, "12_下崖台阶"],
			# 12-16 下崖这一段（截图时落壁影只贴在墙上，不下来）
			[3420.0, "13_下崖石阶"], [3560.0, "14_崖脚塌方"], [3800.0, "15_石崖"], [3990.0, "16_残墙贴墙影"],
			[4300.0, "17_空寨坡入口"], [4560.0, "18_这一段尽头"]]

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
	player.fx = self
	world.add_child(player)
	player.died.connect(_on_player_died)

	enemy = Luobiying.new()
	enemy.wall_x = Level.WALL_X
	enemy.ground_y = Level.LOW_G
	enemy.min_x = Level.STAIR_BOT.x + 20.0
	enemy.max_x = Level.END_X - 20.0
	enemy.player = player
	enemy.fx = self
	enemy.passive = capture_dir != ""
	enemy.z_index = 4               # 主角后面一层；墙上的影子再往后（luobiying 里 -2）
	world.add_child(enemy)
	enemy.risen.connect(_on_enemy_risen)

	var rain_layer: CanvasLayer = CanvasLayer.new()
	rain_layer.layer = 5
	add_child(rain_layer)
	rain = Rain.new()
	rain.count = rain_count
	rain.speed = rain_speed
	rain_layer.add_child(rain)
	var frame: ColorRect = ColorRect.new()
	frame.size = VIEW
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var frame_mat: ShaderMaterial = ShaderMaterial.new()
	frame_mat.shader = preload("res://shaders/framing.gdshader")
	frame_mat.set_shader_parameter("ink", preload("res://palette.gd").c("fg_frame"))
	frame.material = frame_mat
	rain_layer.add_child(frame)
	_build_ui()
	player.actor.set_rim(Color(0.76, 0.78, 0.80))   # 冷灰边缘光（08 §2.1：V 7.5–8.8）
	_place_camera(true)
	if args.has("--selftest"):
		var st: Node = SelfTest.new()
		st.main = self
		add_child(st)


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

	hint_label = _label("A / D 走    空格 跳    J 挥刀", 12, Color(0.62, 0.62, 0.60), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	hint_label.visible = false
	fight_label = _label("J 挥刀    K 影穿    L 架刀", 12, Color(0.62, 0.62, 0.60), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	fight_label.visible = false
	death_label = _label("", 12, Color(0.70, 0.69, 0.66), Rect2(0, 150, 640, 60), HORIZONTAL_ALIGNMENT_CENTER)
	death_label.visible = false
	end_label = _label("灰盒到这里为止（往前是空寨坡，待做）", 12, Color(0.62, 0.62, 0.60), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	end_label.visible = false
	# 血：左上角几个小方块，开打以后才出现
	hp_hud = Node2D.new()
	hp_hud.visible = false
	hp_hud.draw.connect(_draw_hp)
	ui.add_child(hp_hud)
	player.hp_changed.connect(func(_h: int, _m: int) -> void: hp_hud.queue_redraw())


func _draw_hp() -> void:
	var full: Color = Palette.c("hemp_wrap")
	var empty: Color = Color(0.30, 0.31, 0.33)
	for i: int in range(Player.MAX_HP[player.stage]):
		var r: Rect2 = Rect2(14 + i * 9, 14, 6, 6)
		if i < player.hp:
			hp_hud.draw_rect(r, full)
		else:
			hp_hud.draw_rect(r, empty, false, 1.0)


func _on_enemy_risen() -> void:
	hp_hud.visible = true
	hp_hud.queue_redraw()
	if not _fight_shown and not demo:
		_fight_shown = true
		hint_label.visible = false
		fight_label.visible = true
		get_tree().create_timer(6.0, true, false, true).timeout.connect(func() -> void: fight_label.visible = false)


## 灰盒里死了：黑一下，说一句"回修锁铺缝了一针"，然后从台阶口重来，招架换成缝腕版。
func _on_player_died() -> void:
	deaths += 1
	state = "dead"
	state_t = 0.0
	fight_label.visible = false
	if deaths == 1:
		death_label.text = "第 1 次死：回修锁铺，她给你缝上第一块护腕（缝腕）\n灰盒里直接从台阶口重来，招架换成缝腕版"
	else:
		death_label.text = "第 %d 次死（灰盒里壳只做到缝腕）\n从台阶口重来" % deaths


func hitstop(t: float) -> void:
	_stop_until = maxi(_stop_until, Time.get_ticks_msec() + int(t * 1000.0))


func slowmo(scale: float, t: float) -> void:
	_slow_scale = scale
	_slow_until = maxi(_slow_until, Time.get_ticks_msec() + int(t * 1000.0))


func shake(a: float) -> void:
	_shake = maxf(_shake, a)


func _update_time_scale() -> void:
	var now: int = Time.get_ticks_msec()
	if now < _stop_until:
		Engine.time_scale = 0.05
	elif now < _slow_until:
		Engine.time_scale = _slow_scale
	else:
		Engine.time_scale = 1.0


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
	var real_delta: float = delta / maxf(Engine.time_scale, 0.01)
	_update_time_scale()
	_shake = maxf(_shake - 18.0 * real_delta, 0.0)
	state_t += real_delta
	match state:
		"wake":
			# 窗外停留，保留原翻窗时机。
			black.modulate.a = _step_alpha(1.0 - state_t / 0.5, 6.0)
			if state_t > (2.4 if demo else 3.6):
				_vault()
		"play":
			black.modulate.a = 0.0
			if hint_label.visible and state_t > 6.0:
				hint_label.visible = false
			end_label.visible = player.position.x > Level.END_X - 90.0
		"dead":
			black.modulate.a = _step_alpha((state_t - 1.0) / 0.5, 6.0)
			death_label.visible = state_t > 1.6
			if state_t > 4.2:
				player.respawn(Level.RESPAWN, mini(deaths, 1))
				enemy.reset()
				hp_hud.visible = false
				death_label.visible = false
				state = "back"
				state_t = 0.0
				_place_camera(true)
		"back":
			black.modulate.a = _step_alpha(1.0 - state_t / 0.5, 6.0)
			if state_t > 0.5:
				state = "play"
				state_t = 10.0

	_place_camera(false, real_delta)
	_capture_tick(delta)


## 镜头：横向跟人；纵向分三段，每段锁死一个高度（寄居巷 0 → 村子 -40 → 崖边路 -80），
## 段与段之间按主角走到哪儿平滑过渡。村子那段正好锁在据点图原本的取景上。
func _place_camera(snap: bool, delta: float = 0.0) -> void:
	var px: float = player.position.x
	lead = lerpf(lead, float(player.facing) * 18.0, 1.0 - exp(-3.0 * delta))
	var tx: float = clampf(px - hero_screen_x + lead, Level.CAM_MIN, Level.CAM_MAX)
	var ty: float = -40.0 * smoothstep(1000.0, 1200.0, px) - 40.0 * smoothstep(2710.0, 2910.0, px)
	ty += (Level.LOW_G - Level.ROAD_G) * smoothstep(Level.STAIR_TOP.x, Level.STAIR_BOT.x, px)   # 下崖：镜头跟着往下
	var target: Vector2 = Vector2(tx, ty)
	cam = target if snap else cam.lerp(target, 1.0 - exp(-cam_follow * delta))
	var c: Vector2 = cam.round()
	if _shake > 0.0:
		c += Vector2(_rng.randf_range(-_shake, _shake), _rng.randf_range(-_shake, _shake) * 0.5).round()
	world.position = -c
	level.scroll(c.x + VIEW.x * 0.5)
	backdrop.scroll(c.x, c.y)
	rain.camera = c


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
	if player.position.x > (Level.END_X - 120.0 if capture_dir != "" else Level.DEMO_END_X):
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
