extends Node2D
## 《烛城》开场可玩段：约 30 秒能走的一段，画面用已定稿的资产拼。
##   灯芯家亮着的窗 → 翻窗落进寄居巷 → 进坡地村落、上两段石阶
##   → 出寨门走崖边路（没有战斗），河谷和针塔自然显露。
##   → 12-16 灰盒：塌方前顺台阶下崖，空寨坡入口的残墙上，首遇洇影「落壁影」（luobiying.gd）。
## 画面来源见 level.gd / backdrop.gd；这里只管流程、镜头、雨、字、顿帧和死了重来。没有声音。
##
## 操作：A/D 或 ←/→ 走（按住 Ctrl / C 或连点两下方向 = 跑），空格 跳，J 挥刀，K / Shift 影穿，L 架刀，E 点灯 / 歇脚，Esc 回选档页，R 从最后那盏灯重来，0 换壳试手感（不进存档），F1 开关雨，F2 开关前景，Tab 练功房（lab/lab.gd）。
## 命令行：godot --path . -- --demo            自动走一遍（到台阶口为止，不进战斗）
##         godot --path . -- --capture 目录    自动走一遍并存关键截图（12-17 起最后走进残亭，多存 19–21 三张油画画面）
##         godot --path . --fixed-fps 30 -- --oiltest 目录   看残亭过场：从崖脚走进残亭、出几招、走回来，沿途存图（oil/oil_test.gd）
##         godot --headless --path . -- --savetest   存档、油灯、复生、壳阶段的自检（save/save_test.gd）
##         godot --headless --path . -- --selftest   不开窗口，自动打一遍落壁影并检查（selftest.gd）
## 12-16 分段：世界切成房间（rooms.gd），开场一个房间，下崖台阶往下是崖脚房间（落壁影）。走到出口黑一下换房间。
## 12-17 崖脚往右走出画面是残亭（濡墨鹤那一屏，油画画面，oil/oil_room.gd）：画面规格不同（1920×1080 原生），
##       换进去时窗口内容从 640×360 切到 1920×1080、像素那一套藏起来；过场不黑场，是走进雨雾里再从雾里出来（见 _begin_exit）。
## 12-17 画面外框（screen.gd）：游戏画在一块画布上（像素 640×360 / 残亭 1920×1080），外框再按比例铺满窗口，
##       两种房间一样大、不留黑边（像素用锐利放大）。从 main.tscn 起的时候（编辑器 F5 / F6、命令行）main 先换成 screen.tscn，
##       由外框在画布里重新生一个 main（project.godot 的主场景也换成了 screen.tscn）。进出残亭切的是画布尺寸，不再动窗口。

const Level: GDScript = preload("res://level.gd")
const Player: GDScript = preload("res://player.gd")
const Backdrop: GDScript = preload("res://backdrop.gd")
const Luobiying: GDScript = preload("res://luobiying.gd")
const SelfTest: GDScript = preload("res://selftest.gd")
const Palette: GDScript = preload("res://palette.gd")

const Feel = preload("res://feel/feel.gd")
const Impact: GDScript = preload("res://feel/impact.gd")    # 12-22 新手感：镜头、墨、打击声、手柄震动，F3 / F4
const Clock = preload("res://lab/clock.gd")          # 12-24 练功房：游戏自己的钟（慢放、停住时跟着慢）
const Lab: GDScript = preload("res://lab/lab.gd")     # 12-24 练功房和逐帧调试，Tab 开关
const Rain: GDScript = preload("res://rain_valley.gd")
const Rooms: GDScript = preload("res://rooms.gd")
const ArtCache: GDScript = preload("res://art_cache.gd")
const HeroActor: GDScript = preload("res://hero_actor.gd")
const HeroLoco: GDScript = preload("res://hero_loco.gd")
const SkillBook: GDScript = preload("res://skill_book.gd")
const Save = preload("res://save/save_system.gd")         # 12-24 三个存档槽位
const SlotPage: GDScript = preload("res://save/slot_page.gd")
const Shell = preload("res://shell/shell_state.gd")       # 12-24 壳的阶段表
const Lamps = preload("res://lamp/lamps.gd")              # 12-24 油灯都在哪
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
var _warm: Node2D                   # 垫在黑场后面，见 _draw_warm
var _font_res: SystemFont = null
var hint_label: Label
var enemy: Node2D
var hp_hud: Node2D
var fight_label: Label
var lamp_label: Label               # 12-24 灯旁的“E 点灯 / 歇脚”
var end_label: Label
var room: Node2D                    # 现在这个房间（rooms/<房间>.tscn，见 rooms.gd）；level / enemy 都指向它里面的
var room_id: String = ""
var _to_room: String = ""           # 黑场里要换去的房间
var _ai_saved: Array = []           # 黑场里替玩家往出口方向走，走完还原
const FADE_OUT: float = 0.25        # 换房间：黑下去
const FADE_HOLD: float = 0.06       # 全黑停一下（新房间在这时候搭好）
const FADE_IN: float = 0.30         # 亮起来；亮到一半把操作还给玩家
## 12-17 像素房间 ↔ 油画房间：画面规格和画法都变，过场换成“走进雨雾、再从雾里出来”：
##   雾色取油画那一屏的天和雾（oil_room.gd MIST）；像素那头按像素的规矩一档档变（6 档），油画那头平滑地化开。
const OIL_FOG: Color = Color(0.515, 0.515, 0.508)
const OIL_FADE_OUT: float = 0.45
const OIL_FADE_HOLD: float = 0.15
const OIL_FADE_IN: float = 0.85
const UPLOAD_MS: float = 24.0       # 全黑（全雾）的时候每帧最多花多少毫秒往显存里送图
var _fade_out: float = FADE_OUT     # 这次换房间用的三个时长（普通房间 / 换画面规格时不一样）
var _fade_hold: float = FADE_HOLD
var _fade_in: float = FADE_IN
var _smooth_out: bool = false       # true = 平滑变（油画那头），false = 一档档变（像素那头）
var _smooth_in: bool = false
var oil_mode: bool = false          # 现在是不是油画画面（画布 1920×1080）
var _was_oil: bool = false
var rain_layer: CanvasLayer
var deaths: int:                    # 碎过几次，记在存档里
	get:
		return Save.deaths()
## 12-24 碎了 → 回到灯旁：影屑散开一会儿，暗一下，灯先亮、人已经站在那儿了。从碎到能动约 1 秒
const BREAK_SHOW: float = 0.32      # 看得见自己碎开
const BREAK_DIM: float = 0.18       # 暗下去
const BACK_HOLD: float = 0.06       # 全暗停一下
const BACK_IN: float = 0.36         # 亮起来，亮到一半就能动
var page: Node2D                    # 选档页（save/slot_page.gd）
var trial: int = -1                 # 按 0 换着试的那一段壳，-1 = 没在试，按碎过几次算
var fight_lamp: String = ""         # 打 BOSS 时把门口那盏灯写在这里，碎了就回它旁边；空的 = 回最后用过的那盏
var _dest: String = Lamps.HOME      # 正要回哪盏灯（HOME = 灯芯家窗下）
signal returned(lamp: String)       # 人已经回到灯旁。打 BOSS 碎了：房间已经整个重搭过，BOSS 从头打，开场看 Save.has_seen
var _fight_shown: bool = false

# 顿帧 / 慢镜 / 震屏（按真实时间算，不受 time_scale 影响）
var _stop_until: int = 0
var _slow_until: int = 0
var _slow_scale: float = 1.0
var _shake: float = 0.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var feel: Node = null                # 12-22 feel/impact.gd


var cam: Vector2 = Vector2(Level.CAM_MIN, 0.0)   # 镜头左上角（世界像素）
var state: String = "wake"
var state_t: float = 0.0
var lead: float = 0.0

var demo: bool = false
var capture_dir: String = ""
var _shots: Array[Array] = []
var _done_t: float = -1.0
var _oil_shot: int = 0              # 12-17 截图走进残亭以后的几张（见 _capture_oil）
var _oil_t: float = 0.0


func _ready() -> void:
	# 12-17 画面外框：不在外框的画布里（直接从 main.tscn 起）就换成外框场景，它会在画布里重新生一个 main
	if not (get_viewport() is SubViewport):
		set_process(false)
		set_process_input(false)
		get_tree().change_scene_to_file.call_deferred("res://screen.tscn")
		return
	RenderingServer.set_default_clear_color(Color.BLACK)
	ArtCache.prefetch(_always() + Rooms.art_of(Rooms.START), true)     # 后台一起解着，下面搭场景用到时多半已经好了
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var by_hand: bool = true        # 12-24 人在玩。自检、录像、截图不出选档页，也不碰真存档
	for a: String in args:
		if a.begins_with("--") and a != "--old-feel":
			by_hand = false
	if not by_hand:
		Save.off = true
		Save.leave()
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
	player = Player.new()
	player.position = Level.WINDOW
	player.visible = false
	player.control_locked = true
	player.demo = demo
	player.z_index = 5              # 夹在活动层和前景压边之间
	player.fx = self
	feel = Impact.new()             # 12-22 新手感
	feel.main = self
	add_child(feel)
	world.add_child(player)
	player.died.connect(_on_player_died)

	_enter_room(Rooms.START)        # 12-16 分段：开场是第一个房间；落壁影跟着崖脚房间生（room.gd）

	rain_layer = CanvasLayer.new()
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
	_set_oil_mode(false)            # 12-17：从像素画面 640×360 开始（画布由外框 screen.gd 生）
	# 主角 v4 不再描一圈冷灰边：离灯远是冷的深墨色，靠近灯才出暖轮廓光（player.gd _update_lamp）
	_place_camera(true)
	var lab: Node = Lab.new()       # 12-24 练功房：关着的时候什么都不做
	lab.main = self
	add_child(lab)
	if by_hand:
		if Save.slot >= 0:
			_begin()                # 按 R 重来：还是这个槽位
		else:
			_open_page()
	if args.has("--savetest"):
		var sv: Node = load("res://save/save_test.gd").new()
		sv.main = self
		add_child(sv)
	if args.has("--selftest"):
		var st: Node = SelfTest.new()
		st.main = self
		add_child(st)
	var oi: int = args.find("--oiltest")       # 12-17 云端看残亭过场用（oil/oil_test.gd）
	if oi >= 0:
		var ot: Node = load("res://oil/oil_test.gd").new()
		ot.main = self
		ot.dir = args[oi + 1] if oi + 1 < args.size() else "user://oiltest"
		ot.quick = oi + 2 < args.size() and args[oi + 2] == "残亭"
		DirAccess.make_dir_recursive_absolute(ot.dir)
		add_child(ot)


## 所有字共用一份字体：系统字体文件十几兆，一行字读一遍的话，头一次冒出提示那一下会卡。
func _font() -> Font:
	if _font_res != null:
		return _font_res
	var f: SystemFont = SystemFont.new()
	_font_res = f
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
	_warm = Node2D.new()
	_warm.draw.connect(_draw_warm)
	ui.add_child(_warm)
	black = ColorRect.new()
	black.color = Color.BLACK
	black.size = VIEW
	ui.add_child(black)

	hint_label = _label("A / D 走    按住 Ctrl 跑    空格 跳    J 挥刀（可连按）    K 蹬地突进", 12, Color(0.62, 0.62, 0.60), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	hint_label.visible = false
	fight_label = _label("J 挥刀    K 影穿    L 架刀", 12, Color(0.62, 0.62, 0.60), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	fight_label.visible = false
	lamp_label = _label("", 12, Color(0.62, 0.62, 0.60), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	lamp_label.visible = false
	end_label = _label("灰盒到这里为止（往前是空寨坡，待做）", 12, Color(0.62, 0.62, 0.60), Rect2(0, 338, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	end_label.visible = false
	# 血：左上角几个小方块，开打以后才出现
	hp_hud = Node2D.new()
	hp_hud.visible = false
	hp_hud.draw.connect(_draw_hp)
	ui.add_child(hp_hud)
	player.hp_changed.connect(func(_h: int, _m: int) -> void: hp_hud.queue_redraw())
	page = SlotPage.new()
	page.font = _font()
	page.visible = false
	page.picked.connect(_on_picked)
	ui.add_child(page)


## 显卡头一次碰到一张图要现搬、头一次画某种图形要现编译，都会顿一下。趁全黑（全雾）的时候在黑场后面各画一个点，打起来就不会了。
func _draw_warm() -> void:
	for t: Texture2D in ArtCache.fresh:
		_warm.draw_texture_rect(t, Rect2(0, 0, 1, 1), false)
	ArtCache.fresh.clear()
	var c: Color = Color.BLACK
	var tri: PackedVector2Array = PackedVector2Array([Vector2.ZERO, Vector2(1, 0), Vector2(0, 1)])
	_warm.draw_line(Vector2.ZERO, Vector2.ONE, c)
	_warm.draw_line(Vector2.ZERO, Vector2.ONE, c, 1.0)
	_warm.draw_colored_polygon(tri, c)
	_warm.draw_polyline(tri, c, 1.0)
	_warm.draw_circle(Vector2.ONE, 1.0, c)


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


# ---------------- 存档、油灯、复生（12-24） ----------------

func _open_page() -> void:
	state = "slots"
	black.modulate.a = 1.0
	page.open(maxi(Save.last, 0))


func _on_picked(i: int) -> void:
	if Save.pick(i):
		_begin()
	else:
		page.open(i)


## 选好档了，接着玩：从最后那盏灯开始；一盏都没点过，就从开场翻窗开始。
func _begin() -> void:
	player.wear(_stage_now())
	for l: Node2D in room.lamps:        # 开机时先搭好的那间，那时还不知道是哪个档
		l.setup(l.id, Save.is_lit(l.id))
	state_t = 0.0
	if Lamps.has(str(Save.data["lamp"])):
		_dest = str(Save.data["lamp"])
		player.control_locked = true
		state = "load"
	else:
		Save.visit(room_id)
		state = "wake"


## 现在该穿第几段壳。
func _stage_now() -> int:
	return trial if trial >= 0 else Shell.stage_for(deaths)


## 碎的那一刻：当场记一次、存盘，然后定回哪儿。
func _on_player_died() -> void:
	Save.add_death()
	_dest = _return_to()
	state = "dead"
	state_t = 0.0
	ArtCache.prefetch(Rooms.art_of(_room_at(_dest)), true)      # 那个房间的图要是放掉了，现在就开始解
	hint_label.visible = false
	fight_label.visible = false
	lamp_label.visible = false


## 碎了回哪盏灯。第 1 次和收针都回修锁铺：屋里那间还没做，先从灯芯家的窗里翻出来。
func _return_to() -> String:
	if deaths == 1 or Shell.should_close(deaths, false):
		return Lamps.HOME
	if Lamps.has(fight_lamp) and Save.is_lit(fight_lamp):
		return fight_lamp
	return str(Save.data["lamp"]) if Lamps.has(str(Save.data["lamp"])) else Lamps.HOME


func _room_at(lamp: String) -> String:
	return Lamps.room_of(lamp) if Lamps.has(lamp) else Rooms.START


## 把人送到某盏点亮的灯旁（以后灯和灯之间互传也用它）。没点亮的不去。
func send_to(lamp: String) -> bool:
	if state != "play" or not Save.is_lit(lamp) or not Lamps.has(lamp):
		return false
	_dest = lamp
	player.control_locked = true
	ArtCache.prefetch(Rooms.art_of(_room_at(lamp)), true)
	lamp_label.visible = false
	state = "dead"
	state_t = BREAK_SHOW
	return true


## 点亮过的灯，按点亮的先后（以后互传的菜单用）。
func lit_lamps() -> PackedStringArray:
	return PackedStringArray(Save.data["lit"])


## 全暗里：房间整个重搭（没打赢的敌人都从头来），人站到灯旁。
func _arrive() -> void:
	_enter_room(_room_at(_dest))
	black.color = Color.BLACK
	hp_hud.visible = false
	fight_lamp = ""
	state_t = 0.0
	if _dest == Lamps.HOME:
		player.respawn(Level.WINDOW, _stage_now())
		player.visible = false
		player.control_locked = true
		state = "home"
	else:
		player.respawn(Lamps.stand(_dest), _stage_now())
		player.visible = not oil_mode
		player.control_locked = true
		for l: Node2D in room.lamps:
			if l.id == _dest:
				l.sway()
		state = "back"
	_place_camera(true)
	returned.emit(_dest)


## 主角跟前有没有能用的灯：站在地上、没在打架。没有就是 null。
func lamp_here() -> Node2D:
	if state != "play" or demo or player.is_dead() or player.control_locked or not player.is_on_floor():
		return null
	for l: Node2D in room.lamps:
		if l.near(player.position.x):
			return null if _fighting() else l
	return null


func _fighting() -> bool:
	for f: Node in [enemy] + room.foes:
		if f != null and is_instance_valid(f) and f.is_combat():
			return true
	return false


## 点灯 / 歇脚：回满血、存盘，以后碎了就回这盏。
func use_lamp(l: Node2D) -> void:
	Save.rest_at(l.id)
	if l.lit:
		l.sway()
	else:
		l.light()
	player.heal_full()


func _update_lamp_label() -> void:
	var l: Node2D = lamp_here()
	lamp_label.visible = l != null
	if l != null:
		hint_label.visible = false
		lamp_label.text = "E 歇脚" if l.lit else "E 点灯"


## 打赢的精英和 BOSS 记进存档，以后不再出现。
func _watch_beaten() -> void:
	for f: Node in [enemy] + room.foes:
		if f != null and is_instance_valid(f) and f.is_dead() and _keeps_dead(f):
			Save.beat(_save_name(f))


func _keeps_dead(f: Node) -> bool:
	return _save_name(f) != "" and Feel.tier_of(_save_name(f)) in ["精英", "BOSS"]


## 存档里记它用的名字：六只洇影有 foe_name，鹤和以后的 BOSS 有 save_name。都没有（落壁影）就是不记。
func _save_name(f: Node) -> String:
	for k: String in ["save_name", "foe_name"]:
		if f.get(k) != null:
			return str(f.get(k))
	return ""


## 按 0：一段一段换着试，转一圈回到本来那一段。只管手感，不写进存档。
func _try_shell() -> void:
	trial = trial + 1 if trial + 1 < Shell.count() else -1
	player.wear(_stage_now())
	hp_hud.visible = true
	feel.toast(("试第 %d 段：%s（不进存档）" % [trial, Shell.title(trial)]) if trial >= 0 else "回到本来那一段：%s" % Shell.title(_stage_now()), 2.5)


## 壳阶段表.json 改过了就重读（切回游戏时 feel/impact.gd 会叫）。
func reload_shell() -> void:
	var why: String = Shell.load_table()
	if why != "":
		feel.toast(why, 4.0)
	player.load_shell()


func hitstop(t: float) -> void:
	_stop_until = maxi(_stop_until, Clock.ms() + int(t * 1000.0))


func slowmo(scale: float, t: float) -> void:
	_slow_scale = scale
	_slow_until = maxi(_slow_until, Clock.ms() + int(t * 1000.0))


func shake(a: float) -> void:
	_shake = maxf(_shake, a)


func _update_time_scale() -> void:
	var now: int = Clock.ms()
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
	if feel != null and feel.key(e):
		get_viewport().set_input_as_handled()      # 12-22 F3 新旧手感、F4 打击声
		return
	var any_press: bool = (k != null and k.pressed and not k.echo) or (jb != null and jb.pressed)
	if not any_press:
		return
	if state == "slots":
		page.key(e)
		get_viewport().set_input_as_handled()
		return
	if state == "play" and not demo:
		if (k != null and k.physical_keycode == KEY_E) or (jb != null and jb.button_index == JOY_BUTTON_BACK):
			var l: Node2D = lamp_here()
			if l != null:
				use_lamp(l)
				get_viewport().set_input_as_handled()
			return
		if k != null and k.physical_keycode == KEY_0:
			_try_shell()
			get_viewport().set_input_as_handled()
			return
		if (k != null and k.physical_keycode == KEY_ESCAPE) or (jb != null and jb.button_index == JOY_BUTTON_START):
			get_viewport().set_input_as_handled()
			Save.leave()
			get_tree().reload_current_scene()
			return
	if k != null and k.physical_keycode == KEY_R:
		get_viewport().set_input_as_handled()      # 12-17 画面外框：重来会把画布连同外框一起换掉，这个键到此为止
		get_tree().reload_current_scene()
		return
	if k != null and k.physical_keycode == KEY_F1:
		rain.visible = not rain.visible
		if room != null and room.oil != null:
			room.oil.set_rain(rain.visible)
		return
	if k != null and k.physical_keycode == KEY_F2:
		level.front.visible = not level.front.visible
		return
	if state in ["exit", "enter", "dead", "load", "home", "back"]:
		get_viewport().set_input_as_handled()      # 换房间的黑场里不收跳 / 挥刀 / 影穿


## 翻窗：从灯芯家亮着的那扇格窗翻出来，落到巷子里（一小段演出）。
func _vault() -> void:
	state = "vault"
	player.visible = true
	player.position = Level.WINDOW
	# 翻窗动作 11 拍（12 fps），位移画在动作里：从窗台蹲姿到落地站直，正好落在 START
	player.vault_begin()
	var tw: Tween = create_tween()
	tw.tween_interval(float(player.actor.frame_count("window")) / player.actor.ANIM_FPS)
	tw.tween_callback(_landed)


func _landed() -> void:
	state = "play"
	state_t = 0.0
	player.vault_end(Level.START)
	player.control_locked = false
	hint_label.visible = not demo and deaths == 0


func _process(delta: float) -> void:
	var real_delta: float = delta / maxf(Engine.time_scale, 0.01)
	_update_time_scale()
	_shake = maxf(_shake - 18.0 * real_delta, 0.0)
	state_t += minf(real_delta, 0.05)      # 换房间那一帧长，不能让它把后面“亮起来”那一段跳过去
	ArtCache.feed()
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
			end_label.visible = false   # 12-17 崖脚右头不再是尽头：往右走出画面就是残亭
			_watch_beaten()
			_update_lamp_label()
			_check_exits()
		"exit":
			# 换房间①：黑下去（进出油画房间是变成雨雾），主角接着往出口方向走出画面；全黑以后把下一个房间的图送上显存，送完就换
			black.modulate.a = _fade_alpha(state_t / _fade_out, _smooth_out)
			if state_t >= _fade_out and ArtCache.pump(Rooms.art_of(_to_room), UPLOAD_MS):
				_enter_room(_to_room)
				state = "enter"
				state_t = 0.0
				_place_camera(true)
		"enter":
			# 换房间②：镜头直接到新房间的取景，全黑（全雾）停一下再亮，亮到一半把操作还给玩家
			black.modulate.a = _fade_alpha(1.0 - (state_t - _fade_hold) / _fade_in, _smooth_in)
			if not _ai_saved.is_empty() and state_t > _fade_hold + _fade_in * 0.5:
				_release_walk()
			if state_t > _fade_hold + _fade_in:
				state = "play"
				state_t = 10.0
				black.color = Color.BLACK
		"dead":
			# 碎了①：影屑散开，暗下去；全暗以后等那个房间的图上好显存，马上换过去
			black.modulate.a = _fade_alpha((state_t - BREAK_SHOW) / BREAK_DIM, oil_mode)
			if state_t >= BREAK_SHOW + BREAK_DIM and ArtCache.pump(Rooms.art_of(_room_at(_dest)), UPLOAD_MS):
				_arrive()
		"load":
			# 读档：一开始就是黑的，图好了就站到灯旁
			black.modulate.a = 1.0
			if ArtCache.pump(_always() + Rooms.art_of(_room_at(_dest)), UPLOAD_MS):
				_arrive()
		"back":
			# 碎了②：在灯旁亮起来，亮到一半就能动
			black.modulate.a = _fade_alpha(1.0 - (state_t - BACK_HOLD) / BACK_IN, oil_mode)
			if state_t > BACK_HOLD + BACK_IN * 0.5:
				player.control_locked = false
			if state_t > BACK_HOLD + BACK_IN:
				state = "play"
				state_t = 10.0
		"home":
			# 回了修锁铺：窗先亮出来，他再从窗里翻出来
			black.modulate.a = _fade_alpha(1.0 - (state_t - BACK_HOLD) / BACK_IN, false)
			if state_t > BACK_HOLD + BACK_IN:
				_vault()

	_warm.visible = black.modulate.a >= 1.0
	if _warm.visible:
		_warm.queue_redraw()
	_place_camera(false, real_delta)
	_capture_tick(delta)


## 镜头：横向跟人；纵向分三段，每段锁死一个高度（寄居巷 0 → 村子 -40 → 崖边路 -80），
## 段与段之间按主角走到哪儿平滑过渡。村子那段正好锁在据点图原本的取景上。
func _place_camera(snap: bool, delta: float = 0.0) -> void:
	var px: float = player.position.x
	lead = lerpf(lead, float(player.facing) * 18.0, 1.0 - exp(-3.0 * delta))
	# 12-16 分段：镜头的左右范围和高度归房间管（rooms.gd 的 cam_min / cam_max / cam_y）。
	# 下崖台阶上镜头不再跟着往下：主角从开场房间的画面下沿走出去，进了崖脚房间镜头就在崖脚的高度。
	var tx: float = clampf(px - hero_screen_x + lead, room.cam_min, room.cam_max)
	var ty: float = room.cam_y(px)
	var target: Vector2 = Vector2(tx, ty)
	cam = target if snap else cam.lerp(target, 1.0 - exp(-cam_follow * delta))
	var c: Vector2 = cam.round()
	if _shake > 0.0:
		c += Vector2(_rng.randf_range(-_shake, _shake), _rng.randf_range(-_shake, _shake) * 0.5).round()
	var push: Vector2 = feel.kick if feel != null else Vector2.ZERO
	c += push.round()                    # 12-22 新手感：镜头顺着刀顶一下再弹回来
	world.position = -c
	level.scroll(c.x + VIEW.x * 0.5)
	backdrop.scroll(c.x, c.y)
	rain.camera = c
	if room.oil != null:
		# 油画房间有自己的镜头（oil_room.gd）；震屏换成米交给它（像素 1px = 1/34.29 米，推近时按比例缩，屏幕上抖的幅度不变）
		var sh: Vector2 = (c - cam.round()) if _shake > 0.0 else Vector2.ZERO
		if push != Vector2.ZERO:
			sh += push - (push.round() if _shake > 0.0 else Vector2.ZERO)      # 油画不用对齐像素格，照原来的小数顶
		room.oil.shake_m = Vector2(sh.x, -sh.y) / 34.285714 * (1.0 - 0.5 * room.oil.zoom_t)
		if snap:
			room.oil.snap_to_player()


# ---------------- 房间（12-16 分段，见 rooms.gd） ----------------

## 换上一个房间：旧房间（近景、碰撞、敌人）整个释放，新房间从 rooms/<房间>.tscn 搭起来。
## 远景、雨、主角、界面都在 main 里，不跟着换。
func _enter_room(id: String) -> void:
	if room != null:
		world.remove_child(room)
		room.queue_free()
	room = (load(Rooms.scene_path(id)) as PackedScene).instantiate()
	room_id = id
	world.add_child(room)
	world.move_child(room, 0)       # 房间在主角后面；房间里的前景压边 z 10 照旧盖在主角前面
	level = room.level
	enemy = room.enemy
	_set_oil_mode(room.oil != null)
	if room.oil != null:
		room.oil.player = player
		room.oil.set_rain(rain == null or rain.visible)
	if enemy != null:
		enemy.player = player
		enemy.fx = self
		enemy.passive = capture_dir != ""
		enemy.risen.connect(_on_enemy_risen)
	for f: Node in [enemy] + room.foes:     # 12-24 打赢过的精英不再出现
		if f != null and _keeps_dead(f) and Save.is_beaten(_save_name(f)):
			f.leave_beaten()
	Save.visit(id)
	for f: Node2D in room.foes:         # 12-17 洇影批量：房间里别的敌人也要 player / fx
		f.player = player
		f.fx = self
		f.passive = capture_dir != ""
		f.risen.connect(_on_enemy_risen)
	if hp_hud != null:
		hp_hud.visible = false
	# 隔壁几间的图这就在后台慢慢解，走到门口时早就好了；再远的房间，图太多了才放掉
	var keep: PackedStringArray = _always() + Rooms.art_of(id)
	for ex: Dictionary in room.def["exits"]:
		var next: PackedStringArray = Rooms.art_of(str(ex["to"]))
		ArtCache.prefetch(next)
		keep.append_array(next)
	ArtCache.settle(keep)


## 不管在哪个房间都要用的图：主角的像素图（大图集、走跑影穿、绑了键的技能）和远景。
func _always() -> PackedStringArray:
	var out: PackedStringArray = HeroActor.SHEETS + HeroLoco.PX + SkillBook.px_art()
	for entry: Array in Backdrop.LAYERS:
		out.append(str(entry[0]))
	return out


## 走到出口就换房间。
func _check_exits() -> void:
	var ex: Dictionary = room.exit_at(player.position.x)
	if not ex.is_empty():
		_begin_exit(str(ex["to"]), int(ex["dir"]))


func _begin_exit(to: String, dir: int) -> void:
	state = "exit"
	state_t = 0.0
	_to_room = to
	# 12-17 进出油画房间（画面规格变）：走进雨雾里，时间长一点；像素那头一档档变，油画那头平滑化开
	var to_oil: bool = bool(Rooms.ROOMS[to].get("oil", false))
	if to_oil != oil_mode:
		black.color = OIL_FOG
		_fade_out = OIL_FADE_OUT
		_fade_hold = OIL_FADE_HOLD
		_fade_in = OIL_FADE_IN if to_oil else OIL_FADE_OUT
		_smooth_out = oil_mode
		_smooth_in = to_oil
	else:
		black.color = Color.BLACK
		_fade_out = FADE_OUT
		_fade_hold = FADE_HOLD
		_fade_in = FADE_IN
		_smooth_out = oil_mode
		_smooth_in = oil_mode
	ArtCache.prefetch(Rooms.art_of(to), true)
	hint_label.visible = false
	fight_label.visible = false
	# 黑场里不收操作，主角自己接着往出口方向走（跑着出去的就跑着进来），和空洞骑士一样
	_ai_saved = [player.use_ai_axis, player.ai_axis, player.ai_run]
	player.ai_run = player.running
	player.use_ai_axis = true
	player.ai_axis = float(dir)


## 过场的遮罩：像素画面按 6 档硬切（和原来一样），油画画面平滑（先快后慢）。
func _fade_alpha(a: float, smooth: bool) -> float:
	if smooth:
		var x: float = clampf(a, 0.0, 1.0)
		return x * x * (3.0 - 2.0 * x)
	return _step_alpha(a, 6.0)


## 12-17 切画面规格：油画房间 = 画布 1920×1080，像素房间 = 画布 640×360。画布就是 main 所在的视口，
## 外框 screen.gd 每帧照画布尺寸把它按比例铺满窗口（像素锐利放大、油画平滑缩放），两种房间一样大。
## 像素那一套（远景、近景和像素主角、雨和压边）在油画房间里藏起来；界面（黑场、字、血）放大 3 倍照常盖在最上面。
func _set_oil_mode(on: bool) -> void:
	oil_mode = on
	view_canvas().size = Vector2i(1920, 1080) if on else Vector2i(int(VIEW.x), int(VIEW.y))
	get_viewport().msaa_3d = Viewport.MSAA_4X if on else Viewport.MSAA_DISABLED
	RenderingServer.set_default_clear_color(OIL_FOG if on else Color.BLACK)
	if backdrop != null:
		backdrop.visible = not on
	if rain_layer != null:
		rain_layer.visible = not on
	if ui != null:
		ui.scale = Vector2(3.0, 3.0) if on else Vector2.ONE
	# 像素主角不画，但他的物理、招式照常在像素世界里跑（油画房间照抄他画出来）；残亭房间的像素近景本来就是空的。
	# 只在切换的那一下动主角的显隐（开场翻窗前主角是藏着的，不能在这里被打开）
	if player != null and on != _was_oil:
		player.visible = not on
	_was_oil = on


## 游戏画在哪块画布上（外框 screen.gd 生的 SubViewport）。
func view_canvas() -> SubViewport:
	return get_viewport() as SubViewport


## 现在画面的规格：像素房间 640×360，残亭 1920×1080。自检用。
func view_size() -> Vector2i:
	return view_canvas().size


func _release_walk() -> void:
	player.use_ai_axis = _ai_saved[0]
	player.ai_axis = _ai_saved[1]
	player.ai_run = _ai_saved[2]
	_ai_saved = []


func _exit_tree() -> void:
	ArtCache.flush()                # 关游戏 / 按 R 重来时，等后台解图的线程收完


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
	if capture_dir != "":
		# 12-17 截完 18 号以后接着往右走进残亭（油画房间），再截 19–21；00–18 号的位置和时机都没动
		_capture_oil(delta)
		return
	if player.position.x > Level.DEMO_END_X:
		if _done_t < 0.0:
			_done_t = 0.0
		_done_t += delta
		if _done_t > 2.0:
			get_tree().quit(0)


## 截图走进残亭：19 进门（游戏镜头）→ 走到鹤跟前停下，等镜头推到参考图取景 → 20 → 出一刀 → 21 → 退出。
func _capture_oil(delta: float) -> void:
	if player.position.x > Level.END_X - 120.0 and room_id != "canting":
		_done_t = maxf(_done_t, 0.0) + delta
		if _done_t > 25.0:
			print("[opening] 没走进残亭，退出")
			get_tree().quit(1)
	if room_id != "canting" or state != "play":
		return
	_oil_t += delta
	match _oil_shot:
		0:
			if room.oil.hero_x > -6.5:
				_snap("19_残亭_进门")
				_oil_shot = 1
		1:
			if player.position.x > float(room.def.get("cap_x", room.def["x1"] - 12.0)):
				player.demo = false             # 别再顶着墙跑：站住
				player.use_ai_axis = true
				player.ai_axis = 0.0
				_oil_shot = 2
				_oil_t = 0.0
		2:
			if _oil_t > 2.0:
				_snap("20_残亭_推近对鹤")
				player.do_attack()
				_oil_shot = 3
				_oil_t = 0.0
		3:
			if _oil_t > 0.2:
				_snap("21_残亭_出刀")
				_oil_shot = 4
				_oil_t = 0.0
		4:
			if _oil_t > 1.0:
				get_tree().quit(0)


func _snap(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(capture_dir.path_join(name + ".png"))
	print("[opening] ", name)
