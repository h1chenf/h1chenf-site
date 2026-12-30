extends RefCounted
## 把 /tmp/mocap/out/<名字>.bin 里的姿势直接画在游戏里的主角身上（试拍用），人的根照 json 里的 x 走。
var m: Node3D
var h: CharacterBody3D

func run(main: Node3D) -> void:
	m = main
	h = m.hero
	m.slow_ok = false
	m.sound.on = false
	h.pad.ghost = true
	var nm: String = m.args.get("play", "f1")
	await m.get_tree().physics_frame
	m.enter_room(m.args.get("room", "grey"))
	m.home()
	m.set_physics_process(false)
	h.pad.fake.clear()
	h.pad.clear()
	var x0: float = float(m.args.get("x0", "-3.0"))
	h.reset(Vector2(x0, 0.0), 1)
	for c: Node in m.find_children("*", "CanvasLayer", true, false):
		c.visible = false
	for f: Node in m.foes():
		if m.args.has("foe"):
			f.position.x = x0 + float(m.args["foe"])
		else:
			f.position.x = x0 + 60.0
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("/tmp/mocap/out/%s.json" % nm))
	var d: PackedFloat32Array = FileAccess.get_file_as_bytes("/tmp/mocap/out/%s.bin" % nm).to_float32_array()
	var dir: String = "/tmp/mocap/shots/%s" % m.args.get("as", nm)
	DirAccess.make_dir_recursive_absolute(dir)
	var near: float = float(m.args.get("near", "10.5"))
	var step: int = int(m.args.get("step", "1"))
	var from: int = int(m.args.get("from", "0"))
	var fig: Node3D = h.figure
	RenderingServer.render_loop_enabled = false
	for i: int in 40:
		m.tick()
	fig._d = d
	_plug(fig._sk, "/tmp/mocap/out/hero.plug.json", fig.ink)
	if info.has("sheath"):
		_sheath(fig, info["sheath"])
	var n: int = fig.frames()
	var xs: Array = info["x"]
	var cs: Array = info.get("cam", xs)
	var fs: Array = info.get("face", [])
	var cx: float = float(m.args.get("cx", "0.6"))
	var pan: float = float(m.args.get("pan", "1.0"))
	var to: int = int(m.args.get("to", str(n)))
	for i: int in range(0, mini(n, to)):
		h.position.x = x0 + float(xs[i])
		h.figure.position = Vector3.ZERO
		fig.show_frame(i, int(fs[i]) if fs.size() > i else 1)
		m.get_tree().call_group("foe", "step")
		m.cam.view = near
		m.cam._at = Vector2(x0 + float(cs[i]) * pan + cx, float(m.args.get("cy", "0.0")))
		m.cam.kick = Vector2.ZERO
		m.cam._place()
		if i % step == 0 and i >= from:
			RenderingServer.render_loop_enabled = true
			await RenderingServer.frame_post_draw
			m.get_viewport().get_texture().get_image().save_png("%s/%04d.png" % [dir, i + 1000])
			RenderingServer.render_loop_enabled = step == 1
	m.get_tree().quit()


## 刀鞘：一根扁方条，钉在骨头上，跟身子一样是黑的
func _sheath(fig: Node3D, q: Dictionary) -> void:
	var v: Callable = func(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2])
	var ba: BoneAttachment3D = BoneAttachment3D.new()
	fig._sk.add_child(ba)
	ba.bone_name = q["bone"]
	var x: Vector3 = v.call(q["dir"])
	var y: Vector3 = v.call(q["edge"])
	var z: Vector3 = x.cross(y)
	var o: Vector3 = v.call(q["at"])
	var L: float = float(q["len"])
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: Array = [[0.0, 0.034, 0.015], [L * 0.93, 0.032, 0.014], [L, 0.026, 0.010]]
	var P: Array = []
	for g: Array in rings:
		for c: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)]:
			P.append(o + x * g[0] + y * g[1] * c.x + z * g[2] * c.y)
	var quad: Callable = func(a: int, b: int, c: int, d: int) -> void:
		for k: int in [a, b, c, a, c, d, a, c, b, a, d, c]:
			st.add_vertex(P[k])
	for k: int in 2:
		for j: int in 4:
			quad.call(k * 4 + j, k * 4 + (j + 1) % 4, k * 4 + 4 + (j + 1) % 4, k * 4 + 4 + j)
	quad.call(0, 1, 2, 3)
	quad.call(8, 9, 10, 11)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = fig.ink
	ba.add_child(mi)


## 脸和头发之间透光的缝：拿脸那一片的外包壳堵上
func _plug(sk: Skeleton3D, path: String, ink: Material) -> void:
	if not FileAccess.file_exists(path):
		return
	var q: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for t: float in q["t"]:
		var i: int = int(t) * 3
		st.add_vertex(Vector3(q["v"][i], q["v"][i + 1], q["v"][i + 2]))
	var ba: BoneAttachment3D = BoneAttachment3D.new()
	sk.add_child(ba)
	ba.bone_name = "head"
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = ink
	ba.add_child(mi)
