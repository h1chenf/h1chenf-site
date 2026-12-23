extends "res://oil/oil_room.gd"
## 裁缝的戏台（针塔二层风廊）。和残亭一样是“油画房间”：主角照旧是 player.gd 那一个，这里只管看得见的。
##   画层：Blender 里搭好的戏台按远近拆成几层图，立在各自的纵深上（stage_card.gdshader），镜头左右走，错开的量是真的；
##   会动的：十四件裙子（stage_gown.gd）、大白幕（curtain.gdshader）、八音盒的转轮，是实时算的，和画层同一套光；
##   灯：house 场灯、lamp 裁衣台的油灯、front 白幕正面的光、spot 追光。这几个数谁都能改，每帧一起填给所有材质；
##   什么时候放裙子、拉幕、灭灯归 tailor_show.gd，这里不管戏。
## 坐标：x 往右，y 往台里，z 往上，单位米；人都走在 y = 0 那条线上。镜头高度一直是 1.055 米，和底图一样，推近推远只改取多宽。
## 台上的东西只升、降、开、合，演完都回原处，不砸不塌。

const OilRoom: GDScript = preload("res://oil/oil_room.gd")
const Tailor: GDScript = preload("res://boss/tailor/tailor.gd")
const TailorData: GDScript = preload("res://boss/tailor/tailor_data.gd")
const TailorView: GDScript = preload("res://boss/tailor/tailor_view.gd")
const Gown: GDScript = preload("res://boss/tailor/stage/stage_gown.gd")
const Show: GDScript = preload("res://boss/tailor/stage/tailor_show.gd")
const DIR2: String = "boss/tailor/stage/art/"
const ART2: PackedStringArray = ["back", "set", "whiteL", "whiteR", "box", "near", "lip", "table", "wheel", "k_floor", "k_near", "k_lip", "k_table"]
const WIDE: float = 18.8                     # 最宽看到多少米
const CLOSE_UP: float = 10.6                 # 两个人贴着打时看多少米
const SOFT: float = 1.6                      # 镜头慢慢起步；乘上它，到位的时候和不起步的一样早
const ROW: float = 904.0                     # 地面线在画面第几行（1080 高）
const EDGE: float = 7.4                      # 台上能站到 ±几米
const WING: float = 9.3                      # 幕挂在两边多远
const DRAPE: float = 1.5                     # 大白幕挂在往里多少米（和 curtain.gdshader 的 deep 一样）
const CAST: float = 0.84                     # 第三幕两个人落在幕上的影子多深
## 十四件裙子的老地方：x、往里多深、颈口离地、大小、转到多少度（照戏台的 .blend）
const HOME: Dictionary = {
	"A": [-3.363, 2.60, 6.461, 1.103, 35.0], "B": [-1.53, 4.70, 5.57, 1.0, 180.0], "C": [1.71, 4.70, 5.37, 1.0, 0.0], "D": [4.58, 4.70, 5.39, 1.0, -127.0],
	"E": [-6.04, 4.80, 4.04, 1.0, 38.0], "F": [-4.08, 16.47, 6.05, 1.0, 10.0], "G": [4.38, 16.47, 7.28, 1.0, -10.0], "H": [-1.06, 22.42, 4.12, 0.95, 5.0],
	"I": [1.55, 28.87, 4.28, 0.92, -8.0], "J": [5.32, 18.81, 4.15, 1.0, -20.0], "K": [-6.75, 16.75, 3.36, 1.0, 20.0], "L": [-9.35, 22.58, 2.62, 0.92, 25.0],
	"M": [9.42, 30.0, 3.10, 0.90, -10.0], "N": [9.39, 36.0, 2.75, 0.85, -30.0],
}
const DIM: Dictionary = {"J": 0.30, "K": 0.80, "L": 0.7}       # 后厅里本来就吊在暗处的几件
const NEAR_FIVE: String = "ABCDE"
const WALL: float = 12.0                     # 后厅那张画立在往里多少米：再远的裙子缩着挪到它前头来，看着一样

var house: float = 1.0
var lamp: float = 0.0
var front_light: float = 0.0
var glass: float = 0.0                       # 场灯暗了，大窗还亮着几成
var spot: Vector4 = Vector4.ZERO             # x、往里多深、半径、多亮
var spot_b: Vector4 = Vector4.ZERO
var her: float = 1.0                         # 她身上的场灯几成（跟着 house，另外留一点底）
var wheel: float = 0.0                       # 八音盒转到第几格
var wheel_speed: float = 5.0                 # 一秒转几格；0 = 停
var curtain_edge: float = 0.0                # 大白幕拉着的那头在哪；和 curtain_root 一样 = 收在边上
var curtain_root: float = WING
var curtain_edge_b: float = -WING            # 落幕时对面再出来半幅，两边往中间合；不在 curtain_root 对面那头 = 出来了
var curtain_pull: float = 0.0
var curtain_puff: float = 0.0
var curtain_hand: float = 1.9
var want_view: Vector3 = Vector3.ZERO        # 场记要的取景：看多宽、看哪儿、多快过去；宽 0 = 自己跟着两个人走
var view_w: float = WIDE
var _cam_v: Vector2 = Vector2.ZERO           # 镜头这会儿动得多快：取宽、左右（米每秒）
var gowns: Dictionary = {}                   # 字母 → 裙子
var show_: Node = null
var over: Node2D                             # 台上的预警（地上的圈、幕上的金点）
var foe: Node2D = null

var _mats: Array[ShaderMaterial] = []        # 要一起填光的材质
var _wheel_mat: ShaderMaterial
var _back_mats: Array[ShaderMaterial] = []
var _curtain: MeshInstance3D
var _curtain_mat: ShaderMaterial
var _half: MeshInstance3D                    # 对面那半幅
var _table: Sprite2D
var _flame: Sprite2D
var _puff_v: float = 0.0


## 进门前要备好的图：主角的、她的、戏台的。
static func art_list() -> PackedStringArray:
	Gown.load_all()
	var names: PackedStringArray = PackedStringArray(["oil/art/brush_noise"])
	names.append_array(SkillBook.oil_art())
	names.append_array(HeroLoco.oil_names())
	var anims: Dictionary = _json("hero/hero.json")["anims"]
	for a: String in anims:
		names.append_array(ArtCache.paged(ART + "hero/" + a, anims[a]))
	names.append_array(TailorData.art_list())
	for n: String in ART2:
		names.append(DIR2 + n)
	return names


func pic(n: String) -> Texture2D:
	return ArtCache.tex(DIR2 + n)


func _ready() -> void:
	S = {"cam": {"dist": 16.0, "z": 1.055, "pitch_deg": 0.0, "view_w_game": WIDE, "view_w_duel": CLOSE_UP}, "play_y": 0.0, "floor_front_y": -2.3, "hero_x": 0.0}
	L = ArtCache.table("res://" + DIR2 + "stage.json")
	hero_meta = _json("hero/hero.json")
	_noise = tex("brush_noise")
	cam = Camera3D.new()
	add_child(cam)
	cam.current = true
	foe = Tailor.new()
	foe.setup(X0_PX, GROUND_PX, 2.4)
	foe.arena_min_m = -EDGE + 0.5
	foe.arena_max_m = EDGE - 0.5
	crane_target = foe
	_build_stage()
	_build_curtain()
	for n: String in HOME:
		var g: Node3D = Gown.new()
		g.setup(n)
		g.mat.set_shader_parameter("lit", float(DIM.get(n, 1.0)))
		add_child(g)
		gowns[n] = g
		send_home(n)
		_mats.append_array(g.mats())
	_build_2d()
	show_ = Show.new()
	show_.room = self
	show_.foe = foe
	foe.book = show_
	add_child(show_)
	show_.begin()
	layout_overlay()


## 裙子放回老地方（lift 再高多少米）。
func send_home(n: String, lift: float = 0.0) -> void:
	var h: Array = HOME[n]
	var g: Node3D = gowns[n]
	var k: float = minf((16.0 + WALL - 1.0) / (16.0 + float(h[1])), 1.0)
	g.put(float(h[0]) * k, (16.0 + float(h[1])) * k - 16.0, 1.055 + (float(h[2]) + lift - 1.055) * k)
	g.size = float(h[3]) * k
	g.far = 1.0 / k
	g.yaw = float(h[4])
	g.fwd = 0.0
	g.side = 0.0
	g.flare = 0.0
	g.glow = 0.0


func _card(n: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3, order: int, alpha: bool, lamp_pic: String = "") -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://boss/tailor/stage/stage_card.gdshader")
	m.set_shader_parameter("tex", pic(n))
	m.set_shader_parameter("box", _box(n))
	m.set_shader_parameter("use_alpha", alpha)
	if lamp_pic != "":
		m.set_shader_parameter("lamp_tex", pic(lamp_pic))
		m.set_shader_parameter("lamp_box", _box(lamp_pic))
	m.render_priority = order
	_mats.append(m)
	add_child(quad(a, b, c, d, m))
	return m


func _box(n: String) -> Vector4:
	var b: Array = L[n]["box"]
	return Vector4(b[0], b[1], b[2], b[3])


## 底图上的一点（1512×864 那幅）在往里 deep 米的板上是哪儿。
func _on(u: float, v: float, deep: float) -> Vector3:
	var k: float = (16.0 + deep) / 1152.0
	return B((u - 756.0) * k, deep, 1.055 - (v - 641.0) * k)


func _stand(n: String, deep: float, order: int, lamp_pic: String = "") -> ShaderMaterial:
	var b: Vector4 = _box(n)
	return _card(n, _on(b.x, b.y, deep), _on(b.z, b.y, deep), _on(b.z, b.w, deep), _on(b.x, b.w, deep), order, true, lamp_pic)


func _build_stage() -> void:
	const FAR: float = WALL
	const LIP: float = 2.34
	var floor_m: ShaderMaterial = _card("back", _on(0, 0, FAR) * Vector3(1, 0, 1), _on(1512, 0, FAR) * Vector3(1, 0, 1), _on(1512, 0, -LIP) * Vector3(1, 0, 1), _on(0, 0, -LIP) * Vector3(1, 0, 1), -20, false, "k_floor")
	floor_m.set_shader_parameter("floor_on", 1.0)
	var top: Vector3 = _on(0, 0, FAR)
	_back_mats.append(_card("back", top, _on(1512, 0, FAR), Vector3(-top.x, 0, -FAR), Vector3(top.x, 0, -FAR), -20, false))
	_stand("whiteL", 3.36, -6)
	_stand("whiteR", 3.36, -6)
	_wheel_mat = _stand("box", 4.0, -8)
	_wheel_mat.set_shader_parameter("wheel_tex", pic("wheel"))
	_wheel_mat.set_shader_parameter("wheel_box", _box("wheel"))
	_stand("set", 3.4, -7)
	_stand("near", 0.5, -5, "k_near")
	_stand("lip", -LIP, -4, "k_lip")


## 大白幕的格子：每一褶宽窄深浅都不一样。
func _build_curtain() -> void:
	const NX: int = 760
	const NZ: int = 26
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 3
	var stops: PackedFloat32Array = PackedFloat32Array([0.0])
	var amp: PackedFloat32Array = PackedFloat32Array([0.9])
	for i: int in range(30):
		stops.append(stops[-1] + r.randf_range(0.45, 1.6))
		amp.append(r.randf_range(0.6, 1.15))
	var all: float = stops[-1]
	var pos: PackedVector3Array = PackedVector3Array()
	var uv: PackedVector2Array = PackedVector2Array()
	var uv2: PackedVector2Array = PackedVector2Array()
	var col: PackedColorArray = PackedColorArray()
	var idx: PackedInt32Array = PackedInt32Array()
	var k: int = 0
	for i: int in range(NX):
		var u: float = float(i) / float(NX - 1)
		while k < stops.size() - 2 and u * all > stops[k + 1]:
			k += 1
		var w: float = stops[k + 1] - stops[k]
		var f: float = (u * all - stops[k]) / w
		var ph: float = (float(k) + f) * TAU
		for j: int in range(NZ):
			var v: float = float(j) / float(NZ - 1)
			pos.append(Vector3(u, v, 0.0))
			uv.append(Vector2(u, v))
			uv2.append(Vector2(ph, TAU * all / w))
			col.append(Color(lerpf(amp[k], amp[k + 1], f) / 1.2, 0, 0))
			if i > 0 and j > 0:
				var a: int = i * NZ + j
				idx.append_array(PackedInt32Array([a, a - 1, a - NZ, a - 1, a - NZ - 1, a - NZ]))
	var arr: Array = []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = pos
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_COLOR] = col
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_curtain = MeshInstance3D.new()
	_curtain.mesh = mesh
	_curtain.extra_cull_margin = 16000.0
	_curtain_mat = ShaderMaterial.new()
	_curtain_mat.shader = load("res://boss/tailor/stage/curtain.gdshader")
	_curtain_mat.render_priority = -29
	_curtain.material_override = _curtain_mat
	_mats.append(_curtain_mat)
	add_child(_curtain)
	_half = _curtain.duplicate()
	_half.material_override = _curtain_mat.duplicate()
	_mats.append(_half.material_override)
	add_child(_half)
	curtain_edge = curtain_root


func _build_2d() -> void:
	ui = CanvasLayer.new()
	ui.layer = 2
	add_child(ui)
	root2d = Node2D.new()
	root2d.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	ui.add_child(root2d)
	hero_refl = Sprite2D.new()
	hero_refl.centered = false
	hero_refl.region_enabled = true
	hero_refl.flip_v = true
	var hr: ShaderMaterial = ShaderMaterial.new()
	hr.shader = preload("res://oil/shaders/hero_reflect.gdshader")
	hr.set_shader_parameter("noise_tex", _noise)
	hr.set_shader_parameter("fade_px", 80.0)
	hero_refl.material = hr
	root2d.add_child(hero_refl)
	over = Node2D.new()
	over.draw.connect(func() -> void: show_.draw_over(over))
	root2d.add_child(over)
	crane_view = TailorView.new()
	crane_view.foe = foe
	crane_view.room = self
	crane_view.thread = Color(0.70, 0.72, 0.76)
	root2d.add_child(crane_view)
	hero = Sprite2D.new()
	hero.centered = false
	hero.region_enabled = true
	var hm: ShaderMaterial = ShaderMaterial.new()
	hm.shader = preload("res://oil/shaders/hero_figure.gdshader")
	hm.set_shader_parameter("noise_tex", _noise)
	hm.set_shader_parameter("edge_eat", 4.8)
	hm.set_shader_parameter("rim_px", 6.0)
	hm.set_shader_parameter("noise_scale", 0.005)
	hero.material = hm
	root2d.add_child(hero)
	sparks = Node2D.new()
	sparks.draw.connect(_draw_sparks)
	root2d.add_child(sparks)
	root2d.add_child(crane_view.front)
	_table = Sprite2D.new()                  # 裁衣台在台口外头，比谁都靠前
	_table.centered = false
	_table.texture = pic("table")
	var tm: ShaderMaterial = ShaderMaterial.new()
	tm.shader = load("res://boss/tailor/stage/stage_table.gdshader")
	tm.set_shader_parameter("lamp_tex", pic("k_table"))
	_table.material = tm
	root2d.add_child(_table)
	_flame = Sprite2D.new()
	var gt: GradientTexture2D = GradientTexture2D.new()
	gt.width = 256
	gt.height = 256
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.0, 0.5)
	gt.gradient = Gradient.new()
	gt.gradient.colors = PackedColorArray([Color(1.0, 0.72, 0.36, 0.9), Color(1.0, 0.55, 0.22, 0.22), Color(1.0, 0.5, 0.2, 0.0)])
	gt.gradient.offsets = PackedFloat32Array([0.0, 0.30, 1.0])
	_flame.texture = gt
	var add_: CanvasItemMaterial = CanvasItemMaterial.new()
	add_.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_flame.material = add_
	root2d.add_child(_flame)


## 镜头一直在底图那个高度，只左右走、只改取多宽；地面线永远在同一行，她跳多高画面里都留得出来。
func place_camera() -> void:
	var c: Dictionary = S["cam"]
	tan_v = view_w / (2.0 * float(c["dist"])) * SH / SW
	shift_now = -float(c["z"]) / float(c["dist"]) - tan_v * (1.0 - 2.0 * ROW / SH)
	cam.position = B(cam_x + shake_m.x, -float(c["dist"]), float(c["z"]) + shake_m.y)
	cam.rotation = Vector3.ZERO
	cam.set_frustum(2.0 * NEAR * tan_v, Vector2(0, NEAR * shift_now), NEAR, 200.0)


## 平时把两个人都框进来，挨得近就推近；场记点了取景就照它的。
func step_camera(delta: float, snap: bool = false) -> void:
	var w: float
	var x: float
	var fast: float = 1.8
	if want_view.x > 0.0:
		w = want_view.x
		x = want_view.y
		fast = want_view.z
	else:
		var bx: float = foe.oil_x()
		var top: float = (GROUND_PX - foe.hurt_rect().position.y) / PX_PER_M
		if foe.clip["name"] in ["zhui2", "qun2"]:      # 要跳到六米多高，镜头先让开，不等她跳
			top = maxf(top, 6.8)
		w = clampf(maxf(absf(hero_x - bx) + 7.0, (top + 0.7) / 0.83 * 16.0 / 9.0), CLOSE_UP, WIDE)
		x = lerpf(hero_x, bx, 0.45)
		if w > view_w:
			fast = 3.9
	if snap:
		view_w = w
		_cam_v = Vector2.ZERO
	else:
		var q: Vector2 = _ease(view_w, _cam_v.x, w, fast * SOFT, delta)
		view_w = q.x
		_cam_v.x = q.y
	zoom_t = clampf((WIDE - view_w) / (WIDE - CLOSE_UP), 0.0, 1.0)
	var lim: float = maxf(0.85 * (10.5 - view_w * 0.5), 0.0)
	x = clampf(x, -lim, lim)
	if not snap:
		var q: Vector2 = _ease(cam_x, _cam_v.y, x, maxf(fast, 3.5) * SOFT, delta)
		x = q.x
		_cam_v.y = q.y
	cam_x = clampf(x, -lim, lim)


## 从 at 往 to 走一格：慢慢起步、慢慢停，不过头。v 是这会儿走多快，k 越大越快。返回（走到哪，走多快）。
static func _ease(at: float, v: float, to: float, k: float, delta: float) -> Vector2:
	var off: float = at - to
	var push: float = (v + k * off) * delta
	var e: float = exp(-k * delta)
	return Vector2(to + (off + push) * e, (v - k * push) * e)


func layout_overlay() -> void:
	place_camera()
	var o: Vector2 = project(B(0, 0, 0))
	_ppm = project(B(1, 0, 0)).x - o.x
	var s: float = _ppm / float(hero_meta["px_per_m"])
	var face: float = float(player.actor.facing) if player != null else 1.0
	var clip_y: float = project(B(0, S["floor_front_y"], 0)).y
	hero.position = project(B(hero_x, 0, hero_z))
	hero.scale = Vector2(s * face, s)
	hero_refl.position = project(B(hero_x, 0, -hero_z))
	hero_refl.scale = Vector2(s * face, s)
	(hero_refl.material as ShaderMaterial).set_shader_parameter("clip_y", clip_y)
	_shine()
	crane_view.layout(clip_y)
	var b: Vector4 = _box("table")
	var a: Vector2 = project(_on(b.x, b.y, -4.2))
	_table.position = a
	_table.scale = (project(_on(b.z, b.w, -4.2)) - a) / _table.texture.get_size()
	var f: Vector2 = project(B(-6.28, -4.06, 0.30))
	var flick: float = 1.0 + 0.05 * sin(clock * 11.0) + 0.04 * sin(clock * 17.3 + 1.0)
	_flame.position = f
	_flame.scale = Vector2.ONE * _ppm * (0.006 + 0.012 * lamp) * flick
	_flame.modulate = Color(1, 1, 1, clampf(0.25 + 0.75 * lamp, 0.0, 1.0) * flick)
	sparks.queue_redraw()
	over.queue_redraw()


## 把现在的灯填给所有材质。
func _shine() -> void:
	var flick: float = 1.0 + 0.045 * sin(clock * 11.0) + 0.03 * sin(clock * 17.3 + 1.0)
	for m: ShaderMaterial in _mats:
		m.set_shader_parameter("house", house)
		m.set_shader_parameter("lamp", lamp * flick)
		m.set_shader_parameter("spot", spot)
		m.set_shader_parameter("spot_b", spot_b)
	for m: ShaderMaterial in _back_mats:
		m.set_shader_parameter("glass", glass)
	_wheel_mat.set_shader_parameter("wheel_at", fposmod(wheel, 10.0))
	_drape(_curtain, curtain_root, curtain_edge, curtain_puff)
	_drape(_half, -WING, curtain_edge_b, -curtain_puff)
	var tm: ShaderMaterial = _table.material
	tm.set_shader_parameter("house", house)
	tm.set_shader_parameter("lamp", lamp * flick)
	var on_her: float = spot.w * (1.0 - smoothstep(spot.z * 0.8, spot.z * 1.3, absf(foe.shown_x() - spot.x))) if spot.z > 0.0 else 0.0
	crane_view.figure._low = foe.floor_z < -0.5
	crane_view.figure.light(her, on_her, lamp * flick if foe.depth < -1.0 else lamp * 0.25, Vector3((-6.28 - foe.shown_x()) * float(foe.facing), 0.30 - foe.floor_z - 1.4, 4.06 + foe.depth))
	var dim: float = clampf(maxf(house, maxf(lamp * 0.5, front_light * 0.8)) + spot.w * 0.4, 0.05, 1.0)
	(hero.material as ShaderMaterial).set_shader_parameter("mist", Vector3(0.50, 0.51, 0.53) * dim)


func _drape(c: MeshInstance3D, root: float, edge: float, puff: float) -> void:
	c.visible = absf(root - edge) > 0.05
	if not c.visible:
		return
	var m: ShaderMaterial = c.material_override
	m.set_shader_parameter("edge", edge)
	m.set_shader_parameter("root", root)
	m.set_shader_parameter("pull", curtain_pull)
	m.set_shader_parameter("puff", puff)
	m.set_shader_parameter("hand", curtain_hand)
	m.set_shader_parameter("wave", clock * 1.7)
	m.set_shader_parameter("front", front_light)
	m.set_shader_parameter("folds", 1.0 if curtain_edge_b <= -WING else 0.55)       # 两边各半幅的时候，褶子也只要一半
	_cast_two(m)


## 第三幕的白光从台口底下打上来：她和主角的影子放大了落在幕上，跟着他们打。
func _cast_two(m: ShaderMaterial) -> void:
	if front_light < 0.02 or foe.depth > 0.5 or player == null or hero.texture == null:
		m.set_shader_parameter("cast", 0.0)
		return
	var size: Vector2 = get_viewport().get_visible_rect().size
	var per: float = float(hero_meta["px_per_m"])
	m.set_shader_parameter("cast", CAST)
	m.set_shader_parameter("her_tex", crane_view.figure.texture())
	m.set_shader_parameter("her_face", float(foe.facing))
	m.set_shader_parameter("her_at", Vector4(_ppm / size.x, _ppm / size.y, cam.position.x, project(B(0, 0, 0)).y / size.y))
	m.set_shader_parameter("man_tex", hero.texture)
	m.set_shader_parameter("man_at", Vector4(hero_x, hero_z, per * float(player.actor.facing), per))
	var cell: Rect2 = hero.region_rect if hero.visible and hero.modulate.a > 0.5 else Rect2()
	m.set_shader_parameter("man_box", Vector4(cell.position.x, cell.position.y, cell.size.x, cell.size.y))
	m.set_shader_parameter("man_foot", -hero.offset)


## 她吊在幕后头的时候，画面上从哪到哪被幕挡着（两幅，左右左右）；她在幕前头就是全 0。
func veil() -> Vector4:
	if foe.depth < DRAPE + 0.3:
		return Vector4.ZERO
	var a: float = project(B(curtain_root, DRAPE, 1.0)).x
	var b: float = project(B(curtain_edge, DRAPE, 1.0)).x
	var c: float = project(B(-WING, DRAPE, 1.0)).x
	var d: float = project(B(curtain_edge_b, DRAPE, 1.0)).x
	return Vector4(minf(a, b), maxf(a, b), minf(c, d), maxf(c, d))


## 她在幕上的影子：从油灯那儿照过来的剪影，交给幕的材质去投。
func shadow(on: bool) -> void:
	if not on:
		crane_view.figure.shade(false)
		_curtain_mat.set_shader_parameter("shade", 0.0)
		return
	var f: float = float(foe.facing)
	var at: Vector3 = Vector3((-6.28 - foe.shown_x()) * f, 0.30 - foe.floor_z, 4.06 + foe.depth)
	var box: Vector4 = Vector4(-2.6, -1.9, 4.6, 3.5)                 # 朝她面前看得远一些
	_curtain_mat.set_shader_parameter("shade_tex", crane_view.figure.shade(true, at, box))
	_curtain_mat.set_shader_parameter("shade_box", box if f > 0.0 else Vector4(-box.x, box.y, -box.z, box.w))
	_curtain_mat.set_shader_parameter("shade", 1.0)


func _process(delta: float) -> void:
	clock += delta
	wheel += wheel_speed * delta
	_puff_v += (-curtain_puff * 26.0 - _puff_v * 2.6) * delta
	curtain_puff += _puff_v * delta
	for n: String in gowns:
		gowns[n].settle(delta)
	_sync_hero()
	step_camera(delta)
	layout_overlay()


## 幕猛一停，还要晃几下。
func jolt_curtain(v: float) -> void:
	_puff_v += v
