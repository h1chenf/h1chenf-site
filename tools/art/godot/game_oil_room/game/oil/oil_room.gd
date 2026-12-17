extends Node3D
## 残亭（崖边路破檐下，濡墨鹤那一屏）的油画画面。12-17 接进正式游戏：落壁影那段往右走出画面，就进这一屏。
##
## 这一屏和别的房间不一样：画面是 1920×1080 原生的油画（别的房间是 640×360 像素放大 3 倍）。
## main.gd 进这个房间时把窗口内容切成 1920×1080、把像素那一套（远景、近景、雨、像素主角）藏起来，出去时换回来。
##   画层：远景、针塔、近景三张画好的图（3D 定结构、Qwen 照着画、按遮罩切开，生产线见仓库 tools/art/blender/oil），
##         立在各自的纵深上，镜头推拉、平移时视差是真的；谷雾、雨、黑雨线、墨潭、濡墨鹤、主角和倒影是实时画的。
##   主角：操作、物理、招式、受击全是 player.gd 那一套（同一个节点，人还在像素世界的地面上走，只是不画），
##         这里每帧照抄它现在的动作、第几帧、朝向、离地多高，按油画的尺寸画出来：同一个模型、同一套姿势烘成 360px 的墨剪影
##         （oil/art/hero，tools/art/blender/oil/bake_hero_hd.py + pack_hero_game.py），刀光也是同一个月牙。
##   镜头：进门是游戏镜头（屏宽 18.8 米，主角 1/6 屏高，和像素房间里一样大）；走近鹤，慢慢推到参考图 B1 的取景（9.33 米宽）。
##   鹤：只会站着，挨刀抖一下（crane_target.gd），还没有招式和血。
##   跟着主角的光（12-17）：从主角背后照亮他身后的雾和墙（shaders/hero_light），剪影描一圈细边光（ink_figure 的 rim_light）。
##         亮多少按他背后有多暗自动算（painted/value.png 是画层的明度小图）：规范 docs/08 §2.1 要求主角背后比主角亮 2 档以上，
##         亮雾前只留一点点，黑石墙前加到够为止，有封顶。
## 坐标：像素世界 34.29px = 1 米；这一屏的左边（游戏镜头时）在像素世界 x = X0_PX，地面 y = GROUND_PX。

const ArtCache: GDScript = preload("res://art_cache.gd")
const CraneTarget: GDScript = preload("res://oil/crane_target.gd")

const ART: String = "oil/art/"
const SW: float = 1920.0
const SH: float = 1080.0
const MIST: Color = Color(0.515, 0.515, 0.508)
const NEAR: float = 10.0
const PX_PER_M: float = 34.285714          # 像素世界：60px = 1.75 米（hero_sprites.json）
const ZOOM_FROM: float = -7.0              # 主角走到这里（米，0 = 画面正中）开始往参考图取景推
const ZOOM_TO: float = -3.0                # 走到这里推到底
const CRANE_GAP: float = 1.3               # 主角最多走到离鹤这么近（rooms.gd 里 canting 的 x1 按这个算）
const CAM_FOLLOW: float = 0.2              # 推近后镜头跟主角走多少
const EDGE_KEEP: float = 1.5              # 推近时主角离画面左右边至少留这么多米
const PAN_MAX: float = 0.6                 # 推近后镜头最多左右平移多少米：再多，远景板被挡住的地方会露出 Qwen 没去干净的淡影
# 跟着主角的光（明度 V = CIE L*/10，同规范 docs/08 §2.1 的 0–10 灰阶）
const LIGHT_TARGET_V: float = 3.1          # 主角背后（贴着剪影那一圈）至少要到的明度：裸影 V≈0.3，规范要亮 2 档以上；量的是偏暗那三成，再留 0.8 给更暗的缝
const LIGHT_BASE_DV: float = 0.25          # 背后本来就够亮时也留这么一点（“始终有一团很淡的光”）
const LIGHT_MAX_DV: float = 2.6            # 最多提亮几档（封顶，不变成打手电）
const LIGHT_CHEST_M: float = 0.95          # 光心在离地多高（胸口）
const LIGHT_INNER_M: Vector2 = Vector2(0.42, 1.0)   # 满强度的竖椭圆（米）：正好包住一个人，剪影边上那一圈都照到
const LIGHT_SPREAD: float = 2.4            # 往外到几倍收到 0（横 1 米、竖 2.4 米）
const LIGHT_FLOOR_M: float = 0.35          # 脚底往下这么深收到一半，地面不照出亮斑
const LIGHT_TINT: Color = Color(0.88, 0.93, 1.0)    # 冷灰雨雾色（色板 rain_mist_bg 的色相，饱和压低）
const LIGHT_HAZE: float = 0.75             # 要补的那几档里，多少交给“加一层淡光”（雾里的散射，会让石头发灰），其余交给石面接光
const SURF_GAIN: float = 2.6               # 石面接光：正对着光、离光不远的石面在线性空间里最多乘 1 + 2.6（背后越亮越少，跟着 light_dv）
const SURF_R_M: float = 2.2                # 离光多远石面收到不受光（米）
const SURF_BACK_M: float = 0.3             # 光心在主角身后多少米（往墙那边一点，前面的地面少照）
const INK_PLAYER: Color = Color(0.045, 0.048, 0.060)    # 色板 ink_player，裸影主体 V≈0.3（规范 0.2–0.8）
const RIM_LIGHT: float = 1.0               # 剪影边缘光强度（ink_figure 的 rim_light）；颜色 V≈8.2，规范 7.5–8.8

var X0_PX: float = 4700.0                  # 这一屏左边在像素世界的 x（room.gd 按 rooms.gd 的 oil_x0 给）
var GROUND_PX: float = 330.0
var player: CharacterBody2D = null         # main.gd 给
var crane_target: Node2D = null            # 像素世界里鹤站的那一块（挨刀判定用），room.gd 加到房间里

var S: Dictionary
var L: Dictionary
var hero_meta: Dictionary
var crane_meta: Dictionary
var cam: Camera3D
var zoom_t: float = 0.0
var cam_x: float = 0.0
var duel_shift: float = 0.0
var shift_now: float = 0.0
var tan_v: float = 0.1
var shake_m: Vector2 = Vector2.ZERO       # main.gd 的震屏，换成米
var crane_hit: float = 0.0
var clock: float = 0.0
var drop_t: float = 0.0
var hero_x: float = -9.4                   # 米
var hero_z: float = 0.0

var ui: CanvasLayer
var root2d: Node2D
var rains: Array[ColorRect] = []
var hero: Sprite2D
var hero_refl: Sprite2D
var slash: Sprite2D
var crane: Sprite2D
var crane_refl: Sprite2D
var line: Line2D
var bead: Polygon2D
var drop: Polygon2D
var sparks: Node2D                         # 主角的水花、火星、架住的金屑（player.gd 的 _sparks，像素那边算，这里按油画尺寸画）
var _ppm: float = 102.0                    # 现在屏幕上 1 米多少像素
var hero_mats: Dictionary = {}
var _anim: String = ""
var _noise: Texture2D
var _slash_mat: ShaderMaterial
var light: ColorRect
var _light_mat: ShaderMaterial
var _near_mat: ShaderMaterial              # 近层画（石面接光在它的 shader 里）
var _vmap: Image                           # 画层明度小图（游戏镜头取景，每格 L*）
var _game_inv: Transform3D                 # 游戏镜头（不推近、不平移）的世界 → 镜头
var _t0: float = 0.1
var bg_v: float = 5.0                      # 主角背后现在有多亮（V）
var light_dv: float = LIGHT_BASE_DV        # 光现在提亮几档（平滑过的）


## 这一屏要用的全部图（rooms.gd 的 art_of 用它：走近门口时 art_cache 在后台先解好）。
static func art_list() -> PackedStringArray:
	var names: PackedStringArray = PackedStringArray([
		"oil/art/painted/far", "oil/art/painted/near", "oil/art/painted/tower", "oil/art/painted/geo",
		"oil/art/brush_albedo", "oil/art/brush_noise", "oil/art/rain_far", "oil/art/rain_near",
		"oil/art/crane", "oil/art/crane_mask"])
	var meta: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://oil/art/hero/hero.json"))
	if meta is Dictionary:
		for a: String in (meta as Dictionary)["anims"]:
			names.append("oil/art/hero/" + a)
			names.append("oil/art/hero/" + a + "_mask")
			if bool((meta as Dictionary)["anims"][a].get("fx", false)):
				names.append("oil/art/hero/" + a + "_fx")
	return names


static func _json(name: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string("res://" + ART + name))


func tex(name: String) -> Texture2D:
	return ArtCache.tex(ART + name)


func B(x: float, y: float, z: float) -> Vector3:
	## Blender 坐标（x 右、y 往里、z 上）→ Godot
	return Vector3(x, z, -y)


func sp(D: float, px: float, row: float) -> Vector3:
	## 游戏镜头（640x360 屏）上的 (px, row) + 纵深 D → 世界坐标（同 oil_live）
	var c: Dictionary = S["cam"]
	var p: float = deg_to_rad(c["pitch_deg"])
	return B((px - 320.0) / 320.0 * 9.4 * D / c["dist"], D - c["dist"],
			c["z"] - D * tan(p) + (180.0 - row) / 180.0 * 5.3 * D / c["dist"])


func project(p: Vector3) -> Vector2:
	var v: Vector3 = cam.global_transform.affine_inverse() * p
	return Vector2((1.0 + (v.x / -v.z) / (tan_v * SW / SH)) * 0.5 * SW, (1.0 - (v.y / -v.z - shift_now) / tan_v) * 0.5 * SH)


func place_camera() -> void:
	var c: Dictionary = S["cam"]
	var w: float = lerpf(float(c["view_w_game"]), float(c["view_w_duel"]), zoom_t)
	tan_v = w / (2.0 * c["dist"]) * SH / SW
	shift_now = duel_shift * (float(c["view_w_game"]) - w) / (float(c["view_w_game"]) - float(c["view_w_duel"]))
	cam.position = B(cam_x + shake_m.x, -c["dist"], c["z"] + shake_m.y)
	cam.rotation_degrees = Vector3(-c["pitch_deg"], 0, 0)
	cam.set_frustum(2.0 * NEAR * tan_v, Vector2(0, NEAR * shift_now), NEAR, 20000.0)


func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, mat: Material) -> MeshInstance3D:
	## a 左上 b 右上 c 右下 d 左下
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var uv: Array = [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
	var p: Array = [a, b, c, d]
	for i: int in [0, 1, 2, 0, 2, 3]:
		st.set_uv(uv[i])
		st.add_vertex(p[i])
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	mi.extra_cull_margin = 16000.0
	return mi


func screen_to_world(sx: float, sy: float, depth: float) -> Vector3:
	## 游戏镜头（不推近、不平移）屏幕上的一点 + 视线纵深 → 世界坐标
	var c: Dictionary = S["cam"]
	var t0: float = float(c["view_w_game"]) / (2.0 * float(c["dist"])) * SH / SW
	var v: Vector3 = Vector3((sx / SW * 2.0 - 1.0) * t0 * SW / SH * depth, (1.0 - sy / SH * 2.0) * t0 * depth, -depth)
	var xf: Transform3D = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-float(c["pitch_deg"])), 0, 0)), B(0, -c["dist"], c["z"]))
	return xf * v


func _ready() -> void:
	S = _json("scene.json")
	L = _json("painted/layers.json")
	hero_meta = _json("hero/hero.json")
	crane_meta = _json("crane.json")
	_noise = tex("brush_noise")
	_vmap = Image.load_from_file(ArtCache.path_of(ART + "painted/value"))
	var gc: Dictionary = S["cam"]
	_t0 = float(gc["view_w_game"]) / (2.0 * float(gc["dist"])) * SH / SW
	_game_inv = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-float(gc["pitch_deg"])), 0, 0)), B(0, -gc["dist"], gc["z"])).affine_inverse()

	cam = Camera3D.new()
	add_child(cam)
	cam.current = true
	# 推近机位：画幅下移，让地面线落在参考图的位置（同 oil_live）
	zoom_t = 1.0
	duel_shift = 0.0
	place_camera()
	var g: Vector3 = cam.global_transform.affine_inverse() * B(0, S["play_y"], 0)
	duel_shift = g.y / -g.z - tan_v * (1.0 - 2.0 * float(S["cam"]["duel_ground_row"]) / SH)
	zoom_t = 0.0
	place_camera()

	_build_cards()
	_build_mist()
	_build_puddle()
	_build_2d()

	crane_target = CraneTarget.new()
	crane_target.position = Vector2(X0_PX + (float(S["crane_x"]) + float(S["cam"]["view_w_game"]) * 0.5) * PX_PER_M, GROUND_PX)
	crane_target.hit.connect(func() -> void: crane_hit = 1.0)
	layout_overlay()


## 画层：远景板最后面，针塔一层立在 3D 针塔原来的纵深（8 公里），近景一层（亭子、石堆、石台，带透明边）立在活动层上。
func _build_cards() -> void:
	var xf: Transform3D = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-float(S["cam"]["pitch_deg"])), 0, 0)), B(0, -S["cam"]["dist"], S["cam"]["z"]))
	var z0: float = -(xf.affine_inverse() * B(0, S["play_y"], 0)).z
	var ks: float = float(L["canvas"][0]) / SW
	var tb: Array = L["tower"]["box"]
	var cards: Array = [
		["far", z0 + 9000.0, false, Rect2(0, 0, SW, SH)],
		["tower", float(S["tower_depth"]), true, Rect2(tb[0] / ks, tb[1] / ks, (tb[2] - tb[0]) / ks, (tb[3] - tb[1]) / ks)],
		["near", z0, true, Rect2(0, 0, SW, SH)],
	]
	var order: int = 0
	for cfg: Array in cards:
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = preload("res://oil/shaders/paint_card_lit.gdshader") if cfg[0] == "near" else preload("res://oil/shaders/paint_card.gdshader")
		m.set_shader_parameter("tex", tex("painted/" + str(cfg[0])))
		if cfg[0] != "near":
			m.set_shader_parameter("use_alpha", cfg[2])
		m.render_priority = order
		order += 1
		if cfg[0] == "near":                   # 近层带透明边，石面接光
			m.set_shader_parameter("geo_tex", tex("painted/geo"))
			m.set_shader_parameter("tan_xy", Vector2(_t0 * SW / SH, _t0))
			m.set_shader_parameter("light_r", SURF_R_M)
			_near_mat = m
		var d: float = cfg[1]
		var r: Rect2 = cfg[3]
		add_child(quad(screen_to_world(r.position.x, r.position.y, d), screen_to_world(r.end.x, r.position.y, d),
				screen_to_world(r.end.x, r.end.y, d), screen_to_world(r.position.x, r.end.y, d), m))


## 谷雾：夹在几层远山之间的薄雾板，慢慢飘（画层版只留一层薄的，山和雾大多已经画在远景板里）。
func _build_mist() -> void:
	var brush: Texture2D = tex("brush_albedo")
	var k: int = 0
	for cfg: Array in [[900.0, 236.0], [2200.0, 226.0], [4200.0, 214.0], [6400.0, 204.0]]:
		var mm: ShaderMaterial = ShaderMaterial.new()
		mm.shader = preload("res://oil/shaders/mist_card.gdshader")
		mm.set_shader_parameter("noise_tex", _noise)
		mm.set_shader_parameter("brush_tex", brush)
		mm.set_shader_parameter("mist_color", MIST)
		mm.set_shader_parameter("density", 0.10)
		mm.set_shader_parameter("seed", 0.37 * k)
		add_child(quad(sp(cfg[0], -400, cfg[1]), sp(cfg[0], 1040, cfg[1]), sp(cfg[0], 1040, 310), sp(cfg[0], -400, 310), mm))
		k += 1


## 濡墨鹤脚下洇开的墨潭（scene.glb 里的 mid_puddle，取出来存成 puddle.json，不再加载整个 GLB）。
func _build_puddle() -> void:
	var P: Dictionary = S["puddle"]
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	var pos: PackedVector3Array = PackedVector3Array()
	for v: Array in P["pos"]:
		pos.append(Vector3(v[0], v[1], v[2]))
	var nrm: PackedVector3Array = PackedVector3Array()
	for v: Array in P["normal"]:
		nrm.append(Vector3(v[0], v[1], v[2]))
	var uv: PackedVector2Array = PackedVector2Array()
	for v: Array in P["uv"]:
		uv.append(Vector2(v[0], v[1]))
	arrays[Mesh.ARRAY_VERTEX] = pos
	arrays[Mesh.ARRAY_NORMAL] = nrm
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array(P["index"])
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var c: Dictionary = S["cam"]
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://oil/shaders/paint_surface.gdshader")
	m.set_shader_parameter("brush_tex", tex("brush_albedo"))
	var base: Vector3 = Vector3(0.012, 0.012, 0.014)
	m.set_shader_parameter("base_color", Vector3(pow(base.x, 1.0 / 2.2), pow(base.y, 1.0 / 2.2), pow(base.z, 1.0 / 2.2)))
	m.set_shader_parameter("mist_color", MIST)
	m.set_shader_parameter("ambient", 0.06)
	m.set_shader_parameter("sky_gain", 1.3)
	m.set_shader_parameter("near_dark", 0.55)
	m.set_shader_parameter("wet", 0.35)
	m.set_shader_parameter("brush_amount", 0.5)
	m.set_shader_parameter("streak", 0.3)
	m.set_shader_parameter("play_dist", float(c["dist"]) / cos(deg_to_rad(c["pitch_deg"])))
	m.set_shader_parameter("cam_y0", -float(c["dist"]))
	var tp: float = tan(deg_to_rad(c["pitch_deg"]))
	m.set_shader_parameter("mist_top", Vector2(c["z"], -tp + (180.0 - 250.0) / 180.0 * 5.3 / c["dist"]))
	m.set_shader_parameter("mist_bot", Vector2(c["z"], -tp + (180.0 - 292.0) / 180.0 * 5.3 / c["dist"]))
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.extra_cull_margin = 16000.0
	add_child(mi)


func _full_rect(shader: Shader) -> ColorRect:
	var r: ColorRect = ColorRect.new()
	r.size = Vector2(SW, SH)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = shader
	r.material = m
	return r


func _refl_mat() -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://oil/shaders/reflect.gdshader")
	m.set_shader_parameter("noise_tex", _noise)
	m.set_shader_parameter("fade_px", 80.0)
	return m


func _blob(rx: float, ry: float) -> Polygon2D:
	var p: Polygon2D = Polygon2D.new()
	var pts: PackedVector2Array = PackedVector2Array()
	for k: int in 16:
		var a: float = TAU * k / 16.0
		var y: float = sin(a) * ry
		pts.append(Vector2(cos(a) * rx * (0.75 if y < 0.0 else 1.0), y))
	p.polygon = pts
	p.color = Color(0.03, 0.03, 0.035, 0.95)
	return p


## 2D 的东西叠在 3D 画面上：远雨 → 两个倒影 → 鹤 → 黑雨线 → 主角 → 刀光 → 近雨。
## 这个工程默认的贴图过滤是“最近点”（像素画面用），这里的东西都要平滑过滤，挂在一个设了线性过滤的节点下面。
func _build_2d() -> void:
	ui = CanvasLayer.new()
	ui.layer = 2                       # 像素那边的界面（黑场、字）是第 10 层，盖在这上面
	add_child(ui)
	root2d = Node2D.new()
	root2d.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	ui.add_child(root2d)
	light = _full_rect(preload("res://oil/shaders/hero_light.gdshader"))
	_light_mat = light.material
	_light_mat.set_shader_parameter("noise_tex", _noise)
	root2d.add_child(light)                # 最先画：在雨、鹤、主角下面，只照他身后的东西
	var rain_shader: Shader = preload("res://oil/shaders/rain.gdshader")
	var rain_far: ColorRect = _full_rect(rain_shader)
	var rm: ShaderMaterial = rain_far.material
	rm.set_shader_parameter("rain_tex", tex("rain_far"))
	rm.set_shader_parameter("speed", 700.0)
	rm.set_shader_parameter("strength", 0.5)
	rm.set_shader_parameter("tint", Vector3(0.80, 0.81, 0.83))
	root2d.add_child(rain_far)
	rains.append(rain_far)

	var ink: Shader = preload("res://oil/shaders/ink_figure.gdshader")
	hero_refl = Sprite2D.new()
	hero_refl.centered = false
	hero_refl.region_enabled = true
	hero_refl.flip_v = true
	hero_refl.material = _refl_mat()
	root2d.add_child(hero_refl)

	crane = Sprite2D.new()
	crane.texture = tex("crane")
	crane.centered = false
	var cp: Array = crane_meta["pos"]
	var cf: Array = crane_meta["feet"]
	crane.offset = Vector2(cp[0] - cf[0], cp[1] - cf[1])
	var cm: ShaderMaterial = ShaderMaterial.new()
	cm.shader = ink
	cm.set_shader_parameter("mask_tex", tex("crane_mask"))
	cm.set_shader_parameter("noise_tex", _noise)
	cm.set_shader_parameter("rgb_is_normal", false)
	cm.set_shader_parameter("keep_shading", 0.30)
	cm.set_shader_parameter("edge_range", 24.0)
	cm.set_shader_parameter("edge_eat", 1.0)          # 12-17 新鹤（濡墨鹤线程换的）：边少吃一点
	cm.set_shader_parameter("rim_px", 6.0)
	cm.set_shader_parameter("rim_amount", 0.14)
	cm.set_shader_parameter("noise_scale", 0.005)
	crane.material = cm
	crane_refl = Sprite2D.new()
	crane_refl.texture = crane.texture
	crane_refl.centered = false
	crane_refl.flip_v = true
	crane_refl.offset = Vector2(cp[0] - cf[0], -(float(crane_meta["size"][1]) - (cf[1] - cp[1])))
	crane_refl.material = _refl_mat()
	root2d.add_child(crane_refl)
	root2d.add_child(crane)

	line = Line2D.new()
	line.default_color = Color(0.03, 0.03, 0.035, 0.95)
	var wc: Curve = Curve.new()
	wc.add_point(Vector2(0, 1.0))
	wc.add_point(Vector2(0.8, 0.8))
	wc.add_point(Vector2(1, 0.25))
	line.width_curve = wc
	root2d.add_child(line)
	bead = _blob(3.2, 6.5)
	root2d.add_child(bead)
	drop = _blob(1.6, 5.0)
	root2d.add_child(drop)

	hero = Sprite2D.new()
	hero.centered = false
	hero.region_enabled = true
	root2d.add_child(hero)
	slash = Sprite2D.new()
	slash.centered = false
	slash.region_enabled = true
	_slash_mat = ShaderMaterial.new()
	_slash_mat.shader = preload("res://oil/shaders/slash.gdshader")
	_slash_mat.set_shader_parameter("noise_tex", _noise)
	slash.material = _slash_mat
	root2d.add_child(slash)
	sparks = Node2D.new()
	sparks.draw.connect(_draw_sparks)
	root2d.add_child(sparks)

	var rain_near: ColorRect = _full_rect(rain_shader)
	var rn: ShaderMaterial = rain_near.material
	rn.set_shader_parameter("rain_tex", tex("rain_near"))
	rn.set_shader_parameter("speed", 1150.0)
	rn.set_shader_parameter("strength", 0.6)
	rn.set_shader_parameter("x_offset", 333.0)
	root2d.add_child(rain_near)
	rains.append(rain_near)


func set_rain(on: bool) -> void:
	for r: ColorRect in rains:
		r.visible = on


func _hero_mat(anim: String) -> ShaderMaterial:
	if hero_mats.has(anim):
		return hero_mats[anim]
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://oil/shaders/ink_figure.gdshader")
	m.set_shader_parameter("mask_tex", tex("hero/" + anim + "_mask"))
	m.set_shader_parameter("noise_tex", _noise)
	m.set_shader_parameter("edge_range", float(hero_meta["edge_px"]))
	m.set_shader_parameter("edge_eat", 4.8)
	m.set_shader_parameter("rim_px", 6.0)
	m.set_shader_parameter("noise_scale", 0.005)
	m.set_shader_parameter("rim_light", RIM_LIGHT)
	m.set_shader_parameter("ink", Vector3(INK_PLAYER.r, INK_PLAYER.g, INK_PLAYER.b))
	hero_mats[anim] = m
	return m


## 照抄像素主角：动作、第几帧、朝向、无敌闪烁、架住时引线绷亮、刀光。
func _sync_hero() -> void:
	if player == null:
		return
	var act: Node2D = player.actor
	var anim: String = act.anim
	if not hero_meta["anims"].has(anim):
		anim = "idle"
	var a: Dictionary = hero_meta["anims"][anim]
	var n: int = int(a["frames"])
	var i: int = clampi(act.frozen_pose if act.frozen_pose >= 0 else act.pose_i, 0, n - 1)
	if anim != _anim:
		_anim = anim
		hero.texture = tex("hero/" + anim)
		hero.material = _hero_mat(anim)
		hero_refl.texture = hero.texture
		slash.texture = tex("hero/" + anim + "_fx") if bool(a.get("fx", false)) else null
	var fw: float = a["frame_w"]
	var fh: float = a["frame_h"]
	var cols: int = a["cols"]
	var rect: Rect2 = Rect2((i % cols) * fw, (i / cols) * fh, fw, fh)
	var org: Vector2 = Vector2(a["origin"][0], a["origin"][1])
	hero.region_rect = rect
	hero.offset = -org
	hero_refl.region_rect = rect
	hero_refl.offset = Vector2(-org.x, -(fh - org.y))
	slash.region_rect = rect
	slash.offset = -org
	slash.visible = slash.texture != null and act.fx.visible
	var m: ShaderMaterial = hero.material
	m.set_shader_parameter("boil", float(i / 3))
	m.set_shader_parameter("light_dir", Vector2(0.35 * float(player.facing), 0.6))    # 精灵左右翻了，光还是从同一边来
	var fl: Variant = act.sil.get_shader_parameter("flash")
	m.set_shader_parameter("flash", float(fl) if fl != null else 0.0)
	var fc: Variant = act.sil.get_shader_parameter("flash_color")
	if fc != null:
		m.set_shader_parameter("flash_color", fc)
	var edge: Variant = act.fx_mat.get_shader_parameter("edge")
	if edge != null:
		_slash_mat.set_shader_parameter("edge", edge)
	hero.modulate.a = act.modulate.a
	hero_refl.visible = act.reflection.visible
	hero_x = (player.position.x - X0_PX) / PX_PER_M - float(S["cam"]["view_w_game"]) * 0.5
	hero_z = maxf((GROUND_PX - player.position.y) / PX_PER_M, 0.0)


## 2D 的东西每帧按当前镜头重新摆：位置用世界坐标投到屏幕，大小跟镜头推拉走。
func layout_overlay() -> void:
	place_camera()
	var py: float = S["play_y"]
	var o: Vector2 = project(B(0, py, 0))
	var ppm: float = project(B(1, py, 0)).x - o.x
	_ppm = ppm
	var s: float = ppm / float(hero_meta["px_per_m"])
	var face: float = float(player.facing) if player != null else 1.0
	var hf: Vector2 = project(B(hero_x, py, hero_z))
	var hr: Vector2 = project(B(hero_x, py, -hero_z))
	var cf: Vector2 = project(B(S["crane_x"], py, 0)) + Vector2(sin(clock * 75.0) * 7.0 * crane_hit * s, 0)     # 挨刀时抖一下
	var clip_y: float = project(B(0, S["floor_front_y"], 0)).y
	for n: Sprite2D in [hero, slash]:
		n.position = hf
		n.scale = Vector2(s * face, s)
	_light_mat.set_shader_parameter("center", project(B(hero_x, py, hero_z + LIGHT_CHEST_M)))
	_light_mat.set_shader_parameter("inner", LIGHT_INNER_M * ppm)
	_light_mat.set_shader_parameter("spread", LIGHT_SPREAD)
	_light_mat.set_shader_parameter("floor_y", hf.y)
	_light_mat.set_shader_parameter("floor_px", LIGHT_FLOOR_M * ppm)
	var add: float = _srgb_of_v(bg_v + maxf(light_dv * LIGHT_HAZE, LIGHT_BASE_DV)) - _srgb_of_v(bg_v)
	_light_mat.set_shader_parameter("add_color", Vector3(LIGHT_TINT.r, LIGHT_TINT.g, LIGHT_TINT.b) * add)
	_near_mat.set_shader_parameter("light_v", _game_inv * B(hero_x, py + SURF_BACK_M, hero_z + LIGHT_CHEST_M))
	_near_mat.set_shader_parameter("light_gain", SURF_GAIN * light_dv / LIGHT_MAX_DV if player != null else 0.0)
	light.visible = player != null
	hero_refl.position = hr
	hero_refl.scale = Vector2(s * face, s)
	var cs: float = ppm / float(crane_meta["px_per_m"])
	for n: Sprite2D in [crane, crane_refl]:
		n.position = cf
		n.scale = Vector2(cs, cs)
	for n: Sprite2D in [hero_refl, crane_refl]:
		(n.material as ShaderMaterial).set_shader_parameter("clip_y", clip_y)
	var rl: Dictionary = S["rain_line"]
	var top: Vector2 = project(B(rl["x"], py, rl["top_z"]))
	var endp: Vector2 = project(B(rl["x"], py, rl["end_z"]))
	line.points = PackedVector2Array([top, endp])
	line.width = 2.2 * s * 2.0
	bead.position = project(B(rl["x"], py, rl["bead_z"]))
	bead.scale = Vector2(s, s) * 2.0
	var fall: float = clampf((drop_t - 0.9) / 0.5, 0.0, 1.0)
	drop.position = endp + Vector2(0, fall * fall * (o.y - endp.y))
	drop.scale = Vector2(s, s) * 2.0
	drop.visible = fall < 0.98
	sparks.queue_redraw()


## 像素世界的一点 → 屏幕
func _w2s(p: Vector2) -> Vector2:
	return project(B((p.x - X0_PX) / PX_PER_M - float(S["cam"]["view_w_game"]) * 0.5, S["play_y"], (GROUND_PX - p.y) / PX_PER_M))


func _draw_sparks() -> void:
	if player == null:
		return
	var k: float = _ppm / PX_PER_M             # 像素世界 1px 在屏幕上多大
	for sp_: Dictionary in player._sparks:
		var c: Color = sp_["col"]
		c.a = clampf(float(sp_["life"]) / float(sp_["max"]), 0.0, 1.0)
		sparks.draw_circle(_w2s(sp_["p"]), maxf(float(sp_["s"]) * k * 0.55, 1.5), c)
	if player.crit_ready and not player._dead:
		# 完美影穿后下一刀暴击：头顶一个很小的暖点（同像素版）
		sparks.draw_circle(_w2s(player.position + Vector2(0, -66)), k * 0.9, Color(1.0, 0.86, 0.44))


## 镜头：进门是游戏镜头；主角往鹤那边走，按他走到哪儿推到参考图取景，往回走就拉开（门口一定是游戏镜头，出门不跳）。
func step_camera(delta: float, snap: bool = false) -> void:
	var c: Dictionary = S["cam"]
	var gw: float = float(c["view_w_game"])
	var dw: float = float(c["view_w_duel"])
	var want: float = smoothstep(ZOOM_FROM, ZOOM_TO, hero_x)
	zoom_t = want if snap else lerpf(zoom_t, want, 1.0 - exp(-delta * 3.0))
	# 往回跑时推近的镜头跟不上：主角离画面边不到 EDGE_KEEP 米就当场拉开，人不会跑出画面
	var need_w: float = 2.0 * (absf(hero_x - cam_x) + EDGE_KEEP)
	if need_w > dw:
		zoom_t = minf(zoom_t, clampf((gw - need_w) / (gw - dw), 0.0, 1.0))
	var vw: float = lerpf(gw, dw, zoom_t)
	var lim: float = minf((gw - vw) * 0.5, PAN_MAX)
	var want_x: float = (hero_x - float(S["hero_x"])) * CAM_FOLLOW
	cam_x = clampf(want_x if snap else lerpf(cam_x, want_x, 1.0 - exp(-delta * 4.0)), -lim, lim)


func _process(delta: float) -> void:
	clock += delta
	drop_t = fmod(drop_t + delta, 1.4)
	crane_hit = maxf(crane_hit - delta * 3.5, 0.0)
	_sync_hero()
	_measure_bg(delta)
	step_camera(delta)
	layout_overlay()


## 明度 V（0–10，= L*/10）→ sRGB 灰度
static func _srgb_of_v(v: float) -> float:
	var l: float = clampf(v * 10.0, 0.0, 100.0)
	var y: float = pow((l + 16.0) / 116.0, 3.0) if l > 8.0 else l / 903.3
	return 12.92 * y if y <= 0.0031308 else 1.055 * pow(y, 1.0 / 2.4) - 0.055


## 世界坐标 → 游戏镜头（不推近、不平移）下的屏幕像素；画层就是按这个取景画的，明度小图也是。
func _game_px(p: Vector3) -> Vector2:
	var v: Vector3 = _game_inv * p
	return Vector2((1.0 + (v.x / -v.z) / (_t0 * SW / SH)) * 0.5 * SW, (1.0 - (v.y / -v.z) / _t0) * 0.5 * SH)


## 主角背后有多暗：沿光的满强度椭圆（正好包住人）和它外面一点的两圈，查画层明度小图，
## 脚底以下的点不算（那是地面，不是“背后”），取偏暗的那三成（最暗的一侧也要看得清）。
## 然后算光要提亮几档：背后不到 LIGHT_TARGET_V 就补到够，最少 LIGHT_BASE_DV，最多 LIGHT_MAX_DV；慢慢跟，不跳。
func _measure_bg(delta: float, snap: bool = false) -> void:
	if _vmap == null:
		return
	var py: float = S["play_y"]
	var vals: PackedFloat32Array = PackedFloat32Array()
	var w: int = _vmap.get_width()
	var h: int = _vmap.get_height()
	for k_r: float in [0.9, 1.2]:
		var r: Vector2 = LIGHT_INNER_M * k_r
		for k: int in 16:
			var a: float = TAU * float(k) / 16.0
			var up: float = LIGHT_CHEST_M + sin(a) * r.y
			if up < 0.05:
				continue
			var g: Vector2 = _game_px(B(hero_x + cos(a) * r.x, py, hero_z + up))
			var ix: int = int(g.x / SW * float(w))
			var iy: int = int(g.y / SH * float(h))
			if ix >= 0 and iy >= 0 and ix < w and iy < h:
				vals.append(_vmap.get_pixel(ix, iy).r * 10.0)
	if vals.is_empty():
		return
	vals.sort()
	bg_v = vals[int(float(vals.size()) * 0.3)]
	var need: float = clampf(LIGHT_TARGET_V - bg_v, LIGHT_BASE_DV, LIGHT_MAX_DV)
	light_dv = need if snap else lerpf(light_dv, need, 1.0 - exp(-delta * 3.0))


## main.gd 换进这个房间时调：镜头直接到主角现在的位置该有的取景，不滑过去。
func snap_to_player() -> void:
	_sync_hero()
	_measure_bg(0.0, true)
	step_camera(0.0, true)
	layout_overlay()
