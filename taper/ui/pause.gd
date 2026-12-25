extends "res://ui/pen.gd"
## 按 Esc 停住：接着玩，或者退出。鼠标点，或者方向键选、回车定，手柄也行。

var _first: Button


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var dim: ColorRect = ColorRect.new()
	dim.color = Color(PLATE, 0.6)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var mid: CenterContainer = CenterContainer.new()
	mid.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(mid)
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 20)
	mid.add_child(col)
	_first = _button(col, "接着玩（Esc）", close)
	_button(col, "退出", get_tree().quit)


func _button(to: Container, s: String, act: Callable) -> Button:
	var b: Button = Button.new()
	b.text = s
	b.add_theme_font_override("font", font())
	b.add_theme_font_size_override("font_size", 34)
	for state: String in ["normal", "hover", "pressed", "focus"]:
		var box: StyleBoxFlat = StyleBoxFlat.new()
		box.bg_color = Color(1, 1, 1, 0.14 if state == "hover" else 0.05)
		box.set_content_margin_all(18.0)
		if state == "focus":
			box.draw_center = false
			box.set_border_width_all(2)
			box.border_color = PAPER
		b.add_theme_stylebox_override(state, box)
	b.pressed.connect(act)
	to.add_child(b)
	return b


func open() -> void:
	visible = true
	_first.grab_focus()


func close() -> void:
	visible = false
