extends PanelContainer
## 调手感面板（F2）：拉滑条，当场生效，自动存着。能恢复默认，能把数值复制出来发给别人。

const Feel: GDScript = preload("res://billiards/play/feel.gd")

signal changed

var feel: RefCounted
var font: Font
var _rows: Dictionary = {}
var _note: Label


func build(f: RefCounted, with_font: Font) -> void:
	feel = f
	font = with_font
	var box: StyleBoxFlat = StyleBoxFlat.new()
	box.bg_color = Color(0.055, 0.056, 0.062, 0.94)
	box.border_color = Color(0.34, 0.31, 0.26, 0.8)
	box.set_border_width_all(1)
	box.set_content_margin_all(22)
	add_theme_stylebox_override("panel", box)
	var look: Theme = Theme.new()
	look.default_font = font
	look.default_font_size = 19
	look.set_color("font_color", "Label", Color(0.80, 0.78, 0.72))
	theme = look
	var list: VBoxContainer = VBoxContainer.new()
	list.add_theme_constant_override("separation", 7)
	add_child(list)
	list.add_child(_label("调手感    改了当场生效，自动存着    Esc 关上", 21, Color(0.90, 0.86, 0.76)))
	for row: Array in Feel.ROWS:
		var line: HBoxContainer = HBoxContainer.new()
		line.add_theme_constant_override("separation", 14)
		var name: Label = _label(row[1], 19, Color(0.82, 0.80, 0.74))
		name.custom_minimum_size.x = 112
		line.add_child(name)
		var bar: HSlider = HSlider.new()
		bar.min_value = row[2]
		bar.max_value = row[3]
		bar.step = row[4]
		bar.custom_minimum_size = Vector2(240, 26)
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		bar.focus_mode = Control.FOCUS_NONE
		line.add_child(bar)
		var num: Label = _label("", 19, Color(0.90, 0.78, 0.52))
		num.custom_minimum_size.x = 84
		line.add_child(num)
		line.add_child(_label(row[5], 16, Color(0.56, 0.55, 0.52)))
		list.add_child(line)
		_rows[row[0]] = [bar, num]
		bar.value_changed.connect(_slid.bind(row[0]))
	var foot: HBoxContainer = HBoxContainer.new()
	foot.add_theme_constant_override("separation", 14)
	foot.add_child(_button("恢复默认", _on_reset))
	foot.add_child(_button("复制数值", _on_copy))
	_note = _label("", 17, Color(0.62, 0.60, 0.55))
	foot.add_child(_note)
	list.add_child(foot)
	refresh()


func _label(text: String, size: int, col: Color) -> Label:
	var l: Label = Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	return l


func _button(text: String, call: Callable) -> Button:
	var b: Button = Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(call)
	for state: String in ["normal", "hover", "pressed"]:
		var s: StyleBoxFlat = StyleBoxFlat.new()
		s.bg_color = {"normal": Color(0.12, 0.12, 0.125), "hover": Color(0.19, 0.18, 0.17), "pressed": Color(0.26, 0.23, 0.18)}[state]
		s.set_content_margin_all(8)
		s.content_margin_left = 18
		s.content_margin_right = 18
		b.add_theme_stylebox_override(state, s)
	return b


func refresh() -> void:
	for key: String in _rows:
		var bar: HSlider = _rows[key][0]
		bar.set_value_no_signal(feel.v[key])
		_write(key)
	_note.text = ""


func _write(key: String) -> void:
	var x: float = feel.v[key]
	var num: Label = _rows[key][1]
	match key:
		"gain": num.text = "%.2f" % (x / 0.0001)
		"look": num.text = "%.2f" % (x / 0.001)
		"rail_model": num.text = "Stronge" if x > 0.5 else "Mathavan"
		"roll": num.text = "%.4f" % x
		_: num.text = "%.2f" % x if key != "ball_bounce" else "%.3f" % x


func _slid(x: float, key: String) -> void:
	feel.v[key] = x
	_write(key)
	feel.save()
	changed.emit()


func _on_reset() -> void:
	feel.reset()
	feel.save()
	refresh()
	_note.text = "都改回默认了"
	changed.emit()


func _on_copy() -> void:
	DisplayServer.clipboard_set(feel.as_text())
	_note.text = "复制好了，直接粘贴就行"
