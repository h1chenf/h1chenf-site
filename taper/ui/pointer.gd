extends Node
## 鼠标指针：一根针，针尖是点的那一下，tools/taper/menu/needle.py 画的。
## 玩的时候一直收着，画面上只有画面。开着菜单，他动了鼠标才出来，拿键盘、手柄一按又收起来；地图那页没有能点的，也不出来。
## 收着的时候，鼠标搁在哪儿都不算，亮着的只有选中的那一个；出来了，指着哪个就选中哪个（ui/page.gd 的 _heed）。

const NEEDLE: Texture2D = preload("res://ui/menu/needle.png")
const TIP: float = 6.0 / 128.0       ## 针尖在图上哪儿，横竖一样
const BIG: float = 40.0              ## 屏幕不缩放的时候多大，单位是屏幕上的点。屏幕缩放开到一倍半，跟着大一半
const STIR: float = 12.0             ## 一口气挪了这么远才算他动了鼠标：敲键盘桌子一震，鼠标自己会抖一两个点
const CALM: float = 40.0             ## 抖的那一点，一秒忘掉多少
const HUSH: float = 0.6              ## 窗口刚开、刚换了大小或地方，这么几秒里不算他动了鼠标：鼠标没动，Windows 也说它挪了一大截

var main: Node3D
var out: bool = true                 ## 看得见
var _moved: float = 0.0
var _box: Rect2i                     # 窗口在哪、多大
var _hush: float = HUSH


func _ready() -> void:
	if DisplayServer.has_feature(DisplayServer.FEATURE_CUSTOM_CURSOR_SHAPE):
		var side: int = roundi(BIG * clampf(DisplayServer.screen_get_dpi() / 96.0, 1.0, 3.0))
		var one: Image = NEEDLE.get_image()
		one.resize(side, side, Image.INTERPOLATE_LANCZOS)
		Input.set_custom_mouse_cursor(one, Input.CURSOR_ARROW, Vector2.ONE * roundf(TIP * side))
	_put(false)


## 这会儿有没有东西可点。
func _useful() -> bool:
	return main.pause.visible or main.options.visible or (main.title.visible and main.title.going < 0)


func _process(delta: float) -> void:
	var box: Rect2i = Rect2i(get_window().position, get_window().size)
	_hush = HUSH if box != _box else maxf(0.0, _hush - delta)
	_box = box
	_moved = maxf(0.0, _moved - CALM * delta)
	if out and not _useful():
		_put(false)


func _input(e: InputEvent) -> void:
	if e is InputEventMouse:
		if out or not _useful():
			return
		var move: InputEventMouseMotion = e as InputEventMouseMotion
		if move != null:
			_moved += move.relative.length() if _hush == 0.0 else 0.0
			if _moved > STIR:
				_show(e)
		elif e.is_pressed():                 # 看不见的时候点的那一下不算，先让他看见指着哪儿
			_show(e)
			get_viewport().set_input_as_handled()
	elif out and e.is_pressed():
		_put(false)


## 出来，它正指着的那个当场就算。
func _show(e: InputEventMouse) -> void:
	_put(true)
	var here: InputEventMouseMotion = InputEventMouseMotion.new()
	here.position = e.position
	here.global_position = e.global_position
	get_viewport().push_input(here, true)


func _put(on: bool) -> void:
	out = on
	_moved = 0.0
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if on else Input.MOUSE_MODE_HIDDEN
	for page: Control in [main.title, main.pause, main.options]:
		page.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_INHERITED if on else Control.MOUSE_BEHAVIOR_DISABLED
