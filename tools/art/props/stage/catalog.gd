extends "res://main.gd"
## 挑件用的总图，一格一格地拍。由 catalog.py 叫起来，一般不用自己跑。
## 光、天、雾、胶片跟看样台是同一套，另有几样不同：暗角和颗粒关掉（一格一格拼在一起，四角压暗会以为是东西暗），没有雨，地换成一整片素的。
## 镜头钉死在平时镜头那个位置，一格只是从那个画面里剪一块下来，所以哪一格的光、雾、大小都比得。
## 摆一格、拍完、拆掉，再摆下一格：两百多件的贴图不会一起堆在内存里。
##
## 清单：{"cells": [{"name": 名字, "items": [照 main.gd 的写法], "shots": [{"name":…, "eye": [x,y,z], "look": [x,y,z], "open": 离镜头一米的地方画面有多高,
##        "size": [宽, 高], "hero": [x, y, z]（不写就没有人）, "black": 涂黑, "floor": 涂黑时埋在地里的不算}]}]}
## 布和灯有自己的着色器（dry.gd、rest.gd 连 drop.gd、lamp.gd，灯和家什写的）：件里写 "dry": true、"rest": true、"lamp": "cage"，照它们的 build() 装；文件不在就当普通的件拍。
const STILL: Dictionary = {"dry": 0.0, "rest": 170.0}      ## 布停在哪一格：都是没风的时候

var drops: Array[MeshInstance3D] = []


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else ""
	var got: Variant = JSON.parse_string(FileAccess.get_file_as_string(args["spec"]))
	if not got is Dictionary:
		push_error("清单读不出来：" + str(args["spec"]))
		get_tree().quit(1)
		return
	var spec: Dictionary = got
	_air()
	_lights()
	_mist()
	_film()
	(post.material as ShaderMaterial).set_shader_parameter("vignette", 0.0)
	(post.material as ShaderMaterial).set_shader_parameter("grain", 0.0)
	cam = Camera3D.new()
	add_child(cam)
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.set_frustum(0.35, Vector2.ZERO, 1.0, 900.0)
	cam.make_current()
	_quality()
	_floor()
	var out: String = args.get("out", "user://")
	DirAccess.make_dir_recursive_absolute(out)
	var here: Dictionary = skins.duplicate()
	var kept: Dictionary = _imgs.duplicate()
	Engine.time_scale = 0.0                                                      # 风停在一个样子上：涂黑的那张和亮的那张不停在一处，草杆子量出来的就是天
	for c: Dictionary in spec["cells"]:
		var t0: int = Time.get_ticks_msec()
		var roots: Array[Node] = []
		for it: Dictionary in c["items"]:
			_put(it)
			roots.append(get_child(get_child_count() - 1))
		drops.clear()
		for r: Node in roots:                                                     # 布上滴水的那块、drop.gd 的一颗颗水珠
			for n: Node in r.find_children("*", "MeshInstance3D", true, false):
				if str(n.name).ends_with("_drop") or n.get_script() != null:
					drops.append(n)
		for s: Dictionary in c["shots"]:
			await _snap(s, out)
		print("拍好了 ", c["name"], "　", (Time.get_ticks_msec() - t0) / 1000.0, " 秒")
		for n: Node in roots:
			n.free()
		skins.clear()
		_imgs.clear()
		skins.merge(here)
		_imgs.merge(kept)
	get_tree().quit()


func _put(it: Dictionary) -> void:
	var kind: String = ""
	for k: String in ["dry", "rest", "lamp"]:
		if it.has(k):
			kind = k
	if kind == "" or not ResourceLoader.exists("res://%s.gd" % kind):
		super._put(it)
		return
	var tex: String = it["tex"]
	var home: String = str(it["glb"]).get_base_dir()
	var script: GDScript = load("res://%s.gd" % kind)
	var d: Node3D = script.new()
	var open_: Callable = func(n: String) -> Node: return _glb(home.path_join(n + ".glb"))
	if STILL.has(kind):
		d.call("build", open_, func(n: String, nor: bool) -> Texture2D: return _tex(tex.path_join(n + ".png"), nor), func(n: String) -> Texture2D: return ResourceLoader.load(home.path_join(n + ".res")))
		d.call("hold", STILL[kind])
	else:
		d.call("build", script.get_script_constant_map()["LAMPS"][it["lamp"]], open_,
			func(n: String, nor: bool) -> Texture2D: return _tex(_find(tex, n.trim_suffix("_alb").trim_suffix("_nor").trim_suffix("_arm"), n.right(3)), nor),
			func(n: String) -> Material: return _skin({"glb": home.path_join(n + ".glb"), "tex": tex, "mat": n, "damp": 1, "wet": 0.45}, n))
		d.set("lit", 0.0)
	d.position = Vector3(it["at"][0], it["at"][1], it["at"][2])
	add_child(d)


func _snap(s: Dictionary, out: String) -> void:
	get_window().size = Vector2i(int(s["size"][0]), int(s["size"][1]))
	var plain: Dictionary = {"dof": false, "black": s.get("black", false), "floor": s.get("floor", false), "sun": s.get("sun", 1.7)}
	if s.has("hero"):
		plain["hero"] = [s["hero"][0], s["hero"][2]]
	_aim(plain)
	if s.has("hero"):
		hero.position.y = s["hero"][1]
	cam.set_frustum(float(s["open"]), Vector2.ZERO, 1.0, 900.0)
	var eye: Vector3 = Vector3(s["eye"][0], s["eye"][1], s["eye"][2])
	cam.look_at_from_position(eye, Vector3(s["look"][0], s["look"][1], s["look"][2]))
	if s.get("black", false):
		for n: MeshInstance3D in drops:                                          # 布上滴水那块网格平时看不见，一涂黑就成了一大坨
			n.visible = false
		await get_tree().process_frame
		await get_tree().process_frame
	else:
		# 雾是一帧帧攒匀的。上一格攒下的先扔掉，等镜头、件都到了位再从头攒，不然上一格的雾会蒙在这一格的人身上
		env.volumetric_fog_enabled = false
		await get_tree().process_frame
		await get_tree().process_frame
		env.volumetric_fog_enabled = true
		env.volumetric_fog_temporal_reprojection_amount = 0.0
		await get_tree().process_frame
		for i: int in int(s.get("wait", 10)):
			env.volumetric_fog_temporal_reprojection_amount = minf((i + 1.0) / (i + 2.0), 0.9)
			await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(str(s["name"]) + ".png"))


## 一整片素的地，没有花纹：要挑的是上头那件东西。近处是平的，后头往下溜，化进雾里，不留一条硬线。
func _floor() -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j: int in 61:
		for x: float in [-60.0, 60.0]:
			var z: float = lerpf(-60.0, 12.0, j / 60.0)
			st.add_vertex(Vector3(x, -0.022 * pow(maxf(0.0, -4.5 - z), 1.7), z))
	for j: int in 60:
		for d: int in [0, 1, 2, 1, 3, 2]:
			st.add_index(j * 2 + d)
	st.generate_normals()
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(0.46, 0.46, 0.46)
	m.roughness = 1.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	var g: MeshInstance3D = MeshInstance3D.new()
	g.mesh = st.commit()
	g.material_override = m
	g.layers = 3
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.add_to_group("地")
	add_child(g)
