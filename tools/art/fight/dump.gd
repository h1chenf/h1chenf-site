extends RefCounted
## 真打一遍，停在要画的那一格，把那一格的镜头、两副身子每个顶点在哪（和没摆姿势时在哪）存成数，画从这里接着画。
##   godot --path taper --fixed-fps 60 -- --script=<这个文件> --out=<文件夹> [--gap=3.0] [--x=-1.7] [--at=84]
## at 是从鹤起手点墨数的第几格：72 架住，84 喙尖碰地。多写几格用逗号隔开。

func run(m: Node3D) -> void:
	var a: Dictionary = m.args
	var out: String = a["out"]
	m.slow_ok = false
	m.set_physics_process(false)
	for c: Control in [m.hud, m.lab]:
		c.modulate.a = 0.0
	var h: Node3D = m.hero
	var f: Node3D = m.foes()[0]
	h.pad.ghost = true
	var hx: float = float(a.get("x", "-1.7"))
	h.reset(Vector2(hx, 0.0))
	f.position.x = hx + float(a.get("gap", "3.0"))
	f.passive = true
	f.facing = -1
	f._play("idle", "idle")
	m.cam.snap()
	for i: int in 30:
		m.tick()
	f._play("dianmo", "dianmo")
	var want: Array = Array(str(a.get("at", "84")).split(",")).map(func(s: String) -> int: return int(s))
	var clash: Array = []
	h.parried.connect(func(at: Vector2) -> void: clash.append([at.x, at.y]))
	var hit: int = 0
	RenderingServer.render_loop_enabled = false          # 要配 --fixed-fps：走的时候不画，只画要存的那一格
	for i: int in range(1, int(want.max()) + 1):
		if i == 67:                                      # 出手前一格按架刀
			h.pad.press("parry")
		m.tick()
		if not clash.is_empty() and hit == 0:
			hit = i
		if i in want:
			await _save(m, "%s/%03d" % [out, i], {"tick": i, "clash_tick": hit, "clash": clash, "crane": f.state, "crane_t": f.t,
				"hero_x": h.position.x, "crane_x": f.position.x, "tip": [f.at("tip").x, f.at("tip").y]})
	m.get_tree().quit()


func _save(m: Node3D, path: String, info: Dictionary) -> void:
	RenderingServer.render_loop_enabled = true
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	m.get_viewport().get_texture().get_image().save_png(path + ".png")
	RenderingServer.render_loop_enabled = false
	var c: Camera3D = m.cam
	info["cam"] = {"eye": [c.position.x, c.position.y, c.position.z], "tilt": c.rotation.x, "fov": c.fov, "view": c.view}
	var file: FileAccess = FileAccess.open(path + ".bin", FileAccess.WRITE)
	var parts: Array = []
	for who: Array in [["人", m.hero.figure], ["鹤", m.foes()[0].figure]]:
		for x: MeshInstance3D in who[1].find_children("*", "MeshInstance3D", true, false):
			if x.skin == null:
				continue
			for s: int in x.mesh.get_surface_count():
				parts.append(_part(who[0], x, s, file))
	info["parts"] = parts
	var j: FileAccess = FileAccess.open(path + ".json", FileAccess.WRITE)
	j.store_string(JSON.stringify(info, " "))


## 一块面：显卡怎么算蒙皮，这里照着算一遍。
func _part(who: String, x: MeshInstance3D, s: int, file: FileAccess) -> Dictionary:
	var arr: Array = x.mesh.surface_get_arrays(s)
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var rest: PackedVector3Array = v.duplicate()
	for b: int in x.get_blend_shape_count():
		var k: float = x.get_blend_shape_value(b)
		if absf(k) < 0.0001:
			continue
		var to: Array = (x.mesh as ArrayMesh).surface_get_blend_shape_arrays(s)[b]
		var rel: bool = (x.mesh as ArrayMesh).blend_shape_mode == Mesh.BLEND_SHAPE_MODE_RELATIVE
		for i: int in v.size():
			v[i] += (to[Mesh.ARRAY_VERTEX][i] - (Vector3.ZERO if rel else rest[i])) * k
	var sk: Skeleton3D = x.get_node(x.skeleton)
	var mats: Array[Transform3D] = []
	for b: int in x.skin.get_bind_count():
		var id: int = x.skin.get_bind_bone(b)
		if id < 0:
			id = sk.find_bone(x.skin.get_bind_name(b))
		mats.append(sk.global_transform * sk.get_bone_global_pose(id) * x.skin.get_bind_pose(b))
	var bones: PackedInt32Array = arr[Mesh.ARRAY_BONES]
	var w: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
	var per: int = bones.size() / v.size()
	var av: PackedVector3Array = []
	var an: PackedVector3Array = []
	av.resize(v.size())
	an.resize(v.size())
	for i: int in v.size():
		var p: Vector3 = Vector3.ZERO
		var q: Vector3 = Vector3.ZERO
		for k: int in per:
			var g: float = w[i * per + k]
			if g > 0.0:
				var t: Transform3D = mats[bones[i * per + k]]
				p += t * v[i] * g
				q += t.basis * n[i] * g
		av[i] = p
		an[i] = q.normalized()
	var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	var mat: Material = x.mesh.surface_get_material(s)
	var from: int = file.get_position()
	for d: PackedByteArray in [av.to_byte_array(), an.to_byte_array(), rest.to_byte_array(), idx.to_byte_array()]:
		file.store_buffer(d)
	return {"who": who, "mesh": x.name, "mat": mat.resource_name if mat != null else "", "verts": v.size(), "tris": idx.size() / 3, "from": from}
