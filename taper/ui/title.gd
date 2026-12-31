extends "res://ui/page.gd"
## 标题：接着走、换一个档、设置、退出。底下是他醒来的那个地方，停着，雨照样下。画面留满，只在脚底下那条黑里写一行字；
## 镜头停在哪儿写在 camera/follow_cam.gd 的 TITLE。按了接着走，字淡掉，镜头自己推回平时，中间不切。
##
## 换一个档：夜里，雨里，一面黑墙，三扇窗。点着灯的是有人在走的档，墙上是她和猫的影子；他碎过，她的影子上就少一条，再往后越来越淡，猫的一直是满的（docs/02「两只钟」）。空的档没点灯。
## 碎过几次不写给他看：越死越重要他自己发现。挑中一个，别的都暗下去，只剩那一点火，挪到他醒来的那盏灯上，那一幕再亮起来。
## 每个档走到哪、碎过几次、什么时候存的，问 main.slot(第几个)。

const Lamps: GDScript = preload("res://world/lamps.gd")
const ROOM: Texture2D = preload("res://ui/menu/window.webp")
const SHADE: Texture2D = preload("res://ui/menu/shade.webp")
const FLAME: Texture2D = preload("res://ui/menu/flame.webp")
## 窗在画布上：正中隔多远、半边多宽、多高；灯上的火离窗顶正中往右、往下多少。跟 tools/taper/menu/windows.py 开头的一样。
const APART: float = 560.0
const HALF: float = 196.0
const TALL: float = 574.0
const FIRE: Vector2 = Vector2(26.0, 484.0)
const FIRE_BOX: Vector2 = Vector2(72.0, 144.0)       ## 火苗那张图多大
const FIRE_AT: Vector2 = Vector2(36.0, 106.0)        ## 火苗正中在那张图的哪儿
const HUSH: float = 0.30             ## 没指着的那几扇亮几成
const COLD: float = 0.085            ## 指着一扇没点灯的，窗里那点冷光多亮，看得见里头空着
const HER: PackedFloat32Array = preload("res://rooms/shop/shop_room.gd").HER         ## 她的影子还剩几成，照壳的四段，跟修锁铺屋里墙上那道一样
## 挑中以后各用几格：空的档先把灯点上，别的暗下去，火挪过去，那一幕亮起来（这时候他已经能动了）。
const KINDLE: int = 26
const DARKEN: int = 14
const DRIFT: int = 24
const DAWN: int = 24
const BOOT: int = 50                 ## 一开游戏，这一幕从黑里亮起来
const NIGHT: Color = Color(0.045, 0.048, 0.060)      ## 跟 main.gd 的黑场一个颜色

var picking: bool = false            ## 在挑档那一层
var windows: Array[Button] = []      ## 三扇窗
var wipes: Array[Button] = []        ## 三扇窗底下的清掉
var going: int = -1                  ## 挑中了第几个，正过去；-1 = 没在过去
var _go: int = 0                     # 过去走到第几格
var _now: int = 0                    # 指着第几扇
var _on: Vector3 = Vector3.ZERO      # 三盏灯这会儿多亮
var _cold: Vector3 = Vector3.ZERO    # 没点灯的窗里那点冷光
var _her: Vector3 = Vector3.ONE      # 她的影子还剩几成
var _less: Vector3 = Vector3.ZERO    # 少没少那一条，缝腕起就少了
var _used: Array[bool] = [false, false, false]       # 哪几个档有人在走
var _days: Array[Label] = []
var _wall: ColorRect
var _fires: Node2D
var _to: Vector2                     # 火要挪到哪儿
var _small: float = 1.0              # 到了那儿多大
var _woke: bool = false              # 这回开游戏已经亮起来过了


func _init() -> void:
	super()                          # 不叫它，这一页就没有大小，字全缩在左上角
	_quiet = true                    # 一开游戏就是这一页，先只有雨声


func _ready() -> void:
	super()
	_warm([_glass(), _paint("flame")])


func open(_laid_: bool = false) -> void:
	picking = false
	super()
	if not _woke:
		_woke = true
		_dawn(BOOT)


func back() -> void:
	if picking and going < 0:
		main.sound.menu("back")
		_turn(false)


func close(stay: bool = false) -> void:
	main.sound.only_flame(false, DAWN)
	super(stay)


## 正过去的时候、正问着他清不清的时候，指着窗不算。
func _open_to(c: Control) -> bool:
	return going < 0 and not (asking() and (c in windows or c in wipes))


## 正过去的时候窗口变了也不重搭，等到了那儿再说。
func _fit() -> void:
	if going < 0:
		super()


func _turn(to_slots: bool) -> void:
	picking = to_slots
	_t = 0.0
	_on = Vector3.ZERO
	_cold = Vector3.ZERO
	_build()
	_step()
	_pick(_first)
	if not to_slots:
		_dawn(DARKEN)


## 从黑里亮起来。fire_ = 灯上那团火还悬着，跟着化掉。
func _dawn(long: int, fire_: bool = false) -> void:
	var d: Dawn = Dawn.new()
	d.long = long
	d.texture_filter = texture_filter
	get_parent().add_child(d)
	get_parent().move_child(d, get_index() + 1)
	if fire_:
		var f: Node2D = Node2D.new()
		f.material = _paint("flame")
		f.draw.connect(func() -> void: fire(f, _to, _small, 1.0 - smoothstep(0.35, 1.0, d.t / long), 0.95))
		d.add_child(f)


func _build() -> void:
	going = -1
	windows.clear()
	wipes.clear()
	_days.clear()
	_wall = null
	_fires = null
	if picking:
		_slots()
	else:
		_top()


# ---------------- 标题 ----------------

func _top() -> void:
	main.cam.hold_title("" if main.save.home else main.save.lamp)
	var px: int = main.hud.least(28)
	var row: HBoxContainer = _box(_dark(px), HBoxContainer.new(), 4)
	row.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	row.grow_vertical = Control.GROW_DIRECTION_BEGIN
	row.offset_left = 84.0
	row.offset_bottom = -44.0
	_head(row, "烛城", ceili(px * 1.64), Color(0.80, 0.81, 0.80))
	var bar: ColorRect = ColorRect.new()
	bar.color = Color(1.0, 1.0, 1.0, 0.20)
	bar.custom_minimum_size = Vector2(1.0, px * 1.3)
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var gap: MarginContainer = MarginContainer.new()
	gap.add_theme_constant_override("margin_left", 22)
	gap.add_theme_constant_override("margin_right", 12)
	gap.add_child(bar)
	row.add_child(gap)
	_first = _button(row, "开始" if main.save.fresh() else "接着走　" + where(main.save), close)
	_button(row, "换一个档", _turn.bind(true))
	_button(row, "设置", func() -> void: main.options.open_from(self))
	_button(row, "退出", get_tree().quit)
	if main.guest != null:               # 记不记、记在哪，先说清楚；没解压就打开的，提醒他
		var tell: Label = _label(row.get_parent(), main.guest.LOOSE if main.guest.loose else main.guest.TELL, Color(0.80, 0.81, 0.80) if main.guest.loose else GONE.lerp(DUSK, 0.6))
		tell.add_theme_font_size_override("font_size", main.hud.least(20))
		tell.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
		tell.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		tell.grow_vertical = Control.GROW_DIRECTION_BEGIN
		tell.offset_right = -84.0
		tell.offset_bottom = -58.0


# ---------------- 选档 ----------------

func _slots() -> void:
	var px: int = main.hud.least(28)
	var words: Control = _dark(px)
	_wall = _full(_glass())
	_fires = Node2D.new()
	_fires.material = _paint("flame")
	_fires.draw.connect(_draw_fires)
	add_child(_fires)
	move_child(words, -1)
	var ask: Callable = _ask(_foot(words), "清掉，不要了")
	for i: int in 3:
		var s: RefCounted = main.slot(i + 1)
		_used[i] = not s.fresh()
		if _used[i]:                     # 刚清掉的先不动，等灯灭了再说，不然她的影子会忽然跳一下
			var step: int = main.hero.Nums.SHELL.find(main.hero.Nums.shell(s.deaths))
			_her[i] = HER[step]
			_less[i] = float(step > 0)
		_window(words, i, s, px, ask)
	for i: int in 3:
		var b: Button = windows[i]
		b.focus_neighbor_left = b.get_path_to(windows[(i + 2) % 3])
		b.focus_neighbor_right = b.get_path_to(windows[(i + 1) % 3])
	_now = main.settings.slot - 1
	_first = windows[_now]
	var m: ShaderMaterial = _wall.material
	m.set_shader_parameter("full", size)
	m.set_shader_parameter("mid", Vector3(_mid(0), _mid(1), _mid(2)))
	m.set_shader_parameter("top", _roof())
	var row: HBoxContainer = _box(words, HBoxContainer.new(), 0)
	row.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	row.grow_vertical = Control.GROW_DIRECTION_BEGIN
	row.offset_left = 84.0 - px * 0.55
	row.offset_bottom = -44.0
	_button(row, "回去（Esc）", back)


## 一扇窗：整扇都能点，窗台底下写走到哪、什么时候存的，再底下是清掉，指着哪扇才出来。
func _window(to: Control, i: int, s: RefCounted, px: int, ask: Callable) -> void:
	var b: Button = _button(to, "空的" if s.fresh() else where(s), _choose.bind(i))
	b.position = Vector2(_mid(i) - HALF, _roof())
	b.size = Vector2(HALF * 2.0, TALL + 24.0 + px * 1.5)
	var pad: StyleBoxEmpty = StyleBoxEmpty.new()
	pad.content_margin_top = TALL + 24.0
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		b.add_theme_stylebox_override(state, pad)
	b.add_theme_color_override("font_color", LIGHT)
	windows.append(b)
	var small: int = main.hud.least(22)
	var day: Label = _label(to, _day(s.when()), LIGHT)
	day.add_theme_font_size_override("font_size", small)
	day.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	day.position = Vector2(b.position.x, b.position.y + b.size.y + 2.0)
	day.size = Vector2(HALF * 2.0, small * 1.4)
	_days.append(day)
	var w: Button = _button(to, "清掉", func() -> void:
		_now = i
		ask.call("%s这个档，点过的灯和进度都会清掉" % where(s), func() -> void:
			main.wipe_slot(i + 1)
			main.sound.menu("out")
			_build()                     # 就地重搭：那扇窗的灯自己灭掉，别的不动
			_pick(windows[i])))
	w.add_theme_font_size_override("font_size", small)
	w.size = w.get_combined_minimum_size()
	w.position = Vector2(_mid(i) - w.size.x * 0.5, day.position.y + small * 1.6)
	w.disabled = s.fresh()
	w.focus_mode = Control.FOCUS_NONE if w.disabled else Control.FOCUS_ALL
	w.modulate.a = 0.0
	wipes.append(w)


## 底下正中那一行，问话用的。
func _foot(to: Control) -> CenterContainer:
	var c: CenterContainer = CenterContainer.new()
	c.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	c.grow_vertical = Control.GROW_DIRECTION_BEGIN
	c.offset_bottom = -44.0
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	to.add_child(c)
	return c


func _mid(i: int) -> float:
	return size.x * 0.5 + (i - 1) * APART


## 窗顶在多高。窗口比 16:9 高的，三扇窗跟着往下挪，还在当中偏上。
func _roof() -> float:
	return 126.0 + (size.y - 1080.0) * 0.45


func _glass() -> ShaderMaterial:
	var m: ShaderMaterial = _paint("windows")
	m.set_shader_parameter("room", ROOM)
	m.set_shader_parameter("shade", SHADE)
	return m


func _step() -> void:
	super()
	if _wall != null:
		_glow()
		if going >= 0:
			_pass()


## 指着哪扇，哪扇的灯就亮起来。
func _glow() -> void:
	var at: Control = get_viewport().gui_get_focus_owner()
	for i: int in 3:
		if going < 0 and at in [windows[i], wipes[i]]:
			_now = i
	for i: int in 3:
		var mine: bool = i == _now
		var lit: bool = _used[i] or going == i
		_on[i] = lerpf(_on[i], (1.0 if mine else HUSH) if lit else 0.0, 0.16)
		_cold[i] = lerpf(_cold[i], 0.0 if lit else (COLD if mine else COLD * 0.35), 0.16)
		windows[i].modulate.a = move_toward(windows[i].modulate.a, 1.0 if mine else 0.55, 0.08)
		_days[i].modulate.a = windows[i].modulate.a * 0.72
		wipes[i].modulate.a = move_toward(wipes[i].modulate.a, float(mine and going < 0 and _used[i]), 0.10)
	var m: ShaderMaterial = _wall.material
	_facts(self, m, _t)
	m.set_shader_parameter("on", _on)
	m.set_shader_parameter("cold", _cold)
	m.set_shader_parameter("her", _her)
	m.set_shader_parameter("less", _less)
	m.set_shader_parameter("cover", smoothstep(0.0, 8.0, _t))
	m.set_shader_parameter("night", minf(smoothstep(4.0, 20.0, _t), 1.0 - _gone()))
	_fires.queue_redraw()


func _draw_fires() -> void:
	for i: int in 3:
		var a: float = smoothstep(0.02, 0.16, _on[i]) * (0.50 + 0.50 * _on[i]) * smoothstep(4.0, 20.0, _t)
		var at: Vector2 = Vector2(_mid(i), _roof()) + FIRE
		var big: float = 1.0
		var ring: float = 0.30 * _on[i]
		if going >= 0:
			if i == going:
				at = at.lerp(_to, _drift())
				big = lerpf(1.0, _small, _drift())
				ring = lerpf(ring, 0.95, _gone())
			else:
				a *= 1.0 - _gone()
		fire(_fires, at, big, a, ring)


## 在 c 上点一团火。
static func fire(c: CanvasItem, at: Vector2, big: float, a: float, ring: float) -> void:
	if a > 0.0:
		c.draw_texture_rect(FLAME, Rect2(at - FIRE_AT * big, FIRE_BOX * big), false, Color(ring, 1.0, 1.0, a))


# ---------------- 挑中一个 ----------------

func _choose(i: int) -> void:
	if going >= 0:                       # 正过去呢，再点不算
		return
	going = i
	_now = i
	_go = 0
	if not _used[i]:
		_go = -KINDLE
		main.sound.menu("kindle")
		_her[i] = 1.0
		_less[i] = 0.0
	for b: Node in _words.find_children("*", "Button", true, false):
		(b as Button).focus_mode = Control.FOCUS_NONE
		(b as Button).mouse_filter = Control.MOUSE_FILTER_IGNORE


## 别的暗下去几成。
func _gone() -> float:
	return smoothstep(0.0, DARKEN, _go) if going >= 0 else 0.0


## 火挪到几成。
func _drift() -> float:
	return smoothstep(DARKEN + 1, DARKEN + 1 + DRIFT, _go)


func _pass() -> void:
	_go += 1
	if _go == 1:
		main.sound.only_flame(true, DARKEN)          # 雨跟着暗下去，只听得见那点火
	elif _go == DARKEN + 1:
		main.sound.menu("ember")
	_words.modulate.a = 1.0 - smoothstep(0.0 if _used[going] else -KINDLE * 1.0, DARKEN * 0.7, _go)
	if _go == DARKEN:                    # 全黑了才换：读房间要是顿一下，他看见的是一点静着的火
		main.take_slot(going + 1)
		_find_fire()
	if _go >= DARKEN + 1 + DRIFT:
		_arrive()


## 他醒来的地方，跟前那盏灯在屏幕上哪儿；一米多大，火就跟着多大。
func _find_fire() -> void:
	var at: Vector3 = main.hero.global_position + Vector3(-0.7, 1.9, 0.0)
	var one: Node = main.room.find_child("lamp_0", true, false)
	if one is Node3D:
		at = (one as Node3D).global_position
	for l: Node3D in main.lamps():
		if l.id == main.save.lamp and not main.save.home and (l as MeshInstance3D).mesh != null:
			at = l.to_global((l as MeshInstance3D).mesh.get_aabb().get_center())
	var c: Camera3D = main.cam
	_to = c.unproject_position(at)
	_small = clampf(c.unproject_position(at + Vector3(0.0, 1.0, 0.0)).distance_to(_to) / 246.0, 0.2, 2.0)


func _arrive() -> void:
	_dawn(DAWN, true)
	_words.queue_free()                  # 字早就淡没了
	_words = null
	close()


## 这个档醒来在哪儿。
static func where(s: RefCounted) -> String:
	return Lamps.HOME_SAY if s.home or not Lamps.ALL.has(s.lamp) else Lamps.ALL[s.lamp]["say"]


func _day(at: int) -> String:
	if at == 0:
		return ""
	var d: Dictionary = Time.get_datetime_dict_from_unix_time(at)
	return "%d 月 %d 日　%02d:%02d" % [d["month"], d["day"], d["hour"], d["minute"]]


## 一层黑，自己退掉。
class Dawn extends ColorRect:
	var long: int = 24
	var t: float = 0.0

	func _init() -> void:
		color = NIGHT
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _physics_process(_delta: float) -> void:
		t += 1.0
		color.a = 1.0 - smoothstep(0.0, 1.0, t / long)
		for c: Node in get_children():
			(c as Node2D).queue_redraw()
		if t >= long:
			queue_free()
