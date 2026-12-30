extends RefCounted
## 几副身子站在一间房里放同一条动作：--who=名字:glb:往右几米[:往里几米],…
var m: Node3D

func run(main: Node3D) -> void:
	m = main
	m.slow_ok = false
	m.sound.on = false
	m.hero.pad.ghost = true
	await m.get_tree().physics_frame
	m.enter_room("grey")
	m.home()
	m.set_physics_process(false)
	m.hero.pad.fake.clear()
	m.hero.pad.clear()
	var x0: float = float(m.args.get("x0", "-3.0"))
	m.hero.reset(Vector2(x0, 0.0), 1)
	for c: Node in m.find_children("*", "CanvasLayer", true, false):
		c.visible = false
	for f: Node in m.foes():
		f.position.x = x0 + 60.0
	var dir: String = "/tmp/mocap/shots/%s" % m.args["as"]
	DirAccess.make_dir_recursive_absolute(dir)
	var from: int = int(m.args.get("from", "0"))
	var to: int = int(m.args.get("to", "99999"))
	var step: int = int(m.args.get("step", "1"))
	RenderingServer.render_loop_enabled = false
	for i: int in 40:
		m.tick()
	m.hero.figure.visible = false
	var ink: Material = m.hero.figure.ink
	var B: Array = []
	for w: String in String(m.args["who"]).split(","):
		var q: PackedStringArray = w.split(":")
		var doc: GLTFDocument = GLTFDocument.new()
		var st: GLTFState = GLTFState.new()
		doc.append_from_file(q[1], st)
		var n: Node3D = doc.generate_scene(st)
		m.hero.get_parent().add_child(n)
		var sk: Skeleton3D = n.find_children("*", "Skeleton3D", true, false)[0]
		var fist: MeshInstance3D = null
		for x: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
			x.material_override = ink
			x.custom_aabb = AABB(Vector3(-5, -2, -5), Vector3(10, 6, 10))
			if x.get_blend_shape_count() >= 2:
				fist = x
		var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("/tmp/mocap/out/%s.json" % q[0]))
		var d: PackedFloat32Array = FileAccess.get_file_as_bytes("/tmp/mocap/out/%s.bin" % q[0]).to_float32_array()
		var at: PackedInt32Array = []
		for nm: String in info["bones"]:
			at.append(sk.find_bone(nm))
		_plug(sk, String(q[1]).replace(".glb", ".plug.json"), ink)
		if info.has("sheath"):
			_clip(sk, info["sheath"], ink)
		B.append({"n": n, "sk": sk, "fist": fist, "d": d, "at": at, "x": info["x"], "off": float(q[2]), "z": float(q[3]) if q.size() > 3 else 0.0, "z0": m.hero.position.z, "cam": info["cam"]})
	var N: int = (B[0]["x"] as Array).size()
	for i: int in range(from, mini(N, to)):
		if (i - from) % step != 0:
			continue
		for b: Dictionary in B:
			b["n"].position = Vector3(x0 + b["off"] + float(b["x"][i]), 0.0, b["z0"] + b["z"])
			var k: int = i * (b["at"].size() * 7 + 2)
			for j: int in b["at"]:
				b["sk"].set_bone_pose_position(j, Vector3(b["d"][k], b["d"][k + 1], b["d"][k + 2]))
				b["sk"].set_bone_pose_rotation(j, Quaternion(b["d"][k + 3], b["d"][k + 4], b["d"][k + 5], b["d"][k + 6]))
				k += 7
			if b["fist"] != null:
				b["fist"].set_blend_shape_value(0, b["d"][k])
				b["fist"].set_blend_shape_value(1, b["d"][k + 1])
		m.cam.view = float(m.args.get("near", "4.4"))
		m.cam._at = Vector2(x0 + float(B[int(m.args.get("lead", "0"))]["cam"][i]) + float(m.args.get("cx", "0")), float(m.args.get("cy", "0")))
		m.cam.kick = Vector2.ZERO
		m.cam._place()
		RenderingServer.render_loop_enabled = true
		await RenderingServer.frame_post_draw
		m.get_viewport().get_texture().get_image().save_png("%s/%04d.png" % [dir, i + 1000])
	m.get_tree().quit()


func _clip(sk: Skeleton3D, q: Dictionary, ink: Material) -> void:
	var v: Callable = func(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2])
	var ba: BoneAttachment3D = BoneAttachment3D.new()
	sk.add_child(ba)
	ba.bone_name = q["bone"]
	var x: Vector3 = v.call(q["dir"])
	var y: Vector3 = v.call(q["edge"])
	var bx: BoxMesh = BoxMesh.new()
	bx.size = Vector3(float(q["len"]), 0.066, 0.028)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = bx
	mi.material_override = ink
	mi.transform = Transform3D(Basis(x, y, x.cross(y)), (v.call(q["at"]) as Vector3) + x * float(q["len"]) * 0.5)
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
