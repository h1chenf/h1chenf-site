extends SceneTree
## 把几间打成一个 stage.pck，带到有 Godot 的电脑上直接开：
##   godot --headless --path . --script res://pc/pack.gd -- /某处/stage.pck [空壳静海,蜡根石阶]
## 只装 main.gd 里 ROOMS 那几间（写了名字就只装写的），和它们用到的贴图。


func _init() -> void:
	var to := OS.get_cmdline_user_args()[0]
	var p := PCKPacker.new()
	p.pck_start(to)
	var files := ["project.godot", "main.tscn", "main.gd", "act.gd", "stage.gd", "bench.tscn", "bench.gd"]
	for f in DirAccess.get_files_at("res://shader"):
		if f.get_extension() in ["gdshader", "gdshaderinc"]:
			files.append("shader/" + f)
	var text := ""
	var given := OS.get_cmdline_user_args()
	var rooms: Array = Array(given[1].split(",")) if given.size() > 1 else load("res://main.gd").ROOMS
	for room: String in rooms:
		files.append("stage/%s.json" % room)
		files.append("stage/%s.bin" % room)
		text += FileAccess.get_file_as_string("res://stage/%s.json" % room)
	for f in DirAccess.get_files_at("res://stage"):
		if f.ends_with(".png") and (f == "人.png" or text.contains('"%s"' % f.trim_suffix(".png"))):
			files.append("stage/" + f)
	var size := 0
	for f: String in files:
		p.add_file("res://" + f, ProjectSettings.globalize_path("res://" + f))
		size += FileAccess.get_file_as_bytes("res://" + f).size()
	p.flush()
	print(files.size(), " 个文件，", size / 1048576, " MB → ", to)
	quit()
