extends RefCounted
## 手感的全部可调数：物理的在 table_spec.gd 的 DEFAULT 里，鼠标的在这里。F2 面板改的就是这一份，存在 user://台球手感.json。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const PATH: String = "user://台球手感_2.json"     # 默认数大改过一次，换个名字，免得老文件里的数混进来

const HAND: Dictionary = {"gain": 0.00016, "look": 0.0011, "punch": 0.11, "top_speed": 9.0}

## 面板上的每一行：键、名字、最小、最大、每格、说明
const ROWS: Array = [
	["gain", "推杆灵敏度", 0.00004, 0.0006, 0.00001, "鼠标走一格，杆走多远。推着费劲就调大"],
	["look", "转身灵敏度", 0.0003, 0.004, 0.0001, "左右瞄准、上下抬头的快慢"],
	["punch", "冲杆", 0.0, 0.3, 0.01, "大：猛推时杆往前冲得更多。轻推几乎不受影响"],
	["top_speed", "满杆上限", 5.0, 12.0, 0.1, "最快出杆，米每秒"],
	["slide", "台呢摩擦", 0.08, 0.4, 0.01, "大：低杆、高杆、弧线来得快，也没得快"],
	["roll", "滚动阻力", 0.004, 0.02, 0.0002, "小：台子快，球滚得远"],
	["spin", "旋转衰减", 0.1, 1.2, 0.02, "大：侧旋掉得快"],
	["ball_bounce", "球的弹性", 0.85, 0.99, 0.005, "大：定杆停得更死，开球炸得更开"],
	["rail_bounce", "库边弹性", 0.6, 0.98, 0.01, "大：吃库弹得远"],
	["rail_grip", "库边摩擦", 0.05, 0.5, 0.01, "大：加塞吃库拐得更厉害"],
	["throw", "带偏", 0.0, 1.0, 0.05, "切球、加塞把目标球带歪多少，1 是真实值"],
	["english", "加塞强度", 0.3, 1.8, 0.05, "打点一样，左右塞给多少转。1 是真实值"],
	["follow", "高低杆强度", 0.3, 1.8, 0.05, "打点一样，高杆、低杆给多少转。1 是真实值"],
	["rail_model", "库边算法", 0, 1, 1, "0 = Mathavan，1 = Stronge"],
]

var v: Dictionary = {}
var measured: bool = false                     # 量过力气没有
var volume: float = 0.8                        # 声音多大，0 到 1
var path: String = PATH                        # 自检换成别的文件，别把玩家调好的数冲掉


func _init() -> void:
	reset()


static func stock() -> Dictionary:
	var out: Dictionary = Spec.DEFAULT.duplicate()
	out.merge(HAND)
	return out


func reset() -> void:
	v = stock()


func load_saved() -> void:
	if not FileAccess.file_exists(path):
		return
	var got: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if got is Dictionary:
		for row: Array in ROWS:
			if got.has(row[0]) and (got[row[0]] is float or got[row[0]] is int):
				v[row[0]] = clampf(float(got[row[0]]), row[2], row[3])
		measured = bool(got.get("measured", false))
		volume = clampf(float(got.get("volume", volume)), 0.0, 1.0)


## 只存改过的：以后默认数调好了，没动过的那几行自然跟着换
func save() -> void:
	var out: Dictionary = {"measured": measured, "volume": volume}
	var was: Dictionary = stock()
	for row: Array in ROWS:
		if not is_equal_approx(float(v[row[0]]), float(was[row[0]])):
			out[row[0]] = v[row[0]]
	var f: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(out, "\t"))


## 一行一个，贴给人看用
func as_text() -> String:
	var out: PackedStringArray = PackedStringArray()
	var all: Dictionary = stock()
	for row: Array in ROWS:
		var now: float = v[row[0]]
		var was: float = all[row[0]]
		out.append("%s %s%s" % [row[1], String.num(now, 5), "" if is_equal_approx(now, was) else "（原来 %s）" % String.num(was, 5)])
	return "\n".join(out)


func physics() -> Dictionary:
	var out: Dictionary = {}
	for key: String in Spec.DEFAULT:
		out[key] = v[key]
	return out
