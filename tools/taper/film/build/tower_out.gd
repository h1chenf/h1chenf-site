extends SceneTree
## 把第一章那座烛塔的点和面单拿出来，塔脚挪到原点，存成一个文件给 build_far.py 用。跑法见 build.sh
func _init() -> void:
	var s: Node = (load("res://world/chapter1.scn") as PackedScene).instantiate()
	var root: Node3D = Node3D.new()
	root.name = "塔"
	var src: MeshInstance3D = s.get_node("tower")
	var out: ArrayMesh = ArrayMesh.new()
	for k: int in src.mesh.get_surface_count():
		var a: Array = src.mesh.surface_get_arrays(k)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		for i: int in v.size():
			v[i] -= Vector3(215, 2, -700)
		a[Mesh.ARRAY_VERTEX] = v
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var f: FileAccess = FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	var a0: Array = out.surface_get_arrays(0)
	var v0: PackedVector3Array = a0[Mesh.ARRAY_VERTEX]
	var i0: PackedInt32Array = a0[Mesh.ARRAY_INDEX]
	f.store_32(v0.size())
	f.store_32(i0.size())
	f.store_buffer(v0.to_byte_array())
	f.store_buffer(i0.to_byte_array())
	f.close()
	print("面数 ", i0.size() / 3, " 点 ", v0.size(), " 色 ", (a0[Mesh.ARRAY_COLOR] as PackedColorArray).size(), " 层 ", src.mesh.get_surface_count())
	quit()
