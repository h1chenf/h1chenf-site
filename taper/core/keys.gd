extends RefCounted
## 按键表。键位照旧试玩版，手柄也在这里。别处只认动作名，不认键。
##
## 每行：动作名、键盘键、手柄按钮、手柄轴（轴号和方向，没有就空着）。

const TABLE: Array[Array] = [
	["left", [KEY_A, KEY_LEFT], [], [JOY_AXIS_LEFT_X, -1.0]],
	["right", [KEY_D, KEY_RIGHT], [], [JOY_AXIS_LEFT_X, 1.0]],
	["up", [KEY_W, KEY_UP], [], [JOY_AXIS_LEFT_Y, -1.0]],
	["down", [KEY_S, KEY_DOWN], [], [JOY_AXIS_LEFT_Y, 1.0]],
	["run", [KEY_CTRL, KEY_C], [], [JOY_AXIS_TRIGGER_RIGHT, 1.0]],
	["jump", [KEY_SPACE], [JOY_BUTTON_A], []],
	["attack", [KEY_J, KEY_X], [JOY_BUTTON_X], []],
	["dodge", [KEY_K, KEY_SHIFT], [JOY_BUTTON_B], []],
	["parry", [KEY_L, KEY_Q], [JOY_BUTTON_RIGHT_SHOULDER], []],
	["chansi", [KEY_U], [JOY_BUTTON_Y], []],
	["fanyao", [KEY_I], [JOY_BUTTON_LEFT_SHOULDER], []],
	["chuanzhen", [KEY_O], [JOY_BUTTON_DPAD_UP], []],
	["huifeng", [KEY_H], [JOY_BUTTON_DPAD_RIGHT], []],
	["liebei", [KEY_N], [JOY_BUTTON_DPAD_DOWN], []],
	["yishan", [KEY_M], [JOY_BUTTON_DPAD_LEFT], []],
	["feisuo", [KEY_Y], [], []],
	["huizhen", [KEY_P], [], []],
	["look_1", [KEY_1], [], []],           # 送行驿门口那条街：换画法
	["look_2", [KEY_2], [], []],
	["look_3", [KEY_3], [], []],
]


static func actions() -> PackedStringArray:
	var out: PackedStringArray = []
	for row: Array in TABLE:
		out.append(row[0])
	return out


## 动作名 → 键盘上哪个键，写在屏幕上给人看的。
static func names() -> Dictionary[String, String]:
	var out: Dictionary[String, String] = {}
	for row: Array in TABLE:
		out[row[0]] = "空格" if row[1][0] == KEY_SPACE else OS.get_keycode_string(row[1][0])
	return out


static func install() -> void:
	for row: Array in TABLE:
		add(row[0], row[1], row[2], row[3])


static func add(action: String, keys: Array, buttons: Array = [], axis: Array = []) -> void:
	if InputMap.has_action(action):
		InputMap.erase_action(action)
	InputMap.add_action(action, 0.45)
	for k: Key in keys:
		var e: InputEventKey = InputEventKey.new()
		e.physical_keycode = k
		InputMap.action_add_event(action, e)
	for b: JoyButton in buttons:
		var j: InputEventJoypadButton = InputEventJoypadButton.new()
		j.button_index = b
		j.device = -1
		InputMap.action_add_event(action, j)
	if not axis.is_empty():
		var m: InputEventJoypadMotion = InputEventJoypadMotion.new()
		m.axis = axis[0]
		m.axis_value = axis[1]
		m.device = -1
		InputMap.action_add_event(action, m)
