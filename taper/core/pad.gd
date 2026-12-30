extends RefCounted
## 手上按了什么。每个物理帧 poll() 一次；游戏走完一格才清掉。
## 练功房慢放、停住的时候，游戏好几个物理帧才走一格，中间按的键不会丢。
## 自检里的假人不碰键盘：把 ghost 打开，按着什么写进 fake，按一下叫 press()。

const Keys: GDScript = preload("res://core/keys.gd")

## 按住 Ctrl 或者 Shift 再按空格，开着中文输入法的 Windows 当成切中英文、切全角半角：“按下”那一下不传给游戏，只传“抬起”，
## 按住 Ctrl 跑着就跳不起来。所以见了抬起、没见过按下，就补上这一下。我的世界有同样的毛病：mojira.dev/MC-306650。
const TAKEN: Array[Key] = [KEY_SPACE]
const SETTLE: int = 60               ## 切回来头一秒不补：那多半是在别处按下、到这儿才抬起来的

var pressed: Dictionary[String, bool] = {}       ## 这一格新按下的
var deaf: bool = false                           ## 先别听：黑场里按的都不算
var ghost: bool = false
var fake: Dictionary[String, bool] = {}
var lead: int = 0                                ## 换房间的黑场里替人走：-1 往左、1 往右，刚才在跑就接着跑
var _ran: bool = false
var _side: int = 0
var _down: Dictionary[Key, bool] = {}            # TAKEN 里的键，见它按下了、还没抬起来
var _here: int = 0                               # 窗口在跟前多少格了


func poll() -> void:
	_here += 1
	if ghost:
		return
	for a: String in Keys.actions():
		if Input.is_action_just_pressed(a):
			pressed[a] = true


## 键盘来了一下。按下的那一下被系统拿走了，就补上，返回 true。
func heard(e: InputEventKey) -> bool:
	var k: Key = e.physical_keycode
	if not k in TAKEN:
		return false
	var seen: bool = _down.get(k, false)
	_down[k] = e.pressed
	if ghost or seen or (e.pressed and not e.echo) or _here < SETTLE:
		return false
	var lost: bool = false
	for a: String in Keys.actions():
		if InputMap.event_is_action(e, a):
			pressed[a] = true
			lost = true
	return lost


## 他刚切回这个窗口：手上按着的键，不知道是什么时候按下的。
func forget() -> void:
	_here = 0
	_down.clear()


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
