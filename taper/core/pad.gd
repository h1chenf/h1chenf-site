extends RefCounted
## 手上按了什么。每个物理帧 poll() 一次；游戏走完一格才清掉。
## 练功房慢放、停住的时候，游戏好几个物理帧才走一格，中间按的键不会丢。
## 自检里的假人不碰键盘：把 ghost 打开，按着什么写进 fake，按一下叫 press()。

const Keys: GDScript = preload("res://core/keys.gd")

var pressed: Dictionary[String, bool] = {}       ## 这一格新按下的
var deaf: bool = false                           ## 先别听：黑场里按的都不算
var ghost: bool = false
var fake: Dictionary[String, bool] = {}
var lead: int = 0                                ## 换房间的黑场里替人走：-1 往左、1 往右，刚才在跑就接着跑
var _ran: bool = false
var _side: int = 0


func poll() -> void:
	if ghost:
		return
	for a: String in Keys.actions():
		if Input.is_action_just_pressed(a):
			pressed[a] = true


func clear() -> void:
	pressed.clear()


func press(action: String) -> void:
	pressed[action] = true


func hit(action: String) -> bool:
	return pressed.has(action) and not deaf


func held(action: String) -> bool:
	if deaf:
		return lead != 0 and action == "run" and _ran
	return fake.get(action, false) if ghost else Input.is_action_pressed(action)


## 接过来，他按什么都先不听。dir = 替他往哪边走，0 = 站着。
func take(dir: int = 0, run: bool = false) -> void:
	deaf = true
	lead = dir
	_ran = run


func give_back() -> void:
	deaf = false
	lead = 0


## 按着哪边：-1、0、1。两边都按着听后按的：换方向时两根手指总有一小段是叠着的。
func side() -> int:
	if deaf:
		return lead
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
