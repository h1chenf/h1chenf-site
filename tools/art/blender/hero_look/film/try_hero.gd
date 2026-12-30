extends RefCounted
## 试看主角新样子：把一整个人（.glb，不会动）摆进残石古亭，拿掉现在的小人，拍图。只在云端用，不进仓库。
##   --glb=名:文件,…  --at=站哪  --pics=图名:一屏几米高:镜头对着哪:脚在屏幕从下往上几成,…
const SHADE: String = "res://rooms/film/try_cloth.gdshader"
const DIR: String = "res://rooms/film/try/"
## 料子：[哪张布, 一米铺几张, 多深, 花纹多明显, 糙, 凹凸, 反光, 金属, 湿]
const KINDS: Dictionary[String, Array] = {
	"影衣": ["rough_linen", 3.0, 0.0040, 0.5, 0.96, 1.2, 0.10, 0.0, 0.0], "影衣里": ["", 1.0, 0.0010, 0.0, 0.96, 0.0, 0.05, 0.0, 0.0],
	"影裤": ["rough_linen", 3.7, 0.0026, 0.5, 0.96, 1.0, 0.10, 0.0, 0.0], "影靴": ["brown_leather", 2.5, 0.0024, 0.4, 0.90, 0.8, 0.14, 0.0, 0.0], "影发": ["", 1.0, 0.0022, 0.0, 0.70, 0.0, 0.20, 0.0, 0.0],
	"影": ["", 1.0, 0.0018, 0.0, 0.90, 0.0, 0.12, 0.0, 0.0], "发": ["", 1.0, 0.0016, 0.0, 0.50, 0.0, 0.45, 0.0, 0.0], "发底": ["", 1.0, 0.0012, 0.0, 0.6, 0.0, 0.3, 0.0, 0.0],
	"上衣": ["rough_linen", 3.7, 0.022, 0.6, 0.85, 1.0, 0.30, 0.0, 0.6], "上衣里": ["rough_linen", 3.7, 0.012, 0.6, 0.9, 1.0, 0.2, 0.0, 0.0],
	"袍": ["rough_linen", 3.7, 0.022, 0.6, 0.85, 1.0, 0.30, 0.0, 0.6], "袍里": ["rough_linen", 3.7, 0.012, 0.6, 0.9, 1.0, 0.2, 0.0, 0.0],
	"边": ["rough_linen", 5.0, 0.011, 0.5, 0.8, 0.8, 0.3, 0.0, 0.5], "中衣": ["rough_linen", 4.5, 0.20, 0.4, 0.9, 0.7, 0.2, 0.0, 0.2],
	"腰封": ["rough_linen", 4.5, 0.009, 0.5, 0.75, 1.0, 0.35, 0.0, 0.4], "裤": ["rough_linen", 3.7, 0.009, 0.5, 0.88, 1.0, 0.25, 0.0, 0.3], "裤里": ["rough_linen", 3.7, 0.006, 0.5, 0.9, 1.0, 0.2, 0.0, 0.0],
	"绑腿": ["rough_linen", 4.5, 0.018, 0.6, 0.85, 1.0, 0.25, 0.0, 0.3], "靴": ["brown_leather", 2.5, 0.006, 0.5, 0.78, 0.8, 0.30, 0.0, 0.3], "靴底": ["brown_leather", 2.5, 0.004, 0.5, 0.8, 0.7, 0.3, 0.0, 0.3],
	"褂": ["rough_linen", 3.0, 0.012, 0.6, 0.82, 1.0, 0.30, 0.0, 0.6], "褂里": ["rough_linen", 3.0, 0.008, 0.6, 0.9, 1.0, 0.2, 0.0, 0.0], "褂边": ["rough_linen", 5.0, 0.008, 0.5, 0.8, 0.8, 0.3, 0.0, 0.5],
	"引线": ["", 1.0, 0.0016, 0.0, 0.92, 0.0, 0.14, 0.0, 0.0], "刀把": ["", 1.0, 0.006, 0.0, 0.62, 0.0, 0.4, 0.0, 0.2], "刀环": ["brown_leather", 6.0, 0.10, 0.5, 0.42, 0.4, 0.5, 1.0, 0.0],
	"刀身": ["brown_leather", 3.0, 0.30, 0.5, 0.40, 0.15, 0.5, 1.0, 0.0], "刃": ["", 3.0, 0.55, 0.0, 0.28, 0.0, 0.5, 1.0, 0.0],
	"缠布": ["rough_linen", 9.0, 0.040, 0.6, 0.9, 1.0, 0.2, 0.0, 0.3], "扣": ["brown_leather", 5.0, 0.007, 0.6, 0.5, 0.8, 0.45, 0.0, 0.3], "背带": ["brown_leather", 5.0, 0.007, 0.6, 0.5, 0.8, 0.45, 0.0, 0.5],
}
var _tex: Dictionary[String, ImageTexture] = {}
var edge: Vector2 = Vector2.ZERO

func _img(n: String) -> ImageTexture:
	if not _tex.has(n):
		var im: Image = Image.load_from_file(ProjectSettings.globalize_path(DIR + n))
		im.generate_mipmaps("nor" in n)
		_tex[n] = ImageTexture.create_from_image(im)
	return _tex[n]

func _mat(nm: String, gain: float) -> ShaderMaterial:
	var k: Array = KINDS.get(nm, KINDS["影"])
	if not KINDS.has(nm):
		print("没写这种料子：", nm)
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load(SHADE)
	var t: String = k[0] if k[0] != "" else "rough_linen"
	m.set_shader_parameter("nor", _img(t + "_nor_gl.jpg")); m.set_shader_parameter("rou", _img(t + "_Rough.jpg")); m.set_shader_parameter("lum", _img(t + "_Diffuse.jpg"))
	var names: PackedStringArray = ["tile", "base", "vary", "rough", "bump", "spec", "metal", "wet"]
	for i: int in names.size():
		m.set_shader_parameter(names[i], float(k[i + 1]) * (gain if names[i] == "base" and k[0] == "rough_linen" and nm != "中衣" else 1.0))
	if nm.begins_with("影") and edge != Vector2.ZERO:      # --edge=反光:糙：影子靠近光的那一侧留多亮的边
		m.set_shader_parameter("spec", clampf(edge.x * (1.3 if nm == "影发" else 0.5 if nm == "影衣里" else 1.0), 0.0, 1.0))
		m.set_shader_parameter("rough", clampf(edge.y * (0.85 if nm in ["影发", "影靴"] else 1.0), 0.05, 1.0))
	return m

func _person(path: String, gain: float) -> Node3D:
	var d: GLTFDocument = GLTFDocument.new()
	var s: GLTFState = GLTFState.new()
	d.append_from_file(path, s)
	var n: Node3D = d.generate_scene(s)
	var made: Dictionary[String, ShaderMaterial] = {}
	for x: Node in n.find_children("*", "", true, false):
		var mesh: Mesh = null
		if x is MeshInstance3D:
			mesh = x.mesh
			for i: int in mesh.get_surface_count():
				var nm: String = String(mesh.surface_get_material(i).resource_name).get_slice(".", 0)
				if not made.has(nm):
					made[nm] = _mat(nm, gain)
				x.set_surface_override_material(i, made[nm])
			var shade: bool = String(mesh.surface_get_material(0).resource_name).begins_with("影")
			x.layers = 64 if shade and OS.get_cmdline_user_args().has("--nomirror") else 1
			x.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if shade and OS.get_cmdline_user_args().has("--noshadow") else GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	return n

func run(m: Node3D) -> void:
	var a: Dictionary = m.args
	var tree: SceneTree = m.get_tree()
	var out: String = a["out"]
	DirAccess.make_dir_recursive_absolute(out)
	if a.has("edge"):
		edge = Vector2(float(a["edge"].split(":")[0]), float(a["edge"].split(":")[1]))
	m.slow_ok = false
	m.sound.on = false
	var look: Node = m.room.look
	look.visible = false
	look.table = false
	m.hud.help = false
	await tree.physics_frame
	await tree.process_frame
	Engine.max_fps = 0
	var at: float = float(a.get("at", "0.2"))
	m.hero.reset(Vector2(at, 0.0))
	m.cam.snap()
	for i: int in 6:
		RenderingServer.render_loop_enabled = false
		await tree.physics_frame
	m.set_physics_process(false)
	m.hud.visible = false
	m.hero.figure.visible = a.has("old")
	m.thread.visible = false
	var folk: Dictionary[String, Node3D] = {}
	for q: String in a.get("glb", "").split(",", false):
		var p: PackedStringArray = q.split(":")
		var n: Node3D = _person(p[1], float(a.get("gain", "1")))
		n.position = Vector3(at, float(a.get("up", "0")), 0.0)
		n.rotation.y = deg_to_rad(float(a.get("turn", "0")))
		n.visible = false
		m.room.add_child(n)
		folk[p[0]] = n
	if a.has("old"):
		folk["现在"] = m.hero.figure
	for q: String in a["pics"].split(",", false):
		var p: PackedStringArray = q.split(":")
		m.cam.view = float(p[1])
		m.cam._at = Vector2(float(p[2]), m.cam.view * (0.30 - float(p[3])))
		m.cam._place()
		m.cam.position.x = float(p[2])
		var first: bool = true
		for who: String in folk:
			for k: String in folk:
				folk[k].visible = k == who
			RenderingServer.render_loop_enabled = true
			for i: int in (int(a.get("wait", "20")) if first else 5):
				await RenderingServer.frame_post_draw
			first = false
			var f: String = out.path_join("%s_%s.png" % [p[0], who])
			m.get_viewport().get_texture().get_image().save_png(f)
			for more: int in int(a.get("more", "0")):      # 雨丝正好划过人身上的话，挑别的一格
				for i: int in 3:
					await RenderingServer.frame_post_draw
				m.get_viewport().get_texture().get_image().save_png(f.replace(".png", "~%d.png" % (more + 1)))
			print("拍好了 ", f, "　三角面 ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	tree.quit()
