extends RefCounted
## 设置：音量、改过的键、上回走的是第几个档。改一下就写盘，存在 user://settings.json，跟档分开，清档不动它。
## 不记全屏：用户要每回一打开都是小窗口（main.gd 的 _small_window）。

const Keys: GDScript = preload("res://core/keys.gd")
const Save: GDScript = preload("res://core/save.gd")
const VERSION: int = 1
const FULL: int = 10                 ## 音量最大是几

var path: String = "user://settings.json"
var on: bool = true                  ## 自检、拍图的时候不读盘也不写盘
var loud: int = FULL                 ## 总音量，FULL 就是对好的那么大
var rain: int = FULL                 ## 雨另外再调
var slot: int = 1


func fetch() -> void:
	var d: Dictionary = {}
	if on and FileAccess.file_exists(path):
		var js: JSON = JSON.new()
		if js.parse(FileAccess.get_file_as_string(path)) == OK and js.data is Dictionary:
			d = js.data
	loud = _int(d.get("loud"), FULL, 0, FULL)
	rain = _int(d.get("rain"), FULL, 0, FULL)
	slot = _int(d.get("slot"), 1, 1, Save.SLOTS)
	Keys.restore(d["keys"] if d.get("keys") is Dictionary else {})


func write() -> void:
	if not on:
		return
	var f: FileAccess = FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if f == null:
		push_warning("设置存不了：%s（%s）" % [path, error_string(FileAccess.get_open_error())])
		return
	f.store_string(JSON.stringify({"v": VERSION, "loud": loud, "rain": rain, "slot": slot, "keys": Keys.edited()}, "\t"))
	var bad: Error = f.get_error()
	f.close()
	if bad == OK:
		bad = DirAccess.rename_absolute(path + ".tmp", path)
	if bad != OK:
		push_warning("设置没写成：%s（%s）" % [path, error_string(bad)])


func _int(v: Variant, other: int, low: int, high: int) -> int:
	return clampi(int(v), low, high) if v is float else other
