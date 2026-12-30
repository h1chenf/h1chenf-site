extends RefCounted
## 按键表。键位照旧试玩版，手柄也在这里。别处只认动作名，不认键。
##
## 每行：动作名、键盘键、手柄按钮、手柄轴（轴号和方向，没有就空着）。
## TABLE 是原来的样子。他在设置里改过的在 now 里，只有跟 TABLE 不一样的才存（core/settings.gd）。
## 手柄上的一个键写成 ["b", 按钮号] 或者 ["a", 轴号]，后一种只有左右扳机。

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
	["use", [KEY_E], [JOY_BUTTON_BACK], []],
	["map", [KEY_T], [], [JOY_AXIS_TRIGGER_LEFT, 1.0]],
	["chansi", [KEY_U], [JOY_BUTTON_Y], []],
	["fanyao", [KEY_I], [JOY_BUTTON_LEFT_SHOULDER], []],
	["chuanzhen", [KEY_O], [JOY_BUTTON_DPAD_UP], []],
	["huifeng", [KEY_H], [JOY_BUTTON_DPAD_RIGHT], []],
	["liebei", [KEY_N], [JOY_BUTTON_DPAD_DOWN], []],
	["yishan", [KEY_M], [JOY_BUTTON_DPAD_LEFT], []],
	["feisuo", [KEY_Y], [], []],
	["huizhen", [KEY_P], [], []],
]


## 招式以外的动作怎么叫。招式的名字在招式表里。
const SAY: Dictionary[String, String] = {"left": "往左", "right": "往右", "up": "上", "down": "下", "run": "跑", "jump": "跳", "attack": "砍", "dodge": "闪", "parry": "架刀", "use": "点灯、歇脚", "map": "看地图"}
## 留着有别的用，不能改成动作的（main.gd、练功房）。
const FIXED: Array[Key] = [KEY_ESCAPE, KEY_TAB, KEY_F1, KEY_F2, KEY_F11, KEY_Z, KEY_B, KEY_PRINT, KEY_META]
const PLAIN: Dictionary[Key, String] = {KEY_SPACE: "空格", KEY_LEFT: "左方向键", KEY_RIGHT: "右方向键", KEY_UP: "上方向键", KEY_DOWN: "下方向键", KEY_ENTER: "回车"}
const BUTTONS: Dictionary[int, String] = {JOY_BUTTON_A: "A", JOY_BUTTON_B: "B", JOY_BUTTON_X: "X", JOY_BUTTON_Y: "Y", JOY_BUTTON_LEFT_SHOULDER: "LB", JOY_BUTTON_RIGHT_SHOULDER: "RB", JOY_BUTTON_BACK: "Back", JOY_BUTTON_LEFT_STICK: "左摇杆按下",
	JOY_BUTTON_RIGHT_STICK: "右摇杆按下", JOY_BUTTON_DPAD_UP: "十字键上", JOY_BUTTON_DPAD_DOWN: "十字键下", JOY_BUTTON_DPAD_LEFT: "十字键左", JOY_BUTTON_DPAD_RIGHT: "十字键右"}
const TRIGGERS: Dictionary[int, String] = {JOY_AXIS_TRIGGER_LEFT: "LT", JOY_AXIS_TRIGGER_RIGHT: "RT"}
## 按钮号认的是手指按在哪儿，上头印的字各家不一样。上面写的是微软的，电脑上多半是它，认不出是哪家的也照它写。
const PRINTED: Dictionary[String, Dictionary] = {
	"sony": {["b", JOY_BUTTON_A]: "叉", ["b", JOY_BUTTON_B]: "圈", ["b", JOY_BUTTON_X]: "方块", ["b", JOY_BUTTON_Y]: "三角", ["b", JOY_BUTTON_LEFT_SHOULDER]: "L1", ["b", JOY_BUTTON_RIGHT_SHOULDER]: "R1", ["a", JOY_AXIS_TRIGGER_LEFT]: "L2", ["a", JOY_AXIS_TRIGGER_RIGHT]: "R2",
		["b", JOY_BUTTON_LEFT_STICK]: "L3", ["b", JOY_BUTTON_RIGHT_STICK]: "R3", ["b", JOY_BUTTON_BACK]: "SHARE", ["b", JOY_BUTTON_START]: "OPTIONS"},
	"ps5": {["b", JOY_BUTTON_BACK]: "创建键", ["b", JOY_BUTTON_START]: "选项键"},
	"nintendo": {["b", JOY_BUTTON_A]: "B", ["b", JOY_BUTTON_B]: "A", ["b", JOY_BUTTON_X]: "Y", ["b", JOY_BUTTON_Y]: "X", ["b", JOY_BUTTON_LEFT_SHOULDER]: "L", ["b", JOY_BUTTON_RIGHT_SHOULDER]: "R", ["a", JOY_AXIS_TRIGGER_LEFT]: "ZL", ["a", JOY_AXIS_TRIGGER_RIGHT]: "ZR",
		["b", JOY_BUTTON_BACK]: "减号键", ["b", JOY_BUTTON_START]: "加号键"},
}

static var now: Array[Array] = TABLE.duplicate(true)
static var maker: PackedStringArray = []         ## 手上的手柄是哪家的：PRINTED 里先查前头那份，没有再查后头的。空的就照微软的写
static var _held: int = -1                       # 手上是第几个手柄


static func actions() -> PackedStringArray:
	var out: PackedStringArray = []
	for row: Array in TABLE:
		out.append(row[0])
	return out


static func row(action: String) -> Array:
	for r: Array in now:
		if r[0] == action:
			return r
	return []


## 动作名 → 键盘上哪个键，写在屏幕上给人看的。
static func names() -> Dictionary[String, String]:
	var out: Dictionary[String, String] = {}
	for r: Array in now:
		out[r[0]] = "没有键" if r[1].is_empty() else say_key(r[1][0])
	return out


static func say_key(k: Key) -> String:
	return PLAIN.get(k, OS.get_keycode_string(k))


## 手柄上是哪个键。走路是左摇杆，改不了。
static func say_pad(action: String) -> String:
	var at: Array = pad_of(action)
	if at.is_empty():
		return "没有"
	return say_at(at)


## 手柄上这个键怎么叫，照手上那个手柄印的写。
static func say_at(at: Array) -> String:
	for who: String in maker:
		if PRINTED[who].has(at):
			return PRINTED[who][at]
	if at == ["b", JOY_BUTTON_START]:
		return "Start"
	return BUTTONS.get(at[1], "第 %d 个键" % at[1]) if at[0] == "b" else TRIGGERS.get(at[1], "左摇杆")


## 照系统报上来的名字、厂家号认是哪家的。
static func maker_of(title: String, vendor: String = "") -> PackedStringArray:
	var said: Callable = func(w: String) -> bool: return w in title.to_lower()
	if ["ps5", "dualsense"].any(said):
		return ["ps5", "sony"]
	if vendor.to_lower() in ["1356", "054c", "0x054c"] or ["ps3", "ps4", "playstation", "dualshock", "sony"].any(said):
		return ["sony"]
	if vendor.to_lower() in ["1406", "057e", "0x057e"] or ["nintendo", "switch", "joy-con"].any(said):
		return ["nintendo"]
	return []


## 手上拿的是第几个手柄。换了一家，返回 true，写着键名的地方要重写。
static func hold(device: int) -> bool:
	if device == _held:
		return false
	_held = device
	return meet(maker_of(Input.get_joy_name(device), str(Input.get_joy_info(device).get("vendor_id", ""))))


static func meet(who: PackedStringArray) -> bool:
	var was: PackedStringArray = maker
	maker = who
	return maker != was


## 手上正拿着的是不是这一个。
static func holding(device: int) -> bool:
	return device == _held


## 插上、拔掉了一个：号可能换了人，重新认。
static func plugged(device: int, on: bool) -> bool:
	_held = -1
	var left: Array[int] = Input.get_connected_joypads()
	return hold(device) if on else (not left.is_empty() and hold(left[0]))


static func pad_of(action: String) -> Array:
	var r: Array = row(action)
	if not r[2].is_empty():
		return ["b", r[2][0]]
	return ["a", r[3][0]] if not r[3].is_empty() else []


static func walks(action: String) -> bool:
	return action in ["left", "right", "up", "down"]


## 把动作换到这个键上。这个键别的动作正用着，两个就对调，不会有哪一招没了键。
static func rebind(action: String, k: Key) -> bool:
	if k in FIXED or k <= 0:
		return false
	var mine: Array = row(action)[1]
	var had: int = mine.find(k)
	if had >= 0:
		mine.remove_at(had)
		mine.push_front(k)
	else:
		for r: Array in now:
			var i: int = r[1].find(k)
			if i == 0 and not mine.is_empty():
				r[1][0] = mine[0]
			elif i >= 0:
				r[1].remove_at(i)
		if mine.is_empty():
			mine.append(k)
		else:
			mine[0] = k
	install()
	return true


static func rebind_pad(action: String, at: Array) -> bool:
	if walks(action) or not _pad_ok(at):
		return false
	var old: Array = pad_of(action)
	for a: String in actions():
		if a != action and not walks(a) and pad_of(a) == at:
			_put_pad(a, old)
	_put_pad(action, at)
	install()
	return true


static func _pad_ok(at: Array) -> bool:
	return at.size() == 2 and (BUTTONS if at[0] == "b" else TRIGGERS).has(at[1])


static func _put_pad(action: String, at: Array) -> void:
	var r: Array = row(action)
	r[2] = [at[1]] if not at.is_empty() and at[0] == "b" else []
	r[3] = [at[1], 1.0] if not at.is_empty() and at[0] == "a" else []


static func reset() -> void:
	now = TABLE.duplicate(true)
	install()


## 要存的：跟原来不一样的那几个动作。
static func edited() -> Dictionary:
	var out: Dictionary = {}
	for i: int in TABLE.size():
		if now[i] != TABLE[i]:
			out[now[i][0]] = {"keys": now[i][1], "pad": pad_of(now[i][0])}
	return out


## 从存的读回来。写得不对的那几个当没改过；后来新加的动作，原来的键被他占了就让给他。
static func restore(d: Dictionary) -> void:
	now = TABLE.duplicate(true)
	var his: PackedStringArray = []
	var taken: Array = []
	var pads: Array = []
	for r: Array in now:
		var it: Variant = d.get(r[0])
		if not it is Dictionary or not it.get("keys") is Array or not it.get("pad") is Array:
			continue
		var keys: Array = (it["keys"] as Array).filter(func(k: Variant) -> bool: return k is float or k is int).map(func(k: Variant) -> int: return int(k))
		keys = keys.filter(func(k: int) -> bool: return k > 0 and not k in FIXED and not k in taken)
		if keys.is_empty() and not (it["keys"] as Array).is_empty():
			continue
		his.append(r[0])
		taken.append_array(keys)
		r[1] = keys
		if walks(r[0]):
			continue
		var at: Array = [str(it["pad"][0]), int(it["pad"][1])] if it["pad"].size() == 2 and (it["pad"][1] is float or it["pad"][1] is int) else []
		if at.is_empty() or (_pad_ok(at) and not at in pads):
			_put_pad(r[0], at)
			pads.append(at)
	for r: Array in now:
		if not r[0] in his:
			r[1] = r[1].filter(func(k: int) -> bool: return not k in taken)
			if not walks(r[0]) and pad_of(r[0]) in pads:
				_put_pad(r[0], [])
	install()


static func install() -> void:
	for r: Array in now:
		add(r[0], r[1], r[2], r[3])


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
