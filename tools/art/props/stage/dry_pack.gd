extends SceneTree
## 把布的走法（drying_move.py 写的两份原始数）装成引擎自己的贴图文件：不压、不缩，进游戏也不用挑导入的选项。
## 用法：godot --headless --path stage --script res://dry_pack.gd -- <夹子，里头有 pack.json、move.bin、turn.bin>


func _init() -> void:
	var dir: String = OS.get_cmdline_user_args()[0]
	var q: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/pack.json"))
	for one: Array in [["move", Image.FORMAT_RGBAH], ["turn", Image.FORMAT_RGBA8]]:
		var img: Image = Image.create_from_data(int(q["wide"]), int(q["high"]), false, one[1], FileAccess.get_file_as_bytes("%s/%s.bin" % [dir, one[0]]))
		var t: ImageTexture = ImageTexture.create_from_image(img)
		for k: String in ["rows", "frames", "fps", "wide"]:
			t.set_meta(k, int(q[k]))
		var box: Dictionary = {}
		for n: String in q["box"]:
			var b: Array = q["box"][n]
			box[n] = AABB(Vector3(b[0], b[1], b[2]), Vector3(b[3], b[4], b[5]))
		t.set_meta("box", box)
		var err: int = ResourceSaver.save(t, "%s/%s_%s.res" % [q["out"], q.get("name", "zc_dry"), one[0]], ResourceSaver.FLAG_COMPRESS)
		assert(err == OK)
	quit()
