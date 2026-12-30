extends "res://ui/pen.gd"
## 按 Esc 停住：接着玩、重来、换一间、退出；底下是要用户定的两样，镜头的开关和每招顺不顺手，点一下就当场生效、当场记下。
## 中间还有一排是看血条的：不用真死那么多次，点一下就是死过那么多次的样子。
## 鼠标点，或者方向键选、回车定，手柄也行。

const NAMES: Dictionary[String, String] = {"crane": "打濡墨鹤", "tailor": "打裁缝", "grey": "木桩和台子"}

var main: Node3D
var _first: Button
var _note: Label
var _rows: Array[Dictionary] = []    # 每一排开关：{now: 问现在是哪个, buttons}


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false


## 每次打开重新搭：窗口拖大拖小了，字要跟着变。
func _build() -> void:
	for c: Node in get_children():
		remove_child(c)
		c.queue_free()
	_rows.clear()
	theme = _look(main.hud.least(24))
	var dim: ColorRect = ColorRect.new()
	dim.color = Color(PLATE, 0.86)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var mid: CenterContainer = CenterContainer.new()
	mid.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(mid)
	var col: VBoxContainer = _box(mid, VBoxContainer.new(), 16)
	var top: HBoxContainer = _box(col, HBoxContainer.new(), 14)
	_first = _button(top, "接着玩（Esc）", close)
	_button(top, "重来（Z）", func() -> void:
		main.again()
		close())
	_button(top, "按键说明（F2）", func() -> void:
		main.hud.help = not main.hud.help
		close())
	for id: String in main.ROOMS:
		if id != main.room_id:
			_button(top, "去" + NAMES[id], func() -> void:
				main.enter_room(id)
				close())
	if main.room.kept:
		_start_over(top, col)
	else:
		_button(top, "走第一章" if main.save.fresh() else "接着走第一章", func() -> void:
			main.carry_on()
			close())
	_button(top, "退出", get_tree().quit)
	_label(col, "镜头：点掉不想要的，回去打几下比比看", PAPER)
	var cams: GridContainer = _grid(col, 4)
	for k: String in main.cam.on:
		_label(cams, main.picks.say_cam(k))
		_row(cams, ["要", "不要"], func() -> int: return 0 if main.cam.on[k] else 1,
			func(i: int) -> void: main.cam.on[k] = i == 0)
	var blood: HBoxContainer = _box(col, HBoxContainer.new(), 14)
	_label(blood, "壳：当他死过几次，血、伤害、架刀跟着换", PAPER)
	var steps: Array = main.hero.Nums.SHELL.map(func(row: Dictionary) -> int: return row["from"])
	_row(blood, main.hero.Nums.SHELL.map(func(row: Dictionary) -> String: return "%d 次 %s" % [row["from"], row["name"]]), func() -> int: return steps.rfind_custom(func(n: int) -> bool: return main.deaths >= n),
		func(i: int) -> void: main.set_deaths(steps[i]))
	_label(col, "招式：打着顺不顺手", PAPER)
	var moves: GridContainer = _grid(col, 4)
	var keys: Dictionary[String, String] = main.hud.Keys.names()
	for id: String in main.hero.moves.known():
		var how: String = main.hero.moves.HOW[id].format(keys) if main.hero.moves.HOW.has(id) else keys[id]
		if id in main.hero.moves.SLASH:
			how += "，轮着出"
		_label(moves, "%s（%s）" % [main.hero.moves.get_move(id)["title"], how])
		_row(moves, main.picks.SAY, func() -> int: return main.picks.SAY.find(main.picks.moves.get(id, "")),
			func(i: int) -> void: main.picks.moves[id] = main.picks.SAY[i])
	_note = _label(col, "")
	_refresh()


## 会清掉进度，先问一句。问话占的那一行一直留着，点了以后别的按钮不挪地方，连点两下、想点退出都不会误点成确定。
func _start_over(to: Container, col: Container) -> void:
	var ask: HBoxContainer = _box(col, HBoxContainer.new(), 14)
	_label(ask, "从头走，点过的灯和进度都会清掉", PAPER)
	var sure: Button = _button(ask, "清掉，从头走", func() -> void:
		main.start_over()
		close())
	var no: Button = _button(ask, "算了", Callable())
	var show_it: Callable = func(on: bool) -> void:
		ask.modulate.a = float(on)
		for b: Button in [sure, no]:
			b.disabled = not on
			b.focus_mode = Control.FOCUS_ALL if on else Control.FOCUS_NONE
	show_it.call(false)
	no.pressed.connect(func() -> void:
		show_it.call(false)
		_first.grab_focus())
	_button(to, "从头走第一章", func() -> void:
		show_it.call(true)
		no.grab_focus())             # 拿键盘、手柄选的，再按一下是算了


func _look(px: int) -> Theme:
	var t: Theme = Theme.new()
	t.default_font = font()
	t.default_font_size = px
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "focus"]:
		var b: StyleBoxFlat = StyleBoxFlat.new()
		b.bg_color = PAPER if "pressed" in state else Color(1, 1, 1, 0.14 if state == "hover" else 0.05)
		b.content_margin_left = px * 0.6
		b.content_margin_right = px * 0.6
		b.content_margin_top = 2.0
		b.content_margin_bottom = 2.0
		if state == "focus":
			b.draw_center = false
			b.set_border_width_all(2)
			b.border_color = PAPER
		t.set_stylebox(state, "Button", b)
	for c: String in ["font_color", "font_hover_color", "font_focus_color"]:
		t.set_color(c, "Button", PAPER)
	for c: String in ["font_pressed_color", "font_hover_pressed_color"]:
		t.set_color(c, "Button", Color(0.06, 0.065, 0.075))
	return t


func _box(to: Container, b: BoxContainer, gap: int) -> BoxContainer:
	b.add_theme_constant_override("separation", gap)
	to.add_child(b)
	return b


func _grid(to: Container, columns: int) -> GridContainer:
	var g: GridContainer = GridContainer.new()
	g.columns = columns
	g.add_theme_constant_override("h_separation", 26)
	g.add_theme_constant_override("v_separation", 6)
	to.add_child(g)
	return g


func _label(to: Container, s: String, c: Color = DIM) -> Label:
	var l: Label = Label.new()
	l.text = s
	l.add_theme_color_override("font_color", c)
	to.add_child(l)
	return l


func _button(to: Container, s: String, act: Callable) -> Button:
	var b: Button = Button.new()
	b.text = s
	if act.is_valid():
		b.pressed.connect(act)
	to.add_child(b)
	return b


## 一排里只能选一个。now 问现在选的是第几个（-1 = 还没选），pick 点了第几个。
func _row(to: Container, choices: PackedStringArray, now: Callable, pick: Callable) -> void:
	var line: HBoxContainer = _box(to, HBoxContainer.new(), 6)
	var all: Array[Button] = []
	for i: int in choices.size():
		var b: Button = _button(line, choices[i], func() -> void:
			pick.call(i)
			main.picks.save()
			_refresh())
		b.toggle_mode = true
		all.append(b)
	_rows.append({"now": now, "buttons": all})


func _refresh() -> void:
	for r: Dictionary in _rows:
		var now: int = r["now"].call()
		for i: int in r["buttons"].size():
			r["buttons"][i].set_pressed_no_signal(i == now)
	_note.text = "点了就记下来，写在 %s" % main.picks.where if main.picks.where != "" else "点了就当场记下来，不用另外告诉我。"


func open() -> void:
	_build()
	visible = true
	_first.grab_focus()


func close() -> void:
	visible = false
