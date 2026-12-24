extends Node3D
## 按 cells.json 一格一格出图（透明底）。用法：-- 数据目录
var dir := ""
func f32(p: String) -> PackedFloat32Array: return FileAccess.get_file_as_bytes(dir + "/" + p).to_float32_array()
func v3(p: String) -> PackedVector3Array:
	var a := f32(p); var o := PackedVector3Array(); o.resize(a.size() / 3)
	for i in o.size(): o[i] = Vector3(a[i * 3], a[i * 3 + 1], a[i * 3 + 2])
	return o
func v2(p: String) -> PackedVector2Array:
	var a := f32(p); var o := PackedVector2Array(); o.resize(a.size() / 2)
	for i in o.size(): o[i] = Vector2(a[i * 2], a[i * 2 + 1])
	return o
func mat(sh: String) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://" + sh); return m
func tex(p: String) -> ImageTexture:
	var i := Image.load_from_file(p); i.generate_mipmaps(); return ImageTexture.create_from_image(i)
func mesh(pos: PackedVector3Array, nor: PackedVector3Array, uv: PackedVector2Array, idx: PackedInt32Array, col := PackedColorArray()) -> ArrayMesh:
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = pos; a[Mesh.ARRAY_NORMAL] = nor; a[Mesh.ARRAY_INDEX] = idx
	if uv.size(): a[Mesh.ARRAY_TEX_UV] = uv
	if col.size(): a[Mesh.ARRAY_COLOR] = col
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); return m
func _ready() -> void:
	dir = OS.get_cmdline_user_args()[0]
	var J: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/cells.json"))
	var idx := FileAccess.get_file_as_bytes(dir + "/b_idx.bin").to_int32_array(); var uv := v2("b_uv.bin"); var ao := f32("b_ao.bin")
	var col := PackedColorArray(); col.resize(ao.size())
	for i in ao.size(): col[i] = Color(ao[i], ao[i], ao[i])
	var sm := mesh(v3("s_pos.bin"), v3("s_nor.bin"), v2("s_uv.bin"), FileAccess.get_file_as_bytes(dir + "/s_idx.bin").to_int32_array())
	var hidx := FileAccess.get_file_as_bytes(dir + "/h_idx.bin").to_int32_array()
	var bm := mat("tailor_skin.gdshader"); bm.set_shader_parameter("tex", tex(J.tex)); bm.set_shader_parameter("nrm", tex(J.nrm))
	for k in J.get("boss_params", {}): var v: Variant = J.boss_params[k]; bm.set_shader_parameter(k, Vector3(v[0], v[1], v[2]) if v is Array else v)
	var st := tex(J.stex); var im := mat("hero_ink.gdshader")
	var vp := SubViewport.new(); vp.own_world_3d = true; vp.transparent_bg = true; vp.msaa_3d = Viewport.MSAA_4X; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(vp)
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color(0, 0, 0, 0); vp.add_child(env)
	var cam := Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.near = 0.1; cam.far = 60; vp.add_child(cam); cam.current = true
	for L in J.lights:
		var d := DirectionalLight3D.new(); vp.add_child(d); d.look_at_from_position(Vector3(L.from[0], L.from[1], L.from[2]), Vector3.ZERO); d.light_energy = L.e; d.light_color = Color(L.c[0], L.c[1], L.c[2]); d.shadow_enabled = L.sh
		d.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL; d.directional_shadow_max_distance = 40; d.shadow_bias = 0.04; d.shadow_normal_bias = 1.2; d.shadow_blur = 1.6
	var root := Node3D.new(); vp.add_child(root)
	for c in J.cells:
		for q in root.get_children(): root.remove_child(q); q.queue_free()
		vp.size = Vector2i(int(c.w), int(c.h)); cam.size = float(c.h) / float(c.ppm); cam.position = Vector3(c.cx, c.cy, 20)
		var a := float(c.get("yaw", 0.0)); 
		if a != 0.0: cam.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(a)), Vector3(c.cx, c.cy, c.get("cz", 0.0)) + Basis(Vector3.UP, deg_to_rad(a)) * Vector3(0, 0, 20))
		else: cam.rotation = Vector3.ZERO
		if c.get("boss", "") != "":
			var mi := MeshInstance3D.new(); mi.mesh = mesh(v3(c.boss + "_p.bin"), v3(c.boss + "_n.bin"), uv, idx, col); mi.material_override = bm; root.add_child(mi)
		for b in c.blades:
			var mi2 := MeshInstance3D.new(); mi2.mesh = sm; var m2 := mat("shears.gdshader"); m2.set_shader_parameter("tex", st); m2.set_shader_parameter("glint", b.get("glint", 0.0)); mi2.material_override = m2
			var t: Array = b.t; mi2.transform = Transform3D(Basis(Vector3(t[0], t[1], t[2]), Vector3(t[3], t[4], t[5]), Vector3(t[6], t[7], t[8])), Vector3(t[9], t[10], t[11])); root.add_child(mi2)
		for h in c.get("heroes", []):
			var mi3 := MeshInstance3D.new(); mi3.mesh = mesh(v3(h + "_p.bin"), v3(h + "_n.bin"), PackedVector2Array(), hidx); mi3.material_override = im; root.add_child(mi3)
		for k in 3: await RenderingServer.frame_post_draw
		var img := vp.get_texture().get_image(); img.save_png(c.out); print(c.out)
	get_tree().quit()
