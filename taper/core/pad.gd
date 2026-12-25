extends RefCounted
## 手上按了什么。每个物理帧 poll() 一次；游戏走完一格才清掉。
## 练功房慢放、停住的时候，游戏好几个物理帧才走一格，中间按的键不会丢。

const Keys: GDScript = preload("res://core/keys.gd")

var pressed: Dictionary[String, bool] = {}       ## 这一格新按下的
var _side: int = 0


func poll() -> void:
	for a: String in Keys.actions():
		if Input.is_action_just_pressed(a):
			pressed[a] = true


func clear() -> void:
	pressed.clear()


func hit(action: String) -> bool:
	return pressed.has(action)


func held(action: String) -> bool:
	return Input.is_action_pressed(action)


## 按着哪边：-1、0、1。两边都按着听后按的：换方向时两根手指总有一小段是叠着的。
func side() -> int:
	var l: bool = held("left")
	var r: bool = held("right")
	if l and r:
		if pressed.has("left"):
			_side = -1
		elif pressed.has("right"):
			_side = 1
		return _side
	_side = int(r) - int(l)
	return _side
