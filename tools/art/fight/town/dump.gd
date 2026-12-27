extends RefCounted
## 走到要画的那一屏站定，把主角每个顶点在哪存成数，画从这里接着画。蒙皮那一段用的是上一层 dump.gd 里的。
##   godot --path taper --fixed-fps 60 -- --room=town --script=<这个文件> --out=<文件夹> [--x=20] [--wait=90] [--face=1]

func run(m: Node3D) -> void:
	var a: Dictionary = m.args
	var h: Node3D = m.hero
	var x: float = float(a.get("x", "20"))
	m.slow_ok = false
	m.set_physics_process(false)
	for c: Control in [m.hud, m.lab]:
		c.modulate.a = 0.0
	h.pad.ghost = true
	h.reset(Vector2(x, float(a.get("y", "1.35"))), int(a.get("face", "1")))
	m.cam.snap()
	for i: int in int(a.get("wait", "90")):
		m.tick()
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var path: String = str(a["out"]) + "/站"
	m.get_viewport().get_texture().get_image().save_png(path + ".png")
	var skin: RefCounted = (load((get_script() as GDScript).resource_path.get_base_dir().path_join("../dump.gd")) as GDScript).new()
	var file: FileAccess = FileAccess.open(path + ".bin", FileAccess.WRITE)
	var parts: Array = []
	for q: MeshInstance3D in h.figure.find_children("*", "MeshInstance3D", true, false):
		if q.skin == null:
			continue
		for s: int in q.mesh.get_surface_count():
			parts.append(skin._part("人", q, s, file))
	var c: Camera3D = m.cam
	FileAccess.open(path + ".json", FileAccess.WRITE).store_string(JSON.stringify({"parts": parts, "hero": [h.position.x, h.position.y],
		"cam": {"eye": [c.position.x, c.position.y, c.position.z], "tilt": c.rotation.x, "fov": c.fov}}, " "))
	m.get_tree().quit()
