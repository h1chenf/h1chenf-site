extends RefCounted
## 存档：第一章走到哪儿了。记最后用过哪盏灯、点过哪些、碎过几次、哪几间的精英和 BOSS 打赢了。血不记，醒来总是满的。
## 点灯、歇脚、打赢、碎的那一刻当场写盘，关掉游戏躲不掉。
## 怕写坏：先写 .tmp，上一份改名成 .bak，再换上来；读的时候正本坏了就用 .bak。照旧试玩版搬的。
## 三个档，一个档一个文件，在标题那页挑（ui/title.gd）；上回用的是哪个记在 core/settings.gd。档没有别的抄本，也没有“读回上一次”：碎了就是碎了。壳穿到哪一段不另外记，照 deaths 算（hero/nums.gd 的 SHELL）。

const VERSION: int = 1
const SLOTS: int = 3

static var dir: String = "user://save"

var path: String = file(1)
var on: bool = true                  ## 自检、拍图的时候只在内存里记，不写盘
var lamp: String = ""                ## 最后点过、歇过的那盏（world/lamps.gd 的名字），空的 = 一盏都没有
var home: bool = false               ## 头一次碎，被拉回修锁铺，还没再歇过灯。点过的灯照旧亮着、记着，再碎就回灯边
var lit: PackedStringArray = []
var deaths: int = 0
var beaten: PackedStringArray = []   ## 房间的名字
var seen: PackedStringArray = []     ## 走过的房间，写地图上的编号（tools/taper/map/map.json 的 V1、K2），地图照它洇开
var knows: PackedStringArray = []    ## 自己按出来过哪几样，会了的不再写提示（ui/teach.gd）


## 自检换个文件夹存，别碰真的。返回原来的。
static func keep_in(to: String) -> String:
	var was: String = dir
	dir = to
	return was


static func file(n: int) -> String:
	return "%s/slot_%d.json" % [dir, n]


## 最后存盘是什么时候，本地时间的秒数。还没存过是 0。
func when() -> int:
	if not on or not FileAccess.file_exists(path):
		return 0
	return FileAccess.get_modified_time(path) + int(Time.get_time_zone_from_system()["bias"]) * 60


func fresh() -> bool:
	return lamp == "" and deaths == 0 and beaten.is_empty()


## 从盘上读回来。没有、或者两份都坏了，就是从头开始，返回 false。
func fetch() -> bool:
	_put({})
	if on:
		for f: String in [path, path + ".bak"]:
			var d: Dictionary = _read(f)
			if not d.is_empty():
				_put(d)
				return true
	return false


## 点灯、歇脚：以后碎了就在这盏灯边醒。
func rest(id: String) -> void:
	if not id in lit:
		lit.append(id)
	lamp = id
	home = false
	write()


func die() -> void:
	deaths += 1
	home = deaths == 1
	write()


func beat(room: String) -> void:
	if not room in beaten:
		beaten.append(room)
		write()


## 走进一间没去过的。
func see(id: String) -> void:
	if not id in seen:
		seen.append(id)
		write()


## 他要再打一场：又站起来了，存档里也别再算赢。
func unbeat(room: String) -> void:
	var i: int = beaten.find(room)
	if i >= 0:
		beaten.remove_at(i)
		write()


## 从头来。上一份还留在 .bak 里。
func wipe() -> void:
	_put({})
	write()


func write() -> void:
	if not on:
		return
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var f: FileAccess = FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if f == null:
		push_warning("存不了盘：%s（%s）" % [path, error_string(FileAccess.get_open_error())])
		return
	f.store_string(JSON.stringify({"v": VERSION, "lamp": lamp, "home": home, "lit": lit, "deaths": deaths, "beaten": beaten, "seen": seen, "knows": knows}, "\t"))
	var bad: Error = f.get_error()
	f.close()
	if bad == OK:
		if not _read(path).is_empty():          # 正本已经坏了的话，别拿它盖掉还能用的上一份
			DirAccess.rename_absolute(path, path + ".bak")
		bad = DirAccess.rename_absolute(path + ".tmp", path)
	if bad != OK:
		push_warning("存盘没写成，还用上一份：%s（%s）" % [path, error_string(bad)])


func _read(f: String) -> Dictionary:
	if not FileAccess.file_exists(f):
		return {}
	var js: JSON = JSON.new()
	if js.parse(FileAccess.get_file_as_string(f)) != OK or not js.data is Dictionary:
		return {}
	var v: Variant = js.data.get("v")
	return js.data if v is float and int(v) == VERSION else {}


## 缺的、写得不对的，当没有。
func _put(d: Dictionary) -> void:
	lamp = d["lamp"] if d.get("lamp") is String else ""
	home = d["home"] if d.get("home") is bool else false
	deaths = maxi(int(d["deaths"]), 0) if d.get("deaths") is float else 0
	lit = _names(d.get("lit"))
	beaten = _names(d.get("beaten"))
	seen = _names(d.get("seen"))
	knows = _names(d.get("knows"))


func _names(a: Variant) -> PackedStringArray:
	var out: PackedStringArray = []
	if a is Array:
		for s: Variant in a:
			out.append(str(s))
	return out
