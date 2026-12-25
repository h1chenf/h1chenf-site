extends Node2D
## 选档页（12-24）：黑底白字三行，一行一个存档。打开游戏先到这里，游戏里按 Esc 也回到这里。
##   ↑ ↓ 选，J / 回车 / 空格 进去，Delete 按两次删掉。手柄：上下选，A 进，Y 按两次删。
## 只管画和按键；选好了发 picked，由 main.gd 接着走。

signal picked(slot: int)

const Save = preload("res://save/save_system.gd")
const Lamps = preload("res://lamp/lamps.gd")
const NUM: Array[String] = ["一", "二", "三"]
const ON: Color = Color(0.90, 0.89, 0.86)
const OFF: Color = Color(0.42, 0.42, 0.41)
const TOP: float = 128.0
const STEP: float = 38.0

var font: Font
var cur: int = 0
var ask: int = -1                            # 哪一行正等着按第二次 Delete
var _seen: Array[Dictionary] = []


func open(at: int) -> void:
	cur = clampi(at, 0, Save.SLOTS - 1)
	ask = -1
	visible = true
	_look()


func _look() -> void:
	_seen.clear()
	for i: int in range(Save.SLOTS):
		_seen.append(Save.peek(i))
	queue_redraw()


## 这一行写什么。
func text_of(i: int) -> String:
	var s: Dictionary = _seen[i]
	if ask == i:
		return "再按一次 Delete 就删掉，按别的键算了"
	if int(s["state"]) == Save.EMPTY:
		return "空"
	if int(s["state"]) == Save.BROKEN:
		return "这个档读不出来了，要先删掉才能用"
	var d: Dictionary = s["data"]
	var n: int = int(d["deaths"])
	return "%s    点亮 %d 盏灯    %s" % [Lamps.title(str(d["lamp"])), (d["lit"] as Array).size(), "一次没碎" if n == 0 else "碎过 %d 次" % n]


## 收一个按键。返回 true = 用掉了。
func key(e: InputEvent) -> bool:
	var k: InputEventKey = e as InputEventKey
	var jb: InputEventJoypadButton = e as InputEventJoypadButton
	var code: int = KEY_NONE
	if k != null and k.pressed and not k.echo:
		code = k.physical_keycode
	elif jb != null and jb.pressed:
		code = {JOY_BUTTON_DPAD_UP: KEY_UP, JOY_BUTTON_DPAD_DOWN: KEY_DOWN, JOY_BUTTON_A: KEY_ENTER, JOY_BUTTON_Y: KEY_DELETE}.get(jb.button_index, KEY_NONE)
	if code == KEY_NONE:
		return false
	var asked: int = ask
	ask = -1
	match code:
		KEY_UP, KEY_W:
			cur = posmod(cur - 1, Save.SLOTS)
		KEY_DOWN, KEY_S:
			cur = posmod(cur + 1, Save.SLOTS)
		KEY_DELETE:
			if asked == cur:
				Save.erase(cur)
				_look()
			elif int(_seen[cur]["state"]) != Save.EMPTY:
				ask = cur
		KEY_ENTER, KEY_KP_ENTER, KEY_J, KEY_SPACE:
			if asked < 0 and int(_seen[cur]["state"]) != Save.BROKEN:
				visible = false
				picked.emit(cur)
	queue_redraw()
	return true


func _draw() -> void:
	draw_rect(Rect2(0, 0, 640, 360), Color.BLACK)
	for i: int in range(_seen.size()):
		var y: float = TOP + STEP * float(i)
		var c: Color = ON if i == cur else OFF
		if i == cur:
			draw_rect(Rect2(178, y - 7, 3, 3), ON)
		draw_string(font, Vector2(192, y), NUM[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 12, c)
		draw_string(font, Vector2(222, y), text_of(i), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, c)
	draw_string(font, Vector2(0, 338), "↑ ↓ 选    J 进去    Delete 删掉", HORIZONTAL_ALIGNMENT_CENTER, 640, 12, OFF)
