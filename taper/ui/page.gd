extends "res://ui/pen.gd"
## 一整页菜单的底子：标题（title.gd）、停住（pause.gd）、设置（options.gd）都从它长出来。开着的时候游戏停着，见 main.gd 的 halted()。
## 每次打开重新搭：窗口拖大拖小了，字要跟着变。鼠标点，或者方向键选、回车定，手柄也行；Esc、手柄 B 退回去。

var main: Node3D
var _first: Control                  ## 打开时选中哪个


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false


func open() -> void:
	_build()
	visible = true
	if _first != null:
		_first.grab_focus()


func close() -> void:
	visible = false


## 按 Esc、手柄 B：退一层。
func back() -> void:
	close()


func _build() -> void:
	pass


## 清空，铺一层暗底，中间放一列，返回那一列。
func _sheet(dark: float, gap: int) -> VBoxContainer:
	for c: Node in get_children():
		remove_child(c)
		c.queue_free()
	theme = _look(main.hud.least(24))
	var dim: ColorRect = ColorRect.new()
	dim.color = Color(PLATE, dark)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var mid: CenterContainer = CenterContainer.new()
	mid.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(mid)
	return _box(mid, VBoxContainer.new(), gap)


## 会清掉东西的，先问一句。问话占的那一行一直留着，点了以后别的按钮不挪地方，连点两下、想点退出都不会误点成确定。
## 返回一个 func(words, act)：叫它就问出来，点了确定才做 act。
func _ask(col: Container, yes: String) -> Callable:
	var line: HBoxContainer = _box(col, HBoxContainer.new(), 14)
	var words: Label = _label(line, " ", PAPER)
	var todo: Array[Callable] = [Callable()]
	var from: Array[Control] = [null]
	var sure: Button = _button(line, yes, func() -> void: todo[0].call())
	var no: Button = _button(line, "算了", Callable())
	var show_it: Callable = func(on: bool) -> void:
		line.modulate.a = float(on)
		for b: Button in [sure, no]:
			b.disabled = not on
			b.focus_mode = Control.FOCUS_ALL if on else Control.FOCUS_NONE
	show_it.call(false)
	no.pressed.connect(func() -> void:
		show_it.call(false)
		(from[0] if is_instance_valid(from[0]) else _first).grab_focus())
	return func(say: String, act: Callable) -> void:
		words.text = say
		todo[0] = act
		from[0] = get_viewport().gui_get_focus_owner()
		show_it.call(true)
		no.grab_focus()                  # 拿键盘、手柄选的，再按一下是算了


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
