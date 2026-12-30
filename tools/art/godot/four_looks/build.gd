extends SceneTree
## 把 Blender 那边导出来的数据拼成 Godot 的场景和网格，存进 data/。改了数据跑一次：
##   godot --headless --path . -s build.gd -- 数据目录 [stage] [strokes]
## 数据目录里要有 stage/（mesh.py 出的）、strokes/（strokes.py、body_strokes.py 出的）。

var from: String


func _init() -> void:
	var a := OS.get_cmdline_user_args()
	from = a[0]
	if a.size() < 2 or a.has("stage"):
		_stage()
	if a.size() < 2 or a.has("strokes"):
		_strokes()
	quit()


func _slice(b: PackedByteArray, q: Array) -> PackedByteArray:
	return b.slice(int(q[0]), int(q[0]) + int(q[1]))


static func v3(f: PackedFloat32Array) -> PackedVector3Array:
	var o := PackedVector3Array()
	o.resize(f.size() / 3)
	for i in o.size():
		o[i] = Vector3(f[i * 3], f[i * 3 + 1], f[i * 3 + 2])
	return o


static func v2(f: PackedFloat32Array) -> PackedVector2Array:
	var o := PackedVector2Array()
	o.resize(f.size() / 2)
	for i in o.size():
		o[i] = Vector2(f[i * 2], f[i * 2 + 1])
	return o


static func col(f: PackedFloat32Array) -> PackedColorArray:
	var o := PackedColorArray()
	o.resize(f.size() / 4)
	for i in o.size():
		o[i] = Color(f[i * 4], f[i * 4 + 1], f[i * 4 + 2], f[i * 4 + 3])
	return o


func _place(n: Dictionary) -> Transform3D:
	var b: Array = n["b"]
	return Transform3D(Basis(Vector3(b[0], b[1], b[2]), Vector3(b[3], b[4], b[5]), Vector3(b[6], b[7], b[8])), Vector3(n["t"][0], n["t"][1], n["t"][2]))


func _stage() -> void:
	var list: Array = JSON.parse_string(FileAccess.get_file_as_string(from + "/stage/stage.json"))
	var b := FileAccess.get_file_as_bytes(from + "/stage/stage.bin")
	var root := Node3D.new()
	root.name = "戏台"
	for n: Dictionary in list:
		var m := ArrayMesh.new()
		for s: Dictionary in n["surfaces"]:
			var a := []
			a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX] = v3(_slice(b, s["pos"]).to_float32_array())
			a[Mesh.ARRAY_NORMAL] = v3(_slice(b, s["nor"]).to_float32_array())
			a[Mesh.ARRAY_TEX_UV] = v2(_slice(b, s["uv"]).to_float32_array())
			a[Mesh.ARRAY_COLOR] = col(_slice(b, s["col"]).to_float32_array())
			a[Mesh.ARRAY_INDEX] = _slice(b, s["idx"]).to_int32_array()
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
			m.surface_set_name(m.get_surface_count() - 1, s["mat"])
		var o := MeshInstance3D.new()
		o.name = n["name"]
		o.mesh = m
		o.transform = _place(n)
		o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(o)
		o.owner = root
	var p := PackedScene.new()
	p.pack(root)
	print("stage ", ResourceSaver.save(p, "res://data/stage.scn", ResourceSaver.FLAG_COMPRESS))


## 笔画：一条折线拆成一串四边形，每个折点两个顶点（左、右）。
##   pos 折点；NORMAL 那块面朝哪；TANGENT.xyz 笔往哪走，w 左边还是右边；UV 第几类、沿线走了多远（像素）；
##   UV2 半宽（1080p 的像素）、随机数；COLOR 颜色和浓淡；骨头和权重（人身上的才有）
func _strokes() -> void:
	for f in DirAccess.get_files_at(from + "/strokes"):
		if not f.ends_with(".json"):
			continue
		var j: Array = JSON.parse_string(FileAccess.get_file_as_string(from + "/strokes/" + f))
		var b := FileAccess.get_file_as_bytes(from + "/strokes/" + f.replace(".json", ".bin"))
		var out := {}
		for n: Dictionary in j:
			var P := _slice(b, n["pos"]).to_float32_array()
			var N := _slice(b, n["nor"]).to_float32_array()
			var D := _slice(b, n["dir"]).to_float32_array()
			var A := _slice(b, n["a"]).to_float32_array()          # 种类、走了多远、半宽、随机数
			var C := _slice(b, n["col"]).to_float32_array()
			var L := _slice(b, n["off"]).to_int32_array()
			var c := P.size() / 3
			var pos := PackedVector3Array(); pos.resize(c * 2)
			var nor := PackedVector3Array(); nor.resize(c * 2)
			var tan := PackedFloat32Array(); tan.resize(c * 8)
			var uv := PackedVector2Array(); uv.resize(c * 2)
			var uv2 := PackedVector2Array(); uv2.resize(c * 2)
			var co := PackedColorArray(); co.resize(c * 2)
			for i in c:
				for k in 2:
					var v := i * 2 + k
					pos[v] = Vector3(P[i * 3], P[i * 3 + 1], P[i * 3 + 2])
					nor[v] = Vector3(N[i * 3], N[i * 3 + 1], N[i * 3 + 2])
					tan[v * 4] = D[i * 3]
					tan[v * 4 + 1] = D[i * 3 + 1]
					tan[v * 4 + 2] = D[i * 3 + 2]
					tan[v * 4 + 3] = 1.0 if k == 0 else -1.0
					uv[v] = Vector2(A[i * 4], A[i * 4 + 1])
					uv2[v] = Vector2(A[i * 4 + 2], A[i * 4 + 3])
					co[v] = Color(C[i * 4], C[i * 4 + 1], C[i * 4 + 2], C[i * 4 + 3])
			var idx := PackedInt32Array()
			for l in L.size() - 1:
				for i in range(L[l], L[l + 1] - 1):
					var v := i * 2
					idx.append_array([v, v + 1, v + 2, v + 1, v + 3, v + 2])
			var a := []
			a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX] = pos
			a[Mesh.ARRAY_NORMAL] = nor
			a[Mesh.ARRAY_TANGENT] = tan
			a[Mesh.ARRAY_TEX_UV] = uv
			a[Mesh.ARRAY_TEX_UV2] = uv2
			a[Mesh.ARRAY_COLOR] = co
			a[Mesh.ARRAY_INDEX] = idx
			if n.has("bone"):
				var B := _slice(b, n["bone"]).to_int32_array()
				var W := _slice(b, n["weight"]).to_float32_array()
				var bb := PackedInt32Array(); bb.resize(c * 8)
				var ww := PackedFloat32Array(); ww.resize(c * 8)
				for i in c:
					for k in 8:
						bb[i * 8 + k] = B[i * 4 + k % 4]
						ww[i * 8 + k] = W[i * 4 + k % 4]
				a[Mesh.ARRAY_BONES] = bb
				a[Mesh.ARRAY_WEIGHTS] = ww
			var m := ArrayMesh.new()
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
			out[n["name"]] = m
		var r := StrokeBook.new()
		r.meshes = out
		print(f, " ", out.size(), " ", ResourceSaver.save(r, "res://data/" + f.replace(".json", ".res"), ResourceSaver.FLAG_COMPRESS))
