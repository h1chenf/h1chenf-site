extends RefCounted
## 存档（12-24）：三个槽位，一个槽位一个文件，放在 user://save/ 里（Windows 上是 %APPDATA%\Godot\app_userdata\烛城 · 雨谷开场\save）。
##   记什么    停在哪盏灯、点亮过哪些灯、碎过几次、打赢过的精英和 BOSS、看过开场的 BOSS、走过的房间
##   何时存    点灯、歇脚、走进没去过的房间、打赢精英、碎的那一刻。碎了当场就写，关掉游戏躲不掉
##   怕存坏    先写到 .tmp，再把上一份改名成 .bak，最后 .tmp 换上来。读的时候正本坏了就用 .bak
## 用法：const Save = preload("res://save/save_system.gd")，全是静态的，按 R 重来（重新载入场景）也不丢现在是哪个槽位。
## 自检、录像、截图不碰真存档：main.gd 一开始把 off 设成 true，这时只在内存里记碎过几次。
## 收针的永久印记不在这里，见 save/lasting_mark.gd：它在槽位以外，删档清不掉。

const SLOTS: int = 3
const VERSION: int = 1

enum { EMPTY, GOOD, BROKEN }

static var dir: String = "user://save"
static var off: bool = false
static var slot: int = -1                    # 现在玩的是哪个槽位（0–2），-1 = 还没选
static var last: int = 0                     # 上一次玩的是哪个，选档页先停在那一行
static var data: Dictionary = _fresh()
static var writes: int = 0                   # 存过几次盘（自检看）


static func _fresh() -> Dictionary:
	return {"v": VERSION, "lamp": "", "lit": [], "deaths": 0, "beaten": [], "seen": [], "rooms": []}


# ---------------- 槽位 ----------------

static func path_of(i: int) -> String:
	return dir.path_join("slot_%d.json" % (i + 1))


## 看一眼某个槽位（不切过去）：{"state": EMPTY / GOOD / BROKEN, "data": {...}}。
static func peek(i: int) -> Dictionary:
	var p: String = path_of(i)
	var there: bool = false
	for f: String in [p, p + ".bak"]:
		if not FileAccess.file_exists(f):
			continue
		there = true
		var d: Dictionary = _read(f)
		if not d.is_empty():
			return {"state": GOOD, "data": d}
	return {"state": BROKEN if there else EMPTY, "data": _fresh()}


## 选中一个槽位接着玩；空的就从头开始。坏掉读不出来的不许进（免得把它盖掉），返回 false。
static func pick(i: int) -> bool:
	var s: Dictionary = peek(i)
	if int(s["state"]) == BROKEN:
		return false
	slot = i
	last = i
	data = s["data"]
	return true


## 回到选档页。
static func leave() -> void:
	slot = -1
	data = _fresh()


## 删掉一个槽位（正本、上一份、没写完的都删）。
static func erase(i: int) -> void:
	for f: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(path_of(i) + f):
			DirAccess.remove_absolute(path_of(i) + f)


static func _read(f: String) -> Dictionary:
	var js: JSON = JSON.new()
	if js.parse(FileAccess.get_file_as_string(f)) != OK or not js.data is Dictionary:
		return {}
	var got: Dictionary = js.data
	if not got.get("v") is float or int(got["v"]) != VERSION:
		return {}
	var out: Dictionary = _fresh()
	if got.get("lamp") is String:
		out["lamp"] = got["lamp"]
	if got.get("deaths") is float:
		out["deaths"] = maxi(int(got["deaths"]), 0)
	for k: String in ["lit", "beaten", "seen", "rooms"]:
		if got.get(k) is Array:
			for one: Variant in got[k]:
				(out[k] as Array).append(str(one))
	return out


static func write() -> void:
	if off or slot < 0:
		return
	var p: String = path_of(slot)
	DirAccess.make_dir_recursive_absolute(dir)
	var f: FileAccess = FileAccess.open(p + ".tmp", FileAccess.WRITE)
	if f == null:
		push_error("存不了盘：%s（%s）" % [p, error_string(FileAccess.get_open_error())])
		return
	f.store_string(JSON.stringify(data, "\t"))
	var bad: Error = f.get_error()
	f.close()
	if bad != OK:
		push_error("存盘没写完，还用上一份：%s（%s）" % [p, error_string(bad)])
		return
	# 正本要是已经坏了，别拿它去盖掉还能用的上一份
	if FileAccess.file_exists(p) and not _read(p).is_empty():
		DirAccess.rename_absolute(p, p + ".bak")
	bad = DirAccess.rename_absolute(p + ".tmp", p)
	if bad != OK:
		push_error("存盘没换上：%s（%s）" % [p, error_string(bad)])
		return
	writes += 1


# ---------------- 记和查 ----------------

static func deaths() -> int:
	return int(data["deaths"])


## 碎了一次。当场存盘。
static func add_death() -> void:
	data["deaths"] = deaths() + 1
	write()


static func is_lit(lamp: String) -> bool:
	return (data["lit"] as Array).has(lamp)


## 点灯或歇脚：以后就在这盏灯旁复生。
static func rest_at(lamp: String) -> void:
	if not is_lit(lamp):
		(data["lit"] as Array).append(lamp)
	data["lamp"] = lamp
	write()


## 打赢过的精英和 BOSS，不再出现。
static func is_beaten(id: String) -> bool:
	return (data["beaten"] as Array).has(id)


static func beat(id: String) -> void:
	_note("beaten", id)


## 看过开场的 BOSS：碎了重来，开场不重看。
static func has_seen(id: String) -> bool:
	return (data["seen"] as Array).has(id)


static func see(id: String) -> void:
	_note("seen", id)


## 走过的房间（以后给地图用）。
static func visited(room: String) -> bool:
	return (data["rooms"] as Array).has(room)


static func visit(room: String) -> void:
	_note("rooms", room)


static func _note(k: String, id: String) -> void:
	if off or slot < 0 or (data[k] as Array).has(id):
		return
	(data[k] as Array).append(id)
	write()
