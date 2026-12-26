extends RefCounted
## 裁缝的数据：骨头、每段动作每一格的姿势、伤害框、线、网格。
## 都在 data/ 里，是旧戏台那边（tools/art/blender/boss_tailor/）烘出来的，一个数没改：长度本来就是米，一格就是 1/60 秒。
## 这里只管读，全游戏共用一份。

const DIR: String = "res://foes/tailor/data/"

static var J: Dictionary = {}                       # tailor.json：骨头表、动作表、打架的数
static var P: PackedFloat32Array                    # 所有动作首尾相接，一格一行
static var L: PackedFloat32Array                    # 线和粉线（见 lines()）
static var G: Dictionary = {}                       # 网格的各个数组


static func ready() -> void:
	if J.is_empty():
		_read()


static func _gz(n: String) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(DIR + n).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)


static func _read() -> void:
	J = JSON.parse_string(FileAccess.get_file_as_string(DIR + "tailor.json"))
	P = _gz("tailor_pose.bin.gz").to_float32_array()
	L = _gz("tailor_lines.bin.gz").to_float32_array()
	var t: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "tailor_mesh.json"))
	var b: PackedByteArray = _gz("tailor_mesh.bin.gz")
	for k: String in t:
		var s: PackedByteArray = b.slice(int(t[k][0]), int(t[k][0]) + int(t[k][1]))
		match k:
			"idx", "s_idx", "bone":
				G[k] = s.to_int32_array()
			"uv":
				G[k] = s.to_vector2_array()
			"ao", "weight":
				G[k] = s.to_float32_array()
			"pos", "nor", "s_pos", "s_nor":
				G[k] = s.to_vector3_array()
	for n: String in J["clips"]:
		var c: Dictionary = J["clips"][n]
		c["name"] = n
		c["n"] = int(c["n"])
		c["at"] = int(c["at"])
		c["root"] = PackedFloat32Array(c["root"])


## 网格交给显卡以后，这一份不留。
static func let_go() -> void:
	G = {}


static func clip(n: String) -> Dictionary:
	return J["clips"][n]


## 这一格里的线：[{chalk: 是不是粉线, pts: 折线（x 相对这段动作的起点或她的胯，y 离地多高，米）, tie, spot}]
static func lines(c: Dictionary, tick: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var ix: Array = c["lines"]
	if ix.is_empty():
		return out
	var k: int = int(ix[clampi(tick, 0, ix.size() - 1)])
	var n: int = int(L[k])
	k += 1
	for i: int in n:
		var chalk: bool = L[k] > 0.5
		var m: int = int(L[k + 1])
		k += 2
		var pts: PackedVector2Array = PackedVector2Array()
		var tie: PackedInt32Array = PackedInt32Array()       # 线头系在哪：0 没系着，1、2 右左手，3、4 右左脚，5、6 第一、二片刃
		var spot: PackedVector3Array = PackedVector3Array()   # 在它自己的坐标里是哪一点
		for j: int in m:
			pts.append(Vector2(L[k], L[k + 1]))
			tie.append(int(L[k + 2]))
			spot.append(Vector3(L[k + 3], L[k + 4], L[k + 5]))
			k += 6
		out.append({"chalk": chalk, "pts": pts, "tie": tie, "spot": spot})
	return out
