extends RefCounted
## 壳的阶段（12-24）：碎过几次 → 现在是哪一段 → 这一段多强。数全在 shell/壳阶段表.json，改完存盘切回游戏就生效。
## 0 裸影 → 1 缝腕 → 2 裹躯 → 3 披衣 → 4 完人壳。只管强弱，外观还没做（现在每一段看上去都是裸影）。
## 收针只留了位置：表里“开”是 false；就算开了，也要 at_last_tower 为真才进（docs/05：只能在最后的烛塔前触发）。
## 用法：const Shell = preload("res://shell/shell_state.gd")，全是静态的。

const PATH: String = "res://shell/壳阶段表.json"
const NEED: Dictionary = {"名": TYPE_STRING, "碎过几次起": TYPE_FLOAT, "血": TYPE_FLOAT, "伤害": TYPE_FLOAT, "架刀时间": TYPE_FLOAT,
	"架刀冷却": TYPE_FLOAT, "架住后退": TYPE_FLOAT, "架住后多久能再架": TYPE_FLOAT, "能架重攻击": TYPE_BOOL}

static var _rows: Array = []
static var _close: Dictionary = {}          # 收针那一行
static var _stamp: int = 0


static func rows() -> Array:
	if _rows.is_empty():
		load_table()
	return _rows


## 重读表。返回空 = 没问题；不空 = 哪里写错了（这时还用上一次对的那份）。
static func load_table(path: String = PATH) -> String:
	var stamp: int = FileAccess.get_modified_time(path)
	if path == PATH and stamp == _stamp and not _rows.is_empty():
		return ""
	if path == PATH:
		_stamp = stamp
	var js: JSON = JSON.new()
	var why: String = ""
	if js.parse(FileAccess.get_file_as_string(path)) != OK:
		why = "第 %d 行附近写错了" % (js.get_error_line() + 1)
	else:
		why = _wrong(js.data)
	if why != "":
		why = "壳阶段表.json：%s，先用上一次的数" % why
		push_warning(why)
		return why
	_rows = (js.data as Dictionary)["阶段"]
	_close = (js.data as Dictionary).get("收针", {})
	return ""


static func _wrong(v: Variant) -> String:
	if not v is Dictionary or not (v as Dictionary).get("阶段") is Array or ((v as Dictionary)["阶段"] as Array).is_empty():
		return "少了“阶段”"
	var last: float = -1.0
	for r: Variant in v["阶段"]:
		if not r is Dictionary:
			return "“阶段”里有一行不对"
		var name: String = str((r as Dictionary).get("名", "没写名字的那一段"))
		for k: String in NEED:
			if typeof((r as Dictionary).get(k)) != int(NEED[k]):
				return "%s 的“%s”没写或者写错了" % [name, k]
		if float(r["碎过几次起"]) <= last or (last < 0.0 and float(r["碎过几次起"]) != 0.0):
			return "%s 的“碎过几次起”要从 0 开始，一段比一段大" % name
		if float(r["血"]) < 1.0:
			return "%s 的“血”至少要 1" % name
		last = float(r["碎过几次起"])
	return ""


static func count() -> int:
	return rows().size()


static func row(stage: int) -> Dictionary:
	return rows()[clampi(stage, 0, count() - 1)]


static func title(stage: int) -> String:
	return str(row(stage)["名"])


## 碎过 deaths 次是第几段。
static func stage_for(deaths: int) -> int:
	var out: int = 0
	for i: int in range(count()):
		if deaths >= int(rows()[i]["碎过几次起"]):
			out = i
	return out


## 该不该进收针（只留接口，现在永远是 false）。
static func should_close(deaths: int, at_last_tower: bool) -> bool:
	rows()
	return bool(_close.get("开", false)) and at_last_tower and deaths >= int(_close.get("碎过几次起", 17))
