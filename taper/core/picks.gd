extends RefCounted
## 用户试的时候定了什么：镜头的开关、每招顺不顺手。每改一次就写进工程文件夹里的 TXT，给人看；另存一份，下次打开接着用。
## 底下自动记几个数：每招出了几次、砍中几次，打赢几次、倒下几次；打裁缝那间，她每一下他是架住、躲开还是挨了。不用他填。

const TXT: String = "打鹤那间_我挑的.txt"
const KEEP: String = "user://打鹤那间.json"
const SAY: PackedStringArray = ["顺手", "要改", "先不定"]

var main: Node3D
var moves: Dictionary[String, String] = {}       ## 招 → SAY 里的一个，没点过就没有
var count: Dictionary[String, int] = {}          ## 出招xx、砍中xx、打赢、倒下
var where: String = ""                           ## 文本写在哪
var keep: bool = true                            ## 自检、拍图的时候不写盘


func load_kept(m: Node3D) -> void:
	main = m
	if keep and FileAccess.file_exists(KEEP):
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(KEEP))
		if j is Dictionary:
			main.thrift = bool(j.get("thrift", main.thrift))
			for k: String in j.get("cam", {}):
				if main.cam.on.has(k):
					main.cam.on[k] = bool(j["cam"][k])
			for k: String in j.get("moves", {}):
				moves[k] = str(j["moves"][k])
			for k: String in j.get("count", {}):
				count[k] = int(j["count"][k])


func add(what: String) -> void:
	count[what] = count.get(what, 0) + 1


func text() -> String:
	var o: PackedStringArray = ["《烛城》打鹤那间，我挑的", "", "镜头"]
	for k: String in main.cam.on:
		o.append("　%s：%s" % [say_cam(k), "要" if main.cam.on[k] else "不要"])
	o.append_array(["", "技能要攒线，绷直了才能用：%s" % ("要" if main.thrift else "不要"), "", "招式"])
	for id: String in main.hero.moves.known():
		o.append("　%s：%s（出了 %d 次，砍中 %d 下）" % [main.hero.moves.get_move(id)["title"], moves.get(id, "还没点"), count.get("出招" + id, 0), count.get("砍中" + id, 0)])
	o.append_array(["", "打赢 %d 次，倒下 %d 次" % [count.get("打赢", 0), count.get("倒下", 0)]])
	var her: Array = count.keys().filter(func(k: String) -> bool: return k.begins_with("裁缝 "))
	if not her.is_empty():
		her.sort()
		o.append_array(["", "打裁缝，那一个来回"])
		for k: String in her:
			o.append("　%s：%d 次" % [k.trim_prefix("裁缝 "), count[k]])
	return "\r\n".join(o)


## 开关在屏幕上怎么写。
func say_cam(k: String) -> String:
	if k == main.cam.SPARSE:
		return "推近别太密（十秒里最多一次）"
	return "%s，%s" % [k, "推近" if main.cam.MOMENTS[k] == main.cam.CLOSE else "拉远"]


func save() -> void:
	if not keep:
		return
	var f: FileAccess = FileAccess.open(KEEP, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify({"cam": main.cam.on, "thrift": main.thrift, "moves": moves, "count": count}))
		f.close()
	# 打成包的写在 exe 旁边，直接开工程的写在工程文件夹里；写不进去就写进用户目录
	var beside: String = ProjectSettings.globalize_path("res://" + TXT) if OS.has_feature("editor") else OS.get_executable_path().get_base_dir().path_join(TXT)
	for p: String in [beside, ProjectSettings.globalize_path("user://" + TXT)]:
		f = FileAccess.open(p, FileAccess.WRITE)
		if f != null:
			f.store_buffer(PackedByteArray([0xEF, 0xBB, 0xBF]))      # 记事本靠这三个字节认出是 UTF-8
			f.store_string(text())
			f.close()
			where = p
			return
