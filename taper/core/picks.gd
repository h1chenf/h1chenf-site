extends RefCounted
## 他试的时候挑了什么：人多大、动作隔不隔格、每招用新版还是旧版。
## 每改一次就写进“我挑的.txt”（exe 旁边，或者工程文件夹里），给人看；另存一份给下次打开时接着用。

const TXT: String = "我挑的.txt"
const KEEP: String = "user://picks.json"
const UNDECIDED: String = "还没挑"

var d: Dictionary[String, String] = {}       ## 名目 → 挑的
var where: String = ""                       ## 文本文件写在哪
var titles: PackedStringArray = []           ## 按什么顺序写
var keep: bool = true                        ## 自检的时候不写盘


func load_kept() -> void:
	if keep and FileAccess.file_exists(KEEP):
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(KEEP))
		if j is Dictionary:
			for k: String in j:
				d[k] = str(j[k])


func pick(what: String, choice: String) -> void:
	d[what] = choice
	if keep:
		save()


func text() -> String:
	var o: PackedStringArray = ["《烛城》灰模房，我挑的", ""]
	for t: String in titles:
		o.append("%s：%s" % [t, d.get(t, UNDECIDED)])
	o.append_array(["", "把这个文件发回来，或者照着念都行。"])
	return "\r\n".join(o)


func save() -> void:
	var f: FileAccess = FileAccess.open(KEEP, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(d))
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
