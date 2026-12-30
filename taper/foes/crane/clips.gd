extends RefCounted
## 濡墨鹤的动作数据：21 段，每 1/60 秒一行。由 tools/art/blender/ruomohe/engine_pack.py 导出，别手改。
## 都是米，原点在两脚中间的地上，鹤脸朝左（往 −x）。只读一次，鹤重生几回都用这一份。

const TABLE: String = "res://foes/crane/data/crane.json"
const POSES: String = "res://foes/crane/data/poses.bin.gz"

static var info: Dictionary = {}
static var d: PackedFloat32Array = []        ## 一行：转身角、关键点 x y、挨打的框 x0 y0 x1 y1、每根骨头 x y 角 长
static var wide: int = 0                     ## 一行几个数
static var bones_at: int = 0                 ## 骨头从一行的第几个数起
static var _point: Dictionary[String, int] = {}
static var _part: Dictionary[String, int] = {}


static func read_once() -> void:
	if not info.is_empty():
		return
	info = JSON.parse_string(FileAccess.get_file_as_string(TABLE))
	d = FileAccess.get_file_as_bytes(POSES).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP).to_float32_array()
	wide = int(info["row"])
	for k: String in info["kp"]:
		_point[k] = 1 + _point.size() * 2
	for p: String in info["parts"]:
		_part[p] = 1 + _point.size() * 2 + _part.size() * 4
	bones_at = 1 + _point.size() * 2 + _part.size() * 4


static func parts() -> Array[String]:
	return _part.keys()


## {start 第一行, n 几格, loop, move 放完往前挪几米（负的 = 往脸朝的那边）, events [[第几格, 名字]], hits [{id, t, n, dmg, heavy, rects}]}
static func clip(name: String) -> Dictionary:
	return info["clips"][name]


static func row(name: String, t: int) -> int:
	var c: Dictionary = info["clips"][name]
	return (int(c["start"]) + clampi(t, 0, int(c["n"]) - 1)) * wide


static func turned(at: int) -> float:
	return d[at]


static func point(at: int, name: String) -> Vector2:
	var i: int = at + _point[name]
	return Vector2(d[i], d[i + 1])


static func part(at: int, name: String) -> Rect2:
	var i: int = at + _part[name]
	return Rect2(d[i], d[i + 1], d[i + 2] - d[i], d[i + 3] - d[i + 1])
