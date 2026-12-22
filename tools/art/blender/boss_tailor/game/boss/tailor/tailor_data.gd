extends RefCounted
## 裁缝的数据：骨头、每段动作每个 tick 的姿势、伤害框、线、网格。
## 都在 data/ 里，由仓库 tools/art/blender/boss_tailor/bake_game.py 烘出来；这里只管读，全游戏共用一份。
## 动作表解开有几十兆，贴图也不小：她那个房间的图清单里带上 art_list()，人还在隔壁就在后台读好了，进门不卡。

const DIR: String = "res://boss/tailor/data/"
const ART: PackedStringArray = ["boss/tailor/data/tailor_skin", "boss/tailor/data/tailor_bump", "boss/tailor/data/tailor_shear"]      # 她的贴图：身子的颜色、凹凸，剪刃（art_cache.gd 里的名字）

static var J: Dictionary = {}                       # tailor.json：骨头表、动作表、打架的数值
static var P: PackedFloat32Array                    # 所有动作首尾相接，一个 tick 一行
static var L: PackedFloat32Array                    # 线和粉线（见 lines()）
static var G: Dictionary = {}                       # 网格的各个数组
static var _task: int = -1


## 她用到的图。她在哪个房间，那个房间的 art_list() 就要带上（rooms.gd 的 art_of 会问它）。顺手让动作表也在后台读起来。
static func art_list() -> PackedStringArray:
	prefetch()
	return ART


static func prefetch() -> void:
	if _task < 0 and J.is_empty():                 # 先看任务：后台正在写 J 的时候不去碰它
		_task = WorkerThreadPool.add_task(_read, false, "读裁缝的数据")


## 等数据读完；缺文件时返回 false。
static func ready() -> bool:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	if J.is_empty():
		_read()
	return not J.is_empty()


static func _gz(n: String) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(DIR + n).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)


static func _read() -> void:
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + "tailor.json"))
	if not v is Dictionary:
		push_error("缺 %stailor.json，请检查工程是否完整解压" % DIR)
		return
	P = _gz("tailor_pose.bin.gz").to_float32_array()
	L = _gz("tailor_lines.bin.gz").to_float32_array()
	var t: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "tailor_mesh.json"))
	var b: PackedByteArray = _gz("tailor_mesh.bin.gz")
	for k: String in t:
		var s: PackedByteArray = b.slice(int(t[k][0]), int(t[k][0]) + int(t[k][1]))
		match k:
			"idx", "s_idx", "c_idx", "bone", "c_bone":
				G[k] = s.to_int32_array()
			"uv", "s_uv":
				G[k] = _v2(s.to_float32_array())
			"ao", "weight", "c_weight":
				G[k] = s.to_float32_array()
			_:
				G[k] = _v3(s.to_float32_array())
	for n: String in v["clips"]:
		var c: Dictionary = v["clips"][n]
		c["name"] = n
		c["n"] = int(c["n"])
		c["at"] = int(c["at"])
		c["root"] = PackedFloat32Array(c["root"])
	J = v


static func _v3(a: PackedFloat32Array) -> PackedVector3Array:
	var o: PackedVector3Array = PackedVector3Array()
	o.resize(a.size() / 3)
	for i: int in range(o.size()):
		o[i] = Vector3(a[i * 3], a[i * 3 + 1], a[i * 3 + 2])
	return o


static func _v2(a: PackedFloat32Array) -> PackedVector2Array:
	var o: PackedVector2Array = PackedVector2Array()
	o.resize(a.size() / 2)
	for i: int in range(o.size()):
		o[i] = Vector2(a[i * 2], a[i * 2 + 1])
	return o


## 这一格里的线：[{chalk: 是不是粉线, pts: 折线（x 相对这段动作的起点或她的胯，y 离地多高，米）}]
static func lines(c: Dictionary, tick: int) -> Array:
	var out: Array = []
	var ix: Array = c["lines"]
	if ix.is_empty():
		return out
	var k: int = int(ix[clampi(tick, 0, ix.size() - 1)])
	var n: int = int(L[k])
	k += 1
	for i: int in range(n):
		var pts: PackedVector2Array = PackedVector2Array()
		var tie: PackedInt32Array = PackedInt32Array()      # 线头系在哪：0 没系着，1、2 右左手，3、4 右左脚，5、6 第一、二片刃
		var spot: PackedVector3Array = PackedVector3Array()  # 在它自己的坐标里是哪一点
		var m: int = int(L[k + 1])
		pts.resize(m)
		tie.resize(m)
		spot.resize(m)
		k += 2
		for j: int in range(m):
			pts[j] = Vector2(L[k], L[k + 1])
			tie[j] = int(L[k + 2])
			spot[j] = Vector3(L[k + 3], L[k + 4], L[k + 5])
			k += 6
		out.append({"chalk": L[k - 6 * m - 2] > 0.5, "pts": pts, "tie": tie, "spot": spot})
	return out
