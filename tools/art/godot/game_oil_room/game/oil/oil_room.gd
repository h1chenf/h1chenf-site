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
##   残烛（12-17）：偏黑的石墙脚下、墙洞里放几支粗矮的白蜡残烛（Blender 建模渲染的小图，tools/art/blender/oil/candle.py），
##         火苗是实时画的，会很慢很小地晃（塔顶那盏火绝对不晃，路边的残烛会晃）。烛光是真的点光：按 3D 结构的朝向和纵深
##         （painted/geo.png）照到近层画的石头上，平方反比衰减，只照得到墙脚往上一米左右。主角不受光、不描边，
##         还是一个墨黑的剪影，衬在照暖了的石墙前面。用处：进门这段石墙几乎全黑，主角站在前面分不出来（docs/08 §2.1 要背后比主角亮）。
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

# 残烛：[组名（painted/candles/ 下的图）, x（米，和主角同一把尺）, y（往里，主角站在 play_y = -1.0，墙面在 -0.56）, z（离地）, 强度]
# 位置都是 3D 里的真位置：地上的三组贴着墙脚（墙背雨的那一条），一组在左边墙洞的台面上。
const CANDLES: Array = [
	["floor2", -8.50, -0.84, 0.006, 4.0],
	["niche2", -7.70, -0.30, 1.666, 2.0],
	["floor3", -6.40, -0.84, 0.006, 5.0],
	["floor2", -5.20, -0.86, 0.006, 3.6],      # 再往右就进了参考图那个取景，所以最右一组停在这里
]
const CANDLE_TINT: Vector3 = Vector3(1.0, 0.66, 0.36)     # 烛火照到石头上的暖色（线性空间三个通道的比例）
const CANDLE_GLOW: Color = Color(1.0, 0.72, 0.38)         # 火苗外面加的那点光（色板 shop_lamp_glow 的色相）
const CANDLE_HALO: float = 0.30            # 火苗外一小圈光晕，中心加多少（屏幕上的数）
const CANDLE_HAZE: float = 0.030           # 雨雾里很淡的一团
const CANDLE_WET: float = 0.085            # 湿石地上那道倒影
const CANDLE_FLICKER: float = 0.05         # 烛光强弱晃多少（±5%）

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
var _near_mat: ShaderMaterial              # 近层画（烛光照石头在它的 shader 里）
var _game_inv: Transform3D                 # 游戏镜头（不推近、不平移）的世界 → 镜头
var _game_xf: Transform3D
var _t0: float = 0.1
var _z0: float = 59.7                      # 近层画立在多深
var candles_on: bool = true
var _flames: Array = []                    # 每支点着的烛火：{view 镜头空间位置, i 强度, seed, mats}
var _candle_nodes: Array[MeshInstance3D] = []


## 这一屏要用的全部图（rooms.gd 的 art_of 用它：走近门口时 art_cache 在后台先解好）。
static func art_list() -> PackedStringArray:
	var names: PackedStringArray = PackedStringArray([
		"oil/art/painted/far", "oil/art/painted/near", "oil/art/painted/tower", "oil/art/painted/geo",
		"oil/art/painted/candles/floor3", "oil/art/painted/candles/floor2", "oil/art/painted/candles/niche2",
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
	var gc: Dictionary = S["cam"]
	_t0 = float(gc["view_w_game"]) / (2.0 * float(gc["dist"])) * SH / SW
	_game_xf = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-float(gc["pitch_deg"])), 0, 0)), B(0, -gc["dist"], gc["z"]))
	_game_inv = _game_xf.affine_inverse()
	_z0 = -(_game_inv * B(0, S["play_y"], 0)).z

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
	_build_candles()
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
		if cfg[0] == "near":                   # 近层带透明边，烛光照得到
			m.shader = preload("res://oil/shaders/paint_card_lit.gdshader")
			m.set_shader_parameter("geo_tex", tex("painted/geo"))
			m.set_shader_parameter("tan_xy", Vector2(_t0 * SW / SH, _t0))
			m.set_shader_parameter("light_tint", CANDLE_TINT)
			_near_mat = m
		else:
			m.shader = preload("res://oil/shaders/paint_card.gdshader")
			m.set_shader_parameter("use_alpha", cfg[2])
		m.set_shader_parameter("tex", tex("painted/" + str(cfg[0])))
		m.render_priority = order
		order += 1
		var d: float = cfg[1]
		var r: Rect2 = cfg[3]
		add_child(quad(screen_to_world(r.position.x, r.position.y, d), screen_to_world(r.end.x, r.position.y, d),
				screen_to_world(r.end.x, r.end.y, d), screen_to_world(r.position.x, r.end.y, d), m))


## 世界坐标 → 游戏镜头（不推近、不平移）下的屏幕像素；画层就是按这个取景画的。
func _game_px(p: Vector3) -> Vector2:
	var v: Vector3 = _game_inv * p
	return Vector2((1.0 + (v.x / -v.z) / (_t0 * SW / SH)) * 0.5 * SW, (1.0 - (v.y / -v.z) / _t0) * 0.5 * SH)


## 贴在近层画板前面一点的一块小板：中心在游戏镜头屏幕的 c，宽高 size（都是游戏镜头的屏幕像素）。
## 近层画是一张平板，蜡烛在 3D 里其实比它靠里；所以先把真位置投到游戏镜头的屏幕上，再贴回画板这一层，镜头推拉时跟着画一起动。
func _card_quad(c: Vector2, size: Vector2, mat: ShaderMaterial, prio: int) -> MeshInstance3D:
	var d: float = _z0 - 0.02
	var h: Vector2 = size * 0.5
	mat.render_priority = prio
	var mi: MeshInstance3D = quad(screen_to_world(c.x - h.x, c.y - h.y, d), screen_to_world(c.x + h.x, c.y - h.y, d),
			screen_to_world(c.x + h.x, c.y + h.y, d), screen_to_world(c.x - h.x, c.y + h.y, d), mat)
	add_child(mi)
	_candle_nodes.append(mi)
	return mi


func _glow_mat(strength: float, power: float, breakup: float, seed: float) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://oil/shaders/candle_glow.gdshader")
	m.set_shader_parameter("noise_tex", _noise)
	m.set_shader_parameter("color", Vector3(CANDLE_GLOW.r, CANDLE_GLOW.g, CANDLE_GLOW.b))
	m.set_shader_parameter("strength", strength)
	m.set_shader_parameter("power", power)
	m.set_shader_parameter("breakup", breakup)
	m.set_shader_parameter("seed", seed)
	return m


## 残烛：蜡烛本体是一张小图，火苗、光晕、湿地上的倒影各是一块小板；每组最高的那支当点光照石头。
func _build_candles() -> void:
	var meta: Dictionary = _json("painted/candles/candles.json")
	var k: int = 0
	for cfg: Array in CANDLES:
		var info: Dictionary = meta[cfg[0]]
		var base: Vector3 = B(cfg[1], cfg[2], cfg[3])
		var bpx: Vector2 = _game_px(base)
		var depth: float = -(_game_inv * base).z
		var ppm: float = SW / (2.0 * _t0 * SW / SH * depth)            # 游戏镜头里这个纵深上 1 米多少像素
		var s: float = ppm / float(info["px_per_m"])
		var size: Vector2 = Vector2(float(info["size"][0]), float(info["size"][1]))
		var anchor: Vector2 = Vector2(float(info["base"][0]), float(info["base"][1]))
		var bm: ShaderMaterial = ShaderMaterial.new()
		bm.shader = preload("res://oil/shaders/paint_card.gdshader")
		bm.set_shader_parameter("tex", tex("painted/candles/" + str(cfg[0])))
		bm.set_shader_parameter("use_alpha", true)
		_card_quad(bpx + (size * 0.5 - anchor) * s, size * s, bm, 3)
		var first: bool = true
		for f: Dictionary in info["flames"]:
			var fm_m: Array = f["m"]
			var tip: Vector3 = B(float(cfg[1]) + float(fm_m[0]), float(cfg[2]) + float(fm_m[1]), float(cfg[3]) + float(fm_m[2]))
			var tpx: Vector2 = bpx + (Vector2(float(f["px"][0]), float(f["px"][1])) - anchor) * s
			var seed: float = 1.7 + 2.39 * float(k)
			k += 1
			var mats: Dictionary = {}
			var on_floor: bool = float(cfg[3]) < 0.1
			if on_floor:                                                 # 湿石地上的倒影：火苗离地多高，就在落地点下面多远
				var up: float = tpx.y - bpx.y
				mats["wet"] = _glow_mat(CANDLE_WET, 1.6, 0.55, seed)
				_card_quad(Vector2(tpx.x, bpx.y - up * 0.9 + 0.012 * ppm), Vector2(0.07, 0.24) * ppm, mats["wet"], 4)
			mats["haze"] = _glow_mat(CANDLE_HAZE, 2.2, 0.0, seed)
			_card_quad(tpx - Vector2(0, 0.02 * ppm), Vector2(0.9, 0.9) * ppm, mats["haze"], 4)
			mats["halo"] = _glow_mat(CANDLE_HALO, 2.6, 0.0, seed)
			_card_quad(tpx - Vector2(0, 0.022 * ppm), Vector2(0.15, 0.15) * ppm, mats["halo"], 5)
			var flame: ShaderMaterial = ShaderMaterial.new()
			flame.shader = preload("res://oil/shaders/candle_flame.gdshader")
			mats["flame"] = flame
			_card_quad(tpx - Vector2(0, 0.024 * ppm), Vector2(0.034, 0.056) * ppm, flame, 6)
			_flames.append({
				"view": _game_inv * (tip + Vector3(0, 0.016, 0)),        # 点光的位置（镜头空间，米）：烛芯尖上面 1.6 厘米
				"i": float(cfg[4]) if first else 0.0,                    # 每组只让最高的那支照石头，矮的只有火苗和光晕
				"seed": seed,
				"mats": mats,
			})
			first = false
	_step_candles()


## 烛火的微晃：几条不成倍数的慢正弦叠起来，在 -1..1 之间
static func _waver(t: float, seed: float) -> float:
	return 0.5 * sin(t * 4.7 + seed) + 0.3 * sin(t * 9.1 + seed * 2.3) + 0.2 * sin(t * 15.7 + seed * 4.1)


## 每帧：火苗晃一点，烛光强弱跟着晃一点，把点光给近层画。
func _step_candles() -> void:
	var pos: PackedVector3Array = PackedVector3Array()
	var inten: PackedFloat32Array = PackedFloat32Array()
	for f: Dictionary in _flames:
		var w: float = _waver(clock, f["seed"])
		var mats: Dictionary = f["mats"]
		(mats["flame"] as ShaderMaterial).set_shader_parameter("sway", 0.55 * sin(clock * 2.3 + float(f["seed"]) * 1.7) + 0.35 * sin(clock * 5.9 + float(f["seed"]) * 0.6))
		(mats["flame"] as ShaderMaterial).set_shader_parameter("stretch", 1.0 + 0.07 * w)
		(mats["halo"] as ShaderMaterial).set_shader_parameter("strength", CANDLE_HALO * (1.0 + CANDLE_FLICKER * 1.6 * w))
		if float(f["i"]) > 0.0 and candles_on:
			pos.append(f["view"])
			inten.append(float(f["i"]) * (1.0 + CANDLE_FLICKER * w))
	_near_mat.set_shader_parameter("light_count", pos.size())
	if pos.size() > 0:
		while pos.size() < 6:                  # shader 里数组是定长的
			pos.append(Vector3.ZERO)
			inten.append(0.0)
		_near_mat.set_shader_parameter("light_pos", pos)
		_near_mat.set_shader_parameter("light_i", inten)


## 关掉 / 点上全部残烛（云端量前后对比用）
func set_candles(on: bool, sprites: bool = true) -> void:
	candles_on = on
	for n: MeshInstance3D in _candle_nodes:
		n.visible = on and sprites
	_step_candles()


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
	_step_candles()
	step_camera(delta)
	layout_overlay()


## main.gd 换进这个房间时调：镜头直接到主角现在的位置该有的取景，不滑过去。
func snap_to_player() -> void:
	_sync_hero()
	step_camera(0.0, true)
	layout_overlay()
