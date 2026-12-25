extends Control
## Esc 菜单：不常用的都在这儿点，打球只要鼠标和空格。只管长什么样、点了哪个，要做什么由主场景说了算。

signal picked(what: String, value: int)

const PALE: Color = Color(0.86, 0.84, 0.78)
const DIM: Color = Color(0.58, 0.57, 0.53)
const WARM: Color = Color(0.93, 0.77, 0.48)

const HOW: Array = [
	["移鼠标", "瞄准。慢慢移就是细瞄"], ["按住左键", "往后拉，再往前推出去。中途松开就不打了"], ["按住右键", "移鼠标选打点，滚轮抬杆尾。轻点一下回正中"],
	["滚轮", "拉近、拉远"], ["空格", "瞄准时看俯视，球在滚时按住快放"], ["Esc", "菜单：重摆、两人轮打、摆球、声音、画质、退出"]]

## 每行：键、写什么、选项（空的就是一个大按钮）
const LINES: Array = [
	["back", "接着打", []],
	["rack", "重摆一局", []],
	["undo", "退回上一杆", []],
	["arrange", "随手摆球", []],
	["", "", []],
	["players", "几个人", ["自己练", "两人轮打"]],
	["guide", "参考线", ["短", "长", "关"]],
	["sound", "声音", ["关", "小", "中", "大"]],
	["quality", "画质", ["高", "中", "低", "最低"]],
	["window", "窗口", ["全屏", "窗口"]],
	["", "", []],
	["gauge", "量一下力气", []],
	["tune", "调手感", []],
	["leave", "退出", []],
]

var font: Font
var _box: PanelContainer
var _keys: Dictionary = {}                     # 键 → 一个按钮，或者一排按钮


func build(with_font: Font) -> void:
	font = with_font
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var look: Theme = Theme.new()
	look.default_font = font
	look.default_font_size = 22
	theme = look
	_box = PanelContainer.new()
	var back: StyleBoxFlat = _flat(Color(0.045, 0.047, 0.052, 0.95), 14)
	back.set_content_margin_all(34)
	back.border_color = Color(1, 1, 1, 0.07)
	back.set_border_width_all(1)
	_box.add_theme_stylebox_override("panel", back)
	add_child(_box)
	var two: HBoxContainer = HBoxContainer.new()
	two.add_theme_constant_override("separation", 54)
	_box.add_child(two)
	var list: VBoxContainer = VBoxContainer.new()
	list.add_theme_constant_override("separation", 8)
	list.custom_minimum_size.x = 470
	two.add_child(list)
	for line: Array in LINES:
		if line[0] == "":
			var gap: Control = Control.new()
			gap.custom_minimum_size.y = 10
			list.add_child(gap)
		elif line[2].is_empty():
			var b: Button = _button(line[1], HORIZONTAL_ALIGNMENT_LEFT)
			b.pressed.connect(func() -> void: picked.emit(line[0], 0))
			list.add_child(b)
			_keys[line[0]] = b
		else:
			var row: HBoxContainer = HBoxContainer.new()
			row.add_theme_constant_override("separation", 6)
			var name: Label = _label(line[1], 20, DIM)
			name.custom_minimum_size.x = 92
			row.add_child(name)
			var all: Array[Button] = []
			for k: int in line[2].size():
				var b: Button = _button(line[2][k], HORIZONTAL_ALIGNMENT_CENTER)
				b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				b.toggle_mode = true
				b.pressed.connect(func() -> void: picked.emit(line[0], k))
				row.add_child(b)
				all.append(b)
			list.add_child(row)
			_keys[line[0]] = all
	var side: VBoxContainer = VBoxContainer.new()
	side.add_theme_constant_override("separation", 6)
	two.add_child(side)
	side.add_child(_label("怎么打", 24, WARM))
	for h: Array in HOW:
		var gap: Control = Control.new()
		gap.custom_minimum_size.y = 8
		side.add_child(gap)
		side.add_child(_label(h[0], 21, PALE))
		var say: Label = _label(h[1], 18, DIM)
		say.custom_minimum_size.x = 380
		say.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
		side.add_child(say)
	_box.resized.connect(_middle)
	resized.connect(_middle)


## 按窗口高矮整个放大缩小，摆在正中
func _middle() -> void:
	var k: float = clampf(size.y / 1080.0, 0.5, 3.0)
	_box.scale = Vector2(k, k)
	_box.position = ((size - _box.size * k) * 0.5).round()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.01, 0.01, 0.012, 0.52))


func _flat(col: Color, round_by: int) -> StyleBoxFlat:
	var s: StyleBoxFlat = StyleBoxFlat.new()
	s.bg_color = col
	s.set_corner_radius_all(round_by)
	s.content_margin_left = 18
	s.content_margin_right = 18
	s.content_margin_top = 9
	s.content_margin_bottom = 10
	return s


func _label(text: String, px: int, col: Color) -> Label:
	var l: Label = Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", px)
	l.add_theme_color_override("font_color", col)
	return l


func _button(text: String, align: int) -> Button:
	var b: Button = Button.new()
	b.text = text
	b.alignment = align
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_stylebox_override("normal", _flat(Color(1, 1, 1, 0.045), 8))
	b.add_theme_stylebox_override("hover", _flat(Color(1, 1, 1, 0.11), 8))
	b.add_theme_stylebox_override("pressed", _flat(Color(0.93, 0.77, 0.48, 0.20), 8))
	b.add_theme_stylebox_override("hover_pressed", _flat(Color(0.93, 0.77, 0.48, 0.26), 8))
	b.add_theme_stylebox_override("disabled", _flat(Color(1, 1, 1, 0.02), 8))
	b.add_theme_color_override("font_color", PALE)
	b.add_theme_color_override("font_hover_color", Color(1.0, 0.97, 0.90))
	b.add_theme_color_override("font_pressed_color", WARM)
	b.add_theme_color_override("font_hover_pressed_color", WARM)
	b.add_theme_color_override("font_disabled_color", Color(0.36, 0.355, 0.34))
	return b


## on：每一排现在选的是第几个；off：现在点不了的（"guide 1" 指那一排的第 2 个）
func refresh(on: Dictionary, off: Array) -> void:
	for key: String in _keys:
		if _keys[key] is Button:
			_keys[key].disabled = off.has(key)
			continue
		for k: int in _keys[key].size():
			var b: Button = _keys[key][k]
			b.set_pressed_no_signal(int(on.get(key, -1)) == k)
			b.disabled = off.has("%s %d" % [key, k])
