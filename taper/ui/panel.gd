extends "res://ui/pen.gd"
## “你挑哪个”：三件事都在这一页定。鼠标点，或者方向键选、回车定，手柄也行。开着的时候游戏停住。

signal closed

var main: Node3D
var _box: PanelContainer
var _rows: Array[Dictionary] = []            # {what, kind, buttons}
var _note: Label
var _first: Button


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var t: Theme = Theme.new()
	t.default_font = font()
	t.default_font_size = 23
	t.set_color("font_color", "Label", PAPER)
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "focus", "disabled"]:
		var b: StyleBoxFlat = StyleBoxFlat.new()
		b.content_margin_left = 16.0
		b.content_margin_right = 16.0
		b.content_margin_top = 3.0
		b.content_margin_bottom = 3.0
		b.bg_color = Color(1, 1, 1, 0.05)
		if state in ["pressed", "hover_pressed"]:
			b.bg_color = PAPER
		elif state == "hover":
			b.bg_color = Color(1, 1, 1, 0.14)
		elif state == "focus":
			b.draw_center = false
			b.set_border_width_all(2)
			b.border_color = PAPER
		t.set_stylebox(state, "Button", b)
	t.set_color("font_color", "Button", DIM)
	t.set_color("font_hover_color", "Button", PAPER)
	t.set_color("font_focus_color", "Button", PAPER)
	t.set_color("font_disabled_color", "Button", Color(DIM, 0.45))
	for c: String in ["font_pressed_color", "font_hover_pressed_color"]:
		t.set_color(c, "Button", Color(0.06, 0.065, 0.075))
	theme = t
	_box = PanelContainer.new()
	var plate: StyleBoxFlat = StyleBoxFlat.new()
	plate.bg_color = Color(0.05, 0.055, 0.065, 0.94)
	plate.set_content_margin_all(36.0)
	_box.add_theme_stylebox_override("panel", plate)
	var mid: CenterContainer = CenterContainer.new()
	mid.set_anchors_preset(Control.PRESET_FULL_RECT)
	mid.add_child(_box)
	add_child(mid)
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 14)
	_box.add_child(col)
	col.add_child(_label("你挑哪个", 34))
	col.add_child(_label("点了就当场换上，也当场记下来。拿不准就点“先不定”。", 21, DIM))
	var top: GridContainer = _grid(2)
	col.add_child(top)
	var sizes: PackedStringArray = []
	for s: Dictionary in main.cam.SIZES:
		sizes.append(s.name)
	_row(top, main.SIZE_ROW, "size", sizes)
	_row(top, main.EVERY_ROW, "every", ["每一格都动", "隔一格动一次"])
	var two: GridContainer = _grid(4)
	two.add_theme_constant_override("h_separation", 26)
	col.add_child(two)
	for id: String in main.hero.moves.judged():
		_row(two, main.hero.moves.title(id), id, ["旧版", "新版"], main.hero.moves.how(id))
	_note = _label("", 19, DIM)
	col.add_child(_note)
	var end: HBoxContainer = HBoxContainer.new()
	end.add_theme_constant_override("separation", 18)
	col.add_child(end)
	_first = _button("接着玩（Esc）")
	_first.pressed.connect(close)
	end.add_child(_first)
	var out: Button = _button("退出")
	out.pressed.connect(func() -> void: get_tree().quit())
	end.add_child(out)


func _grid(columns: int) -> GridContainer:
	var g: GridContainer = GridContainer.new()
	g.columns = columns
	g.add_theme_constant_override("h_separation", 24)
	g.add_theme_constant_override("v_separation", 7)
	return g


func _label(s: String, px: int, c: Color = PAPER) -> Label:
	var l: Label = Label.new()
	l.text = s
	l.add_theme_font_size_override("font_size", px)
	l.add_theme_color_override("font_color", c)
	return l


func _button(s: String) -> Button:
	var b: Button = Button.new()
	b.text = s
	return b


func _row(to: GridContainer, what: String, kind: String, choices: PackedStringArray, how: String = "") -> void:
	to.add_child(_label(what if how == "" else "%s（%s）" % [what, how], 23))
	var line: HBoxContainer = HBoxContainer.new()
	line.add_theme_constant_override("separation", 6)
	to.add_child(line)
	var bs: Array[Button] = []
	for i: int in choices.size() + 1:
		var b: Button = _button("先不定" if i == choices.size() else choices[i])
		b.toggle_mode = true
		b.pressed.connect(_chose.bind(what, kind, i, "先不定" if i == choices.size() else choices[i]))
		line.add_child(b)
		bs.append(b)
	_rows.append({"what": what, "kind": kind, "buttons": bs})


func _chose(what: String, kind: String, i: int, choice: String) -> void:
	main.picks.pick(what, choice)
	if choice != "先不定":
		main.apply_choice(kind, i)
	refresh()


func refresh() -> void:
	var done: int = 0
	for r: Dictionary in _rows:
		var now: String = main.picks.d.get(r["what"], "")
		done += int(now != "" and now != "先不定")
		for b: Button in r["buttons"]:
			b.set_pressed_no_signal(b.text == now)
	_note.text = "挑好了 %d 样，一共 %d 样。" % [done, _rows.size()]
	if main.picks.where != "":
		_note.text += "都写在：%s" % main.picks.where


func open() -> void:
	visible = true
	refresh()
	_first.grab_focus()


func close() -> void:
	visible = false
	closed.emit()
