extends SceneTree
## 出图：godot --path . --script shot.gd -- 场景目录 出图目录 "名字 镜头名 右 前 上 [材质.参数=值 …]; 名字 …" [宽] [高] [放大几倍画]
var place: FirePlace
var jobs: Array = []
var a: PackedStringArray
var n := 0


func _initialize() -> void:
	a = OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(a[1])
	for s in a[2].split(";", false):
		jobs.append(s.strip_edges().split(" ", false))
	root.size = Vector2i(int(a[3]) if a.size() > 3 else 1344, int(a[4]) if a.size() > 4 else 768)
	root.scaling_3d_scale = float(a[5]) if a.size() > 5 else 1.0
	RenderingServer.render_loop_enabled = false


func _process(_d: float) -> bool:
	n += 1
	if n == 2:
		var t := Time.get_ticks_msec()
		place = FirePlace.new()
		root.add_child(place)
		place.open(a[0])
		var w := WorldEnvironment.new()
		w.environment = place.world()
		root.add_child(w)
		print("装好 %d 毫秒" % (Time.get_ticks_msec() - t))
	elif n > 2:
		if jobs.is_empty():
			quit()
			return true
		var j: PackedStringArray = jobs.pop_front()
		place.aim(place.spec["camera"][j[1]], Vector3(float(j[2]), float(j[3]), float(j[4])) if j.size() > 4 else Vector3.ZERO)
		for q in j.slice(5):
			var e := q.split("=")
			place.mat(e[0].get_slice(".", 0)).set_shader_parameter(e[0].get_slice(".", 1), float(e[1]))
		var t := Time.get_ticks_msec()
		RenderingServer.force_draw(false, 0.016)
		root.get_texture().get_image().save_png("%s/%s.png" % [a[1], j[0]])
		print("%s %d 毫秒" % [j[0], Time.get_ticks_msec() - t])
	return false
