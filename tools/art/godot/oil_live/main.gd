extends Node3D
## 油画样片 · 活的 3D 版：残亭场景的 3D 模型（scene.glb）直接实时渲染，没有任何一张画好的背景图。
## 油画感来自：笔触材质 shader（所有模型共用）+ 按距离算的雾 + 屏幕后期（揉边、Kuwahara、调色、画布纹）。
## 画面从后往前：3D 后景（天、远山、谷雾、针塔、残亭、石台、石台上的湿水膜）→ 远雨 → 后期 → 倒影、濡墨鹤、黑雨线、主角
##               → 3D 前景（檐顶、近景框，单独一个视口）→ 近雨 → 调色。
##   godot --path . -- --capture 目录    存静帧：游戏镜头 / 推近成参考图取景，各两张，外加一张不过后期的
##   godot --path . -- --demo            镜头在两个机位之间来回推拉，主角循环出招（录屏用）
##   godot --path .                      同上；左右键平移镜头，上下键推拉

const ART := "res://art/"
const SW := 1920.0
const SH := 1080.0
const MIST := Color(0.515, 0.515, 0.508)
const NEAR := 10.0

# 每种材质只有几个数，不贴图：ambient 逆光暗面、top 顶面受光、wet 顶面湿反光、brush 笔触强度
const MAT := {
	"wood": {"wet": 0.08, "brush": 0.60},
	"wood_old": {"wet": 0.08, "brush": 0.60},
	"plank": {"wet": 0.06, "brush": 0.60},
	"tile": {"wet": 0.22, "brush": 0.55},
	"stone": {"wet": 0.16, "brush": 0.65},
	"stone_dark": {"wet": 0.12, "brush": 0.65},
	"path": {"wet": 0.30, "brush": 0.70},
	"moss": {"wet": 0.0, "brush": 0.80},
	"dark_in": {"wet": 0.0, "brush": 0.3},
	"mountain": {"sky": 0.9, "wet": 0.0, "brush": 0.75},
	"wax": {"wet": 0.0, "brush": 0.18, "fog_max": 0.14, "tint": 0.25},
	"flame": {"sky": 0.0, "wet": 0.0, "brush": 0.0, "fog_max": 0.0, "emit": Vector3(1.6, 1.4, 1.1)},
	"puddle": {"wet": 0.35, "brush": 0.5},
}
# 组别增益：檐顶是压在画面上方的暗框，整体压一档
const GROUP_GAIN := {"roof": 1.0, "near": 1.6, "mid": 1.55, "far": 1.0, "tower": 1.5}
# 组别暗面底光：近景框几乎照不到天，留一点底光才不至于死黑一片（参考图里框是 V0.5–0.9，看得出木头石头）
const GROUP_AMB := {"near": 1.30, "mid": 0.07, "roof": 0.16}
const GROUP_NEAR_DARK := {"near": 0.20, "mid": 0.55}

var S: Dictionary
var hero_meta: Dictionary
var crane_meta: Dictionary
var cam: Camera3D
var cam_front: Camera3D
var front_vp: SubViewport
var zoom_t := 0.0          # 0 = 游戏镜头（18.8 米宽），1 = 推近成参考图取景（9.33 米宽）
var cam_x := 0.0
var duel_shift := 0.0      # 推近时画幅往下移多少（tan 单位）
var shift_now := 0.0
var tan_v := 0.1
var surf_mats: Array[ShaderMaterial] = []
var timed_mats: Array[ShaderMaterial] = []

var post: ColorRect
var grade: ColorRect
var front_rect: TextureRect
var rains: Array[ColorRect] = []
var hero: Sprite2D
var hero_refl: Sprite2D
var crane: Sprite2D
var crane_refl: Sprite2D
var line: Line2D
var bead: Polygon2D
var drop: Polygon2D
var hero_mats := {}
var hero_tex := {}
var hero_anim := "idle"
var hero_frame := 0
var hero_t := 0.0
var demo_seq := [["idle", 2.0], ["walk", 1.4], ["attack1", 0.0], ["attack2", 0.0], ["attack3", 0.0], ["idle", 1.2], ["parry", 0.0]]
var demo_i := 0
var demo_left := 0.0
var auto_play := true
var demo_cam := false
var clock := 0.0
var drop_t := 0.0


func B(x: float, y: float, z: float) -> Vector3:
	## Blender 坐标（x 右、y 往里、z 上）→ Godot
	return Vector3(x, z, -y)


func sp(D: float, px: float, row: float) -> Vector3:
	## 游戏镜头（640x360 屏）上的 (px, row) + 纵深 D → 世界坐标。和 Blender 那边 ruomohe/scene.py 的 sp() 同一个换算
	var c: Dictionary = S["cam"]
	var p := deg_to_rad(c["pitch_deg"])
	return B((px - 320.0) / 320.0 * 9.4 * D / c["dist"], D - c["dist"],
			c["z"] - D * tan(p) + (180.0 - row) / 180.0 * 5.3 * D / c["dist"])


func tex(name: String, mips := false) -> Texture2D:
	var img := Image.load_from_file(ProjectSettings.globalize_path(ART + name))
	if mips:
		img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


func project(p: Vector3) -> Vector2:
	var v := cam.global_transform.affine_inverse() * p
	return Vector2((1.0 + (v.x / -v.z) / (tan_v * SW / SH)) * 0.5 * SW, (1.0 - (v.y / -v.z - shift_now) / tan_v) * 0.5 * SH)


func place_camera() -> void:
	var c: Dictionary = S["cam"]
	var w: float = lerp(float(c["view_w_game"]), float(c["view_w_duel"]), zoom_t)
	tan_v = w / (2.0 * c["dist"]) * SH / SW
	shift_now = duel_shift * (float(c["view_w_game"]) - w) / (float(c["view_w_game"]) - float(c["view_w_duel"]))
	for k in [cam, cam_front]:
		k.position = B(cam_x, -c["dist"], c["z"])
		k.rotation_degrees = Vector3(-c["pitch_deg"], 0, 0)
		k.set_frustum(2.0 * NEAR * tan_v, Vector2(0, NEAR * shift_now), NEAR, 20000.0)


func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, mat: Material) -> MeshInstance3D:
	## a 左上 b 右上 c 右下 d 左下
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var uv := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
	var p := [a, b, c, d]
	for i in [0, 1, 2, 0, 2, 3]:
		st.set_uv(uv[i])
		st.add_vertex(p[i])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	mi.extra_cull_margin = 16000.0
	return mi


func surface_mat(group: String, mat_name: String, brush: Texture2D) -> ShaderMaterial:
	var key := mat_name if MAT.has(mat_name) else ("puddle" if "ink" in mat_name else "stone")
	var p: Dictionary = MAT[key]
	var base: Array = S["mats"].get(mat_name, {"base": [0.012, 0.012, 0.014]})["base"]
	var c: Dictionary = S["cam"]
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/paint_surface.gdshader")
	m.set_shader_parameter("brush_tex", brush)
	# 这个渲染器里 unshaded 材质写出去的数直接就是屏幕上的明度，所以把模型的线性底色先换成屏幕明度，shader 里全按“画面上的明度”来算
	m.set_shader_parameter("base_color", Vector3(pow(base[0], 1.0 / 2.2), pow(base[1], 1.0 / 2.2), pow(base[2], 1.0 / 2.2)))
	m.set_shader_parameter("mist_color", MIST)
	m.set_shader_parameter("ambient", p.get("ambient", GROUP_AMB.get(group, 0.02)))
	m.set_shader_parameter("sky_gain", p.get("sky", 1.5))
	m.set_shader_parameter("near_dark", GROUP_NEAR_DARK.get(group, 0.72))
	m.set_shader_parameter("tint_amount", p.get("tint", 1.0))
	m.set_shader_parameter("value_gain", GROUP_GAIN.get(group, 1.0))
	m.set_shader_parameter("wet", p["wet"])
	m.set_shader_parameter("brush_amount", p["brush"])
	m.set_shader_parameter("fog_max", p.get("fog_max", 1.0))
	m.set_shader_parameter("emit", p.get("emit", Vector3.ZERO))
	m.set_shader_parameter("play_dist", float(c["dist"]) / cos(deg_to_rad(c["pitch_deg"])))
	m.set_shader_parameter("cam_y0", -float(c["dist"]))
	# 谷雾顶面 / 底面：屏幕第 250 行以上没雾，到第 292 行全是雾（按纵深换成世界高度）
	var tp := tan(deg_to_rad(c["pitch_deg"]))
	m.set_shader_parameter("mist_top", Vector2(c["z"], -tp + (180.0 - 250.0) / 180.0 * 5.3 / c["dist"]))
	m.set_shader_parameter("mist_bot", Vector2(c["z"], -tp + (180.0 - 292.0) / 180.0 * 5.3 / c["dist"]))
	surf_mats.append(m)
	return m


func _ready() -> void:
	S = JSON.parse_string(FileAccess.get_file_as_string(ART + "scene.json"))
	hero_meta = JSON.parse_string(FileAccess.get_file_as_string(ART + "hero.json"))
	crane_meta = JSON.parse_string(FileAccess.get_file_as_string(ART + "crane.json"))
	RenderingServer.set_default_clear_color(MIST)
	var brush := tex("brush_albedo.png", true)
	var noise := tex("brush_noise.png", true)

	# ---- 3D：场景模型原样加载，材质统一换成笔触 shader
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	var err := doc.append_from_file(ProjectSettings.globalize_path(ART + "scene.glb"), st)
	assert(err == OK)
	var world := doc.generate_scene(st)
	add_child(world)
	var tris := 0
	for mi in world.find_children("*", "MeshInstance3D", true, false):
		var nm: String = mi.name
		var group := nm.get_slice("_", 0)
		var mat_name := nm.substr(group.length() + 1)
		mi.material_override = surface_mat(group, mat_name, brush)
		mi.layers = 2 if group in ["roof", "near"] else 1
		mi.extra_cull_margin = 16000.0
		tris += int(S["tris"].get(nm, 0))
	print("scene: ", world.find_children("*", "MeshInstance3D", true, false).size(), " meshes, ", tris, " tris")

	# 天：一块很远的大板
	var sky := ShaderMaterial.new()
	sky.shader = load("res://shaders/sky.gdshader")
	sky.set_shader_parameter("brush_tex", brush)
	sky.set_shader_parameter("noise_tex", noise)
	sky.set_shader_parameter("mist_color", MIST)
	sky.set_shader_parameter("glow_uv", Vector2(0.519, 0.55))      # 针塔在天板上的位置：塔后面的雾最亮
	timed_mats.append(sky)
	add_child(quad(sp(9500, -500, -160), sp(9500, 1140, -160), sp(9500, 1140, 520), sp(9500, -500, 520), sky))
	# 湿地面：石台顶面上一层水膜（映的是当前画面）
	var fm3 := ShaderMaterial.new()
	fm3.shader = load("res://shaders/wet_film.gdshader")
	fm3.set_shader_parameter("brush_tex", brush)
	fm3.set_shader_parameter("noise_tex", noise)
	var fx0 := -6.3
	var fx1 := 6.8
	var fy0: float = S["floor_front_y"]
	var fy1: float = S["floor_back_y"]
	fm3.set_shader_parameter("size_m", Vector2(fx1 - fx0, fy1 - fy0))
	fm3.set_shader_parameter("backdrop_z", -(fy1 + 3.0))
	add_child(quad(B(fx0, fy1, 0.012), B(fx1, fy1, 0.012), B(fx1, fy0, 0.012), B(fx0, fy0, 0.012), fm3))
	# 谷雾：夹在几层远山之间，慢慢飘
	var k := 0
	for cfg in [[900.0, 236.0, 0.50], [2200.0, 226.0, 0.55], [4200.0, 214.0, 0.55], [6400.0, 204.0, 0.45]]:
		var mm := ShaderMaterial.new()
		mm.shader = load("res://shaders/mist_card.gdshader")
		mm.set_shader_parameter("noise_tex", noise)
		mm.set_shader_parameter("brush_tex", brush)
		mm.set_shader_parameter("mist_color", MIST)
		mm.set_shader_parameter("density", cfg[2])
		mm.set_shader_parameter("seed", 0.37 * k)
		timed_mats.append(mm)
		add_child(quad(sp(cfg[0], -400, cfg[1]), sp(cfg[0], 1040, cfg[1]), sp(cfg[0], 1040, 310), sp(cfg[0], -400, 310), mm))
		k += 1

	# 两台相机：主相机画后景（第 1 层），前景相机在单独视口里画檐顶和近景框（第 2 层），好叠在角色前面
	cam = Camera3D.new()
	cam.cull_mask = 1
	add_child(cam)
	front_vp = SubViewport.new()
	front_vp.size = Vector2i(int(SW), int(SH))
	front_vp.transparent_bg = true
	front_vp.msaa_3d = Viewport.MSAA_4X
	front_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(front_vp)
	cam_front = Camera3D.new()
	cam_front.cull_mask = 2
	front_vp.add_child(cam_front)
	cam.current = true
	cam_front.current = true
	# 推近机位：画幅下移，让地面线落在参考图的位置
	zoom_t = 1.0
	duel_shift = 0.0
	place_camera()
	var g := cam.global_transform.affine_inverse() * B(0, S["play_y"], 0)
	duel_shift = g.y / -g.z - tan_v * (1.0 - 2.0 * float(S["cam"]["duel_ground_row"]) / SH)
	zoom_t = 0.0
	place_camera()

	# ---- 2D：叠在 3D 上面
	var ui := CanvasLayer.new()
	add_child(ui)
	var rain_far := full_rect("res://shaders/rain.gdshader")
	var rm: ShaderMaterial = rain_far.material
	rm.set_shader_parameter("rain_tex", tex("rain_far.png"))
	rm.set_shader_parameter("speed", 700.0)
	rm.set_shader_parameter("strength", 0.5)
	rm.set_shader_parameter("tint", Vector3(0.80, 0.81, 0.83))
	ui.add_child(rain_far)
	rains.append(rain_far)

	ui.add_child(backbuffer())
	post = full_rect("res://shaders/paint_post.gdshader")
	(post.material as ShaderMaterial).set_shader_parameter("noise_tex", noise)
	ui.add_child(post)

	var ink := load("res://shaders/ink_figure.gdshader")
	hero_refl = Sprite2D.new()
	hero_refl.centered = false
	hero_refl.region_enabled = true
	hero_refl.flip_v = true
	hero_refl.material = refl_mat(noise)
	ui.add_child(hero_refl)

	crane = Sprite2D.new()
	crane.texture = tex("crane.png")
	crane.centered = false
	var cp: Array = crane_meta["pos"]
	var cf: Array = crane_meta["feet"]
	crane.offset = Vector2(cp[0] - cf[0], cp[1] - cf[1])
	var cm := ShaderMaterial.new()
	cm.shader = ink
	cm.set_shader_parameter("mask_tex", tex("crane_mask.png"))
	cm.set_shader_parameter("noise_tex", noise)
	cm.set_shader_parameter("rgb_is_normal", false)
	cm.set_shader_parameter("keep_shading", 0.30)
	cm.set_shader_parameter("edge_range", 24.0)
	cm.set_shader_parameter("edge_eat", 3.0)
	cm.set_shader_parameter("rim_px", 6.0)
	cm.set_shader_parameter("rim_amount", 0.14)
	cm.set_shader_parameter("noise_scale", 0.005)
	crane.material = cm
	crane_refl = Sprite2D.new()
	crane_refl.texture = crane.texture
	crane_refl.centered = false
	crane_refl.flip_v = true
	crane_refl.offset = Vector2(cp[0] - cf[0], -(float(crane_meta["size"][1]) - (cf[1] - cp[1])))
	crane_refl.material = refl_mat(noise)
	ui.add_child(crane_refl)
	ui.add_child(crane)

	line = Line2D.new()
	line.default_color = Color(0.03, 0.03, 0.035, 0.95)
	var wc := Curve.new()
	wc.add_point(Vector2(0, 1.0))
	wc.add_point(Vector2(0.8, 0.8))
	wc.add_point(Vector2(1, 0.25))
	line.width_curve = wc
	ui.add_child(line)
	bead = blob(3.2, 6.5)
	ui.add_child(bead)
	drop = blob(1.6, 5.0)
	ui.add_child(drop)

	hero = Sprite2D.new()
	hero.centered = false
	hero.region_enabled = true
	for a in hero_meta["anims"]:
		hero_tex[a] = tex("hero_%s.png" % a)
		var m := ShaderMaterial.new()
		m.shader = ink
		m.set_shader_parameter("mask_tex", tex("hero_%s_mask.png" % a))
		m.set_shader_parameter("noise_tex", noise)
		m.set_shader_parameter("edge_range", float(hero_meta["edge_px"]))
		m.set_shader_parameter("edge_eat", 4.8)
		m.set_shader_parameter("rim_px", 6.0)
		m.set_shader_parameter("noise_scale", 0.005)
		hero_mats[a] = m
	ui.add_child(hero)
	set_hero("idle", 0)

	front_rect = TextureRect.new()
	front_rect.texture = front_vp.get_texture()
	front_rect.size = Vector2(SW, SH)
	front_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fm := ShaderMaterial.new()
	fm.shader = load("res://shaders/front_layer.gdshader")
	fm.set_shader_parameter("noise_tex", noise)
	front_rect.material = fm
	ui.add_child(front_rect)

	var rain_near := full_rect("res://shaders/rain.gdshader")
	var rn: ShaderMaterial = rain_near.material
	rn.set_shader_parameter("rain_tex", tex("rain_near.png"))
	rn.set_shader_parameter("speed", 1150.0)
	rn.set_shader_parameter("strength", 0.6)
	rn.set_shader_parameter("x_offset", 333.0)
	ui.add_child(rain_near)
	rains.append(rain_near)

	ui.add_child(backbuffer())
	grade = full_rect("res://shaders/grade.gdshader")
	(grade.material as ShaderMaterial).set_shader_parameter("canvas_tex", tex("canvas.png"))
	ui.add_child(grade)

	var args := OS.get_cmdline_user_args()
	demo_cam = "--demo" in args
	var i := args.find("--capture")
	if i >= 0:
		auto_play = false
		capture(args[i + 1] if i + 1 < args.size() else "user://cap")
	else:
		demo_left = demo_seq[0][1]
	layout_overlay()


func full_rect(shader_path: String) -> ColorRect:
	var r := ColorRect.new()
	r.size = Vector2(SW, SH)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load(shader_path)
	r.material = m
	return r


func backbuffer() -> BackBufferCopy:
	var b := BackBufferCopy.new()
	b.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT
	return b


func refl_mat(noise: Texture2D) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/reflect.gdshader")
	m.set_shader_parameter("noise_tex", noise)
	m.set_shader_parameter("fade_px", 80.0)
	return m


func blob(rx: float, ry: float) -> Polygon2D:
	var p := Polygon2D.new()
	var pts := PackedVector2Array()
	for k in 16:
		var a := TAU * k / 16.0
		var y := sin(a) * ry
		pts.append(Vector2(cos(a) * rx * (0.75 if y < 0.0 else 1.0), y))
	p.polygon = pts
	p.color = Color(0.03, 0.03, 0.035, 0.95)
	return p


func set_hero(anim: String, frame: int) -> void:
	var a: Dictionary = hero_meta["anims"][anim]
	hero_anim = anim
	hero_frame = frame % int(a["frames"])
	hero.texture = hero_tex[anim]
	hero.material = hero_mats[anim]
	var fw: float = a["frame_w"]
	var fh: float = a["frame_h"]
	var cols: int = a["cols"]
	hero.region_rect = Rect2((hero_frame % cols) * fw, (hero_frame / cols) * fh, fw, fh)
	hero.offset = -Vector2(a["origin"][0], a["origin"][1])
	hero_refl.texture = hero.texture
	hero_refl.region_rect = hero.region_rect
	hero_refl.offset = Vector2(-float(a["origin"][0]), -(fh - float(a["origin"][1])))
	(hero.material as ShaderMaterial).set_shader_parameter("boil", float(hero_frame / 3))


func layout_overlay() -> void:
	## 2D 的东西（主角、鹤、黑雨线、倒影）每帧按当前镜头重新摆：位置用世界坐标投到屏幕，大小跟镜头推拉走
	place_camera()
	var py: float = S["play_y"]
	var o := project(B(0, py, 0))
	var ppm := project(B(1, py, 0)).x - o.x
	var s := ppm / float(hero_meta["px_per_m"])
	var hf := project(B(S["hero_x"], py, 0))
	var cf := project(B(S["crane_x"], py, 0))
	var clip_y := project(B(0, S["floor_front_y"], 0)).y
	for n in [hero, hero_refl]:
		n.position = hf
		n.scale = Vector2(s, s)
	var cs := ppm / float(crane_meta["px_per_m"])
	for n in [crane, crane_refl]:
		n.position = cf
		n.scale = Vector2(cs, cs)
	for n in [hero_refl, crane_refl]:
		(n.material as ShaderMaterial).set_shader_parameter("clip_y", clip_y)
	var rl: Dictionary = S["rain_line"]
	var top := project(B(rl["x"], py, rl["top_z"]))
	var endp := project(B(rl["x"], py, rl["end_z"]))
	line.points = PackedVector2Array([top, endp])
	line.width = 2.2 * s * 2.0
	bead.position = project(B(rl["x"], py, rl["bead_z"]))
	bead.scale = Vector2(s, s) * 2.0
	var fall: float = clamp((drop_t - 0.9) / 0.5, 0.0, 1.0)
	drop.position = endp + Vector2(0, fall * fall * (o.y - endp.y))
	drop.scale = Vector2(s, s) * 2.0
	drop.visible = fall < 0.98
	var zoom := ppm / (SW / float(S["cam"]["view_w_game"]))
	for r in [post, front_rect]:
		var m: ShaderMaterial = r.material
		m.set_shader_parameter("pan_px", -(o - Vector2(SW, SH) * 0.5) / zoom)
		m.set_shader_parameter("zoom", zoom)


func _process(delta: float) -> void:
	clock += delta
	drop_t = fmod(drop_t + delta, 1.4)
	if auto_play:
		if demo_cam:
			zoom_t = smoothstep(0.0, 1.0, clamp(0.5 - 0.75 * cos(clock * TAU / 12.0), 0.0, 1.0))
			cam_x = 0.7 * sin(clock * TAU / 6.0) * (1.0 - zoom_t)      # 拉远时左右晃一下，看得出远近层的视差
		else:
			cam_x += (Input.get_axis("ui_left", "ui_right")) * 4.0 * delta
			zoom_t = clamp(zoom_t + Input.get_axis("ui_down", "ui_up") * delta, 0.0, 1.0)
		var a: Dictionary = hero_meta["anims"][hero_anim]
		hero_t += delta
		var step := 1.0 / float(a["fps"])
		while hero_t >= step:
			hero_t -= step
			var nf := hero_frame + 1
			if nf >= int(a["frames"]) and not a["loop"]:
				next_demo()
				break
			set_hero(hero_anim, nf)
		if demo_seq[demo_i][1] > 0.0:
			demo_left -= delta
			if demo_left <= 0.0:
				next_demo()
	layout_overlay()


func next_demo() -> void:
	demo_i = (demo_i + 1) % demo_seq.size()
	demo_left = demo_seq[demo_i][1]
	hero_t = 0.0
	set_hero(demo_seq[demo_i][0], 0)


func set_post(on: bool) -> void:
	(post.material as ShaderMaterial).set_shader_parameter("amount", 1.0 if on else 0.0)
	(post.material as ShaderMaterial).set_shader_parameter("warp_px", 2.2 if on else 0.0)
	(front_rect.material as ShaderMaterial).set_shader_parameter("warp_px", 2.6 if on else 0.0)
	(grade.material as ShaderMaterial).set_shader_parameter("enabled", on)


func capture(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var shots := [
		["L1_游戏镜头_待机", 0.0, 0.0, "idle", 4, true],
		["L2_游戏镜头_出刀", 0.0, 0.0, "attack1", 3, true],
		["L3_推近_待机", 1.0, 0.0, "idle", 4, true],
		["L4_推近_出刀", 1.0, 0.0, "attack1", 3, true],
		["L5_游戏镜头_镜头右移0.8米", 0.0, 0.8, "idle", 4, true],
		["L6_游戏镜头_不过后期", 0.0, 0.0, "idle", 4, false],
	]
	for s in shots:
		zoom_t = s[1]
		cam_x = s[2]
		set_hero(s[3], s[4])
		set_post(s[5])
		for r in rains:
			(r.material as ShaderMaterial).set_shader_parameter("t_override", 3.25)
		for m in timed_mats:
			m.set_shader_parameter("t_override", 20.0)
		drop_t = 1.1
		for k in 4:
			await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.save_png(dir.path_join(s[0] + ".png"))
		print("captured ", s[0], " ", img.get_size())
	get_tree().quit()
