extends SceneTree
## 把底子的 .glb 读进引擎，核对镜头的位置、低头、张角跟游戏里一样不一样。差多了就退 1。  godot --script glb.gd -- 底子.glb 真画面文件夹
func _initialize() -> void:
	var d: GLTFDocument = GLTFDocument.new()
	var s: GLTFState = GLTFState.new()
	var a: PackedStringArray = OS.get_cmdline_user_args()
	if d.append_from_file(a[0], s) != OK:
		quit(1)
		return
	var r: Node = d.generate_scene(s)
	root.add_child(r)
	await process_frame
	var cams: Dictionary = {}
	for f: String in DirAccess.get_files_at(a[1]):
		if f.begins_with("cam_"):
			for c: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(a[1].path_join(f))):
				cams[c["name"]] = c
	var worst: Vector3 = Vector3.ZERO
	var n: int = 0
	var extra: PackedStringArray = []
	for c: Node in r.find_children("*", "Camera3D", true, false):
		var k: String = String(c.name).split("_")[1]
		if not cams.has(k):
			extra.append("%s 在 %v" % [k, (c as Camera3D).global_position])
			continue
		var g: Dictionary = cams[k]
		var p: Vector3 = (c as Camera3D).global_position - Vector3(g["cam"][0], g["cam"][1], g["cam"][2])
		var look: Vector3 = -(c as Camera3D).global_basis.z
		n += 1
		worst.x = maxf(worst.x, p.length())
		worst.y = maxf(worst.y, absf(asin(look.y) - float(g["tilt"])))
		worst.z = maxf(worst.z, absf((c as Camera3D).fov - 20.0) if (c as Camera3D).keep_aspect == Camera3D.KEEP_HEIGHT else 99.0)
	print("镜头 %d 台，位置最多差 %.5f 米，抬头低头最多差 %.6f，张角最多差 %.4f 度，另有 " % [n, worst.x, worst.y, worst.z], extra)
	quit(0 if n > 20 and worst.x < 0.001 and worst.y < 0.0001 and worst.z < 0.001 else 1)
