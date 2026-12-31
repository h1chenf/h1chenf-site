extends "res://ui/page.gd"
## 设置：音量、改键、手柄。从标题、停住那页进来，退回去还是那一页。改一下当场生效、当场写盘。
## 改键：点一格，再按想要的键。那个键别的动作正用着，两个就对调。

const Keys: GDScript = preload("res://core/keys.gd")

var waiting: Array = []              ## 等他按键：[动作名, "key" 或 "pad"]，空的 = 没在等
var _from: Control                   # 从哪一页进来的
var _spot: int = -1                  # 那一页上选着第几个
var _cells: Dictionary[String, Array] = {}       # 动作名 → 键盘那一格、手柄那一格
var _note: Label


func _init() -> void:
	super()
	on_paper = true


func open_from(page: Control) -> void:
	_from = page
	_spot = page._spots().find(get_viewport().gui_get_focus_owner())
	page.close(page.on_paper)
	open(page.on_paper)


func back() -> void:
	if not waiting.is_empty():
		_stop("没改")
		main.sound.menu("back")
		return
	var laid: bool = _from != null and _from.on_paper
	close(laid)
	if _from != null:
		_from.open(laid)
		var all: Array[Node] = _from._spots()
		if _spot >= 0 and _spot < all.size():
			_from._pick(all[_spot])      # 从哪儿进来的，退回去还停在哪儿
	main.sound.menu("back")


func _build() -> void:
	waiting = []
	_cells.clear()
	var px: int = main.hud.least(27)
	var col: VBoxContainer = _sheet(12, px)
	_head(col, "设置", ceili(px * 2.0), INK)
	_gap(col, 2)
	var loud: GridContainer = _grid(col, 3, 34)
	_first = null
	_volume(loud, "总音量", main.settings.loud, func(n: int) -> void: main.settings.loud = n)
	_volume(loud, "雨声", main.settings.rain, func(n: int) -> void: main.settings.rain = n)
	_gap(col, 10)
	var say: HBoxContainer = _box(col, HBoxContainer.new(), 34)
	_label(say, "按键", INK)
	_label(say, "点一格，再按想要的键。别的动作正用着的，两个就对调")
	var all: PackedStringArray = Keys.actions()
	var tall: int = ceili(all.size() / 2.0)
	var two: HBoxContainer = _box(col, HBoxContainer.new(), px * 3)
	for half: int in 2:                  # 两栏，先从上往下排完左边一栏
		var table: GridContainer = _grid(two, 3, 10)
		for i: int in range(half * tall, mini(all.size(), (half + 1) * tall)):
			_line(table, all[i])
	_note = _label(col, " ", INK)
	var foot: HBoxContainer = _line_up(col, 14)
	_button(foot, "回去（Esc）", back)
	_button(foot, "按键换回原来的", func() -> void:
		Keys.reset()
		_kept("按键都换回原来的了"))
	_button(foot, "全屏、小窗口（F11）", main.full_screen)
	_refresh()


func _volume(to: Container, what: String, now: int, put: Callable) -> void:
	_label(to, what, INK)
	var bar: HSlider = HSlider.new()
	bar.max_value = main.settings.FULL
	bar.value = now
	bar.custom_minimum_size = Vector2(theme.default_font_size * 20.0, theme.default_font_size * 1.6)
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	to.add_child(bar)
	_heed(bar)
	var n: Label = _label(to, str(now), INK)
	bar.value_changed.connect(func(v: float) -> void:
		put.call(int(v))
		n.text = str(int(v))
		main.set_loud()
		main.sound.menu("move")
		main.settings.write())
	if _first == null:
		_first = bar


func _line(to: Container, action: String) -> void:
	var what: Label = _label(to, Keys.SAY[action] if Keys.SAY.has(action) else main.hero.moves.get_move(action)["title"])
	what.custom_minimum_size.x = theme.default_font_size * 5.4
	var pair: Array = []
	for kind: String in ["key", "pad"]:
		var b: Button = _button(to, "", _wait.bind(action, kind))
		b.custom_minimum_size.x = theme.default_font_size * 6.0
		b.disabled = kind == "pad" and Keys.walks(action)
		b.focus_mode = Control.FOCUS_NONE if b.disabled else Control.FOCUS_ALL
		b.add_theme_color_override("font_color", INK)
		pair.append(b)
	_cells[action] = pair


func _refresh() -> void:
	var names: Dictionary[String, String] = Keys.names()
	for a: String in _cells:
		_cells[a][0].text = names[a]
		_cells[a][1].text = "左摇杆" if Keys.walks(a) else Keys.say_pad(a)


## 换了一家的手柄。这页正开着，键名当场换过来；正等他按键就先不动，按完了自己会重写。
func renamed() -> void:
	if visible and waiting.is_empty():
		_refresh()


func _wait(action: String, kind: String) -> void:
	_refresh()
	waiting = [action, kind]
	_cells[action][int(kind == "pad")].text = "按一个键" if kind == "key" else "按手柄"
	_note.text = "Esc 不改了"


func _stop(say: String) -> void:
	waiting = []
	_note.text = say
	_refresh()


func _kept(say: String) -> void:
	_stop(say)
	main.sound.menu("press")
	main.hud.reword()
	main.settings.write()


## 正等他按键，指着别的格子不算。
func _open_to(_c: Control) -> bool:
	return waiting.is_empty()


## 等着的时候，他按的全归这儿，不传给菜单。
func _input(e: InputEvent) -> void:
	if not visible or waiting.is_empty():
		return
	var m: InputEventMouseButton = e as InputEventMouseButton
	if m != null and m.pressed:
		_stop(" ")                       # 点了别处：不改了，那一下照旧算数
		return
	var k: InputEventKey = e as InputEventKey
	var j: InputEventJoypadButton = e as InputEventJoypadButton
	var t: InputEventJoypadMotion = e as InputEventJoypadMotion
	if k != null:
		get_viewport().set_input_as_handled()
		if k.pressed and not k.echo:
			_took_key(k.physical_keycode if k.physical_keycode != 0 else k.keycode)
	elif j != null:
		get_viewport().set_input_as_handled()
		if j.pressed:
			_took_pad(["b", int(j.button_index)])
	elif t != null and absf(t.axis_value) > 0.6:
		get_viewport().set_input_as_handled()
		if Keys.TRIGGERS.has(t.axis):
			_took_pad(["a", int(t.axis)])


func _took_key(k: Key) -> void:
	if k == KEY_ESCAPE:
		back()
	elif waiting[1] == "pad":
		_note.text = "这一格是手柄的，按手柄上的键；Esc 不改了"
	elif not Keys.rebind(waiting[0], k):
		_note.text = "%s 留着有别的用，换一个；Esc 不改了" % Keys.say_key(k)
	else:
		_kept("记下了")


func _took_pad(at: Array) -> void:
	if at == ["b", int(JOY_BUTTON_START)]:
		back()
	elif waiting[1] == "key":
		_note.text = "这一格是键盘的，按键盘上的键；手柄 %s 不改了" % Keys.say_at(["b", JOY_BUTTON_START])
	elif not Keys.rebind_pad(waiting[0], at):
		_note.text = "这个键用不了，换一个；手柄 %s 不改了" % Keys.say_at(["b", JOY_BUTTON_START])
	else:
		_kept("记下了")
