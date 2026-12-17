extends Node3D
## 油画样片 · 活的 3D 版：残亭场景的 3D 模型（scene.glb）直接实时渲染，没有任何一张画好的背景图。
## 油画感来自：笔触材质 shader（所有模型共用）+ 按距离算的雾 + 屏幕后期（揉边、Kuwahara、调色、画布纹）。
## 画面从后往前：3D 后景（天、远山、谷雾、针塔、残亭、石台、石台上的湿水膜）→ 远雨 → 后期 → 倒影、濡墨鹤、黑雨线、主角
##               → 3D 前景（檐顶、近景框，单独一个视口）→ 近雨 → 调色。
##   godot --path . -- --capture 目录    存静帧：游戏镜头 / 推近成参考图取景，各两张，外加一张不过后期的
##   godot --path . -- --demo            镜头在两个机位之间来回推拉，主角循环出招（录屏用）
##   godot --path .                      自己操作：A / D 走，Shift 跑，J 出刀（连按三段），K 架刀，Tab 拉远 / 推近，Esc 退出
##   godot --path . --fixed-fps 10 -- --playtest 目录    自测：照固定的时间表代替键盘走一遍，沿途存图
##   godot --path . [--shader] -- --at 目录 -9.4,9.4     游戏镜头平移到这几处各出一张：纯 shader 版出结构图和遮罩，画层模式出“画层”
##   godot --path . -- --scroll 目录                     画层模式：游戏镜头从最左卷到最右，沿途存图（三屏卷动验证）

const ART := "res://art/"
const SW := 1920.0
const SH := 1080.0
const MIST := Color(0.515, 0.515, 0.508)
const NEAR := 10.0

# 每种材质只有几个数，不贴图：wet 顶面湿反光、brush 笔触强度、streak 干笔丝占比、key 主光（左前上方来的天光，让石头的各个面分出明暗）、
# win 窗光（画面中间的亮雾）、moss 顶面长苔、tone 明暗收成几档、crack 石面裂纹
const MAT := {
	"wood_old": {"wet": 0.05, "brush": 0.50, "streak": 0.75, "key": 0.3},
	"deck": {"wet": 0.0, "brush": 0.40, "streak": 0.7},
	"rafter": {"wet": 0.05, "brush": 0.50, "streak": 0.75, "win": 0.5, "key": 0.2},
	"post": {"wet": 0.0, "brush": 0.50, "streak": 0.9, "key": 1.3, "sky": 0.7},
	"tile": {"wet": 0.15, "brush": 0.55, "streak": 0.3},
	"rock": {"wet": 0.12, "brush": 0.45, "streak": 0.15, "key": 0.45, "win": 0.25, "moss": 0.6, "tone": 4.0, "crack": 0.55, "near_fog": 0.06},
	"rock_dark": {"wet": 0.10, "brush": 0.45, "streak": 0.15, "key": 0.3, "moss": 0.25, "tone": 4.0, "crack": 0.5},
	"flag": {"wet": 0.30, "brush": 0.45, "streak": 0.35, "crack": 0.3},
	"moss_y": {"wet": 0.0, "brush": 0.55, "streak": 0.0, "key": 0.4, "near_fog": 0.06},
	"grass": {"wet": 0.0, "brush": 0.25, "streak": 0.5, "key": 0.4},
	"dark_in": {"wet": 0.0, "brush": 0.3, "streak": 0.3},
	"mountain": {"sky": 0.95, "wet": 0.0, "brush": 0.50, "streak": 0.75},
	"canopy": {"sky": 0.9, "wet": 0.0, "brush": 0.7, "streak": 0.0},
	"wax": {"wet": 0.0, "brush": 0.18, "streak": 0.5, "fog_max": 0.14, "tint": 0.25},
	"flame": {"sky": 0.0, "wet": 0.0, "brush": 0.0, "streak": 0.0, "fog_max": 0.0, "emit": Vector3(1.6, 1.4, 1.1)},
	"puddle": {"wet": 0.35, "brush": 0.5, "streak": 0.3},
	"ink": {"wet": 0.0, "brush": 0.55, "streak": 0.85, "key": 0.25, "sky": 0.5, "fog_max": 0.3, "ambient": 0.25},
	"pile": {"wet": 0.12, "brush": 0.45, "streak": 0.15, "key": 0.45, "win": 0.25, "moss": 0.6, "tone": 4.0, "crack": 0.55, "near_fog": 0.06},
}
# 组别增益和暗面底光：亭子（roof）是压暗的框；石台石堆（mid）是中间调
const GROUP_GAIN := {"roof": 1.0, "mid": 1.0, "far": 1.0, "tower": 1.5}
const GROUP_AMB := {"mid": 0.06, "roof": 0.14}
const GROUP_NEAR_DARK := {"mid": 0.55, "fg": 0.15}      # fg：前景剪影要在 08 §2.1 的 0.5–1.5 档，不能压成纯黑
const FRONT_GROUPS := ["front", "fg"]    # 要叠在角色前面的组（fg：左屏前景的枯树剪影，实时画，不进 Qwen 的画）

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
var id_mats := []             # [材质, 遮罩色]：出分层遮罩时每组一个纯色
var fx_nodes: Array[Node3D] = []   # 天、谷雾、水膜：出遮罩时藏掉
var puddle_node: Node3D
var mesh_nodes := []          # [节点, 组, 材质名]
var clean := false            # 出结构图 / 遮罩时不画角色
var painted := false          # 画层模式：近处和远景用画好的图层（art/painted/），不用笔触 shader 现算
var card_nodes: Array[Node3D] = []
var pile_node: MeshInstance3D       # 验证 2：Tripo 石堆模型（只有导出时带了 --pile 才有）
var pile_card: Node3D
var mist_mats: Array[ShaderMaterial] = []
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

# ---- 自己操作（直接运行，不带 --demo / --capture 时）
const WALK_SPEED := 1.45      # 米 / 秒
const RUN_SPEED := 3.6
const PLAY_X0 := -2.85        # 石台左头（再往左是台阶和柱子）
const CRANE_GAP := 1.3        # 走到离鹤多近就停
const HIT_REACH := 2.4        # 刀够得着鹤的距离
const CAM_FOLLOW := 0.2       # 推近时镜头跟主角走多少
const PAN_MAX := 0.6          # 画层模式下镜头最多平移多少米：再多，远景板被挡住的部分会露出檐和格栅的淡影（Qwen 没去干净）
const HINT_TEXT := "A / D 走    Shift 跑    J 出刀（连按三段）    K 架刀    Tab 拉远 / 推近    H 收起提示    F11 窗口 / 全屏    Esc 退出"
var play := false
var hero_x := 0.0
var hero_face := 1.0
var hero_state := "idle"      # idle / walk / run / attack / parry
var attack_i := 0
var chain := false
var want_attack := false
var want_parry := false
var zoom_target := 1.0
var crane_hit := 0.0
var hint: Label
var hint_left := 14.0
var sim := {}                 # 自测时代替键盘：{"axis": -1..1, "run": bool}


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
	var key := mat_name if MAT.has(mat_name) else ("puddle" if "puddle" in mat_name else "rock")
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
	m.set_shader_parameter("sky_gain", p.get("sky", 1.3))
	m.set_shader_parameter("win_gain", p.get("win", 0.0))
	m.set_shader_parameter("key_gain", p.get("key", 0.0))
	m.set_shader_parameter("crack", p.get("crack", 0.0))
	m.set_shader_parameter("near_dark", GROUP_NEAR_DARK.get(group, 0.72))
	m.set_shader_parameter("near_fog", p.get("near_fog", 0.0))
	m.set_shader_parameter("tint_amount", p.get("tint", 1.0))
	m.set_shader_parameter("tone_steps", p.get("tone", 0.0))
	m.set_shader_parameter("value_gain", GROUP_GAIN.get(group, 1.0))
	m.set_shader_parameter("wet", p["wet"])
	m.set_shader_parameter("moss", p.get("moss", 0.0))
	m.set_shader_parameter("brush_amount", p["brush"])
	m.set_shader_parameter("streak", p.get("streak", 0.3))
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
	hero_x = S["hero_x"]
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
	var has_front := false
	for mi in world.find_children("*", "MeshInstance3D", true, false):
		var nm: String = mi.name
		var group := nm.get_slice("_", 0)
		var mat_name := nm.substr(group.length() + 1)
		mi.material_override = surface_mat(group, mat_name, brush)
		var idc: Color = {"mid": Color(1, 0, 0), "roof": Color(1, 0, 0), "tower": Color(0, 1, 0), "far": Color(0, 0, 1)}.get(group, Color(1, 0, 0))
		if mat_name == "pile":
			idc = Color(1, 1, 0)          # 验证 2 的石堆：黄（切单件用）
			pile_node = mi
		id_mats.append([mi.material_override, idc])
		if "puddle" in nm:
			puddle_node = mi
		mesh_nodes.append([mi, group, mat_name])
		mi.layers = 2 if group in FRONT_GROUPS else 1
		has_front = has_front or group in FRONT_GROUPS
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
	fx_nodes.append(quad(sp(9500, -500, -160), sp(9500, 1140, -160), sp(9500, 1140, 520), sp(9500, -500, 520), sky))
	add_child(fx_nodes[-1])
	# 湿地面：石台顶面上一层水膜（映的是当前画面）
	var fm3 := ShaderMaterial.new()
	fm3.shader = load("res://shaders/wet_film.gdshader")
	fm3.set_shader_parameter("brush_tex", brush)
	fm3.set_shader_parameter("noise_tex", noise)
	var fx0 := -10.6
	var fx1 := 10.6
	if S.get("ext", false):
		fx0 = -31.0
		fx1 = 31.0
	var fy0: float = S["floor_front_y"]
	var fy1: float = S["floor_back_y"]
	fm3.set_shader_parameter("size_m", Vector2(fx1 - fx0, fy1 - fy0))
	fm3.set_shader_parameter("backdrop_z", -(fy1 + 3.0))
	fx_nodes.append(quad(B(fx0, fy1, 0.012), B(fx1, fy1, 0.012), B(fx1, fy0, 0.012), B(fx0, fy0, 0.012), fm3))
	add_child(fx_nodes[-1])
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
		mist_mats.append(mm)
		fx_nodes.append(quad(sp(cfg[0], -400, cfg[1]), sp(cfg[0], 1040, cfg[1]), sp(cfg[0], 1040, 310), sp(cfg[0], -400, 310), mm))
		add_child(fx_nodes[-1])
		k += 1

	# 两台相机：主相机画后景（第 1 层），前景相机在单独视口里画檐顶和近景框（第 2 层），好叠在角色前面
	cam = Camera3D.new()
	cam.cull_mask = 1
	add_child(cam)
	front_vp = SubViewport.new()
	front_vp.size = Vector2i(int(SW), int(SH))
	front_vp.transparent_bg = true
	front_vp.msaa_3d = Viewport.MSAA_4X
	front_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if has_front else SubViewport.UPDATE_DISABLED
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

	# ---- 画层模式：有 art/painted/ 就用画好的图层（加 --shader 可以切回纯 shader 版对比）
	painted = FileAccess.file_exists(ART + "painted/layers.json") and not ("--shader" in OS.get_cmdline_user_args())
	if painted:
		setup_painted()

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
	if S.get("ext", false):          # 前景枯树：边上挖成干笔的破边
		fm.set_shader_parameter("eat", 7.0)
		fm.set_shader_parameter("eat_amount", 0.6)
	front_rect.material = fm
	front_rect.visible = front_vp.render_target_update_mode != SubViewport.UPDATE_DISABLED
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
	var j := args.find("--structure")
	var jt := args.find("--tower")
	var jp := args.find("--playtest")
	var ja := args.find("--at")
	var js := args.find("--scroll")
	if ja >= 0:
		auto_play = false
		var xs := []
		for t in args[ja + 2].split(","):
			xs.append(float(t))
		capture_at(args[ja + 1], xs)
	elif js >= 0:
		auto_play = false
		capture_scroll(args[js + 1] if js + 1 < args.size() else "user://scroll")
	elif jp >= 0:
		start_play(ui, false)
		playtest(args[jp + 1] if jp + 1 < args.size() else "user://playtest")
	elif jt >= 0:
		auto_play = false
		capture_tower(args[jt + 1] if jt + 1 < args.size() else "user://tower")
	elif j >= 0:
		auto_play = false
		capture_structure(args[j + 1] if j + 1 < args.size() else "user://structure")
	elif i >= 0:
		auto_play = false
		capture(args[i + 1] if i + 1 < args.size() else "user://cap")
	elif demo_cam:
		demo_left = demo_seq[0][1]
	else:
		start_play(ui, true)
	layout_overlay()


func screen_to_world(sx: float, sy: float, depth: float) -> Vector3:
	## 游戏镜头（不推近、不平移）屏幕上的一点 + 视线纵深 → 世界坐标
	var c: Dictionary = S["cam"]
	var t0: float = float(c["view_w_game"]) / (2.0 * float(c["dist"])) * SH / SW
	var v := Vector3((sx / SW * 2.0 - 1.0) * t0 * SW / SH * depth, (1.0 - sy / SH * 2.0) * t0 * depth, -depth)
	var xf := Transform3D(Basis.from_euler(Vector3(deg_to_rad(-float(c["pitch_deg"])), 0, 0)), B(0, -c["dist"], c["z"]))
	return xf * v


func setup_painted() -> void:
	## 两块对着镜头的板：远景板在最后面；近层（亭子、石堆、石台，带透明边）立在活动层的纵深上，所以镜头平移时
	## 近层跟着角色一起走、远景几乎不动（视差是真的）。针塔还是 3D 模型，夹在两层中间。雾、雨、角色照旧实时画。
	for e in mesh_nodes:
		if e[1] in ["mid", "roof", "far"] and not ("puddle" in e[2]):
			e[0].visible = false
	fx_nodes[0].visible = false          # 天
	fx_nodes[1].visible = false          # 水膜（画上已经有湿反光）
	for m in mist_mats:
		m.set_shader_parameter("density", 0.10)
	var xf := Transform3D(Basis.from_euler(Vector3(deg_to_rad(-float(S["cam"]["pitch_deg"])), 0, 0)), B(0, -S["cam"]["dist"], S["cam"]["z"]))
	var z0: float = -(xf.affine_inverse() * B(0, S["play_y"], 0)).z
	# 每块板：[图, 纵深, 带不带透明, 在游戏镜头屏幕上的框]。从后往前排。
	var L: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ART + "painted/layers.json"))
	# 远景板几乎在无穷远：镜头卷过两屏它只挪十几个像素，所以三屏共用一块，四边放宽一点免得露边
	var fpad: float = float(L.get("far_pad", 0.0))
	var cards := [[L.get("far_file", "far.png"), z0 + 9000.0, false, Rect2(-SW * fpad, -SH * fpad, SW * (1.0 + 2.0 * fpad), SH * (1.0 + 2.0 * fpad))]]
	if L.has("tower") and not ("--tower" in OS.get_cmdline_user_args()):
		# 针塔也有画好的一层：立在 3D 针塔原来的纵深上（视差不变），3D 的那座藏起来
		var ks: float = float(L["canvas"][0]) / SW
		var tb: Array = L["tower"]["box"]
		cards.append([L["tower"]["file"], tower_depth(), true, Rect2(tb[0] / ks, tb[1] / ks, (tb[2] - tb[0]) / ks, (tb[3] - tb[1]) / ks)])
		for e in mesh_nodes:
			if e[1] == "tower":
				e[0].visible = false
	# 近层：中间这屏一张，左右新画的屏各一张（都立在活动层的纵深上，屏幕框按世界 x 换算）
	var mpx := SW / (float(S["cam"]["view_w_game"]) * z0 / float(S["cam"]["dist"]))     # 近层卡片上每米多少像素（卡片在 z0 处，比 60 米近一点）
	var extra := []
	for nc in L.get("near_cards", []):
		# 从接画窗口里切出来的卡片：画它的镜头在 cam_x，框是窗口图（1920x1080）上的像素框；默认立在活动层纵深上，
		# 单件（石堆）可以给 depth_y，立在它自己的纵深上（镜头在 cam_x 时和画完全对上，平移时有自己的视差）
		var d := z0
		if nc.has("depth_y"):
			d = -(xf.affine_inverse() * B(0, float(nc["depth_y"]), 0)).z
		var bx: Array = nc["box"]
		extra.append([nc["file"], d, true, Rect2(bx[0], bx[1], bx[2] - bx[0], bx[3] - bx[1]), float(nc["cam_x"]), nc.get("kind", "")])
	# 画的顺序：中间这屏先画，左右新屏后画（它们的接缝渐变带要盖在中间这屏上才有渐变），再画单件（石堆），
	# 最后画贯穿三屏的挡墙条（kind=ground，盖住各屏之间对不上的挡墙纹理）。同一类里从后往前。
	var rank := {"": 0, "pile": 1, "ground": 2}
	extra.sort_custom(func(p, q):
		var a: int = rank.get(p[5], 0)
		var b: int = rank.get(q[5], 0)
		return a < b if a != b else p[1] > q[1])
	cards.append(["near.png", z0, true, Rect2(0, 0, SW, SH)])
	for e in extra:
		cards.append(e)
	var order := 0
	var wide := float(L.get("x_range", [-9.4, 9.4])[1]) - float(L.get("x_range", [-9.4, 9.4])[0]) > 19.0
	for cfg in cards:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/paint_card.gdshader")
		m.set_shader_parameter("tex", tex("painted/" + cfg[0], true))
		m.set_shader_parameter("use_alpha", cfg[2])
		m.render_priority = order            # 带透明的板按从后往前的顺序画
		order += 1
		var d: float = cfg[1]
		var r: Rect2 = cfg[3]
		var off := Vector3(cfg[4], 0, 0) if cfg.size() > 4 else Vector3.ZERO
		var q := quad(screen_to_world(r.position.x, r.position.y, d) + off, screen_to_world(r.end.x, r.position.y, d) + off,
				screen_to_world(r.end.x, r.end.y, d) + off, screen_to_world(r.position.x, r.end.y, d) + off, m)
		card_nodes.append(q)
		add_child(q)
		if cfg.size() > 5 and cfg[5] == "pile":
			pile_card = q
	if wide:
		add_ground_mist(L)
	setup_pile(L)


func setup_pile(L: Dictionary) -> void:
	## 验证 2 石堆的几个版本（-- --pile-mode a|b|c）：
	##   a 画的单件：Qwen 在整屏里画、按 3D 遮罩抠出来的一张卡，立在石堆自己的纵深上（默认）
	##   b Tripo 模型 + 把同一张画从画它的镜头方向投回去（侧面补暗）
	##   c Tripo 模型 + 笔触 shader（剥掉贴图、统一材质，Gemini 原方案）
	if pile_node == null:
		return
	var args := OS.get_cmdline_user_args()
	var mode := "a"
	if "--pile-mode" in args:
		mode = args[args.find("--pile-mode") + 1]
	pile_node.visible = mode != "a"
	if pile_card:
		pile_card.visible = mode == "a"
	if mode == "a":
		return
	var ab := pile_node.global_transform * pile_node.get_aabb()
	# 接触阴影：平放在石堆脚下，比石堆底面宽一圈
	contact_shadow(ab.position.x - 0.35, ab.end.x + 0.35, -ab.end.z - 0.3, -ab.position.z + 0.25, 0.6)
	if mode == "b":
		var pc: Dictionary = L["pile_projection"]
		var keep := [cam_x, zoom_t]
		cam_x = float(pc["cam_x"])
		zoom_t = 0.0
		place_camera()
		var vp := cam.get_camera_projection() * Projection(cam.global_transform.affine_inverse())
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/project_paint.gdshader")
		m.set_shader_parameter("tex", tex("painted/" + pc["file"], true))
		m.set_shader_parameter("proj_vp", vp)
		m.set_shader_parameter("proj_dir", -cam.global_transform.basis.z)
		m.render_priority = 60
		pile_node.material_override = m
		cam_x = keep[0]
		zoom_t = keep[1]
		place_camera()
	else:
		# 笔触 shader 本来走不透明队列（会被立在活动层上的近层卡片盖住）：复制一份改成透明队列、自己写深度
		var src: ShaderMaterial = pile_node.material_override
		var sh := Shader.new()
		sh.code = src.shader.code.replace("render_mode unshaded;", "render_mode unshaded, depth_draw_always;").replace("void fragment() {", "void fragment() {\n\tALPHA = 1.0;")
		src.shader = sh
		src.render_priority = 60


func add_ground_mist(L: Dictionary) -> void:
	## 贴地薄雾带：三屏共用一条，立在活动线前面一点，盖住墙脚和地面的交界
	var xr: Array = L.get("x_range", [-9.4, 9.4])
	var x0: float = float(xr[0]) - 1.0
	var x1: float = float(xr[1]) + 1.0
	var mm := ShaderMaterial.new()
	mm.shader = load("res://shaders/ground_mist.gdshader")
	mm.set_shader_parameter("noise_tex", tex("brush_noise.png", true))
	mm.set_shader_parameter("brush_tex", tex("brush_albedo.png", true))
	mm.set_shader_parameter("mist_color", MIST)
	mm.set_shader_parameter("density", float(L.get("ground_mist", 0.3)))
	mm.set_shader_parameter("len_m", x1 - x0)
	# 噪声锚在世界坐标上：锚点取四屏半那版雾带的左端（-19.7539 米），那版逐像素不变；再往外接屏，已有那段的雾也不变
	mm.set_shader_parameter("x0_m", x0 - (-19.7539))
	mm.render_priority = 100
	timed_mats.append(mm)
	var y := -1.35
	var q := quad(B(x0, y, 0.75), B(x1, y, 0.75), B(x1, y, -0.25), B(x0, y, -0.25), mm)
	fx_nodes.append(q)
	add_child(q)


func contact_shadow(x0: float, x1: float, y0: float, y1: float, strength := 0.55) -> MeshInstance3D:
	## 平放在地面上的接触阴影（实时 3D 物件落地用）
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/contact_shadow.gdshader")
	m.set_shader_parameter("noise_tex", tex("brush_noise.png", true))
	m.set_shader_parameter("strength", strength)
	m.render_priority = 50
	var q := quad(B(x0, y1, 0.015), B(x1, y1, 0.015), B(x1, y0, 0.015), B(x0, y0, 0.015), m)
	add_child(q)
	return q


func pan_limits(vw: float) -> Vector2:
	## 画层模式下镜头 x 能走的范围：画到哪儿就到哪儿（只有中间一屏时 = 原来的 ±PAN_MAX）
	var r: Array = S.get("x_range", [-9.4, 9.4])
	var painted_r := Vector2(-9.4, 9.4)
	if FileAccess.file_exists(ART + "painted/layers.json"):
		var L: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ART + "painted/layers.json"))
		painted_r = Vector2(L.get("x_range", [-9.4, 9.4])[0], L.get("x_range", [-9.4, 9.4])[1])
	if not painted:
		painted_r = Vector2(r[0], r[1])
	if painted_r.y - painted_r.x <= 18.81:
		var lim: float = minf((float(S["cam"]["view_w_game"]) - vw) * 0.5, PAN_MAX if painted else 1.0e9)
		return Vector2(-lim, lim)
	return Vector2(painted_r.x + vw * 0.5, painted_r.y - vw * 0.5)


func tower_depth() -> float:
	## 针塔离镜头多远（沿视线）
	var c: Dictionary = S["cam"]
	var inv := Transform3D(Basis.from_euler(Vector3(deg_to_rad(-float(c["pitch_deg"])), 0, 0)), B(0, -c["dist"], c["z"])).affine_inverse()
	var z := 0.0
	var n := 0
	for e in mesh_nodes:
		if e[1] == "tower":
			var mi: MeshInstance3D = e[0]
			z += -(inv * (mi.global_transform * mi.get_aabb().get_center())).z
			n += 1
	return z / maxf(n, 1.0)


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
	var hf := project(B(hero_x, py, 0))
	var cf := project(B(S["crane_x"], py, 0)) + Vector2(sin(clock * 75.0) * 7.0 * crane_hit * s, 0)     # 挨刀时抖一下
	var clip_y := project(B(0, S["floor_front_y"], 0)).y
	for n in [hero, hero_refl]:
		n.position = hf
		n.scale = Vector2(s * hero_face, s)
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
	drop.visible = fall < 0.98 and not clean
	var zoom := ppm / (SW / float(S["cam"]["view_w_game"]))
	for r in [post, front_rect]:
		var m: ShaderMaterial = r.material
		m.set_shader_parameter("pan_px", -(o - Vector2(SW, SH) * 0.5) / zoom)
		m.set_shader_parameter("zoom", zoom)


func _process(delta: float) -> void:
	clock += delta
	drop_t = fmod(drop_t + delta, 1.4)
	if play:
		play_step(delta)
	elif auto_play:
		zoom_t = smoothstep(0.0, 1.0, clamp(0.5 - 0.75 * cos(clock * TAU / 12.0), 0.0, 1.0))
		# 左右晃一下，看得出远近层的视差。画层模式下这一屏只画了游戏镜头那么宽，所以推近了才晃
		cam_x = 0.7 * sin(clock * TAU / 6.0) * (zoom_t if painted else 1.0 - zoom_t)
		if painted:      # 镜头不能平移出画好的范围
			var vw: float = lerp(float(S["cam"]["view_w_game"]), float(S["cam"]["view_w_duel"]), zoom_t)
			var lim: float = (float(S["cam"]["view_w_game"]) - vw) * 0.5
			cam_x = clampf(cam_x, -lim, lim)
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


func start_play(ui: CanvasLayer, fullscreen: bool) -> void:
	## 自己操作：从参考图的取景（推近机位）开场
	play = true
	auto_play = false
	zoom_t = 1.0
	zoom_target = 1.0
	hint = Label.new()
	var f := SystemFont.new()
	f.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "WenQuanYi Zen Hei", "Noto Sans CJK SC", "sans-serif"])
	hint.add_theme_font_override("font", f)
	hint.add_theme_font_size_override("font_size", 24)
	hint.add_theme_color_override("font_color", Color(0.86, 0.86, 0.84))
	hint.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	hint.add_theme_constant_override("shadow_offset_x", 2)
	hint.add_theme_constant_override("shadow_offset_y", 2)
	hint.text = HINT_TEXT
	hint.position = Vector2(40, SH - 62)
	ui.add_child(hint)
	if fullscreen:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)


func _unhandled_input(e: InputEvent) -> void:
	if not play or not (e is InputEventKey) or not e.pressed or e.echo:
		return
	match (e as InputEventKey).physical_keycode:
		KEY_J:
			want_attack = true
		KEY_K:
			want_parry = true
		KEY_TAB:
			zoom_target = 0.0 if zoom_target > 0.5 else 1.0
		KEY_H:
			hint_left = 0.0 if hint_left > 0.0 else 1.0e9
		KEY_F11:
			var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
		KEY_ESCAPE:
			get_tree().quit()


func key(a: Key, b: Key) -> float:
	return 1.0 if Input.is_physical_key_pressed(a) or Input.is_physical_key_pressed(b) else 0.0


func start_action(state: String, n: int) -> void:
	hero_state = state
	attack_i = n
	chain = false
	hero_t = 0.0
	set_hero("attack%d" % n if state == "attack" else state, 0)


func play_step(delta: float) -> void:
	var ax: float = sim.get("axis", 0.0)
	var running: bool = sim.get("run", false)
	if sim.is_empty():
		ax = key(KEY_D, KEY_RIGHT) - key(KEY_A, KEY_LEFT)
		running = Input.is_physical_key_pressed(KEY_SHIFT)
		zoom_target = clampf(zoom_target + (key(KEY_W, KEY_UP) - key(KEY_S, KEY_DOWN)) * delta * 0.9, 0.0, 1.0)
	var busy := hero_state == "attack" or hero_state == "parry"
	if want_attack:
		if not busy:
			start_action("attack", 1)
		elif hero_state == "attack":
			chain = true
	elif want_parry and not busy:
		start_action("parry", 0)
	want_attack = false
	want_parry = false
	var crane_x: float = S["crane_x"]
	if hero_state != "attack" and hero_state != "parry":
		var st := "idle"
		if ax != 0.0:
			hero_face = signf(ax)
			st = "run" if running else "walk"
			var xr: Array = S.get("x_range", [-9.4, 9.4])
			var x_lo := PLAY_X0 if not S.get("ext", false) else float(xr[0]) + 1.0
			hero_x = clampf(hero_x + ax * (RUN_SPEED if running else WALK_SPEED) * delta, x_lo, crane_x - CRANE_GAP)
		if st != hero_state:
			hero_state = st
			hero_t = 0.0
			set_hero(st, 0)
	(hero.material as ShaderMaterial).set_shader_parameter("light_dir", Vector2(0.35 * hero_face, 0.6))     # 精灵左右翻了，光还是从同一边来
	# 动画往前走；出刀打到的那一帧看够不够得着鹤；连按的话在收招前接下一刀
	var a: Dictionary = hero_meta["anims"][hero_anim]
	hero_t += delta
	var step := 1.0 / float(a["fps"])
	while hero_t >= step:
		hero_t -= step
		var nf := hero_frame + 1
		if hero_state == "attack":
			var hit_f := int(a["events"]["hit"][0])
			if nf == hit_f and hero_face > 0.0 and crane_x - hero_x < HIT_REACH:
				crane_hit = 1.0
			if chain and attack_i < 3 and nf >= hit_f + 3:
				start_action("attack", attack_i + 1)
				break
		if nf >= int(a["frames"]) and not a["loop"]:
			hero_state = "idle"
			hero_t = 0.0
			set_hero("idle", 0)
			break
		set_hero(hero_anim, nf)
	crane_hit = maxf(crane_hit - delta * 3.5, 0.0)
	# 镜头：推拉慢慢靠过去；推近时跟着主角走一部分（开场正好是参考图的取景），但不出画好的范围
	zoom_t = lerpf(zoom_t, zoom_target, 1.0 - exp(-delta * 5.0))
	var vw: float = lerp(float(S["cam"]["view_w_game"]), float(S["cam"]["view_w_duel"]), zoom_t)
	var lims := pan_limits(vw)
	var follow := CAM_FOLLOW if lims.y - lims.x < 2.0 else 1.0       # 能卷动的话镜头跟着主角走
	var want_x := (hero_x - float(S["hero_x"])) * follow + (float(S["hero_x"]) if follow == 1.0 else 0.0)
	cam_x = clampf(lerpf(cam_x, want_x, 1.0 - exp(-delta * 4.0)), lims.x, lims.y)
	hint_left -= delta
	hint.modulate.a = clampf(hint_left, 0.0, 1.0)
	if hint_left > 0.0:
		hint.text = HINT_TEXT + "    %d 帧/秒" % int(Engine.get_frames_per_second())


func playtest(dir: String) -> void:
	## 自测（配 --fixed-fps 10 跑）：照时间表代替键盘走一遍，沿途存图，最后打印主角位置
	DirAccess.make_dir_recursive_absolute(dir)
	sim = {"axis": 0.0, "run": false}
	var plan := [      # [做什么, 然后等几秒, 存图名（空 = 不存）]
		["", 0.5, "P1_开场_推近"],
		["right", 1.2, "P2_往右走"],
		["", 1.6, ""],
		["stop", 1.0, "P3_走到鹤跟前_镜头跟到最右"],
		["attack", 0.3, "P4_第一刀"],
		["attack", 0.5, "P5_第二刀"],
		["attack", 0.5, "P6_第三刀"],
		["", 1.0, ""],
		["parry", 0.25, "P7_架刀"],
		["", 0.6, ""],
		["runleft", 0.7, "P8_往左跑"],
		["", 0.8, ""],
		["stop", 0.3, ""],
		["zoomout", 1.6, "P9_拉远"],
	]
	for st in plan:
		match st[0]:
			"right":
				sim["axis"] = 1.0
			"runleft":
				sim["axis"] = -1.0
				sim["run"] = true
			"stop":
				sim["axis"] = 0.0
				sim["run"] = false
			"attack":
				want_attack = true
			"parry":
				want_parry = true
			"zoomout":
				zoom_target = 0.0
		await get_tree().create_timer(st[1], false).timeout
		if st[2] != "":
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(dir.path_join(st[2] + ".png"))
			print("playtest ", st[2], " hero_x=%.2f cam_x=%.2f zoom=%.2f state=%s/%s f%d fps=%d" % [hero_x, cam_x, zoom_t, hero_state, hero_anim, hero_frame, int(Engine.get_frames_per_second())])
	get_tree().quit()


func next_demo() -> void:
	demo_i = (demo_i + 1) % demo_seq.size()
	demo_left = demo_seq[demo_i][1]
	hero_t = 0.0
	set_hero(demo_seq[demo_i][0], 0)


func set_post(on: bool) -> void:
	on = on and not painted
	(post.material as ShaderMaterial).set_shader_parameter("amount", 1.0 if on else 0.0)
	(post.material as ShaderMaterial).set_shader_parameter("warp_px", 2.2 if on else 0.0)
	(front_rect.material as ShaderMaterial).set_shader_parameter("warp_px", 2.6 if on else 0.0)
	(grade.material as ShaderMaterial).set_shader_parameter("enabled", on)


func capture_structure(dir: String) -> void:
	## 给 Qwen 的结构图和切层用的遮罩，两个机位各一张。结构图：场景本身（带雾，不带角色、雨、后期）。
	## 遮罩：每组一个纯色——红 = 近处（亭子、石台、石堆），绿 = 针塔，蓝 = 远山，黑 = 天。
	DirAccess.make_dir_recursive_absolute(dir)
	clean = true
	for n in [hero, hero_refl, crane, crane_refl, line, bead, drop]:
		n.visible = false
	for r in rains:
		r.visible = false
	if puddle_node:
		puddle_node.visible = false
	set_post(false)
	for m in timed_mats:
		m.set_shader_parameter("t_override", 20.0)
	for e in mesh_nodes:               # 针塔是活的 3D，不让它进画；山上的树冠团子也不给（让 Qwen 自己长树，免得被认成塔楼）；前景剪影实时画，也不给
		if e[1] == "tower" or e[2] == "canopy" or e[1] == "fg":
			e[0].visible = false
	for kind in ["结构", "远景结构", "遮罩"]:
		if kind == "远景结构":
			for e in mesh_nodes:
				if e[1] in ["mid", "roof"]:
					e[0].visible = false
			fx_nodes[1].visible = false      # 水膜
		if kind == "遮罩":
			for e in mesh_nodes:
				e[0].visible = e[1] != "tower" and e[2] != "puddle" and e[1] != "fg"
			if puddle_node:
				puddle_node.visible = false
			RenderingServer.set_default_clear_color(Color.BLACK)
			for n in fx_nodes:
				n.visible = false
			for e in id_mats:
				(e[0] as ShaderMaterial).set_shader_parameter("id_color", e[1])
			post.visible = false
			grade.visible = false
		for v in [["游戏镜头", 0.0], ["推近", 1.0]]:
			zoom_t = v[1]
			cam_x = 0.0
			for k in 4:
				await RenderingServer.frame_post_draw
			var img := get_viewport().get_texture().get_image()
			img.save_png(dir.path_join("%s_%s.png" % [kind, v[0]]))
			print("captured ", kind, "_", v[0])
	get_tree().quit()


func capture_tower(dir: String) -> void:
	## 给 Qwen 画针塔用（画层模式下跑）：推近机位，画好的远近两层 + 3D 针塔原位，不带角色、雨、雾；再出一张只有塔的遮罩。
	DirAccess.make_dir_recursive_absolute(dir)
	clean = true
	for n in [hero, hero_refl, crane, crane_refl, line, bead, drop]:
		n.visible = false
	for r in rains:
		r.visible = false
	set_post(false)
	for m in timed_mats:
		m.set_shader_parameter("t_override", 20.0)
	for n in fx_nodes:
		n.visible = false
	for e in mesh_nodes:
		e[0].visible = e[1] == "tower"
	zoom_t = 1.0
	cam_x = 0.0
	for kind in ["塔_上画", "塔_遮罩"]:
		if kind == "塔_遮罩":
			for q in card_nodes:
				q.visible = false
			RenderingServer.set_default_clear_color(Color.BLACK)
			for e in id_mats:
				(e[0] as ShaderMaterial).set_shader_parameter("id_color", e[1])
			post.visible = false
			grade.visible = false
		for i in 4:
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir.path_join(kind + "_推近.png"))
		print("captured ", kind)
	print("tower depth ", tower_depth())
	get_tree().quit()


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
	if painted:
		shots[4] = ["L5_推近_镜头左移0.6米", 1.0, -0.6, "idle", 4, true]
		shots[5] = ["L6_推近_镜头右移0.6米", 1.0, 0.6, "idle", 4, true]
		shots.append(["L7_推近_只有画层", 1.0, 0.0, "idle", 4, true])
	for s in shots:
		if s[0].begins_with("L7"):       # 只留画层：不画角色、雨、雾、塔，用来和参考图逐像素比
			clean = true
			for n in [hero, hero_refl, crane, crane_refl, line, bead, drop]:
				n.visible = false
			for r in rains:
				r.visible = false
			for e in mesh_nodes:
				e[0].visible = false
			for n in fx_nodes:
				n.visible = false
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


func hide_for_capture() -> void:
	clean = true
	for n in [hero, hero_refl, crane, crane_refl, line, bead, drop]:
		n.visible = false
	for r in rains:
		r.visible = false
	if puddle_node:
		puddle_node.visible = false
	set_post(false)
	for m in timed_mats:
		m.set_shader_parameter("t_override", 20.0)


func capture_at(dir: String, xs: Array) -> void:
	## 游戏镜头平移到 xs 这几处，各出一张。纯 shader 版（--shader）：结构图（不带角色、雨、后期、针塔、前景剪影）+ 遮罩；
	## 画层模式：只有画层（远景板 + 近层 + 针塔层），拿来当 Qwen 接着往外画的“已经画好的那一半”。
	DirAccess.make_dir_recursive_absolute(dir)
	hide_for_capture()
	for e in mesh_nodes:
		if e[1] == "tower" or e[2] == "canopy" or e[1] == "fg":
			e[0].visible = false
	var kinds := ["画层"] if painted else ["结构", "遮罩"]
	if painted:
		for n in fx_nodes:
			n.visible = false
		front_rect.visible = false
	for kind in kinds:
		if kind == "遮罩":
			for e in mesh_nodes:
				e[0].visible = e[1] != "tower" and e[2] != "puddle" and e[1] != "fg"
			RenderingServer.set_default_clear_color(Color.BLACK)
			for n in fx_nodes:
				n.visible = false
			for e in id_mats:
				(e[0] as ShaderMaterial).set_shader_parameter("id_color", e[1])
			post.visible = false
			grade.visible = false
		for x in xs:
			zoom_t = 0.0
			cam_x = x
			for k in 4:
				await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(dir.path_join("%s_x%+.1f.png" % [kind, x]))
			print("captured ", kind, " x=", x)
	get_tree().quit()


func capture_scroll(dir: String) -> void:
	## 三屏卷动：游戏镜头从能到的最左走到最右（主角跟着站在画面中间，待机），沿途存图；再在每道接缝上推近各存一张
	DirAccess.make_dir_recursive_absolute(dir)
	for r in rains:
		(r.material as ShaderMaterial).set_shader_parameter("t_override", 3.25)
	for m in timed_mats:
		m.set_shader_parameter("t_override", 20.0)
	set_post(true)
	drop_t = 1.1
	var shots := []
	var lim0 := pan_limits(float(S["cam"]["view_w_game"]))
	var n := 9
	for i in n:
		shots.append(["S%d_游戏镜头_x%+.1f" % [i + 1, lerpf(lim0.x, lim0.y, float(i) / (n - 1))], 0.0, lerpf(lim0.x, lim0.y, float(i) / (n - 1))])
	for sx in [-18.8, -9.4, 9.4, 18.8]:
		if sx >= lim0.x - 0.1 and sx <= lim0.y + 0.1:
			shots.append(["Z_接缝x%+.1f_推近" % sx, 1.0, sx])
	for s in shots:
		zoom_t = s[1]
		cam_x = s[2]
		hero_x = cam_x + (-1.2 if s[1] == 0.0 else -0.8)
		set_hero("idle", 4)
		for k in 4:
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir.path_join(s[0] + ".png"))
		print("captured ", s[0])
	get_tree().quit()
