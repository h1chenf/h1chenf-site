extends SceneTree
## 交货前查带骨架的 .glb：check.sh 模型.glb …
## 前头加一个 feet=低,高（米）：另量这一段高度里的点（人踩的板）挪多少，吊着让人走的板要在三厘米以内
## 查四样：骨头多少根、一个点跟几根；静止的时候骨架不改样子（每根的静止位置乘上蒙皮记的那份，得是原样）；动起来哪儿也不撕开（同一处的点跑到一处）；晃得多大。

func _initialize() -> void:
	_run()


var feet: Vector2 = Vector2.ZERO


func _run() -> void:
	await process_frame
	var bad: int = 0
	for path: String in OS.get_cmdline_user_args():
		if path.begins_with("feet="):
			var q: PackedStringArray = path.trim_prefix("feet=").split(",")
			feet = Vector2(float(q[0]), float(q[1]))
			continue
		var doc: GLTFDocument = GLTFDocument.new()
		var st: GLTFState = GLTFState.new()
		if doc.append_from_file(path, st) != OK:
			print("打不开 ", path); bad += 1
			continue
		var scene: Node3D = doc.generate_scene(st)
		root.add_child(scene)
		var skel: Array[Node] = scene.find_children("*", "Skeleton3D", true, false)
		print(path.get_file(), "：", skel.size(), " 副骨架")
		for sk: Skeleton3D in skel:
			var sway: RopeSway = RopeSway.new()
			sway.always = true
			scene.add_child(sway)
			sway.take(sk)
			sway.set_physics_process(false)
			for mi: MeshInstance3D in sk.find_children("*", "MeshInstance3D", true, false):
				bad += _look(sk, mi, sway)
		scene.free()
	print("有 %d 处不对" % bad if bad else "全部通过")
	quit(1 if bad else 0)


func _look(sk: Skeleton3D, mi: MeshInstance3D, sway: RopeSway) -> int:
	var bad: int = 0
	var skin: Skin = mi.skin
	var a: Array = mi.mesh.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var bo: PackedInt32Array = a[Mesh.ARRAY_BONES]
	var we: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
	var per: int = bo.size() / v.size()
	var most: int = 0
	for i: int in v.size():
		var c: int = 0
		for k: int in per:
			c += 1 if we[i * per + k] > 0.001 else 0
		most = maxi(most, c)
	var bind: Dictionary[int, int] = {}
	for b: int in skin.get_bind_count():
		bind[b] = skin.get_bind_bone(b) if skin.get_bind_bone(b) >= 0 else sk.find_bone(skin.get_bind_name(b))
	var pose: Callable = func() -> PackedVector3Array:
		var m: Array[Transform3D] = []
		for b: int in skin.get_bind_count():
			m.append(sk.get_bone_global_pose(bind[b]) * skin.get_bind_pose(b))
		var o: PackedVector3Array = PackedVector3Array()
		o.resize(v.size())
		for i: int in v.size():
			var q: Vector3 = Vector3.ZERO
			for k: int in per:
				if we[i * per + k] > 0.0:
					q += (m[bo[i * per + k]] * v[i]) * we[i * per + k]
			o[i] = q
		return o
	var still: PackedVector3Array = pose.call()
	var off: float = 0.0
	for i: int in v.size():
		off = maxf(off, still[i].distance_to(v[i]))
	var name_: String = mi.name
	print("  ", name_, "：骨头 ", sk.get_bone_count(), " 根，一个点最多跟 ", most, " 根，", a[Mesh.ARRAY_INDEX].size() / 3, " 个三角，静止时最多差 %.5f 米" % off)
	if sk.get_bone_count() > 32 or most > 4 or off > 0.0005:
		print("    不对：骨头最多 32 根，一个点最多 4 根，静止时要一点不差"); bad += 1
	# 同一处的点（展开的接缝两边、板和绑着它的绳）动起来还得在一处
	var cell: Dictionary[Vector3i, PackedInt32Array] = {}
	for i: int in v.size():
		cell.get_or_add(Vector3i((v[i] / 0.03).round()), PackedInt32Array()).append(i)
	for w: float in [1.0, 2.0]:
		sway.wind = w
		var far: float = 0.0
		var up: float = 0.0
		var tread: float = 0.0
		var tear: float = 0.0
		for f: int in 24:
			sway.step(f * 1.37)
			var o: PackedVector3Array = pose.call()
			for i: int in v.size():
				far = maxf(far, o[i].distance_to(v[i]))
				up = maxf(up, absf(o[i].y - v[i].y))
				if v[i].y > feet.x and v[i].y < feet.y:
					tread = maxf(tread, o[i].distance_to(v[i]))
			for c: PackedInt32Array in cell.values():
				for j: int in range(1, c.size()):
					tear = maxf(tear, absf(o[c[j]].distance_to(o[c[0]]) - v[c[j]].distance_to(v[c[0]])))
		print("    风 %.0f：最多挪 %.3f 米，其中上下 %.3f 米；挨着的点最多错开 %.4f 米" % [w, far, up, tear])
		if feet != Vector2.ZERO:
			print("      人踩的板最多挪 %.3f 米" % tread)
		if tear > 0.02:
			print("    不对：有地方撕开了"); bad += 1
	sway.wind = 0.0
	sway.step(3.0)
	if not sway._rafts.is_empty():
		bad += _walk(sway, v, cell, pose)
	return bad


## 浮桥：一个人从左走到右，当中跳一下。沉多深、撕没撕开、问出来的 dip 跟板真动的对不对得上
func _walk(sway: RopeSway, v: PackedVector3Array, cell: Dictionary[Vector3i, PackedInt32Array], pose: Callable) -> int:
	var a: float = sway._rafts[0]["x"] - 1.2
	var b: float = sway._rafts[-1]["x"] + 1.0
	var deep: float = 0.0
	var tear: float = 0.0
	var miss: float = 0.0
	for f: int in 240:
		var x: float = lerpf(a, b, f / 239.0)
		if f < 118 or f > 150:
			sway.stand(x)
		if f == 151:
			sway.land(x)
		sway._float(1.0 / 60.0)
		sway.step(3.0)
		var d: float = sway.dip(x)
		deep = minf(deep, d)
		if f % 12 != 0:
			continue
		var o: PackedVector3Array = pose.call()
		for c: PackedInt32Array in cell.values():
			for j: int in range(1, c.size()):
				tear = maxf(tear, absf(o[c[j]].distance_to(o[c[0]]) - v[c[j]].distance_to(v[c[0]])))
		var top: int = -1
		for i: int in v.size():
			if absf(v[i].x - x) < 0.05 and absf(v[i].z) < 0.3 and (top < 0 or v[i].y > v[top].y):
				top = i
		if top >= 0:
			miss = maxf(miss, absf(o[top].y - v[top].y - d))
	print("    有人走过去：脚下最多沉 %.3f 米；挨着的点最多错开 %.4f 米；dip 跟板差 %.4f 米" % [-deep, tear, miss])
	if tear > 0.02 or miss > 0.008:
		print("    不对：撕开了，或者 dip 说的跟板对不上")
		return 1
	return 0
