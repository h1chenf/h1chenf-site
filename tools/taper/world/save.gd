extends SceneTree
## 把 pack.py 打的那包数存成游戏直接读的场景。godot --headless --path taper --script <这个文件> -- <包> <存到哪>


func _init() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var f: FileAccess = FileAccess.open(a[0], FileAccess.READ)
	var root: Node3D = Node3D.new()
	root.name = "chapter1"
	for k: int in f.get_32():
		var id: String = f.get_buffer(f.get_32()).get_string_from_utf8()
		var nv: int = f.get_32()
		var ni: int = f.get_32()
		var pos: PackedVector3Array = f.get_buffer(nv * 12).to_vector3_array()
		var raw: PackedByteArray = f.get_buffer(nv * 3)
		var col: PackedColorArray = PackedColorArray()
		col.resize(nv)
		for i: int in nv:
			col[i] = Color8(raw[i * 3], raw[i * 3 + 1], raw[i * 3 + 2])
		var arrays: Array = []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = pos
		arrays[Mesh.ARRAY_COLOR] = col
		arrays[Mesh.ARRAY_INDEX] = f.get_buffer(ni * 4).to_int32_array()
		var mesh: ArrayMesh = ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var m: MeshInstance3D = MeshInstance3D.new()
		m.name = id
		m.mesh = mesh
		root.add_child(m)
		m.owner = root
	for i: int in f.get_32():
		var p: Marker3D = Marker3D.new()
		p.name = "lamp_%d" % i
		p.position = Vector3(f.get_float(), f.get_float(), f.get_float())
		root.add_child(p)
		p.owner = root
	var s: PackedScene = PackedScene.new()
	s.pack(root)
	var err: int = ResourceSaver.save(s, a[1], ResourceSaver.FLAG_COMPRESS)
	print("存好了 %s %s，%d 块" % [a[1], error_string(err), root.get_child_count()])
	root.free()
	quit(err)
