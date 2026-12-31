extends RefCounted
## 连着走：崖边路、崖脚前一间、崖脚、残亭、塌石，五间试验房首尾接起来，从头走到路断的地方，也走得回来。
## 只有从“从崖边走到塌石.bat”进来才接（它启动时带 --chain）；单独开哪一间，都跟没有这个文件一样。第一章自己的房间一行没动。
## 在哪儿换房间、换过去站在哪儿，是关卡排的。以后这几间装进第一章，数从这儿抄。
## 换房间不黑一下，是一块黑石头横着扫过去（ui/sweep.gd），用的就是那个口子跟前摆着的那块石头。只有下完台阶那一处直接切：两边是同一棵树、同一段台阶，镜头只近了一档。往回上台阶照旧扫。
## 启动时写 --chain=black，就都照旧黑一下，拿来比的。

## at = 这间的原点在第一章地图上哪儿（左右、高低）。ways 的写法见 rooms/room.gd。
## frames 只有残亭写：它单独开的时候镜头跟着人，连着走才钉住。两个画面就是它单独开时站在左头、走过了灯看到的那两张，一格没挪。
const ROOMS: Dictionary[String, Dictionary] = {
	"edge": {"at": Vector2(106.0, 2.33), "ways": [{"to": "shore", "x": 11.0, "dir": 1, "cut": true}]},
	"shore": {"at": Vector2(119.0, -0.87), "ways": [{"to": "edge", "x": -2.8, "dir": -1, "sweep": "edge"}, {"to": "foot", "x": 9.2, "dir": 1, "in": -15.6, "sweep": "shore"}]},
	"foot": {"at": Vector2(142.0, -0.87), "ways": [{"to": "shore", "x": -16.2, "dir": -1, "in": 8.6, "sweep": "shore"}, {"to": "film", "x": 15.4, "dir": 1, "in": -14.5, "sweep": "foot"}]},
	# 残亭和塌石就当两间换：石头扫过去正好盖住接缝，残亭一块石头都不用动
	"film": {"at": Vector2(170.7, -0.87), "ways": [{"to": "foot", "x": -15.3, "dir": -1, "in": 14.6, "sweep": "foot"}, {"to": "fall", "x": 10.3, "dir": 1, "sweep": "fall"}],
		"frames": [{"name": "整张亭子", "from": -99.0, "to": 1.5, "x": -3.55, "view": 14.0}, {"name": "亭子右头", "from": 1.5, "to": 99.0, "x": 6.66, "view": 10.5}]},
	"fall": {"at": Vector2(186.0, -0.87), "ways": [{"to": "film", "x": -5.6, "dir": -1, "sweep": "fall"}]},
}
const STEP: float = 0.6              ## 按 Z 重来站的地方，离口子至少一步，不然一站上去就换走了
const PAST: float = 4.0              ## 口子外头还有这么长的路：换的那一下他还在往前走，不能撞上看不见的墙

static var fade: bool = "--chain=black" in OS.get_cmdline_user_args()
static var on: bool = fade or "--chain" in OS.get_cmdline_user_args()
static var _asked: PackedStringArray = []        # 还在后台读的
static var _held: Array[Resource] = []           # 读好了攥着的。放了手，下一间又得现读


## 自检里开、关用的，black = 照旧黑一下。关的时候等没读完的读完，都放手。
static func turn(yes: bool, black: bool = false) -> void:
	on = yes
	fade = black
	if not yes:
		for p: String in _asked:
			ResourceLoader.load_threaded_get(p)
		_asked.clear()
		_held.clear()


## 房间搭地以前叫一次：写上原点和口子，把口子那头的墙往外挪，出生的地方收到口子里头。
static func join(room: Node3D, id: String) -> void:
	if not on or not ROOMS.has(id):
		return
	var q: Dictionary = ROOMS[id]
	room.origin = Vector3(q["at"].x, q["at"].y, 0.0)
	for w: Dictionary in q["ways"]:
		var way: Dictionary = w.duplicate()
		if fade:
			way.erase("sweep")
			way.erase("cut")
		room.ways.append(way)
	if q.has("frames"):
		room.frames.assign(q["frames"])
	for w: Dictionary in room.ways:
		if w["dir"] < 0:
			room.ends.x = w["x"] - PAST
			room.spawn.x = maxf(room.spawn.x, w["x"] + STEP)
		else:
			room.ends.y = w["x"] + PAST
			room.spawn.x = minf(room.spawn.x, w["x"] - STEP)
	if _asked.is_empty() and _held.is_empty():
		_ask()


## 一间房现读现搭要愣一秒上下，全黑着不动。所以一进头一间就在后台把五间的模型、贴图都读进来（四百九十兆），换房间只剩下搭，石头还没走开就换好了。
## 不开画面跑自检的时候老老实实当场读：引擎那套假渲染记模型、材质的本子不许两条线程一起写，后台读偶尔会写乱，报一串 mem is null。真的渲染没这毛病。
static func _ask() -> void:
	var bare: bool = DisplayServer.get_name() == "headless"
	for id: String in ROOMS:
		_held.append(load("res://rooms/%s/%s_room.gd" % [id, id]))           # 脚本也先读好，头一回进那间不用现读
		for dir: String in ["", "models/", "tex/"]:
			var at: String = "res://rooms/%s/assets/%s" % [id, dir]
			if not DirAccess.dir_exists_absolute(at):
				continue
			for f: String in ResourceLoader.list_directory(at):
				if f.ends_with("/") or not ResourceLoader.exists(at + f):
					continue
				if bare:
					_held.append(load(at + f))
				elif ResourceLoader.load_threaded_request(at + f) == OK:
					_asked.append(at + f)


## 每一格叫一次：读好的收过来。
static func step() -> void:
	for i: int in range(_asked.size() - 1, -1, -1):
		var now: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(_asked[i])
		if now == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			continue
		if now == ResourceLoader.THREAD_LOAD_LOADED:
			_held.append(ResourceLoader.load_threaded_get(_asked[i]))
		_asked.remove_at(i)
